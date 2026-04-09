#!/usr/bin/env python3
"""Demostración de sincronización de velas en tiempo real."""

import sys
sys.path.insert(0, '/media/argos/chemita/argos_bot')

from core.vela_sync import VelaSync


def demo_info_vela():
    """Muestra información de la vela actual y próximas velas."""
    print("\n" + "=" * 60)
    print("📊 INFORMACIÓN DE VELAS EN TIEMPO REAL")
    print("=" * 60)

    sync = VelaSync(timeframe="M1", zona_horaria="UTC")

    print(f"\n🕐 Zona horaria: {sync.zona_horaria}")
    print(f"⏱️  Timeframe: {sync.timeframe} ({sync.duracion_segundos}s)")

    print(f"\n📍 Vela actual:")
    vela = sync.ahora_vela()
    cierre = sync.proximo_cierre()
    print(f"   Apertura: {vela.strftime('%H:%M:%S')}")
    print(f"   Cierre:   {cierre.strftime('%H:%M:%S')}")
    print(f"   Resto:    {sync.segundos_hasta_cierre():.1f}s")

    print(f"\n📍 Próximas velas:")
    for i in range(1, 4):
        siguiente_apertura = cierre + __import__('datetime').timedelta(seconds=i*sync.duracion_segundos)
        siguiente_cierre = siguiente_apertura + __import__('datetime').timedelta(seconds=sync.duracion_segundos)
        print(f"   Vela +{i}: {siguiente_apertura.strftime('%H:%M:%S')} → {siguiente_cierre.strftime('%H:%M:%S')}")


def demo_esperar_cierre():
    """Demuestra esperar al cierre de la vela actual."""
    print("\n" + "=" * 60)
    print("⏳ ESPERANDO CIERRE DE VELA (primeros 5 segundos)")
    print("=" * 60)

    sync = VelaSync(timeframe="M1", zona_horaria="UTC")
    
    print(f"\nVela actual: {sync.ahora_vela().strftime('%H:%M:%S')}")
    print(f"Cierra en:  {sync.segundos_hasta_cierre():.1f}s")
    
    # Demostración parcial: esperar máximo 5 segundos
    import time
    for i in range(5):
        segundos = sync.segundos_hasta_cierre()
        print(f"  {i}s: {segundos:.1f}s hasta cierre")
        time.sleep(1)


def demo_tiempos_diferentes():
    """Compara diferentes timeframes."""
    print("\n" + "=" * 60)
    print("⏱️  COMPARACIÓN DE TIMEFRAMES")
    print("=" * 60)

    timeframes = ["M1", "M5", "M15", "M30", "H1"]

    for tf in timeframes:
        sync = VelaSync(timeframe=tf, zona_horaria="UTC")
        vela = sync.ahora_vela()
        cierre = sync.proximo_cierre()
        segundos = sync.segundos_hasta_cierre()
        
        print(f"\n{tf}:")
        print(f"  Vela:    {vela.strftime('%H:%M:%S')} → {cierre.strftime('%H:%M:%S')}")
        print(f"  Falta:   {int(segundos)}s")


if __name__ == "__main__":
    demo_info_vela()
    print("\n" + "=" * 60)
    print("💡 Para usar en el bot:")
    print("=" * 60)
    print("""
from core.vela_sync import VelaSync
from config import config as cfg

# Crear sincronizador una sola vez
sync = VelaSync(cfg.TIMEFRAME, cfg.ZONA_HORARIA)

# En el loop principal:
if condicion_para_operar:
    sync.esperar_apertura(verbose=True)  # Bloquea hasta nueva vela
    # ... ejecutar operación ...
    sync.esperar_cierre(verbose=True)    # Bloquea hasta cierre
""")
