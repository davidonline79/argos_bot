#!/usr/bin/env python3
"""
QUICK START: Cómo usar estrategias en main.py

La arquitectura de ArgosBot soporta estrategias pluggables.
Actualmente Inercia está configurada como estrategia activa.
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
    print("OPCIÓN 1: USAR INERCIA EN LA PRÓXIMA EJECUCIÓN")
    print("=" * 70)
    
    print("""
    En tu terminal:
    
    $ export ESTRATEGIA=inercia
    $ python main.py
    
    O en una sola línea:
    
    $ ESTRATEGIA=inercia python main.py
    """)
    
    print("\n" + "=" * 70)
    print("OPCIÓN 2: GUARDAR ESTRATEGIA EN config.json")
    print("=" * 70)
    
    print("""
    Edita: config/config.json
    
    Agrega o modifica:
    {
        "ESTRATEGIA": "inercia",
        ...
    }
    
    Entonces la próxima vez que ejecutes main.py, usará Inercia por defecto.
    """)
    
    print("\n" + "=" * 70)
    print("¿QUÉ ES LA ESTRATEGIA INERCIA?")
    print("=" * 70)
    
    print("""
    Inercia sigue el impulso de los últimos ticks y genera señales cuando:
    
    1️⃣  Existe tendencia previa en los ticks recientes
    
        2️⃣  Los 2 últimos movimientos mantienen esa inercia
            • CALL si los dos últimos ticks suben
            • PUT si los dos últimos ticks bajan
    
    3️⃣  Opcionalmente, se aplica veto por tendencia fuerte (si hay >=100 ticks)
    
    Parámetros configurables en core/estrategias/inercia.py:
        • ticks_necesarios
        • ventana_tendencia
    """)
    
    print("\n" + "=" * 70)
    print("ESTRATEGIA ACTUAL")
    print("=" * 70)
    
    print("""
    Inercia es la estrategia principal registrada en el selector.
    Si agregas nuevas estrategias, aparecerán automáticamente
    al registrarlas en core/estrategias/__init__.py.
    """)
    
    print("\n" + "=" * 70)
    print("VER TODOS LOS INDICADORES")
    print("=" * 70)
    
    print("""
    Indicadores disponibles en core/technical_indicators.py:
    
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
    Tests de estrategia Inercia:

    $ python -m pytest tests/test_core_strategy.py -v
    
    Todos los tests (sin operaciones interactivas):
    
    $ python -m pytest --ignore=tests/test_operacion.py -v
    
    Estado actual: 92 tests ✅ | 2 skipped
    """)
    
    print("\n" + "=" * 70)
    print("PRÓXIMOS PASOS")
    print("=" * 70)
    
    print("""
     1. Prueba Inercia:
         $ ESTRATEGIA=inercia python main.py
    
    2. Ajusta parámetros si es necesario:
    • Edita core/estrategias/inercia.py
       • O crea una nueva: core/estrategias/mi_estrategia.py
    
    3. Monitorea en vivo:
         El bot usará Inercia y ejecutará operaciones según sus señales
    
     4. Mantén Inercia como baseline:
       $ ESTRATEGIA=inercia python main.py
    """)
    
    print("\n" + "=" * 70 + "\n")


if __name__ == "__main__":
    main()
