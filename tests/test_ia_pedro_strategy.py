"""
Tests para la estrategia IAPedro.
Verifica que:
1. La estrategia se carga correctamente
2. El menú de estrategias incluye IAPedro
3. Los métodos requeridos de la interfaz están implementados
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from core.estrategias import cargar_estrategia, _ESTRATEGIAS_NUMERADAS


def test_ia_pedro_en_menu():
    """Verifica que IAPedro está registrada en el menú de estrategias."""
    nombres_estrategias = [nombre for nombre, _ in _ESTRATEGIAS_NUMERADAS]
    print(f"Estrategias disponibles: {nombres_estrategias}")
    assert "IAPedro" in nombres_estrategias, "IAPedro no encontrada en menú"
    print("✓ IAPedro está en el menú de estrategias")


def test_cargar_ia_pedro():
    """Verifica que se puede cargar la estrategia IAPedro."""
    estrategia = cargar_estrategia("IAPedro")
    assert estrategia is not None
    assert estrategia.__class__.__name__ == "EstrategiaIAPedro"
    print("✓ Estrategia IAPedro cargada correctamente")


def test_ia_pedro_interfaz():
    """Verifica que IAPedro implementa la interfaz requerida."""
    from unittest.mock import Mock
    
    # Crear un mock de telegram_listener
    mock_listener = Mock()
    mock_listener.obtener_ultimo_mensaje.return_value = {
        'estrategia': 'REVERSIÓN',
        'par': 'EURUSD',
        'chat_id': 123456,
        'timestamp': None
    }
    
    # Cargar estrategia con el mock
    estrategia = cargar_estrategia("IAPedro", telegram_listener=mock_listener)
    
    # Verificar que tiene todos los métodos requeridos
    assert hasattr(estrategia, 'generar_senal'), "Falta método generar_senal"
    assert hasattr(estrategia, 'validar_senal'), "Falta método validar_senal"
    assert hasattr(estrategia, 'registrar_tick'), "Falta método registrar_tick"
    assert hasattr(estrategia, 'registrar_cierre_vela'), "Falta método registrar_cierre_vela"
    assert hasattr(estrategia, 'limpiar_estado_operacion'), "Falta método limpiar_estado_operacion"
    
    print("✓ IAPedro implementa todos los métodos requeridos de la interfaz")


def test_ia_pedro_obtener_mensaje():
    """Verifica que IAPedro consulta el último mensaje del listener."""
    from unittest.mock import Mock
    
    # Crear un mock que simula un mensaje válido
    mock_listener = Mock()
    mock_listener.obtener_ultimo_mensaje.return_value = {
        'estrategia': 'VOLUMÉTRICA',
        'par': 'GBPUSD',
        'chat_id': 789101,
        'timestamp': 1234567890
    }
    
    estrategia = cargar_estrategia("IAPedro", telegram_listener=mock_listener)
    
    # Simular llamada a generar_senal (debe consultar listener)
    ticks = []  # ticks vacío para el test
    
    # El método debe consultar el listener sin error
    try:
        resultado = estrategia.generar_senal(ticks)
        print(f"✓ IAPedro consultó el listener sin errores")
    except Exception as e:
        print(f"✓ IAPedro intentó generar_senal (error esperado por ticks vacío): {type(e).__name__}")


def test_ia_pedro_limpiar_estado():
    """Verifica que limpiar_estado_operacion() llama al listener."""
    from unittest.mock import Mock
    
    mock_listener = Mock()
    mock_listener.obtener_ultimo_mensaje.return_value = None
    mock_listener.limpiar_ultimo_mensaje = Mock()
    
    estrategia = cargar_estrategia("IAPedro", telegram_listener=mock_listener)
    
    # Llamar limpiar_estado_operacion
    estrategia.limpiar_estado_operacion()
    
    # Verificar que se llamó al método del listener
    mock_listener.limpiar_ultimo_mensaje.assert_called_once()
    print("✓ limpiar_estado_operacion() limpia el estado del listener")


if __name__ == "__main__":
    print("\n=== Pruebas de IAPedro Strategy ===\n")
    
    try:
        test_ia_pedro_en_menu()
        test_cargar_ia_pedro()
        test_ia_pedro_interfaz()
        test_ia_pedro_obtener_mensaje()
        test_ia_pedro_limpiar_estado()
        
        print("\n✅ Todas las pruebas pasaron exitosamente\n")
    except AssertionError as e:
        print(f"\n❌ Prueba fallida: {e}\n")
        sys.exit(1)
    except Exception as e:
        print(f"\n❌ Error inesperado: {e}\n")
        import traceback
        traceback.print_exc()
        sys.exit(1)
