"""Lógica de vetos en cascada para señales de trading."""


class VetoEngine:
    """Valida señales aplicando vetos en cascada: tendencia → S/R → IA."""

    def __init__(self, filtro, sr_detector, validador_ia, sr_proximidad=0.0005):
        self.filtro = filtro
        self.sr_detector = sr_detector
        self.validador_ia = validador_ia
        self.sr_proximidad = sr_proximidad

    def veto_tendencia(self, senal, ticks):
        """Rechaza señal si va en contra de la tendencia.

        Returns:
            bool: True si debe vetarse
        """
        if not ticks or len(ticks) < 100:
            return False

        direccion = self.filtro.detectar_direccion_tendencia(list(ticks))

        if direccion == "ALCISTA" and senal == "CALL":
            return False
        if direccion == "BAJISTA" and senal == "PUT":
            return False

        return True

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
        """Aplica todos los vetos en cascada.

        Returns:
            tuple: (aprobada: bool, motivo: str, prob_ia: float)
        """
        if self.veto_tendencia(senal, ticks):
            direccion = self.filtro.detectar_direccion_tendencia(list(ticks))
            return False, f"TENDENCIA ({senal} vs {direccion})", 0.0

        if self.veto_sr(senal, ticks):
            return False, "S/R (proximidad zona crítica)", 0.0

        vetado, prob = self.veto_ia(senal, ticks)
        if vetado:
            return False, f"IA (P(Win)={prob:.1%})", prob

        return True, "OK", prob
