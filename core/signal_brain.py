"""Motor de señales con máquina de estados de 3 fases."""

import time
from typing import List, Tuple, Optional
from enum import Enum

from core.technical_indicators import TechnicalIndicators


class SignalPhase(Enum):
    """Estados de la máquina de estados de señales."""
    IDLE = "IDLE"              # Sin actividad, esperando alerta
    ALERT = "ALERT"            # Fase 1: Zig Zag + RSI detectado
    CONFIRMATION = "CONFIRMATION"  # Fase 2: Esperando confirmación de vela
    READY_TO_FIRE = "READY_TO_FIRE"  # Fases 1-3 cumplidas, listo para disparar
    FIRED = "FIRED"            # Operación ejecutada
    EXPIRED = "EXPIRED"        # Señal expiró


class SignalBrain:
    """Motor de señales de trading con state machine de 3 fases.

    Fases:
        1. ALERTA: Zig Zag + RSI en zona extrema (>70 o <30)
        2. CONFIRMACIÓN: Cierre de vela debe coincidir con dirección RSI
        3. FILTRO VOLATILIDAD: Descartar si vela de confirmación es "mucha vela" (>150% promedio)

    Ventana de Disparo:
        - Solo en los primeros 10 segundos de una nueva vela
        - Tiempo de expiración: 3 segundos desde el disparo
    """

    # Configuración de indicadores
    RSI_PERIODO = 14
    RSI_SOBRECOMPRA = 70
    RSI_SOBREVENTA = 30

    # Zig Zag: (min_percent, max_percent, min_ticks)
    ZIG_ZAG_MIN = 5.0
    ZIG_ZAG_MAX = 6.0
    ZIG_ZAG_TICKS = 3

    # Volatilidad
    VOLATILITY_THRESHOLD = 1.5  # 150% del promedio
    VOLATILITY_LOOKBACK = 5    # Últimas 5 velas

    # Ventana de disparo
    FIRE_WINDOW_SECONDS = 10
    EXPIRATION_SECONDS = 3

    def __init__(self, timeframe_segundos: int = 60):
        self.timeframe_segundos = timeframe_segundos
        self.phase = SignalPhase.IDLE
        self.alert_triggered_at = None
        self.alert_rsi_zone = None  # 'OVERBOUGHT' o 'OVERSOLD'
        self.confirmation_candle_closed = False
        self.vertex_index = None
        self.fired_at = None

    # ================================================================ #
    #  FASE 1: ALERTA (Zig Zag + RSI)                                 #
    # ================================================================ #

    def check_alert(self, precios: List[float]) -> bool:
        """FASE 1: Detecta nuevo vértice Zig Zag + RSI extremo.

        Args:
            precios: Lista de precios de cierre

        Returns:
            True si se detecta alerta, False en caso contrario
        """
        if len(precios) < self.ZIG_ZAG_TICKS + 1:
            return False

        # Calcular Zig Zag y RSI
        indices, tipos = TechnicalIndicators.zig_zag(
            precios,
            min_percent=self.ZIG_ZAG_MIN,
            max_percent=self.ZIG_ZAG_MAX,
            min_ticks=self.ZIG_ZAG_TICKS
        )
        rsi = TechnicalIndicators.rsi(precios, periodo=self.RSI_PERIODO)

        if not indices or rsi is None:
            return False

        # Tomar el último vértice detectado
        ultimo_idx = indices[-1]
        ultimo_tipo = tipos[-1]

        # Condición: RSI extremo + Zig Zag vértice reciente
        rsi_zone = None
        if rsi > self.RSI_SOBRECOMPRA:
            rsi_zone = 'OVERBOUGHT'
            # En sobrecompra, esperamos vértice ALTO
            if ultimo_tipo != 'HIGH':
                return False
        elif rsi < self.RSI_SOBREVENTA:
            rsi_zone = 'OVERSOLD'
            # En sobreventa, esperamos vértice BAJO
            if ultimo_tipo != 'LOW':
                return False
        else:
            return False

        # Alerta detectada
        self.phase = SignalPhase.ALERT
        self.alert_triggered_at = time.time()
        self.alert_rsi_zone = rsi_zone
        self.vertex_index = ultimo_idx

        return True

    # ================================================================ #
    #  FASE 2: CONFIRMACIÓN (Color de vela)                           #
    # ================================================================ #

    def check_confirmation(self, open_price: float, close_price: float) -> bool:
        """FASE 2: Verifica que el cierre de vela confirme la dirección.

        Si alerta fue SOBRECOMPRA → esperamos vela ROJA (close < open)
        Si alerta fue SOBREVENTA → esperamos vela VERDE (close > open)

        Args:
            open_price: Precio de apertura de la vela de confirmación
            close_price: Precio de cierre de la vela de confirmación

        Returns:
            True si la confirmación es válida
        """
        if self.phase != SignalPhase.ALERT:
            return False

        color = TechnicalIndicators.candle_color(open_price, close_price)

        # Validar concordancia con zona RSI
        if self.alert_rsi_zone == 'OVERBOUGHT':
            return color == 'RED'
        elif self.alert_rsi_zone == 'OVERSOLD':
            return color == 'GREEN'

        return False

    # ================================================================ #
    #  FASE 3: FILTRO VOLATILIDAD                                     #
    # ================================================================ #

    def is_too_volatile(self, ohlc_data: List[Tuple[float, float, float, float]]) -> bool:
        """FASE 3: Comprueba si la vela de confirmación es "mucha vela".

        Una vela es "demasiado volátil" si su tamaño de cuerpo es > 150% del promedio
        de las últimas 5 velas. Si es así, la señal se descarta.

        Args:
            ohlc_data: Lista de tuplas (Open, High, Low, Close)
                      Último elemento debe ser la vela de confirmación

        Returns:
            True si la vela es demasiado volátil (DESCARTAR señal)
            False si está dentro de tolerancia (CONTINUAR)
        """
        if len(ohlc_data) < 2:
            return False

        # Vela de confirmación (actual)
        current_open, current_high, current_low, current_close = ohlc_data[-1]
        current_body = TechnicalIndicators.candle_body_size(current_open, current_close)

        # Promedio de últimas 5 velas
        avg_body = TechnicalIndicators.average_body_size(ohlc_data, period=self.VOLATILITY_LOOKBACK)

        if avg_body is None or avg_body == 0:
            return False

        # Comparar con umbral
        ratio = current_body / avg_body
        return ratio > self.VOLATILITY_THRESHOLD

    # ================================================================ #
    #  ESTADO FINAL Y DISPARO                                         #
    # ================================================================ #

    def signal_ready_to_fire(self, ohlc_data: List[Tuple[float, float, float, float]]) -> bool:
        """Verifica que todas las fases se cumplieron y despeja para disparar.

        Llamar DESPUÉS de check_alert(), check_confirmation() e is_too_volatile().

        Args:
            ohlc_data: Datos OHLC para validar volatilidad

        Returns:
            True si la señal pasó todas las fases y está lista para disparar
        """
        if self.phase != SignalPhase.ALERT:
            return False

        # Ya pasó alerta
        # Ya pasó confirmación (check_confirmation debería haber sido llamado)
        # Ahora validar volatilidad
        if self.is_too_volatile(ohlc_data):
            self.phase = SignalPhase.EXPIRED
            return False

        self.phase = SignalPhase.READY_TO_FIRE
        return True

    def can_fire_now(self, vela_abierta_hace_segundos: float) -> bool:
        """Verifica si ahora es momento de disparar.

        El disparo SOLO es válido en los primeros 10 segundos de una vela.

        Args:
            vela_abierta_hace_segundos: Cuántos segundos hace que se abrió la vela actual

        Returns:
            True si estamos en ventana de disparo, False si ya pasó
        """
        if self.phase != SignalPhase.READY_TO_FIRE:
            return False

        return vela_abierta_hace_segundos <= self.FIRE_WINDOW_SECONDS

    def mark_as_fired(self) -> None:
        """Marca la señal como ejecutada."""
        self.phase = SignalPhase.FIRED
        self.fired_at = time.time()

    def has_expired(self) -> bool:
        """Verifica si la operación ejecutada ha expirado (3 segundos).

        Returns:
            True si han pasado más de 3 segundos desde el disparo
        """
        if self.phase != SignalPhase.FIRED:
            return False

        if self.fired_at is None:
            return False

        elapsed = time.time() - self.fired_at
        return elapsed > self.EXPIRATION_SECONDS

    def reset(self) -> None:
        """Resetea la máquina de estados para la siguiente señal."""
        self.phase = SignalPhase.IDLE
        self.alert_triggered_at = None
        self.alert_rsi_zone = None
        self.confirmation_candle_closed = False
        self.vertex_index = None
        self.fired_at = None

    # ================================================================ #
    #  CONSULTAS DE ESTADO                                            #
    # ================================================================ #

    def get_estado(self) -> dict:
        """Devuelve el estado actual de la máquina de estados."""
        return {
            "phase": self.phase.value,
            "alert_triggered_at": self.alert_triggered_at,
            "alert_rsi_zone": self.alert_rsi_zone,
            "vertex_index": self.vertex_index,
            "fired_at": self.fired_at,
        }

    def __repr__(self) -> str:
        return f"<SignalBrain phase={self.phase.value} rsi_zone={self.alert_rsi_zone}>"
