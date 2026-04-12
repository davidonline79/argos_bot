#!/usr/bin/env python3
"""
Demo: Carga de estrategias usando el sistema pluggable.
Configurado para trabajar con Inercia como estrategia activa.
"""

import os
import sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

# Setear la estrategia antes de importar main
os.environ['ESTRATEGIA'] = 'inercia'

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
    
    print()


def demo_signal_generation():
    """Demuestra generación de señales con Inercia."""
    print("=" * 60)
    print("GENERACIÓN DE SEÑALES CON INERCIA")
    print("=" * 60)
    
    inercia = cargar_estrategia("inercia")

    # Escenario 1: Tendencia alcista con inercia final al alza
    print("\n[Test 1] Tendencia alcista (espera CALL o None):")
    ticks_bullish = []
    ticks_bullish.extend([100.0 + i * 0.4 for i in range(20)])
    ticks_bullish.extend([108.0, 108.6])

    senal = inercia.generar_senal(ticks_bullish)
    print(f"    Señal generada: {senal}")

    if senal in ('CALL', 'PUT'):
        valida, motivo = inercia.validar_senal(senal, ticks_bullish)
        print(f"    Validación {senal}: {valida} ({motivo})")

    # Escenario 2: Tendencia bajista con inercia final a la baja
    print("\n[Test 2] Tendencia bajista (espera PUT o None):")
    ticks_bearish = []
    ticks_bearish.extend([120.0 - i * 0.5 for i in range(20)])
    ticks_bearish.extend([109.7, 109.0])

    inercia_fresh = cargar_estrategia("inercia")
    senal = inercia_fresh.generar_senal(ticks_bearish)
    print(f"    Señal generada: {senal}")

    if senal in ('CALL', 'PUT'):
        valida, motivo = inercia_fresh.validar_senal(senal, ticks_bearish)
        print(f"    Validación {senal}: {valida} ({motivo})")
    
    print()


def demo_indicators():
    """Demuestra indicadores técnicos."""
    print("=" * 60)
    print("INDICADORES TÉCNICOS")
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
        print("  1. Ejecutar el bot con Inercia:")
        print("     export ESTRATEGIA=inercia")
        print("     python main.py")
        print()
        print("  2. Para crear una nueva estrategia:")
        print("     - crear core/estrategias/mi_estrategia.py")
        print("     - heredar de EstrategiaBase")
        print("     - registrar en core/estrategias/__init__.py")
        print()
        
    except Exception as e:
        print(f"\n✗ Error: {e}", file=sys.stderr)
        import traceback
        traceback.print_exc()
        sys.exit(1)
