"""Retrocompatibilidad: InertiaStrategy → EstrategiaInercia."""
from core.estrategias.inercia import EstrategiaInercia


class InertiaStrategy(EstrategiaInercia):
    """Alias retrocompat. Mantiene el método .analizar() usado en tests anteriores."""

    def analizar(self, ticks):
        return self.generar_senal(ticks)