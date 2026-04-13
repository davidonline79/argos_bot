"""Estrategia VOLUMÉTRICA: PUT cuando cierre de vela roja."""

from core.estrategias.color_cierre_base import EstrategiaColorCierreBase


class EstrategiaVolumetrica(EstrategiaColorCierreBase):
    NOMBRE_ESTRATEGIA = "Volumetrica"
    COLOR_OBJETIVO = "RED"
    ACCION_OBJETIVO = "PUT"
    SENAL_UNICA = "PUT"
