"""
brain/features.py — Ingeniería de Características de Alta Frecuencia (ARGOS V2)

Diseño para latencia < 3ms:
  - Operaciones 100% vectorizadas con NumPy (sin bucles Python en hot path).
  - Sin pandas: el overhead de crear un DataFrame para UNA muestra es ~20ms.
  - Sin I/O en caliente: todo en memoria.

Dataset CSV resultante (22 columnas):
  ┌─────────────────────────────────────────────────────────────────────┐
  │ Grupo A  │ acel_1..5    │ 2ª derivada del precio (aceleración)     │
  │ Grupo B  │ vola_5/10/20 │ Desviación estándar en ventanas rolling  │
  │          │ ratio_vola   │ vola_5 / vola_20  (velocidad de cambio)  │
  │ Grupo C  │ fuerza_sma*  │ (precio - SMA) / SMA                     │
  │          │ cruce_sma    │ señal de cruce SMA-5 vs SMA-10           │
  │          │ pendiente    │ slope regresión lineal (últimos 10 ticks) │
  │ Grupo D  │ mom_3/5/10/20│ retorno porcentual en distintos horizontes│
  │ Grupo E  │ velocidad    │ Δprice último tick                        │
  │          │ pct_alcistas │ % ticks alcistas en ventana de 20        │
  ├─────────────────────────────────────────────────────────────────────┤
  │ Label    │ direccion_enc│ CALL=1, PUT=0                            │
  │          │ etiqueta     │ Win=1, Loss=0                            │
  └─────────────────────────────────────────────────────────────────────┘

Cálculo matemático de cada grupo
─────────────────────────────────
A  Aceleración:
     vel[i]  = price[i] - price[i-1]        (1ª derivada discreta)
     acc[i]  = vel[i]  - vel[i-1]           (2ª derivada discreta)
     → últimas 5 aceleraciones del vector acc

B  Micro-Volatilidad:
     vola_N  = std(prices[-N:])
     ratio   = vola_5 / vola_20             (compresión o expansión local)

C  Fuerza de Tendencia:
     fuerza  = (price - SMA_N) / SMA_N      (distancia relativa normalizada)
     cruce   = +1 si SMA_5 > SMA_10 else -1  (momentum de cruce)
     pendiente = polyfit(range(10), prices[-10:], deg=1)[slope] / price

D  Momentum:
     mom_N   = (price - price[-N-1]) / price[-N-1]  (retorno porcentual)

E  Señales directas:
     velocidad    = vel[-1]                   (dirección instantánea)
     pct_alcistas = count(vel[-20:] > 0) / 20  (presión compradora)
"""

import numpy as np

MIN_TICKS: int = 30  # mínimo para calcular mom_20 con seguridad

NOMBRES_FEATURES: list = [
    # A — Aceleración (5)
    "acel_1", "acel_2", "acel_3", "acel_4", "acel_5",
    # B — Micro-Volatilidad (4)
    "vola_5", "vola_10", "vola_20", "ratio_vola",
    # C — Fuerza de Tendencia (5)
    "fuerza_sma5", "fuerza_sma10", "fuerza_sma20", "cruce_sma", "pendiente",
    # D — Momentum (4)
    "mom_3", "mom_5", "mom_10", "mom_20",
    # E — Señales directas (2)
    "velocidad", "pct_alcistas",
]  # Total: 20 features

# Cabecera completa del CSV de entrenamiento de IA
CABECERA_DATASET_IA: list = NOMBRES_FEATURES + ["direccion_enc", "etiqueta"]


def extract_features(ticks: list) -> list:
    """
    Transforma una serie de precios en un vector de 20 features.

    Args:
        ticks: Lista de floats en orden cronológico (más antiguo → más reciente).
               Debe tener al menos MIN_TICKS=30 elementos.

    Returns:
        Lista de 20 floats, o None si hay datos insuficientes o error numérico.

    Latencia típica: < 3ms (numpy vectorizado, sin I/O, sin pandas).
    """
    if not isinstance(ticks, list) or len(ticks) < MIN_TICKS:
        return None

    try:
        # Tomamos los últimos MIN_TICKS puntos y forzamos float64
        arr    = np.array(ticks[-MIN_TICKS:], dtype=np.float64)
        precio = arr[-1]

        # ── A: Aceleración ─────────────────────────────────────────────────────
        # vel  = np.diff(arr)  →  29 velocidades
        # acc  = np.diff(vel)  →  28 aceleraciones
        vel = np.diff(arr)   # (29,)
        acc = np.diff(vel)   # (28,)
        acel_feats = acc[-5:].tolist()  # [acel_1 .. acel_5]

        # ── B: Micro-Volatilidad ───────────────────────────────────────────────
        vola_5  = float(np.std(arr[-5:]))
        vola_10 = float(np.std(arr[-10:]))
        vola_20 = float(np.std(arr[-20:]))
        ratio_vola = (vola_5 / vola_20) if vola_20 > 1e-10 else 0.0

        # ── C: Fuerza de Tendencia ─────────────────────────────────────────────
        sma_5  = float(np.mean(arr[-5:]))
        sma_10 = float(np.mean(arr[-10:]))
        sma_20 = float(np.mean(arr[-20:]))

        def _fuerza(sma: float) -> float:
            return (precio - sma) / sma if abs(sma) > 1e-10 else 0.0

        fuerza_sma5  = _fuerza(sma_5)
        fuerza_sma10 = _fuerza(sma_10)
        fuerza_sma20 = _fuerza(sma_20)
        cruce_sma    = 1.0 if sma_5 > sma_10 else -1.0

        # Pendiente de regresión lineal normalizada sobre últimos 10 ticks
        x_reg   = np.arange(10, dtype=np.float64)
        coefs   = np.polyfit(x_reg, arr[-10:], 1)
        pendiente = float(coefs[0]) / precio if abs(precio) > 1e-10 else 0.0

        # ── D: Momentum ────────────────────────────────────────────────────────
        def _mom(n: int) -> float:
            ref = arr[-(n + 1)]
            return float((precio - ref) / ref) if abs(ref) > 1e-10 else 0.0

        mom_3  = _mom(3)
        mom_5  = _mom(5)
        mom_10 = _mom(10)
        mom_20 = _mom(20)

        # ── E: Señales directas ────────────────────────────────────────────────
        velocidad    = float(vel[-1])
        pct_alcistas = float(np.sum(vel[-20:] > 0) / 20)

        features = (
            acel_feats
            + [vola_5, vola_10, vola_20, ratio_vola]
            + [fuerza_sma5, fuerza_sma10, fuerza_sma20, cruce_sma, pendiente]
            + [mom_3, mom_5, mom_10, mom_20]
            + [velocidad, pct_alcistas]
        )

        assert len(features) == 20
        return features

    except (IndexError, ZeroDivisionError, ValueError, AssertionError):
        return None
