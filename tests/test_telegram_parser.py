"""Test del parser Telegram para mensajes de estrategias."""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from action.telegram_listener import detectar_estrategia_y_par


def test_parser_reversion():
    """Test para mensaje ESTRATEGIA 1 (REVERSIÓN)."""
    mensaje = """---
ESTRATEGIA 1 (REVERSIÓN)
🟢 POSIBLE ENTRADA CALL

Activo: USDCHF-OTCpko
Expiración: de 1 a 4 minutos

⚠️ ESPERAR CIERRE DE VELA VERDE Y RSI DEBAJO DE 30.

⚠️ DEBE HABER VISTO EL VIDEO DE ENTRENAMIENTO.

⚠️ Entrar solo la primera vez que se dan las condiciones requeridas. Pasado ese tiempo se debe DESCARTAR la entrada.

NO es señal ni consejo de inversión. Lo que usted haga, lo hace bajo su responsabilidad.
---"""
    
    resultado = detectar_estrategia_y_par(mensaje)
    print(f"Test REVERSIÓN: {resultado}")
    assert resultado == ("reversion", "USDCHF-OTCPKO"), f"Expected ('reversion', 'USDCHF-OTCPKO'), got {resultado}"
    print("✅ Test REVERSIÓN pasado")


def test_parser_volumetrica():
    """Test para mensaje ESTRATEGIA 2 (VOLUMÉTRICA)."""
    mensaje = """---
ESTRATEGIA 2 (VOLUMÉTRICA)
🔴 POSIBLE ENTRADA PUT

Activo: USDBDT-OTCpko
Expiración: de 2 a 4 minutos

⚠️ ESPERAR CIERRE DE VELA ROJA.

⚠️ DEBE HABER VISTO EL VIDEO DE ENTRENAMIENTO.

⚠️ Entrar solo la primera vez que se dan las condiciones requeridas. Pasado ese tiempo se debe DESCARTAR la entrada.

NO es señal ni consejo de inversión. Lo que usted haga, lo hace bajo su responsabilidad.
---"""
    
    resultado = detectar_estrategia_y_par(mensaje)
    print(f"Test VOLUMÉTRICA: {resultado}")
    assert resultado == ("volumetrica", "USDBDT-OTCPKO"), f"Expected ('volumetrica_alcista', 'USDBDT-OTCPKO'), got {resultado}"
    print("✅ Test VOLUMÉTRICA pasado")


def test_parser_variaciones():
    """Test con variaciones en el formato."""
    # Sin guión
    msg1 = "ESTRATEGIA 1 (REVERSIÓN)\nActivo: EURUSD\n"
    r1 = detectar_estrategia_y_par(msg1)
    print(f"Variación 1 (sin guión): {r1}")
    assert r1 == ("reversion", "EURUSD"), f"Expected ('reversion_alcista', 'EURUSD'), got {r1}"
    
    # Con par/Par en lugar de Activo
    msg2 = "ESTRATEGIA 2 (VOLUMÉTRICA)\nPar: GBPUSD-OTC\n"
    r2 = detectar_estrategia_y_par(msg2)
    print(f"Variación 2 (Par field): {r2}")
    assert r2 == ("volumetrica", "GBPUSD-OTC"), f"Expected ('volumetrica', 'GBPUSD-OTC'), got {r2}"
    
    print("✅ Todas las variaciones pasadas")


def test_parser_invalido():
    """Test con mensajes inválidos."""
    # Sin estrategia
    msg1 = "Activo: EURUSD\n"
    r1 = detectar_estrategia_y_par(msg1)
    assert r1 is None, f"Expected None, got {r1}"
    
    # Sin par
    msg2 = "ESTRATEGIA 1 (REVERSIÓN)\n"
    r2 = detectar_estrategia_y_par(msg2)
    assert r2 is None, f"Expected None, got {r2}"
    
    # Estrategia inválida
    msg3 = "ESTRATEGIA 5 (INEXISTENTE)\nActivo: EURUSD\n"
    r3 = detectar_estrategia_y_par(msg3)
    assert r3 is None, f"Expected None, got {r3}"
    
    print("✅ Tests de rechazo de inválidos pasados")


if __name__ == "__main__":
    test_parser_reversion()
    test_parser_volumetrica()
    test_parser_variaciones()
    test_parser_invalido()
    print("\n✅ ¡Todos los tests pasaron!")
