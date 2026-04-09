"""Indicadores técnicos: Zig Zag y RSI para análisis de señales."""

import numpy as np
from typing import List, Tuple, Optional


class TechnicalIndicators:
    """Colección de indicadores técnicos para análisis de trading."""

    @staticmethod
    def rsi(precios: List[float], periodo: int = 14) -> Optional[float]:
        """Calcula el Relative Strength Index (RSI).

        Args:
            precios: Lista de precios de cierre
            periodo: Período del RSI (default: 14)

        Returns:
            Valor del RSI [0-100] o None si datos insuficientes
        """
        if not precios or len(precios) < periodo + 1:
            return None

        precios = np.array(precios[-periodo - 1:], dtype=float)
        deltas = np.diff(precios)

        gains = np.where(deltas > 0, deltas, 0)
        losses = np.where(deltas < 0, -deltas, 0)

        avg_gain = np.mean(gains)
        avg_loss = np.mean(losses)

        if avg_loss == 0:
            return 100.0 if avg_gain > 0 else 50.0

        rs = avg_gain / avg_loss
        rsi = 100 - (100 / (1 + rs))
        return float(rsi)

    @staticmethod
    def zig_zag(precios: List[float], min_percent: float = 5.0,
                max_percent: float = 6.0, min_ticks: int = 3) -> Tuple[List[int], List[str]]:
        """Calcula el Zig Zag: identifica picos (altos) y valles (bajos).

        Args:
            precios: Lista de precios
            min_percent: Porcentaje mínimo de cambio para marcar reversión
            max_percent: Porcentaje máximo de cambio (tolerancia de ruido)
            min_ticks: Número mínimo de puntos entre picos/valles

        Returns:
            Tupla (indices_vertices, tipos_vertices)
            - indices_vertices: índices donde se detectan vértices
            - tipos_vertices: lista de 'HIGH' o 'LOW'
        """
        if not precios or len(precios) < min_ticks + 1:
            return [], []

        precios = np.array(precios, dtype=float)
        n = len(precios)
        vertices = []
        vertex_types = []

        # Iniciar con el primer punto
        i = 0
        trend = None  # None, 'UP', 'DOWN'

        while i < n - min_ticks:
            if trend is None:
                # Buscar el primer movimiento
                for j in range(i + min_ticks, min(n, i + min_ticks + 10)):
                    pct_change = abs((precios[j] - precios[i]) / precios[i]) * 100
                    if pct_change >= min_percent:
                        if precios[j] > precios[i]:
                            trend = 'UP'
                        else:
                            trend = 'DOWN'
                        break
                if trend is None:
                    i += 1
                    continue

            # Buscar reversión
            if trend == 'UP':
                high_idx = i
                high_val = precios[i]
                j = i + 1
                while j < n:
                    if precios[j] > high_val:
                        high_idx = j
                        high_val = precios[j]
                    elif (high_val - precios[j]) / high_val * 100 >= min_percent:
                        if high_idx not in [v for v, _ in vertices]:
                            vertices.append((high_idx, 'HIGH'))
                        i = j
                        trend = 'DOWN'
                        break
                    j += 1
                if j >= n:
                    break
            else:  # trend == 'DOWN'
                low_idx = i
                low_val = precios[i]
                j = i + 1
                while j < n:
                    if precios[j] < low_val:
                        low_idx = j
                        low_val = precios[j]
                    elif (precios[j] - low_val) / low_val * 100 >= min_percent:
                        if low_idx not in [v for v, _ in vertices]:
                            vertices.append((low_idx, 'LOW'))
                        i = j
                        trend = 'UP'
                        break
                    j += 1
                if j >= n:
                    break

        if not vertices:
            return [], []

        indices = [v for v, _ in vertices]
        types = [t for _, t in vertices]
        return indices, types

    @staticmethod
    def candle_body_size(open_price: float, close_price: float) -> float:
        """Calcula el tamaño del cuerpo de la vela (distancia Open-Close).

        Args:
            open_price: Precio de apertura
            close_price: Precio de cierre

        Returns:
            Valor absoluto de (close - open)
        """
        return abs(close_price - open_price)

    @staticmethod
    def candle_color(open_price: float, close_price: float) -> str:
        """Determina el color de la vela.

        Args:
            open_price: Precio de apertura
            close_price: Precio de cierre

        Returns:
            'GREEN' si close > open, 'RED' si close < open, 'NEUTRAL' si close == open
        """
        if close_price > open_price:
            return 'GREEN'
        elif close_price < open_price:
            return 'RED'
        else:
            return 'NEUTRAL'

    @staticmethod
    def average_body_size(ohlc_data: List[Tuple[float, float, float, float]],
                          period: int = 5) -> Optional[float]:
        """Calcula el promedio del tamaño de cuerpo de velas recientes.

        Args:
            ohlc_data: Lista de tuplas (Open, High, Low, Close)
            period: Número de velas a promediar

        Returns:
            Promedio del tamaño de cuerpo o None si datos insuficientes
        """
        if not ohlc_data or len(ohlc_data) < period:
            return None

        recent_candles = ohlc_data[-period:]
        body_sizes = [TechnicalIndicators.candle_body_size(o, c)
                      for o, h, l, c in recent_candles]
        return float(np.mean(body_sizes))
