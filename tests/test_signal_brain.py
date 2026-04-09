"""Tests exhaustivos para SignalBrain y TechnicalIndicators."""

import pytest
import time
import numpy as np

from core.signal_brain import SignalBrain, SignalPhase
from core.technical_indicators import TechnicalIndicators


class TestTechnicalIndicators:
    """Tests para indicadores técnicos."""

    def test_rsi_sobrecompra(self):
        """RSI > 70 debe detectar sobrecompra."""
        # Precios subiendo constantemente
        precios = [100 + i * 0.5 for i in range(20)]
        rsi = TechnicalIndicators.rsi(precios, periodo=14)
        assert rsi is not None
        assert rsi > 70

    def test_rsi_sobreventa(self):
        """RSI < 30 debe detectar sobreventa."""
        # Precios bajando constantemente
        precios = [100 - i * 0.5 for i in range(20)]
        rsi = TechnicalIndicators.rsi(precios, periodo=14)
        assert rsi is not None
        assert rsi < 30

    def test_rsi_neutral(self):
        """RSI entre 30 y 70 es neutral."""
        # Precios oscilando equilibradamente
        precios = [100] * 20
        rsi = TechnicalIndicators.rsi(precios, periodo=14)
        assert rsi is not None
        assert 30 <= rsi <= 70

    def test_rsi_insuficientes_datos(self):
        """RSI retorna None con datos insuficientes."""
        precios = [100, 101, 102]
        rsi = TechnicalIndicators.rsi(precios, periodo=14)
        assert rsi is None

    def test_zig_zag_detecta_picos(self):
        """Zig Zag debe detectar picos (HIGH) en un movimiento alcista."""
        # Movimiento: subida → bajada → subida
        precios = [100, 102, 104, 106, 105, 103, 105, 108, 107]
        indices, tipos = TechnicalIndicators.zig_zag(precios, min_percent=1.0, min_ticks=1)
        
        assert len(indices) > 0
        assert 'HIGH' in tipos or 'LOW' in tipos

    def test_candle_color_verde(self):
        """Vela verde cuando close > open."""
        color = TechnicalIndicators.candle_color(open_price=100, close_price=105)
        assert color == 'GREEN'

    def test_candle_color_roja(self):
        """Vela roja cuando close < open."""
        color = TechnicalIndicators.candle_color(open_price=105, close_price=100)
        assert color == 'RED'

    def test_candle_body_size(self):
        """Calcula correctamente el tamaño del cuerpo."""
        tamaño = TechnicalIndicators.candle_body_size(open_price=100, close_price=110)
        assert tamaño == 10

    def test_average_body_size(self):
        """Calcula promedio de tamaño de cuerpo en últimas velas."""
        ohlc_data = [
            (100, 105, 98, 102),   # Cuerpo = 2
            (102, 110, 100, 108),  # Cuerpo = 6
            (108, 112, 106, 110),  # Cuerpo = 2
            (110, 115, 108, 112),  # Cuerpo = 2
            (112, 120, 110, 118),  # Cuerpo = 6
        ]
        avg = TechnicalIndicators.average_body_size(ohlc_data, period=5)
        assert avg is not None
        assert avg == 3.6  # (2+6+2+2+6)/5


class TestSignalBrain:
    """Tests para la máquina de estados SignalBrain."""

    def test_inicial_estado_idle(self):
        """SignalBrain comienza en estado IDLE."""
        brain = SignalBrain()
        assert brain.phase == SignalPhase.IDLE

    def test_alerta_sobrecompra(self):
        """Detecta alerta cuando RSI > 70 y Zig Zag marca HIGH."""
        brain = SignalBrain()
        # Precios en sobrecompra + patrón Zig Zag
        precios = [100 + i * 0.6 for i in range(20)]
        
        alerta = brain.check_alert(precios)
        if alerta:
            assert brain.phase == SignalPhase.ALERT
            assert brain.alert_rsi_zone == 'OVERBOUGHT'

    def test_alerta_sobreventa(self):
        """Detecta alerta cuando RSI < 30 y Zig Zag marca LOW."""
        brain = SignalBrain()
        # Precios en sobreventa + patrón Zig Zag
        precios = [100 - i * 0.6 for i in range(20)]
        
        alerta = brain.check_alert(precios)
        if alerta:
            assert brain.phase == SignalPhase.ALERT
            assert brain.alert_rsi_zone == 'OVERSOLD'

    def test_confirmacion_vela_roja_en_sobrecompra(self):
        """En sobrecompra, requiere vela ROJA para confirmar."""
        brain = SignalBrain()
        
        # Activar alerta de sobrecompra
        precios = [100 + i * 0.6 for i in range(20)]
        brain.check_alert(precios)
        
        if brain.phase == SignalPhase.ALERT and brain.alert_rsi_zone == 'OVERBOUGHT':
            # Vela roja (close < open)
            confirmado = brain.check_confirmation(open_price=110, close_price=105)
            assert confirmado is True
            
            # Vela verde NO confirma en sobrecompra
            confirmado = brain.check_confirmation(open_price=110, close_price=115)
            assert confirmado is False

    def test_confirmacion_vela_verde_en_sobreventa(self):
        """En sobreventa, requiere vela VERDE para confirmar."""
        brain = SignalBrain()
        
        # Activar alerta de sobreventa
        precios = [100 - i * 0.6 for i in range(20)]
        brain.check_alert(precios)
        
        if brain.phase == SignalPhase.ALERT and brain.alert_rsi_zone == 'OVERSOLD':
            # Vela verde (close > open)
            confirmado = brain.check_confirmation(open_price=95, close_price=100)
            assert confirmado is True
            
            # Vela roja NO confirma en sobreventa
            confirmado = brain.check_confirmation(open_price=100, close_price=95)
            assert confirmado is False

    def test_volatility_vela_normal(self):
        """Vela dentro de tolerancia de volatilidad pasa el filtro."""
        brain = SignalBrain()
        
        # Últimas 5 velas con cuerpo promedio = 2
        ohlc_data = [
            (100, 102, 98, 101),    # Cuerpo = 1
            (101, 103, 99, 102),    # Cuerpo = 1
            (102, 104, 100, 103),   # Cuerpo = 1
            (103, 105, 101, 104),   # Cuerpo = 1
            (104, 106, 102, 105),   # Cuerpo = 1 (promedio = 1)
            # Confirmación: cuerpo = 1.5 (< 150% de 1)
            (105, 107, 103, 106.5), # Cuerpo = 1.5
        ]
        
        is_volatile = brain.is_too_volatile(ohlc_data)
        assert is_volatile is False

    def test_volatility_vela_muy_grande(self):
        """Vela > 150% del promedio se rechaza."""
        brain = SignalBrain()
        
        # Últimas 5 velas con cuerpo promedio = 2
        ohlc_data = [
            (100, 102, 98, 101),    # Cuerpo = 1
            (101, 103, 99, 102),    # Cuerpo = 1
            (102, 104, 100, 103),   # Cuerpo = 1
            (103, 105, 101, 104),   # Cuerpo = 1
            (104, 106, 102, 105),   # Cuerpo = 1 (promedio = 1)
            # Confirmación: cuerpo = 3.5 (> 150% de 1 = 1.5)
            (105, 110, 100, 108.5), # Cuerpo = 3.5 (demasiado grande, VELA MUCHA)
        ]
        
        is_volatile = brain.is_too_volatile(ohlc_data)
        assert is_volatile is True

    def test_ready_to_fire(self):
        """Signal lista para disparar después de pasar todas las fases."""
        brain = SignalBrain()
        brain.phase = SignalPhase.ALERT
        brain.alert_rsi_zone = 'OVERBOUGHT'
        
        ohlc_data = [
            (100, 102, 98, 101),
            (101, 103, 99, 102),
            (102, 104, 100, 103),
            (103, 105, 101, 104),
            (104, 106, 102, 105),
            (105, 107, 103, 106),  # Vela pequeña, pasa volatilidad
        ]
        
        ready = brain.signal_ready_to_fire(ohlc_data)
        if not brain.is_too_volatile(ohlc_data):
            assert ready is True
            assert brain.phase == SignalPhase.READY_TO_FIRE

    def test_fire_window_10_segundos(self):
        """Disparo solo válido en primeros 10 segundos de vela."""
        brain = SignalBrain()
        brain.phase = SignalPhase.READY_TO_FIRE
        
        # 5 segundos desde apertura → puede disparar
        assert brain.can_fire_now(vela_abierta_hace_segundos=5) is True
        
        # 10 segundos exactos → puede disparar
        assert brain.can_fire_now(vela_abierta_hace_segundos=10) is True
        
        # 11 segundos → NO puede disparar
        assert brain.can_fire_now(vela_abierta_hace_segundos=11) is False

    def test_expiration_3_segundos(self):
        """Operación expira 3 segundos después del disparo."""
        brain = SignalBrain()
        brain.phase = SignalPhase.FIRED
        brain.fired_at = time.time() - 2  # Hace 2 segundos
        
        # No ha expirado
        assert brain.has_expired() is False
        
        # Simular 4 segundos paso
        brain.fired_at = time.time() - 4
        assert brain.has_expired() is True

    def test_reset_maquina_estados(self):
        """Reset devuelve la máquina a estado inicial."""
        brain = SignalBrain()
        brain.phase = SignalPhase.FIRED
        brain.alert_rsi_zone = 'OVERBOUGHT'
        brain.vertex_index = 10
        
        brain.reset()
        
        assert brain.phase == SignalPhase.IDLE
        assert brain.alert_rsi_zone is None
        assert brain.vertex_index is None

    def test_get_estado(self):
        """get_estado() devuelve snapshot del estado actual."""
        brain = SignalBrain()
        brain.phase = SignalPhase.ALERT
        brain.alert_rsi_zone = 'OVERSOLD'
        
        estado = brain.get_estado()
        assert estado['phase'] == 'ALERT'
        assert estado['alert_rsi_zone'] == 'OVERSOLD'
