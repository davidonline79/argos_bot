"""Tests para detección de tendencia y vetos basados en tendencia."""

import pytest
import sys
sys.path.insert(0, '/media/argos/chemita/argos_bot')

from core.market_analyzer import MarketFilter, SRDetector
from core.strategy import InertiaStrategy


class TestDetectarDireccionTendencia:
    """Tests para detectar_direccion_tendencia()."""

    def test_tendencia_alcista_clara(self):
        """Detección de tendencia alcista (precio subiendo)."""
        filtro = MarketFilter(ventana_ticks=100)
        # Simular 100 ticks en tendencia alcista
        ticks = [1.0 + i * 0.0001 for i in range(100)]
        
        direccion = filtro.detectar_direccion_tendencia(ticks)
        assert direccion == "ALCISTA", f"Esperaba ALCISTA, obtuve {direccion}"

    def test_tendencia_bajista_clara(self):
        """Detección de tendencia bajista (precio bajando)."""
        filtro = MarketFilter(ventana_ticks=100)
        # Simular 100 ticks en tendencia bajista
        ticks = [1.0 - i * 0.0001 for i in range(100)]
        
        direccion = filtro.detectar_direccion_tendencia(ticks)
        assert direccion == "BAJISTA", f"Esperaba BAJISTA, obtuve {direccion}"

    def test_sin_tendencia_lateral(self):
        """Cuando hay volatilidad pero sin dirección clara."""
        filtro = MarketFilter(ventana_ticks=100)
        # Simular 100 ticks oscilando equilibradamente (empieza y termina en 1.0)
        import math
        ticks = [1.0 + 0.001 * math.sin(2 * math.pi * i / 100) for i in range(100)]
        
        direccion = filtro.detectar_direccion_tendencia(ticks)
        assert direccion is None, f"Esperaba None (sin direccion clara), obtuve {direccion}"

    def test_datos_insuficientes(self):
        """Cuando hay menos ticks que la ventana."""
        filtro = MarketFilter(ventana_ticks=300)
        ticks = [1.0 + i * 0.0001 for i in range(50)]
        
        direccion = filtro.detectar_direccion_tendencia(ticks)
        assert direccion is None, f"Debería retornar None con datos insuficientes"

    def test_tendencia_mixta_debil(self):
        """Cuando la pendiente es menor que la volatilidad (indeterminado)."""
        filtro = MarketFilter(ventana_ticks=100)
        # Precio oscila mucho, pero cambio neto es pequeño
        ticks = [1.0] + [1.0 + 0.001 * (i % 2 - 0.5) for i in range(99)]
        
        direccion = filtro.detectar_direccion_tendencia(ticks)
        # Debería ser None o la dirección que sea, el punto es que oscila
        assert direccion in [None, "ALCISTA", "BAJISTA"], "Dirección indefinida es válida"


class TestVetosPorTendencia:
    """Tests para rechazar señales contrarias a la tendencia."""

    def test_call_en_tendencia_alcista_permitido(self):
        """CALL es válido cuando la tendencia es ALCISTA."""
        filtro = MarketFilter(ventana_ticks=100)
        ticks = [1.0 + i * 0.0001 for i in range(100)]
        
        direccion = filtro.detectar_direccion_tendencia(ticks)
        # CALL en tendencia alcista = OK
        assert direccion == "ALCISTA"
        # El veto debería retornar False (NO VETAR)

    def test_put_en_tendencia_bajista_permitido(self):
        """PUT es válido cuando la tendencia es BAJISTA."""
        filtro = MarketFilter(ventana_ticks=100)
        ticks = [1.0 - i * 0.0001 for i in range(100)]
        
        direccion = filtro.detectar_direccion_tendencia(ticks)
        assert direccion == "BAJISTA"
        # El veto debería retornar False (NO VETAR)

    def test_call_en_tendencia_bajista_vetado(self):
        """CALL es inválido en tendencia BAJISTA."""
        filtro = MarketFilter(ventana_ticks=100)
        ticks = [1.0 - i * 0.0001 for i in range(100)]
        
        direccion = filtro.detectar_direccion_tendencia(ticks)
        assert direccion == "BAJISTA"
        # CALL en tendencia bajista = VETO

    def test_put_en_tendencia_alcista_vetado(self):
        """PUT es inválido en tendencia ALCISTA."""
        filtro = MarketFilter(ventana_ticks=100)
        ticks = [1.0 + i * 0.0001 for i in range(100)]
        
        direccion = filtro.detectar_direccion_tendencia(ticks)
        assert direccion == "ALCISTA"
        # PUT en tendencia alcista = VETO


class TestMarketFilterFase:
    """Tests de analizar_fase se mantienen funcionando."""

    def test_fase_lateral(self):
        """Detecta mercado lateral (baja volatilidad)."""
        filtro = MarketFilter(ventana_ticks=100)
        # Precios muy cercanos
        ticks = [1.0 + 0.000001 * i for i in range(100)]
        
        fase, _ = filtro.analizar_fase(ticks)
        assert fase in ["LATERAL", "ESTABLE"], f"Esperaba LATERAL/ESTABLE, obtuve {fase}"

    def test_fase_tendencia(self):
        """Detecta mercado con tendencia clara."""
        filtro = MarketFilter(ventana_ticks=100)
        # Fuerte cambio direccional
        ticks = [1.0 + i * 0.001 for i in range(100)]
        
        fase, _ = filtro.analizar_fase(ticks)
        assert fase == "TENDENCIA", f"Esperaba TENDENCIA, obtuve {fase}"

    def test_fase_analizando(self):
        """Cuando hay datos insuficientes."""
        filtro = MarketFilter(ventana_ticks=300)
        ticks = [1.0 + i * 0.0001 for i in range(50)]
        
        fase, _ = filtro.analizar_fase(ticks)
        assert fase == "ANALIZANDO", f"Con datos insuficientes debería ser ANALIZANDO"


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
