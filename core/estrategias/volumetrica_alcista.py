"""Estrategia Volumétrica Alcista: CALL en cierres verdes (volumen alcista)."""

from core.estrategias.color_cierre_base import EstrategiaColorCierreBase


class EstrategiaVolumetricaAlcista(EstrategiaColorCierreBase):
    NOMBRE_ESTRATEGIA = "Volumetrica Alcista"
    COLOR_OBJETIVO = "GREEN"
    ACCION_OBJETIVO = "CALL"
