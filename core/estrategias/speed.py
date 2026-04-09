"""EstrategiaSpeed – cambios de tendencia con RSI + Zig Zag + confirmación de color."""

import numpy as np
from core.estrategia_base import EstrategiaBase
from core.technical_indicators import TechnicalIndicators


class EstrategiaSpeed(EstrategiaBase):
    """
    Estrategia Speed: detección de reversiones con Zig Zag + RSI + confirmación de color.
    
    Fases:
    1. Zig Zag detecta peak/valley (vertex)
    2. RSI debe estar extremo (>70 sobrecompra o <30 sobreventa)
    3. Candle siguiente debe confirmar con color correcto (roja para CALL, verde para PUT)
    """
    
    nombre = "speed"
    
    # Configuración
    ZIG_ZAG_MIN_PERCENT = 5
    ZIG_ZAG_MAX_PERCENT = 6
    ZIG_ZAG_MIN_TICKS = 3
    RSI_PERIODO = 14
    RSI_SOBRECOMPRA = 70
    RSI_SOBREVENTA = 30
    MIN_TICKS_HISTORIA = 20  # Mínimo para hacer cálculos confiables
    
    def __init__(self):
        super().__init__()
        self.ultimo_vertex = None
        self.vertex_es_pico = None  # True=pico (venta/CALL), False=valle (compra/PUT)
    
    def generar_senal(self, ticks):
        """
        Genera señal si hay cambio de tendencia + RSI extremo.
        
        Returns: 'CALL', 'PUT', or None
        """
        if len(ticks) < self.MIN_TICKS_HISTORIA:
            return None

        # Normalizar: acepta floats directos o dicts OHLC {'c': ...}
        precios = np.array([float(t['c']) if isinstance(t, dict) else float(t) for t in ticks])
        
        # Buscar vértices (peaks/valleys) con Zig Zag
        indices, tipos = TechnicalIndicators.zig_zag(
            precios.tolist(),
            min_percent=self.ZIG_ZAG_MIN_PERCENT,
            max_percent=self.ZIG_ZAG_MAX_PERCENT,
            min_ticks=self.ZIG_ZAG_MIN_TICKS
        )
        
        if not indices:
            return None
        
        # El último vértice es el más reciente
        ultimo_idx = indices[-1]
        ultimo_precio = precios[ultimo_idx]
        es_pico = tipos[-1] == 'HIGH'  # True si es pico (HIGH), False si es valle (LOW)
        
        # ¿Es un vértice nuevo? (no lo habíamos visto)
        if self.ultimo_vertex is None or self.ultimo_vertex[0] != ultimo_idx:
            self.ultimo_vertex = (ultimo_idx, ultimo_precio, es_pico)
            self.vertex_es_pico = es_pico
        else:
            # Mismo vértice, sin cambio todavía
            return None
        
        # Calcular RSI
        rsi_values = TechnicalIndicators.rsi(precios.tolist(), periodo=self.RSI_PERIODO)
        if rsi_values is None:
            return None
        
        rsi_actual = rsi_values
        
        # Validación de extremo RSI según el tipo de vértice
        if es_pico:  # PICO = sobrecompra esperada = CALL
            if rsi_actual > self.RSI_SOBRECOMPRA:
                return 'CALL'
        else:  # VALLE = sobreventa esperada = PUT
            if rsi_actual < self.RSI_SOBREVENTA:
                return 'PUT'
        
        return None
    
    def validar_senal(self, senal, ticks):
        """
        Valida que la señal tenga confirmación de color de candle.
        
        Args:
            senal: 'CALL' o 'PUT'
            ticks: histórico de ticks
        
        Returns: (bool, str) - (es_valida, motivo)
        """
        if senal is None:
            return False, "Señal nula"
        
        if len(ticks) < 2:
            return False, "Historial insuficiente"

        # Normalizar: acepta floats directos o dicts OHLC
        ultimo = ticks[-1]
        penultimo = ticks[-2]
        if isinstance(ultimo, dict):
            open_price = ultimo.get('o')
            close_price = ultimo.get('c')
            if open_price is None or close_price is None:
                return False, "No hay datos OHLC"
        else:
            # Con floats: usamos tick anterior como apertura y último como cierre
            open_price = float(penultimo)
            close_price = float(ultimo)

        color = TechnicalIndicators.candle_color(open_price, close_price)
        
        # Validación de coincidencia señal-color
        if senal == 'CALL':
            # CALL (venta) espera candle ROJA (cierre < apertura)
            if color == 'RED':
                return True, "Confirmada: candle roja"
            else:
                return False, f"Color no coincide: esperaba RED, obtuvo {color}"
        
        elif senal == 'PUT':
            # PUT (compra) espera candle VERDE (cierre > apertura)
            if color == 'GREEN':
                return True, "Confirmada: candle verde"
            else:
                return False, f"Color no coincide: esperaba GREEN, obtuvo {color}"
        
        return False, f"Señal desconocida: {senal}"
