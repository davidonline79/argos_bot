import numpy as np

class MarketFilter:
    def __init__(self, ventana_ticks=120):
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