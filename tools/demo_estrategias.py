#!/usr/bin/env python3
"""
Demo: Carga de estrategias usando el sistema pluggable.
Muestra cómo cambiar entre Inercia y Speed con una simple variable de entorno.
"""

import os
import sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

# Setear la estrategia antes de importar main
os.environ['ESTRATEGIA'] = 'speed'

from core.estrategias import cargar_estrategia, estrategias_disponibles
from core.technical_indicators import TechnicalIndicators


def demo_estrategias_disponibles():
    """Muestra estrategias disponibles."""
    print("=" * 60)
    print("ESTRATEGIAS DISPONIBLES")
    print("=" * 60)
    
    disponibles = estrategias_disponibles()
    for nombre in disponibles:
        estrat = cargar_estrategia(nombre)
        print(f"  • {nombre.upper():12} - {estrat.nombre}")
    
    print()


def demo_carga_dinamica():
    """Demuestra carga dinámica de estrategias."""
    print("=" * 60)
    print("CARGA DINÁMICA DE ESTRATEGIAS")
    print("=" * 60)
    
    # Cargar Inercia
    print("\n[1] Cargando INERCIA:")
    inercia = cargar_estrategia("inercia")
    print(f"    Nombre: {inercia.nombre}")
    print(f"    Tipo: {type(inercia).__name__}")
    
    # Cargar Speed
    print("\n[2] Cargando SPEED:")
    speed = cargar_estrategia("speed")
    print(f"    Nombre: {speed.nombre}")
    print(f"    Tipo: {type(speed).__name__}")
    print(f"    RSI período: {speed.RSI_PERIODO}")
    print(f"    Zig Zag: {speed.ZIG_ZAG_MIN_PERCENT}%-{speed.ZIG_ZAG_MAX_PERCENT}%")
    
    print()


def demo_signal_generation():
    """Demuestra generación de señales con Speed."""
    print("=" * 60)
    print("GENERACIÓN DE SEÑALES CON SPEED")
    print("=" * 60)
    
    speed = cargar_estrategia("speed")
    
    # Escenario 1: Tendencia alcista fuerte (should detect CALL)
    print("\n[Test 1] Tendencia alcista fuerte (espera CALL):")
    ticks_bullish = []
    for i in range(10):
        ticks_bullish.append({'c': 100.0 - (i * 1.0)})  # Baja
    for i in range(15):
        ticks_bullish.append({'c': 90.0 + (i * 2.0)})   # Sube fuerte
    
    senal = speed.generar_senal(ticks_bullish)
    print(f"    Señal generada: {senal}")
    
    # Validar con un candle rojo (esperado para CALL)
    if senal == 'CALL':
        ticks_bullish[-1]['o'] = ticks_bullish[-1]['c'] + 1.0  # Forzar RED
        valida, motivo = speed.validar_senal(senal, ticks_bullish)
        print(f"    Validación CALL: {valida} ({motivo})")
    
    # Escenario 2: Tendencia bajista fuerte (should detect PUT)
    print("\n[Test 2] Tendencia bajista fuerte (espera PUT):")
    ticks_bearish = []
    for i in range(10):
        ticks_bearish.append({'c': 100.0 + (i * 1.0)})  # Sube
    for i in range(15):
        ticks_bearish.append({'c': 110.0 - (i * 2.0)})  # Baja fuerte
    
    # Reset para limpiar el estado anterior
    speed_fresh = cargar_estrategia("speed")
    senal = speed_fresh.generar_senal(ticks_bearish)
    print(f"    Señal generada: {senal}")
    
    # Validar con un candle verde (esperado para PUT)
    if senal == 'PUT':
        ticks_bearish[-1]['o'] = ticks_bearish[-1]['c'] - 1.0  # Forzar GREEN
        valida, motivo = speed_fresh.validar_senal(senal, ticks_bearish)
        print(f"    Validación PUT: {valida} ({motivo})")
    
    print()


def demo_indicators():
    """Demuestra indicadores técnicos."""
    print("=" * 60)
    print("INDICADORES TÉCNICOS (SPEED usa estos)")
    print("=" * 60)
    
    # Crear datos de prueba con tendencia clara
    precios = [
        100.0, 101.0, 102.0, 103.0, 104.0,
        105.0, 106.0, 107.0, 108.0, 109.0,
        110.0, 111.0, 112.0, 111.0, 110.0,
        109.0, 108.0, 107.0, 106.0, 105.0
    ]
    
    print("\n[1] RSI (14):")
    rsi = TechnicalIndicators.rsi(precios, periodo=14)
    print(f"    Valor: {rsi:.2f}")
    print(f"    Estado: {'SOBRECOMPRA (>70)' if rsi > 70 else 'SOBREVENTA (<30)' if rsi < 30 else 'NEUTRAL (30-70)'}")
    
    print("\n[2] Zig Zag (5%, 6%, 3 ticks):")
    indices, tipos = TechnicalIndicators.zig_zag(precios, min_percent=5, max_percent=6, min_ticks=3)
    print(f"    Vértices encontrados: {len(indices)}")
    for idx, tipo in zip(indices, tipos):
        print(f"      - Índice {idx}: {tipo} (precio={precios[idx]:.2f})")
    
    print("\n[3] Candle Color:")
    print(f"    Verde (close > open): {TechnicalIndicators.candle_color(100.0, 101.0)}")
    print(f"    Roja (close < open): {TechnicalIndicators.candle_color(100.0, 99.0)}")
    
    print()


def demo_from_env():
    """Demuestra carga desde variable de entorno."""
    print("=" * 60)
    print("CARGA DESDE VARIABLE DE ENTORNO")
    print("=" * 60)
    
    estrategia_env = os.environ.get('ESTRATEGIA', 'inercia')
    print(f"\nESTRATEGIA (env var): {estrategia_env}")
    print(f"Cargando: {estrategia_env}...")
    
    estrat = cargar_estrategia(estrategia_env)
    print(f"✓ Estrategia cargada: {estrat.nombre}")
    print(f"✓ Tipo: {type(estrat).__name__}")
    
    print()


if __name__ == "__main__":
    print("\n")
    print("╔" + "=" * 58 + "╗")
    print("║" + " " * 58 + "║")
    print("║" + "  DEMOSTRACIÓN: SISTEMA PLUGGABLE DE ESTRATEGIAS".center(58) + "║")
    print("║" + " " * 58 + "║")
    print("╚" + "=" * 58 + "╝")
    print()
    
    try:
        demo_estrategias_disponibles()
        demo_carga_dinamica()
        demo_indicators()
        demo_signal_generation()
        demo_from_env()
        
        print("=" * 60)
        print("✓ TODOS LOS DEMOS COMPLETADOS EXITOSAMENTE")
        print("=" * 60)
        print()
        print("Próximos pasos:")
        print("  1. Para integrar Speed en main.py:")
        print("     export ESTRATEGIA=speed")
        print("     python main.py")
        print()
        print("  2. Para cambiar a Inercia:")
        print("     export ESTRATEGIA=inercia")
        print("     python main.py")
        print()
        print("  3. Para crear una nueva estrategia:")
        print("     - crear core/estrategias/mi_estrategia.py")
        print("     - heredar de EstrategiaBase")
        print("     - registrar en core/estrategias/__init__.py")
        print()
        
    except Exception as e:
        print(f"\n✗ Error: {e}", file=sys.stderr)
        import traceback
        traceback.print_exc()
        sys.exit(1)
