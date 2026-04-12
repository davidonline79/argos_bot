"""Estrategia VOLUMÉTRICA: PUT cuando cierre de vela roja.

Busca reversiones siguiendo cambios volumétricos de precio.
Genera PUT cuando la última vela cerrada es RED (anticipando reversión a la baja).
"""

from core.estrategia_base import EstrategiaBase


class EstrategiaVolumetrica(EstrategiaBase):
    """Estrategia VOLUMÉTRICA: PUT en cierres rojos (reversión bajista).

    Generación de señal:
        - Requiere cierre de vela RED confirmado
        - Genera PUT para aprovechar reversión esperada a la baja

    Validación:
        - Sin vetos adicionales (aprueba cualquier PUT)
        - No genera CALL (estrategia unidireccional)
    """

    def __init__(self):
        super().__init__()
        self._ultimo_color_cierre = None

    @property
    def nombre(self) -> str:
        return "Volumetrica"

    def generar_senal(self, ticks: list) -> str | None:
        """
        Genera PUT si la última vela cerrada fue RED.
        No genera señales sin información de cierre.

        Returns: 'PUT', or None
        """
        # Solo se genera PUT cuando se ha registrado un cierre rojo
        # El color se establece via registrar_cierre_vela()
        if self._ultimo_color_cierre == "RED":
            return "PUT"
        return None

    def validar_senal(self, senal: str, ticks: list) -> tuple[bool, str]:
        """Aprueba cualquier PUT. Rechaza CALL (estrategia unidireccional)."""
        if senal == "CALL":
            return False, "Volumetrica solo genera PUT (no CALL)"
        return True, "OK"

    def registrar_cierre_vela(self, open_: float, high: float, low: float,
                              close: float, color: str) -> None:
        """Memoriza el color de la última vela cerrada.

        color ∈ {'GREEN', 'RED', 'NEUTRAL'}
        """
        self._ultimo_color_cierre = color
