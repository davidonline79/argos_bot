"""Estrategia de inercia filtrada por RSI sobre cierres de vela M1."""

import time

from core.estrategias.inercia import EstrategiaInercia
from core.technical_indicators import TechnicalIndicators
from core.cierres_vela import CierresVela


class EstrategiaInerciRSI(EstrategiaInercia):
    """Igual que Inercia pero veta señales en zonas RSI extremas.

    El RSI se calcula sobre los cierres de las últimas 14 velas de 1 minuto,
    no sobre ticks crudos. Cada tick alimenta el agregador CierresVela vía
    registrar_tick(), que el engine llama en cada precio nuevo.

    Añade sobre Inercia:
        - CALL vetado si RSI >= RSI_SOBRECOMPRA (>= 70): agotamiento alcista.
        - PUT  vetado si RSI <= RSI_SOBREVENTA  (<= 30): agotamiento bajista.
    """

    RSI_PERIODO: int = 14
    RSI_SOBRECOMPRA: float = 70.0
    RSI_SOBREVENTA: float = 30.0

    def __init__(self, ticks_necesarios: int = 8, ventana_tendencia: int = 300,
                 ojo_visual=None, usar_ocr_rsi: bool = False,
                 intervalo_lectura_rsi_seg: float = 0.2):
        super().__init__(ticks_necesarios=ticks_necesarios, ventana_tendencia=ventana_tendencia)
        # Acumula cierres de velas M1 para el RSI
        self._cierres_vela = CierresVela(timeframe_seg=60, max_cierres=self.RSI_PERIODO + 6)
        self._ojo_visual = ojo_visual
        self._usar_ocr_rsi = usar_ocr_rsi
        self._intervalo_lectura_rsi_seg = max(0.05, float(intervalo_lectura_rsi_seg))
        self._ultimo_estado_rsi_visual = None
        self._ultimo_estado_rsi_ts = 0.0
        self._ultimo_color_cierre_vela = None
        self._rsi_extremo_desde_ts = 0.0

    def _estado_rsi_visual_cacheado(self):
        """Lee RSI visual con rate-limit para reducir coste por iteración."""
        ahora = time.perf_counter()
        if (ahora - self._ultimo_estado_rsi_ts) < self._intervalo_lectura_rsi_seg:
            return self._ultimo_estado_rsi_visual

        try:
            estado = self._ojo_visual.leer_estado_rsi_lineas()
        except Exception:
            estado = None

        self._ultimo_estado_rsi_visual = estado
        self._ultimo_estado_rsi_ts = ahora
        return estado

    @property
    def nombre(self) -> str:
        return "InerciRSI"

    def registrar_tick(self, precio: float) -> None:
        """Alimenta el agregador de cierres de vela con cada nuevo tick."""
        self._cierres_vela.registrar(precio)

    def registrar_cierre_vela(self, open_: float, high: float, low: float,
                              close: float, color: str) -> None:
        """Memoriza el color de la última vela cerrada (GREEN/RED/NEUTRAL)."""
        self._ultimo_color_cierre_vela = color

    def _evaluar_riesgo_rsi(self) -> bool:
        """Devuelve True si el RSI se encuentra en zona de sobrecompra o sobreventa."""
        if self._usar_ocr_rsi and self._ojo_visual is not None:
            estado = self._estado_rsi_visual_cacheado()
            if estado in ("OVERBOUGHT", "OVERSOLD"):
                return True
            if estado == "NEUTRAL":
                return False

        rsi_val = None
        if self._usar_ocr_rsi and self._ojo_visual is not None:
            try:
                rsi_val = self._ojo_visual.leer_rsi_pantalla()
            except Exception:
                pass

        if rsi_val is None:
            rsi_val = TechnicalIndicators.rsi(self._cierres_vela.cierres, self.RSI_PERIODO)

        if rsi_val is not None:
            return rsi_val >= self.RSI_SOBRECOMPRA or rsi_val <= self.RSI_SOBREVENTA
        return False

    def generar_senal(self, ticks: list) -> str | None:
        # 1) Verificamos si llevamos más de 15s atascados en riesgo extremo.
        if self._evaluar_riesgo_rsi():
            ahora = time.time()
            if self._rsi_extremo_desde_ts == 0.0:
                self._rsi_extremo_desde_ts = ahora
            elif (ahora - self._rsi_extremo_desde_ts) > 120.0:
                self._rsi_extremo_desde_ts = 0.0
                return "ROTAR_PAR"
        else:
            self._rsi_extremo_desde_ts = 0.0

        # Si no hay estancamiento, la estrategia base genera sus CALL/PUT normales
        return super().generar_senal(ticks)

    def validar_senal(self, senal: str, ticks: list) -> tuple[bool, str]:
        """Veto RSI (sobre cierres M1) primero, luego delega en Inercia."""
        # 1) Preferente: detección visual de líneas RSI (blanca vs roja/verde)
        if self._usar_ocr_rsi and self._ojo_visual is not None:
            estado = self._estado_rsi_visual_cacheado()

            if estado == "OVERBOUGHT" and senal == "CALL":
                return False, "RSI visual sobrecompra (línea blanca sobre 70)"
            if estado == "OVERSOLD" and senal == "PUT":
                return False, "RSI visual sobreventa (línea blanca bajo 30)"

            # Si se detecta estado neutral, no hace falta OCR numérico.
            if estado == "NEUTRAL":
                return super().validar_senal(senal, ticks)

        rsi_val = None

        # Vía rápida: RSI leído por OCR del indicador dibujado en plataforma.
        if self._usar_ocr_rsi and self._ojo_visual is not None:
            try:
                rsi_val = self._ojo_visual.leer_rsi_pantalla()
            except Exception:
                rsi_val = None

        # Fallback robusto: RSI sobre cierres M1 si OCR no está disponible.
        if rsi_val is None:
            rsi_val = TechnicalIndicators.rsi(self._cierres_vela.cierres, self.RSI_PERIODO)

        if rsi_val is not None:
            if senal == "CALL" and rsi_val >= self.RSI_SOBRECOMPRA:
                return False, f"RSI sobrecompra ({rsi_val:.1f} ≥ {self.RSI_SOBRECOMPRA:.0f})"
            if senal == "PUT" and rsi_val <= self.RSI_SOBREVENTA:
                return False, f"RSI sobreventa ({rsi_val:.1f} ≤ {self.RSI_SOBREVENTA:.0f})"

        return super().validar_senal(senal, ticks)
