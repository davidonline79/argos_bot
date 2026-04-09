#!/usr/bin/env python3
"""Test de lectura de saldo en tiempo real para verificar que OCR funciona correctamente."""

import sys
import time
from perception.vision import AssetVerifier
from config import config as cfg

def main():
    print("=" * 60)
    print("🧪 TEST: Lectura de Saldo en Tiempo Real")
    print("=" * 60)

    if not cfg.ZONA_SALDO:
        print("\n❌ ZONA_SALDO no está calibrada.")
        print("   Ejecuta primero: python tools/calibrar_zona_saldo.py")
        return 1

    print(f"\n✅ Zona configurada: {cfg.ZONA_SALDO}")

    ojo = AssetVerifier()

    print("\n🔄 Leyendo saldo continuamente (Ctrl+C para detener)...")
    print("   Haz una operación para ver cómo cambia el valor\n")

    try:
        while True:
            saldo = ojo.obtener_saldo_pantalla()
            ts = time.strftime("%H:%M:%S")

            if saldo is not None:
                print(f"[{ts}] 💰 Saldo: ${saldo:.2f}")
            else:
                print(f"[{ts}] ⚠️ No se pudo leer el saldo")

            time.sleep(1)

    except KeyboardInterrupt:
        print("\n\n👋 Test detenido")

    return 0

if __name__ == '__main__':
    sys.exit(main())
