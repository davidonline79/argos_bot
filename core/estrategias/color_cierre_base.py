"""Base reusable para estrategias basadas en color de cierre de vela."""

from core.estrategia_base import EstrategiaBase


class EstrategiaColorCierreBase(EstrategiaBase):
    """Estrategia genérica: emite una señal al detectar color objetivo de vela.

    Clases hijas deben definir:
    - NOMBRE_ESTRATEGIA
    - COLOR_OBJETIVO: 'GREEN' o 'RED'
    - ACCION_OBJETIVO: 'CALL' o 'PUT'
    - SENAL_UNICA (opcional): si se define, rechaza la señal opuesta en validar.
    """

    NOMBRE_ESTRATEGIA = "ColorCierre"
    COLOR_OBJETIVO = "GREEN"
    ACCION_OBJETIVO = "CALL"
    SENAL_UNICA: str | None = None

    def __init__(self):
        super().__init__()
        self._ultimo_color = None

    @property
    def nombre(self) -> str:
        return self.NOMBRE_ESTRATEGIA

    def generar_senal(self, ticks: list) -> str | None:
        if self._ultimo_color == self.COLOR_OBJETIVO:
            return self.ACCION_OBJETIVO
        return None

    def validar_senal(self, senal: str, ticks: list) -> tuple[bool, str]:
        if self.SENAL_UNICA and senal and senal != self.SENAL_UNICA:
            return False, f"{self.NOMBRE_ESTRATEGIA} solo genera {self.SENAL_UNICA}"
        return True, "OK"

    def registrar_cierre_vela(
        self,
        open_: float,
        high: float,
        low: float,
        close: float,
        color: str,
    ) -> None:
        self._ultimo_color = color
