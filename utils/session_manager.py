"""Gestión de la sesión: estado, saldo, stop-loss y cambio de importe."""

import random

from config import config as cfg


class SessionManager:
    """Controla el estado de la sesión de trading."""

    def __init__(self, teclado, ojo_visual=None):
        self.teclado = teclado
        self.ojo_visual = ojo_visual

    # ------------------------------------------------------------------ #
    # Saldo inicial                                                        #
    # ------------------------------------------------------------------ #

    def pedir_saldo(self):
        """Obtiene el saldo inicial.

        Prioriza lectura automática por OCR. Si falla, usa entrada manual.

        Returns:
            float o None si inválido
        """
        saldo = self._leer_saldo_inicial_ocr()
        if saldo is not None:
            print(f"✅ Saldo inicial detectado automáticamente: ${saldo:.2f}")
            return saldo

        print("⚠️ No se pudo leer saldo inicial por OCR. Fallback manual.")
        try:
            saldo = float(input("👉 Introduce Saldo Inicial: "))
        except (TypeError, ValueError):
            print("❌ Saldo inválido.")
            return None

        if saldo <= 0:
            print("❌ Saldo debe ser > 0.")
            return None

        return saldo

    def _leer_saldo_inicial_ocr(self, intentos=8):
        """Intenta leer el saldo inicial desde pantalla con OCR.

        Usa varias lecturas y devuelve una estimación robusta para evitar
        falsos positivos puntuales (ej: leer "30" cuando el saldo real es 259.xx).
        """
        if self.ojo_visual is None:
            return None

        import time
        import statistics

        lecturas_validas = []

        for intento in range(1, intentos + 1):
            saldo = self.ojo_visual.obtener_saldo_pantalla()
            if saldo is not None and saldo > 0:
                lecturas_validas.append(float(saldo))
            if intento < intentos:
                time.sleep(0.35)

        if not lecturas_validas:
            return None

        # Mediana robusta contra outliers OCR de una sola lectura.
        saldo_estimado = float(statistics.median(lecturas_validas))
        if len(lecturas_validas) >= 3:
            print(f"🔎 OCR saldo (muestras): {', '.join(f'{x:.2f}' for x in lecturas_validas)}")
            print(f"✅ Saldo OCR estabilizado: ${saldo_estimado:.2f}")
        return saldo_estimado

    # ------------------------------------------------------------------ #
    # Control de parada de sesión                                          #
    # ------------------------------------------------------------------ #

    def debe_detener(
        self,
        operaciones_cerradas,
        saldo_inicial,
        gestor,
        inicio_sesion: float | None = None,
        stop_loss_pct: float | None = None,
        take_profit_pct: float | None = None,
    ):
        """Comprueba si la sesión debe detenerse.

        Returns:
            str | None: motivo de parada si hay que detener la operativa
        """
        import time as time_module
        
        # Control de duración máxima de sesión (cansancio humano)
        if inicio_sesion is not None:
            tiempo_transcurrido = time_module.time() - inicio_sesion
            if tiempo_transcurrido >= cfg.MAX_TIEMPO_SESION_SEG:
                horas = tiempo_transcurrido / 3600
                return f"Fatiga humana: sesión de {horas:.1f}h exceeds límite de {cfg.MAX_TIEMPO_SESION_SEG/3600:.1f}h"

        stop_loss_cfg = float(stop_loss_pct if stop_loss_pct is not None else cfg.STOP_LOSS_SESION_PCT)
        stop_loss_cfg_con_rango = random.uniform(stop_loss_cfg - 0.2, stop_loss_cfg)
        take_profit_cfg = float(
            take_profit_pct if take_profit_pct is not None else cfg.TAKE_PROFIT_SESION_PCT
        )

        if operaciones_cerradas >= cfg.MAX_OPERACIONES_SESION:
            return f"Límite de operaciones alcanzado ({cfg.MAX_OPERACIONES_SESION})"

        if saldo_inicial > 0:
            perdida_pct = ((saldo_inicial - gestor.caja_actual) / saldo_inicial) * 100
            if perdida_pct >= stop_loss_cfg_con_rango:
                return f"Stop-loss de sesión alcanzado ({perdida_pct:.2f}% vs {stop_loss_cfg_con_rango:.2f}%)"

            ganancia_pct = ((gestor.caja_actual - saldo_inicial) / saldo_inicial) * 100
            if ganancia_pct >= take_profit_cfg:
                return f"Take-profit de sesión alcanzado ({ganancia_pct:.2f}%)"

        return None
