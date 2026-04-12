"""Estrategia Volumétrica Bajista: PUT en cierres rojos (volumen bajista)."""

from core.estrategia_base import EstrategiaBase


class EstrategiaVolumetricaBajista(EstrategiaBase):
    """VOLUMÉTRICA BAJISTA: PUT cuando cierra vela RED.
    
    Basada en análisis de volumen en movimientos bajistas.
    Genera PUT cuando la vela cierra roja (precio baja).
    """

    def __init__(self):
        super().__init__()
        self._ultimo_color = None

    @property
    def nombre(self) -> str:
        return "Volumetrica Bajista"

    def generar_senal(self, ticks: list) -> str | None:
        """Retorna PUT si la última vela fue RED."""
        if self._ultimo_color == "RED":
            return "PUT"
        return None

    def registrar_cierre_vela(self, open_: float, high: float, low: float,
                              close: float, color: str) -> None:
        """Registra el color de la última vela."""
        self._ultimo_color = color
