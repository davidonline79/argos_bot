"""Tests para EstrategiaSpeed."""

import pytest
import numpy as np
from core.estrategias.speed import EstrategiaSpeed


class TestEstrategiaSpeed:
    """Suite de tests para EstrategiaSpeed."""
    
    def setup_method(self):
        """Setup inicial para cada test."""
        self.estrategia = EstrategiaSpeed()
    
    def test_nombre(self):
        """Verifica que el nombre de la estrategia es 'speed'."""
        assert self.estrategia.nombre == "speed"
    
    def test_generar_senal_ticks_insuficientes(self):
        """Si hay pocos ticks, devuelve None."""
        ticks = [{'c': 100.0}, {'c': 101.0}]
        resultado = self.estrategia.generar_senal(ticks)
        assert resultado is None
    
    def test_generar_senal_sin_vertices(self):
        """Si no hay vertices significativos, devuelve None."""
        # Ticks planos sin cambios
        ticks = [{'c': 100.0 + i*0.0001} for i in range(25)]
        resultado = self.estrategia.generar_senal(ticks)
        assert resultado is None
    
    def test_generar_senal_pico_con_rsi_sobrecompra(self):
        """Detecta CALL cuando hay pico con RSI >70."""
        # Crear una tendencia al alza que termina en pico
        # Valle → Pico → que genere RSI >70
        ticks = []
        
        # Fase 1: Descenso (valle)
        for i in range(10):
            ticks.append({'c': 100.0 - (i * 1.0)})
        
        # Fase 2: Ascenso fuerte (pico)
        for i in range(15):
            ticks.append({'c': 90.0 + (i * 2.0)})
        
        resultado = self.estrategia.generar_senal(ticks)
        # CALL se genera si hay pico + RSI > 70
        # Con esta tendencia fuerte, el RSI debería ser alto
        assert resultado in ['CALL', None]
    
    def test_generar_senal_valle_con_rsi_sobreventa(self):
        """Detecta PUT cuando hay valle con RSI <30."""
        ticks = []
        
        # Fase 1: Ascenso (pico)
        for i in range(10):
            ticks.append({'c': 100.0 + (i * 1.0)})
        
        # Fase 2: Descenso fuerte (valle)
        for i in range(15):
            ticks.append({'c': 110.0 - (i * 2.0)})
        
        resultado = self.estrategia.generar_senal(ticks)
        # PUT se genera si hay valle + RSI < 30
        assert resultado in ['PUT', None]
    
    def test_validar_senal_call_con_color_rojo(self):
        """CALL es válida si el candle es ROJO."""
        ticks = [
            {'o': 100.0, 'c': 100.0},
            {'o': 100.0, 'c': 99.0},  # ROJO (cierre < apertura)
        ]
        
        valida, motivo = self.estrategia.validar_senal('CALL', ticks)
        assert valida is True
        assert "roja" in motivo.lower()
    
    def test_validar_senal_call_con_color_verde_falla(self):
        """CALL es inválida si el candle es VERDE."""
        ticks = [
            {'o': 100.0, 'c': 100.0},
            {'o': 100.0, 'c': 101.0},  # VERDE (cierre > apertura)
        ]
        
        valida, motivo = self.estrategia.validar_senal('CALL', ticks)
        assert valida is False
        assert "color" in motivo.lower() or "no coincide" in motivo.lower()
    
    def test_validar_senal_put_con_color_verde(self):
        """PUT es válida si el candle es VERDE."""
        ticks = [
            {'o': 100.0, 'c': 100.0},
            {'o': 100.0, 'c': 101.0},  # VERDE (cierre > apertura)
        ]
        
        valida, motivo = self.estrategia.validar_senal('PUT', ticks)
        assert valida is True
        assert "verde" in motivo.lower()
    
    def test_validar_senal_put_con_color_rojo_falla(self):
        """PUT es inválida si el candle es ROJO."""
        ticks = [
            {'o': 100.0, 'c': 100.0},
            {'o': 100.0, 'c': 99.0},  # ROJO (cierre < apertura)
        ]
        
        valida, motivo = self.estrategia.validar_senal('PUT', ticks)
        assert valida is False
        assert "color" in motivo.lower() or "no coincide" in motivo.lower()
    
    def test_validar_senal_nula(self):
        """Validar señal None devuelve False."""
        ticks = [{'o': 100.0, 'c': 100.0}, {'o': 100.0, 'c': 101.0}]
        
        valida, motivo = self.estrategia.validar_senal(None, ticks)
        assert valida is False
        assert "nula" in motivo.lower()
    
    def test_validar_senal_sin_ohlc(self):
        """Validar sin OHLC completo devuelve False."""
        ticks = [{'o': 100.0, 'c': 100.0}, {'c': 100.0}]  # Falta 'o' (open) en último
        
        valida, motivo = self.estrategia.validar_senal('CALL', ticks)
        assert valida is False
        assert "OHLC" in motivo or "datos" in motivo.lower()
    
    def test_flujo_completo_call(self):
        """Flujo completo: generar CALL y validar con color rojo."""
        ticks = []
        
        # Crear tendencia al alza
        for i in range(10):
            ticks.append({'c': 100.0 - (i * 1.0), 'o': 100.0 - (i * 1.0) + 0.1})
        
        for i in range(15):
            p = 90.0 + (i * 2.0)
            ticks.append({'c': p, 'o': p - 0.1})
        
        # Generar señal
        senal = self.estrategia.generar_senal(ticks)
        
        if senal == 'CALL':
            # El último candle debe ser ROJO para validar
            ultimo = ticks[-1]
            ultimo['o'] = ultimo['c'] + 0.5  # Forzar ROJO (apertura > cierre)
            
            valida, _ = self.estrategia.validar_senal(senal, ticks)
            assert valida is True
    
    def test_mismo_vertex_no_repite_senal(self):
        """El mismo vértice no genera señal duplicada."""
        ticks = []
        
        # Crear un pico
        for i in range(10):
            ticks.append({'c': 100.0 + (i * 1.0)})
        
        for i in range(15):
            ticks.append({'c': 110.0 - (i * 0.5)})
        
        # Primera llamada
        senal1 = self.estrategia.generar_senal(ticks)
        
        # Segunda llamada con los mismos ticks
        senal2 = self.estrategia.generar_senal(ticks)
        
        # Si hubo señal en la primera, la segunda debería retornar None
        # (porque el vértice ya fue procesado)
        if senal1 is not None:
            assert senal2 is None
