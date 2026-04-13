"""Estrategia Volumétrica Bajista: PUT en cierres rojos (volumen bajista)."""

from core.estrategias.color_cierre_base import EstrategiaColorCierreBase


class EstrategiaVolumetricaBajista(EstrategiaColorCierreBase):
    NOMBRE_ESTRATEGIA = "Volumetrica Bajista"
    COLOR_OBJETIVO = "RED"
    ACCION_OBJETIVO = "PUT"
