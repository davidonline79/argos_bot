"""Estrategia Reversión Alcista: CALL en cierres verdes (soportes)."""

from core.estrategias.color_cierre_base import EstrategiaColorCierreBase


class EstrategiaReversionAlcista(EstrategiaColorCierreBase):
    NOMBRE_ESTRATEGIA = "Reversion Alcista"
    COLOR_OBJETIVO = "GREEN"
    ACCION_OBJETIVO = "CALL"
