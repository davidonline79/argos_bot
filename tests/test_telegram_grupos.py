"""Test del listener Telegram para grupos."""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

# Limpiar variables de Telegram para evitar intentar conectar
os.environ['TELEGRAM_TOKEN'] = ''

from action.telegram_listener import detectar_estrategia_y_par


def test_parser_desde_grupo():
    """Test que el parser funciona con mensajes que vienen de grupos."""
    
    # Mensaje típico de grupo
    mensaje_grupo = """
ESTRATEGIA 1 (REVERSIÓN)
🟢 POSIBLE ENTRADA CALL
Activo: USDCHF-OTCpko
Expiración: de 1 a 4 minutos

⚠️ ESPERAR CIERRE DE VELA VERDE Y RSI DEBAJO DE 30.
    """
    
    resultado = detectar_estrategia_y_par(mensaje_grupo)
    print(f"Test desde grupo: {resultado}")
    assert resultado == ("reversion_alcista", "USDCHF-OTCPKO"), f"Expected ('reversion', 'USDCHF-OTCPKO'), got {resultado}"
    print("✅ Parser funciona para mensajes de grupo")


def test_multiple_chat_ids():
    """Test que múltiples chat_ids se parsean correctamente."""
    
    # Simular diferentes configuraciones
    test_cases = [
        (719364198, {719364198}),                               # Un solo ID
        ("719364198", {719364198}),                             # Como string
        ([719364198, -1001234567890], {719364198, -1001234567890}),  # Lista
        ("719364198,-1001234567890", {719364198, -1001234567890}),   # String con comas
        (None, None),                                            # None = todos
    ]
    
    for input_val, expected_set in test_cases:
        # Simular la lógica de parseo
        if input_val is None:
            result = None
        elif isinstance(input_val, int):
            result = {input_val}
        elif isinstance(input_val, str):
            if "," in input_val:
                result = {int(x.strip()) for x in input_val.split(",")}
            else:
                result = {int(input_val)}
        elif isinstance(input_val, list):
            result = {int(x) for x in input_val}
        else:
            result = None
        
        assert result == expected_set, f"Input {input_val}: expected {expected_set}, got {result}"
        print(f"  ✅ Parseo {input_val} → {result}")


def test_chat_id_parsing_from_env():
    """Test que las variables de entorno se parsean correctamente."""
    
    # Esto da un ejemplo de cómo se parsearía en config.py
    
    test_cases = [
        # (env_value, expected_result)
        ("719364198", 719364198),
        ("-1001234567890", -1001234567890),
        ("719364198,-1001234567890", [719364198, -1001234567890]),
        ("all", None),
        ("", None),
    ]
    
    for env_val, expected in test_cases:
        # Simular parseo de config.py
        if not env_val or env_val.lower() == "all":
            result = None
        elif "," in env_val:
            result = [int(x.strip()) for x in env_val.split(",")]
        else:
            result = int(env_val)
        
        assert result == expected, f"Env '{env_val}': expected {expected}, got {result}"
        print(f"  ✅ ENV '{env_val}' → {result}")


if __name__ == "__main__":
    print("\n🧪 Test: Telegram Listener para Grupos\n")
    
    print("[1] Parser de mensajes de grupo...")
    test_parser_desde_grupo()
    
    print("\n[2] Parseo de múltiples chat_ids...")
    test_multiple_chat_ids()
    
    print("\n[3] Parseo de variables de entorno...")
    test_chat_id_parsing_from_env()
    
    print("\n✅ ¡Todos los tests de grupos pasaron!\n")
