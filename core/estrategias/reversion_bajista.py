"""Estrategia Reversión Bajista: PUT en cierres rojos (resistencias)."""

from core.estrategia_base import EstrategiaBase


class EstrategiaReversionBajista(EstrategiaBase):
    """REVERSIÓN BAJISTA: PUT cuando cierra vela RED.
    
    Basada en reversión de precios en niveles de resistencia.
    Genera PUT cuando la vela cierra roja (precio baja).
    """

    def __init__(self):
        super().__init__()
        self._ultimo_color = None

    @property
    def nombre(self) -> str:
        return "Reversion Bajista"

    def generar_senal(self, ticks: list) -> str | None:
        """Retorna PUT si la última vela fue RED."""
        if self._ultimo_color == "RED":
            return "PUT"
        return None

    def registrar_cierre_vela(self, open_: float, high: float, low: float,
                              close: float, color: str) -> None:
        """Registra el color de la última vela."""
        self._ultimo_color = color
