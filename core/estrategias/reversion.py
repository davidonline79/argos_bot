"""Estrategia REVERSIÓN: CALL cuando cierre de vela verde.

Busca reversiones de tendencia detectando cambios de color de vela.
Genera CALL cuando la última vela cerrada es GREEN (anticipando reversión al alza).
"""

from core.estrategia_base import EstrategiaBase


class EstrategiaReversion(EstrategiaBase):
    """Estrategia REVERSIÓN: CALL en cierres verdes (reversión alcista).

    Generación de señal:
        - Requiere cierre de vela GREEN confirmado
        - Genera CALL para aprovechar reversión esperada al alza

    Validación:
        - Sin vetos adicionales (aprueba cualquier CALL)
        - No genera PUT (estrategia unidireccional)
    """

    def __init__(self):
        super().__init__()
        self._ultimo_color_cierre = None

    @property
    def nombre(self) -> str:
        return "Reversion"

    def generar_senal(self, ticks: list) -> str | None:
        """
        Genera CALL si la última vela cerrada fue GREEN.
        No genera señales sin información de cierre.

        Returns: 'CALL', or None
        """
        # Solo se genera CALL cuando se ha registrado un cierre verde
        # El color se establece via registrar_cierre_vela()
        if self._ultimo_color_cierre == "GREEN":
            return "CALL"
        return None

    def validar_senal(self, senal: str, ticks: list) -> tuple[bool, str]:
        """Aprueba cualquier CALL. Rechaza PUT (estrategia unidireccional)."""
        if senal == "PUT":
            return False, "Reversion solo genera CALL (no PUT)"
        return True, "OK"

    def registrar_cierre_vela(self, open_: float, high: float, low: float,
                              close: float, color: str) -> None:
        """Memoriza el color de la última vela cerrada.

        color ∈ {'GREEN', 'RED', 'NEUTRAL'}
        """
        self._ultimo_color_cierre = color
