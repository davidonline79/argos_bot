"""Estrategia de inercia: sigue el impulso del mercado."""

from core.estrategia_base import EstrategiaBase
from core.market_analyzer import MarketFilter


class EstrategiaInercia(EstrategiaBase):
    """Genera señales siguiendo la tendencia e inercia de los últimos ticks.

    CALL cuando: tendencia previa alcista + 2 últimos ticks al alza.
    PUT  cuando: tendencia previa bajista + 2 últimos ticks a la baja.

    Veto propio (validar_senal):
        Rechaza señales contratendencia cuando hay >= 100 ticks disponibles.
        Este veto es específico de esta estrategia y no aplica a otras.
    """

    def __init__(self, ticks_necesarios: int = 8, ventana_tendencia: int = 300):
        self.ticks_necesarios = ticks_necesarios
        self._filtro = MarketFilter(ventana_ticks=ventana_tendencia)

    @property
    def nombre(self) -> str:
        return "Inercia"

    def generar_senal(self, ticks: list) -> str | None:
        if not isinstance(ticks, list) or len(ticks) < self.ticks_necesarios:
            return None
        try:
            ticks = [float(t) for t in ticks]
        except (TypeError, ValueError):
            return None

        deltas = [ticks[i] - ticks[i - 1] for i in range(1, len(ticks))]
        if len(deltas) < 2:
            return None

        direcciones = [1 if d > 0 else (-1 if d < 0 else 0) for d in deltas]
        tendencia_previa = sum(deltas[-7:-2])

        if tendencia_previa < 0 and direcciones[-1] == -1 and direcciones[-2] == -1:
            return "PUT"
        elif tendencia_previa > 0 and direcciones[-1] == 1 and direcciones[-2] == 1:
            return "CALL"

        return None

    def validar_senal(self, senal: str, ticks: list) -> tuple[bool, str]:
        """Veto si la señal va contratendencia (requiere >= 100 ticks)."""
        if len(ticks) < 100:
            return True, "OK"

        direccion = self._filtro.detectar_direccion_tendencia(list(ticks))

        if direccion == "ALCISTA" and senal == "PUT":
            return False, f"TENDENCIA ({senal} vs ALCISTA)"
        if direccion == "BAJISTA" and senal == "CALL":
            return False, f"TENDENCIA ({senal} vs BAJISTA)"

        return True, "OK"
