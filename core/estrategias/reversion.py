"""Estrategia REVERSIÓN: CALL cuando cierre de vela verde."""

from core.estrategias.color_cierre_base import EstrategiaColorCierreBase


class EstrategiaReversion(EstrategiaColorCierreBase):
    NOMBRE_ESTRATEGIA = "Reversion"
    COLOR_OBJETIVO = "GREEN"
    ACCION_OBJETIVO = "CALL"
    SENAL_UNICA = "CALL"
