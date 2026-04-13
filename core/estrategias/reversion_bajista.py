"""Estrategia Reversión Bajista: PUT en cierres rojos (resistencias)."""

from core.estrategias.color_cierre_base import EstrategiaColorCierreBase


class EstrategiaReversionBajista(EstrategiaColorCierreBase):
    NOMBRE_ESTRATEGIA = "Reversion Bajista"
    COLOR_OBJETIVO = "RED"
    ACCION_OBJETIVO = "PUT"
