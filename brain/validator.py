"""
brain/validator.py — SignalValidatorIA: Módulo de Veto de IA (ARGOS V2)

Arquitectura de latencia optimizada para operaciones de 3 segundos:

  1. Modelo cargado UNA SOLA VEZ en memoria al arrancar el bot.
     → Sin I/O en disco durante el trading en caliente.

  2. Inferencia sobre np.ndarray crudo (shape 1×21).
     → Evitar pandas DataFrame elimina ~15-20ms de overhead por llamada.

  3. XGBoost predict_proba en single-row: ~2-7ms (backend C++).

  4. extract_features() 100% NumPy vectorizado: ~1-3ms.

  Tiempo total esperado de inferencia: 3–10ms  ──────────────────── bajo el límite de 50ms.

Modos de operación:
  - ACTIVO:      modelo .pkl cargado → veta si P(Win) < umbral.
  - TRANSPARENTE: sin .pkl o sin librerías → aprueba todo (sin interrumpir trading).
"""

import os
import numpy as np

from brain.features import extract_features

try:
    import joblib
    _IA_DISPONIBLE = True
except ImportError:
    _IA_DISPONIBLE = False

MODEL_PATH  = os.path.join(os.path.dirname(__file__), "model_veto.pkl")
UMBRAL_DEFAULT = 0.65


class SignalValidatorIA:
    """
    Validador de señales mediante XGBoost.

    Uso en main.py:
        validator = SignalValidatorIA(umbral=cfg.IA_UMBRAL_VETO)
        vetado, prob = validator.veto(ticks_filtro, "CALL")
        if vetado:
            continue   # saltar el trade
    """

    def __init__(self, umbral: float = UMBRAL_DEFAULT):
        if not (0.0 < umbral < 1.0):
            raise ValueError(f"umbral debe estar en (0, 1), recibido: {umbral}")
        self.umbral = umbral
        self.modelo  = None
        self.activo  = False
        self._cargar_modelo()

    # ── Carga del modelo ───────────────────────────────────────────────────────

    def _cargar_modelo(self) -> None:
        if not _IA_DISPONIBLE:
            print("⚠️  joblib no disponible. Validador IA en modo transparente.")
            return

        if os.path.exists(MODEL_PATH):
            try:
                self.modelo = joblib.load(MODEL_PATH)
                self.activo = True
                print(f"✅ Modelo IA cargado | Umbral de veto: {self.umbral:.0%}")
            except Exception as e:
                print(f"⚠️  Error cargando modelo IA ({e}). Modo transparente.")
        else:
            print(
                f"⚠️  {MODEL_PATH} no encontrado.\n"
                "   El validador opera en modo TRANSPARENTE (sin veto).\n"
                "   Cuando tengas 30+ operaciones, entrena el modelo con:\n"
                "       python -m brain.trainer"
            )

    # ── Inferencia ─────────────────────────────────────────────────────────────

    def veto(self, ticks: list, direccion: str) -> tuple:
        """
        Evalúa si la IA debe bloquear la señal.

        Args:
            ticks:     Historial de precios (>= brain.features.MIN_TICKS).
            direccion: "CALL" o "PUT".

        Returns:
            (vetado: bool, prob: float)
              vetado = True  → IA bloquea el trade.
              prob           → P(Win) estimada [0.0 – 1.0].

        Latencia objetivo: < 10ms.
        """
        # Modo transparente: sin modelo o sin datos suficientes → aprobar
        if not self.activo:
            return False, 1.0

        feats = extract_features(ticks)
        if feats is None:
            return False, 1.0

        dir_enc = 1.0 if direccion == "CALL" else 0.0

        # Vector de entrada: 20 features + dirección codificada → shape (1, 21)
        X = np.array(feats + [dir_enc], dtype=np.float64).reshape(1, -1)

        prob   = float(self.modelo.predict_proba(X)[0][1])
        vetado = prob < self.umbral

        return vetado, prob
