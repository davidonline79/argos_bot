"""Vetos genéricos de plataforma independientes de la estrategia: S/R e IA."""


class VetoEngine:
    """Aplica vetos genéricos (S/R, IA) que son válidos para cualquier estrategia.

    El veto de tendencia es responsabilidad de cada estrategia (EstrategiaBase.validar_senal).
    """

    def __init__(self, sr_detector, validador_ia, sr_proximidad=0.0005):
        self.sr_detector = sr_detector
        self.validador_ia = validador_ia
        self.sr_proximidad = sr_proximidad

    def veto_sr(self, senal, ticks):
        """Rechaza señal si el precio está cerca de una zona S/R crítica.

        Returns:
            bool: True si debe vetarse
        """
        if not ticks:
            return False

        precio_actual = ticks[-1]
        soportes, resistencias = self.sr_detector.detectar_niveles(ticks)

        if senal == 'CALL' and self.sr_detector.cerca_de_nivel(
                precio_actual, resistencias, self.sr_proximidad):
            return True

        if senal == 'PUT' and self.sr_detector.cerca_de_nivel(
                precio_actual, soportes, self.sr_proximidad):
            return True

        return False

    def veto_ia(self, senal, ticks):
        """Veto por modelo IA.

        Returns:
            tuple: (vetado: bool, probabilidad: float)
        """
        return self.validador_ia.veto(list(ticks), senal)

    def validar_cascada(self, senal, ticks):
        """Aplica vetos genéricos en cascada: S/R → IA.

        Returns:
            tuple: (aprobada: bool, motivo: str, prob_ia: float)
        """
        if self.veto_sr(senal, ticks):
            return False, "S/R (proximidad zona crítica)", 0.0

        vetado, prob = self.veto_ia(senal, ticks)
        if vetado:
            return False, f"IA (P(Win)={prob:.1%})", prob

        return True, "OK", prob
