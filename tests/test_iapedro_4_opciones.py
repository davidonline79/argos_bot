"""Tests para las 4 nuevas opciones de IAPedro."""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from core.estrategias import cargar_estrategia
from action.telegram_listener import detectar_estrategia_y_par


def test_cargar_4_estrategias():
    """Verifica que se pueden cargar las 4 estrategias nuevas."""
    estrategias = [
        "reversion_alcista",
        "reversion_bajista",
        "volumetrica_alcista",
        "volumetrica_bajista"
    ]
    
    for nombre in estrategias:
        estrategia = cargar_estrategia(nombre)
        assert estrategia is not None, f"No se pudo cargar {nombre}"
        assert estrategia.nombre is not None
        print(f"✓ {nombre:25} → {estrategia.nombre}")
    
    print(f"\n✅ Todas las 4 estrategias se cargan correctamente")


def test_parser_4_estrategias():
    """Verifica que el parser Telegram detecta las 4 estrategias."""
    
    test_cases = [
        ("ESTRATEGIA 1\nActivo: EURUSD", ("reversion_alcista", "EURUSD")),
        ("ESTRATEGIA 2\nPar: GBPUSD", ("reversion_bajista", "GBPUSD")),
        ("ESTRATEGIA 3\nActivo: USDCHF-OTCpko", ("volumetrica_alcista", "USDCHF-OTCPKO")),
        ("ESTRATEGIA 4\nPar: CHFJPY", ("volumetrica_bajista", "CHFJPY")),
        ("estrategia 1\nactivo: eurusd", ("reversion_alcista", "EURUSD")),  # case-insensitive
    ]
    
    for texto, esperado in test_cases:
        resultado = detectar_estrategia_y_par(texto)
        assert resultado == esperado, f"Para '{texto[:20]}...': esperado {esperado}, got {resultado}"
        print(f"✓ Parser detectó: {resultado}")
    
    print(f"\n✅ Parser detecta todas las 4 estrategias correctamente")


def test_señales_por_color_vela():
    """Verifica que cada estrategia genera la señal correcta según color de vela."""
    
    test_cases = [
        ("reversion_alcista", "GREEN", "CALL"),
        ("reversion_alcista", "RED", None),
        ("reversion_bajista", "RED", "PUT"),
        ("reversion_bajista", "GREEN", None),
        ("volumetrica_alcista", "GREEN", "CALL"),
        ("volumetrica_alcista", "RED", None),
        ("volumetrica_bajista", "RED", "PUT"),
        ("volumetrica_bajista", "GREEN", None),
    ]
    
    for nombre, color, senal_esperada in test_cases:
        estrategia = cargar_estrategia(nombre)
        # Registrar cierre de vela con el color
        estrategia.registrar_cierre_vela(100, 105, 95, 102, color)
        # Generar señal
        senal = estrategia.generar_senal([])
        
        assert senal == senal_esperada, \
            f"{nombre} con color {color}: esperado {senal_esperada}, got {senal}"
        
        status = f"→ {senal}" if senal else "→ No genera"
        print(f"✓ {nombre:25} + {color:6} {status}")
    
    print(f"\n✅ Todas las estrategias generan señales correctas por color de vela")


if __name__ == "__main__":
    print("\n=== Pruebas de 4 Opciones para IAPedro ===\n")
    
    try:
        test_cargar_4_estrategias()
        print()
        test_parser_4_estrategias()
        print()
        test_señales_por_color_vela()
        
        print("\n✅ Todas las pruebas pasaron exitosamente\n")
    except AssertionError as e:
        print(f"\n❌ Prueba fallida: {e}\n")
        sys.exit(1)
    except Exception as e:
        print(f"\n❌ Error inesperado: {e}\n")
        import traceback
        traceback.print_exc()
        sys.exit(1)
