#!/usr/bin/env python3
"""
QUICK START: Cómo usar la estrategia SPEED en main.py

La arquitectura de ArgosBot soporta estrategias pluggables.
Cambiar entre estrategias es tan simple como setear una variable de entorno.
"""

import os
import sys

# Insertamos el path para que el script funcione desde cualquier ubicación
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from core.estrategias import estrategias_disponibles
from config.config import ESTRATEGIA


def main():
    print("\n" + "=" * 70)
    print("QUICK START: USAR ESTRATEGIAS EN ArgosBot")
    print("=" * 70)
    
    print("\n📋 ESTRATEGIAS DISPONIBLES:")
    print("-" * 70)
    for estrategia in estrategias_disponibles():
        es_actual = "✓ ACTUAL" if estrategia == ESTRATEGIA else ""
        print(f"  • {estrategia.upper():12} {es_actual}")
    
    print(f"\n📍 ESTRATEGIA CONFIGURADA ACTUALMENTE: {ESTRATEGIA.upper()}")
    
    print("\n" + "=" * 70)
    print("OPCIÓN 1: USAR SPEED EN LA PRÓXIMA EJECUCIÓN")
    print("=" * 70)
    
    print("""
    En tu terminal:
    
    $ export ESTRATEGIA=speed
    $ python main.py
    
    O en una sola línea:
    
    $ ESTRATEGIA=speed python main.py
    """)
    
    print("\n" + "=" * 70)
    print("OPCIÓN 2: GUARDAR ESTRATEGIA EN config.json")
    print("=" * 70)
    
    print("""
    Edita: config/config.json
    
    Agrega o modifica:
    {
        "ESTRATEGIA": "speed",
        ...
    }
    
    Entonces la próxima vez que ejecutes main.py, usará Speed por defecto.
    """)
    
    print("\n" + "=" * 70)
    print("¿QUÉ ES LA ESTRATEGIA SPEED?")
    print("=" * 70)
    
    print("""
    Speed detecta cambios de tendencia y genera señales cuando:
    
    1️⃣  Zig Zag detecta un vértice (pico/valle)
         • Configuración: 5% mínimo, 6% máximo, 3 ticks
    
    2️⃣  RSI confirma extremo
         • PICO (CALL):  RSI > 70 (sobrecompra)
         • VALLE (PUT):  RSI < 30 (sobreventa)
    
    3️⃣  Candle siguiente valida el color
         • CALL requiere candle ROJO (close < open)
         • PUT requiere candle VERDE (close > open)
    
    Parámetros configurables en core/estrategias/speed.py:
        • ZIG_ZAG_MIN_PERCENT = 5
        • ZIG_ZAG_MAX_PERCENT = 6
        • ZIG_ZAG_MIN_TICKS = 3
        • RSI_PERIODO = 14
        • RSI_SOBRECOMPRA = 70
        • RSI_SOBREVENTA = 30
    """)
    
    print("\n" + "=" * 70)
    print("COMPARACIÓN RÁPIDA")
    print("=" * 70)
    
    print("""
    ┌─────────────┬──────────────────┬──────────────────┐
    │ Aspecto     │ Inercia          │ Speed            │
    ├─────────────┼──────────────────┼──────────────────┤
    │ Indicador   │ Tendencia + 2t   │ Zig Zag + RSI    │
    │ Base        │ Confirmación     │ Vértices         │
    │ RSI         │ No               │ Sí (14-período)  │
    │ Velocidad   │ Medio            │ Rápido           │
    │ Complejidad │ Simple           │ Intermedia       │
    │ Volatilidad │ Adaptativa       │ Volatility check │
    └─────────────┴──────────────────┴──────────────────┘
    """)
    
    print("\n" + "=" * 70)
    print("VER TODOS LOS INDICADORES")
    print("=" * 70)
    
    print("""
    Speed usa core/technical_indicators.py:
    
    $ python -c "
    import sys
    sys.path.insert(0, '.')
    from core.technical_indicators import TechnicalIndicators
    print('RSI:', TechnicalIndicators.rsi([100, 101, 102, ...]))
    print('Zig Zag:', TechnicalIndicators.zig_zag([100, 102, 101, ...]))
    print('Candle:', TechnicalIndicators.candle_color(100, 101))
    "
    
    O ejecuta el demo:
    
    $ python tools/demo_estrategias.py
    """)
    
    print("\n" + "=" * 70)
    print("TESTS DISPONIBLES")
    print("=" * 70)
    
    print("""
    Tests de EstrategiaSpeed:
    
    $ python -m pytest tests/test_estrategia_speed.py -v
    
    Todos los tests (sin operaciones interactivas):
    
    $ python -m pytest --ignore=tests/test_operacion.py -v
    
    Estado actual: 92 tests ✅ | 2 skipped
    """)
    
    print("\n" + "=" * 70)
    print("PRÓXIMOS PASOS")
    print("=" * 70)
    
    print("""
    1. Prueba Speed:
       $ ESTRATEGIA=speed python main.py
    
    2. Ajusta parámetros si es necesario:
       • Edita core/estrategias/speed.py
       • O crea una nueva: core/estrategias/mi_estrategia.py
    
    3. Monitorea en vivo:
       El bot usará Speed y ejecutará operaciones según sus señales
    
    4. Vuelve a Inercia si es necesario:
       $ ESTRATEGIA=inercia python main.py
    """)
    
    print("\n" + "=" * 70 + "\n")


if __name__ == "__main__":
    main()
