import numpy as np

class MarketFilter:
    def __init__(self, ventana_ticks=300):
        self.ventana = ventana_ticks
        self.umbral_lateral = 0.00005 # Ajustar según el par (ej: 5 pips de rango)

    def analizar_fase(self, ticks):
        if len(ticks) < self.ventana:
            return "ANALIZANDO", 0
        
        # Calculamos la volatilidad de la muestra
        precios = np.array(ticks[-self.ventana:])
        volatilidad = np.std(precios)
        if volatilidad == 0:
            return "LATERAL", 0
        
        # Cálculo de tendencia simple (pendiente)
        pendiente = abs(precios[-1] - precios[0])
        
        if volatilidad < self.umbral_lateral:
            return "LATERAL", volatilidad
        elif pendiente > (volatilidad * 1.5):
            return "TENDENCIA", volatilidad
        else:
            return "ESTABLE", volatilidad

    def detectar_direccion_tendencia(self, ticks):
        """Detecta si la tendencia es alcista (subida), bajista (bajada) o ninguna.
        
        Retorna: "ALCISTA", "BAJISTA" o None
        """
        if len(ticks) < self.ventana:
            return None
        
        precios = np.array(ticks[-self.ventana:])
        pendiente_neta = precios[-1] - precios[0]
        volatilidad = np.std(precios)
        
        # Solo si hay tendencia clara (diferencia neta > volatilidad)
        if abs(pendiente_neta) < volatilidad:
            return None
        
        return "ALCISTA" if pendiente_neta > 0 else "BAJISTA"


class SRDetector:
    """Detector algorítmico de Soportes y Resistencias por fractales."""

    def __init__(self, ventana_analisis=300, sensibilidad=10):
        self.ventana_analisis = ventana_analisis
        self.sensibilidad = sensibilidad

    def detectar_niveles(self, ticks):
        """
        Detecta niveles fractales en la ventana reciente.

        Un punto es resistencia si es máximo local frente a n ticks a izquierda y derecha.
        Un punto es soporte si es mínimo local frente a n ticks a izquierda y derecha.
        """
        if not isinstance(ticks, list) or len(ticks) < (self.sensibilidad * 2 + 1):
            return [], []

        precios = np.array(ticks[-self.ventana_analisis:], dtype=np.float64)
        n = self.sensibilidad
        resistencias = []
        soportes = []

        for i in range(n, len(precios) - n):
            centro = precios[i]
            izquierda = precios[i - n:i]
            derecha = precios[i + 1:i + n + 1]

            if centro >= np.max(izquierda) and centro >= np.max(derecha):
                resistencias.append(float(centro))
            if centro <= np.min(izquierda) and centro <= np.min(derecha):
                soportes.append(float(centro))

        # Conserva solo niveles únicos redondeados para evitar duplicados por ruido.
        resistencias = sorted(set(round(v, 6) for v in resistencias))
        soportes = sorted(set(round(v, 6) for v in soportes))
        return soportes, resistencias

    @staticmethod
    def cerca_de_nivel(precio_actual, niveles, umbral):
        """Devuelve True si el precio está a umbral o menos de algún nivel."""
        if precio_actual is None or not niveles:
            return False
        return any(abs(precio_actual - nivel) <= umbral for nivel in niveles)