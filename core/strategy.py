class InertiaStrategy:
    def __init__(self, ticks_necesarios=8):
        self.ticks_necesarios = ticks_necesarios

    def analizar(self, ticks):
        """Analiza la tendencia e inercia de los últimos ticks."""
        if not isinstance(ticks, list) or len(ticks) < self.ticks_necesarios:
            return None

        try:
            ticks = [float(t) for t in ticks]
        except (TypeError, ValueError):
            return None
            
        deltas = [ticks[i] - ticks[i-1] for i in range(1, len(ticks))]
        if len(deltas) < 2:
            return None

        direcciones = [1 if d > 0 else (-1 if d < 0 else 0) for d in deltas]
        tendencia_previa = sum(deltas[-7:-2])
        
        # Lógica de inercia: tendencia + confirmación de últimos 2 ticks
        if tendencia_previa < 0 and direcciones[-1] == -1 and direcciones[-2] == -1:
            return "PUT"
        elif tendencia_previa > 0 and direcciones[-1] == 1 and direcciones[-2] == 1:
            return "CALL"
            
        return None