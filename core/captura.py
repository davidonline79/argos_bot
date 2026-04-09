"""Captura continua de precios y análisis de fase de mercado."""

import time
import threading


class CapturaEngine:
    """Gestiona captura de ticks en background y análisis de fase."""

    CAPTURA_SLEEP_S = 0.01      # 100 Hz
    ANALISIS_MIN_TICKS = 30
    ANALISIS_BUFFER_TICKS = 36000  # 6 minutos a 100 Hz

    def __init__(self, ojo_radar, filtro, ui):
        self.ojo_radar = ojo_radar
        self.filtro = filtro
        self.ui = ui

        self._activo = False
        self._thread = None

    # ------------------------------------------------------------------ #
    # Thread de captura en background                                      #
    # ------------------------------------------------------------------ #

    def iniciar_background(self):
        """Arranca el hilo de captura en background."""
        self._activo = True
        self._thread = threading.Thread(target=self._loop_background, daemon=True)
        self._thread.start()

    def detener_background(self):
        """Detiene el hilo de captura."""
        self._activo = False

    def _loop_background(self):
        while self._activo:
            self.ojo_radar.get_price()
            time.sleep(self.CAPTURA_SLEEP_S)

    # ------------------------------------------------------------------ #
    # Captura + análisis de fase (bloqueante hasta confirmar fase)         #
    # ------------------------------------------------------------------ #

    def capturar_hasta_fase(self, ticks, gestor, saldo_inicial,
                            inicio_sesion, historial_vueltas,
                            stake_inicial=None, primer_disparo=False):
        """Captura ticks y analiza fase hasta confirmar TENDENCIA o ESTABLE.

        Args:
            ticks: deque compartido con el buffer de precios
            gestor: MasanielloNormal activo
            saldo_inicial: float
            inicio_sesion: timestamp float
            historial_vueltas: lista de strings
            stake_inicial: float opcional (muestra stake en UI durante warmup)
            primer_disparo: bool – si True, muestra stake en UI mientras espera

        Returns:
            tuple: (fase confirmada: str, ticks actualizado: deque)
        """
        contador_render = 0
        while True:
            p = self.ojo_radar.get_price()
            if p is not None:
                if not ticks or p != ticks[-1]:
                    ticks.append(p)

            if len(ticks) >= self.ANALISIS_MIN_TICKS:
                fase, _ = self.filtro.analizar_fase(list(ticks))
            else:
                fase = "ANALIZANDO"

            # Renderizar UI cada ~0.1s
            contador_render += 1
            if contador_render >= 10:
                contador_render = 0
                profit_usd = gestor.caja_actual - saldo_inicial
                stake_show = stake_inicial or 0
                pw = (
                    (profit_usd + (stake_show * gestor.payout_rate)) / saldo_inicial * 100
                    if stake_show and saldo_inicial > 0 else 0
                )
                pl = (
                    (profit_usd - stake_show) / saldo_inicial * 100
                    if stake_show and saldo_inicial > 0 else 0
                )
                self.ui.render(
                    fase, len(ticks), gestor, saldo_inicial,
                    inicio_sesion, historial_vueltas,
                    stake=stake_show, pw=pw, pl=pl
                )

            if fase in ["TENDENCIA", "ESTABLE"]:
                if stake_inicial is not None and primer_disparo:
                    print()
                return fase, ticks

            if fase == "LATERAL":
                print("\n⛔ LATERAL. Acumulando datos para confirmar tendencia...")
                continue

            time.sleep(self.CAPTURA_SLEEP_S)
