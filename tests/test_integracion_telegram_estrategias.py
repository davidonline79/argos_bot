"""Test de integración: Telegram + ArgosBunker."""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

# Limpiar variables de Telegram para evitar intentar conectar
os.environ['TELEGRAM_TOKEN'] = ''
os.environ['TELEGRAM_CHAT_ID'] = '0'

from core.estrategias import cargar_estrategia, estrategias_disponibles


def test_estrategias_cargables():
    """Verifica que todas las estrategias sean cargables."""
    disponibles = estrategias_disponibles()
    print(f"Estrategias disponibles: {disponibles}")
    
    for est_name in disponibles:
        try:
            est = cargar_estrategia(est_name.lower())
            print(f"  ✅ {est_name} ({est.nombre})")
            assert hasattr(est, 'generar_senal'), f"{est_name} sin generar_senal()"
            assert hasattr(est, 'validar_senal'), f"{est_name} sin validar_senal()"
            assert hasattr(est, 'registrar_cierre_vela'), f"{est_name} sin registrar_cierre_vela()"
        except Exception as e:
            print(f"  ❌ {est_name}: {e}")
            raise


def test_reversion_senal():
    """Test la estrategia REVERSIÓN."""
    reversion = cargar_estrategia('reversion')
    
    # Sin cierre registrado, sin senal
    senal = reversion.generar_senal([1.0, 1.1, 1.2])
    assert senal is None, f"Esperado None, got {senal}"
    print("  ✅ Sin cierre = sin senal")
    
    # Registrar cierre GREEN
    reversion.registrar_cierre_vela(open_=1.0, high=1.1, low=0.9, close=1.05, color='GREEN')
    senal = reversion.generar_senal([1.0, 1.1, 1.2])
    assert senal == 'CALL', f"Esperado CALL, got {senal}"
    print("  ✅ Cierre GREEN = CALL")
    
    # Validar CALL (debe aprobar)
    ok, motivo = reversion.validar_senal('CALL', [1.0, 1.1])
    assert ok is True, f"CALL debe ser aprobado"
    print("  ✅ CALL validado")
    
    # Validar PUT (debe rechazar)
    ok, motivo = reversion.validar_senal('PUT', [1.0, 1.1])
    assert ok is False, f"PUT debe ser rechazado"
    print("  ✅ PUT rechazado correctamente")


def test_volumetrica_senal():
    """Test la estrategia VOLUMÉTRICA."""
    volumetrica = cargar_estrategia('volumetrica')
    
    # Sin cierre registrado, sin senal
    senal = volumetrica.generar_senal([1.2, 1.1, 1.0])
    assert senal is None, f"Esperado None, got {senal}"
    print("  ✅ Sin cierre = sin senal")
    
    # Registrar cierre RED
    volumetrica.registrar_cierre_vela(open_=1.1, high=1.2, low=1.0, close=1.05, color='RED')
    senal = volumetrica.generar_senal([1.2, 1.1, 1.0])
    assert senal == 'PUT', f"Esperado PUT, got {senal}"
    print("  ✅ Cierre RED = PUT")
    
    # Validar PUT (debe aprobar)
    ok, motivo = volumetrica.validar_senal('PUT', [1.2, 1.1])
    assert ok is True, f"PUT debe ser aprobado"
    print("  ✅ PUT validado")
    
    # Validar CALL (debe rechazar)
    ok, motivo = volumetrica.validar_senal('CALL', [1.2, 1.1])
    assert ok is False, f"CALL debe ser rechazado"
    print("  ✅ CALL rechazado correctamente")


def test_neutral_color():
    """Test color NEUTRAL en ambas estrategias."""
    reversion = cargar_estrategia('reversion_alcista')
    volumetrica = cargar_estrategia('volumetrica_alcista')
    
    # Registrar NEUTRAL
    reversion.registrar_cierre_vela(1.0, 1.1, 0.9, 1.0, 'NEUTRAL')
    volumetrica.registrar_cierre_vela(1.0, 1.1, 0.9, 1.0, 'NEUTRAL')
    
    # Ambas sin senal
    r_senal = reversion.generar_senal([1.0])
    v_senal = volumetrica.generar_senal([1.0])
    
    assert r_senal is None, f"Reversion NEUTRAL debe dar None"
    assert v_senal is None, f"Volumetrica NEUTRAL debe dar None"
    print("  ✅ NEUTRAL en ambas = sin senal")


if __name__ == "__main__":
    print("\n🧪 Test de Integración: Estrategias Telegram\n")
    
    print("[1] Cargando estrategias...")
    test_estrategias_cargables()
    
    print("\n[2] Test REVERSIÓN...")
    test_reversion_senal()
    
    print("\n[3] Test VOLUMÉTRICA...")
    test_volumetrica_senal()
    
    print("\n[4] Test color NEUTRAL...")
    test_neutral_color()
    
    print("\n✅ ¡Todos los tests de integración pasaron!\n")
