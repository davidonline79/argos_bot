"""Tests para sincronización de velas."""

import pytest
from datetime import datetime, timedelta
from core.vela_sync import VelaSync


def test_timeframe_duracion():
    """Verifica que los timeframes tienen duraciones correctas."""
    assert VelaSync("M1").duracion_segundos == 60
    assert VelaSync("M5").duracion_segundos == 300
    assert VelaSync("M15").duracion_segundos == 900
    assert VelaSync("M30").duracion_segundos == 1800
    assert VelaSync("H1").duracion_segundos == 3600


def test_timeframe_invalido():
    """Rechaza timeframes desconocidos."""
    with pytest.raises(ValueError):
        VelaSync("M99")


def test_ahora_vela_m1():
    """Verifica que ahora_vela() redondea correctamente a minutos."""
    sync = VelaSync("M1")
    vela = sync.ahora_vela()
    
    # La vela abierta debe estar en minuto :00
    assert vela.second == 0
    assert vela.microsecond == 0


def test_ahora_vela_m5():
    """Verifica que ahora_vela() redondea correctamente a multiplos de 5 minutos."""
    sync = VelaSync("M5")
    vela = sync.ahora_vela()
    
    # La vela abierta debe estar en múltiplos de 5 minutos
    assert vela.second == 0
    assert vela.microsecond == 0
    assert vela.minute % 5 == 0


def test_proximo_cierre():
    """Verifica que el próximo cierre es correctamente calculado."""
    sync = VelaSync("M1")
    ahora = sync.ahora()
    vela = sync.ahora_vela()
    cierre = sync.proximo_cierre()
    
    # El cierre debe ser >= ahora
    assert cierre >= ahora
    # El cierre debe estar dentro de la duración siguiente
    diferencia = (cierre - vela).total_seconds()
    assert abs(diferencia - sync.duracion_segundos) < 1  # Permitir 1 segundo de tolerancia


def test_proximo_apertura():
    """Verifica que la próxima apertura = próximo cierre."""
    sync = VelaSync("M5")
    apertura = sync.proximo_apertura()
    cierre = sync.proximo_cierre()
    
    # Deben ser segundos aparte (permitir tolerancia)
    diferencia = abs((apertura - cierre).total_seconds())
    assert diferencia < 1


def test_segundos_hasta_cierre():
    """Verifica que el cálculo de segundos es realista."""
    sync = VelaSync("M1")
    segundos = sync.segundos_hasta_cierre()
    
    # Debe estar entre 0 y la duración de la vela
    assert 0 <= segundos <= sync.duracion_segundos


def test_zona_horaria():
    """Verifica que se puede especificar zona horaria."""
    sync_utc = VelaSync("M1", zona_horaria="UTC")
    sync_cet = VelaSync("M1", zona_horaria="Europe/Berlin")
    
    # Ambas deben funcionar (aunque den horas diferentes)
    assert sync_utc.ahora() is not None
    assert sync_cet.ahora() is not None


def test_repr():
    """Verifica que __repr__ genera un string útil."""
    sync = VelaSync("M5")
    repr_str = repr(sync)
    
    assert "VelaSync" in repr_str
    assert "M5" in repr_str
    assert "→" in repr_str
