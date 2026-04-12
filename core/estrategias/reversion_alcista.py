"""Estrategia Reversión Alcista: CALL en cierres verdes (soportes)."""

from core.estrategia_base import EstrategiaBase


class EstrategiaReversionAlcista(EstrategiaBase):
    """REVERSIÓN ALCISTA: CALL cuando cierra vela GREEN.
    
    Basada en reversión de precios en niveles de soporte.
    Genera CALL cuando la vela cierra verde (precio sube).
    """

    def __init__(self):
        super().__init__()
        self._ultimo_color = None

    @property
    def nombre(self) -> str:
        return "Reversion Alcista"

    def generar_senal(self, ticks: list) -> str | None:
        """Retorna CALL si la última vela fue GREEN."""
        if self._ultimo_color == "GREEN":
            return "CALL"
        return None

    def registrar_cierre_vela(self, open_: float, high: float, low: float,
                              close: float, color: str) -> None:
        """Registra el color de la última vela."""
        self._ultimo_color = color
