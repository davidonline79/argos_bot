#!/usr/bin/env python3
"""Test real del selector de tiempo (9 recuadros)."""

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from action.interaction import CyborgHand
from perception.vision import AssetVerifier
from config import config as cfg


def main():
    mano = CyborgHand()
    ojo = AssetVerifier()

    print("=" * 64)
    print("TEST REAL: SELECTOR DE TIEMPO")
    print("=" * 64)
    print("- Abre selector con clic aleatorio en zona.")
    print("- Selecciona recuadro objetivo (o aleatorio).")
    print("- Verifica OCR de tiempo actual.")
    print("- Cierra con clic aleatorio fuera del recuadro.")

    objetivo = input("\nTiempo objetivo (S3,S15,S30,M1,M3,M5,M30,H1,H4) o ENTER aleatorio: ").strip().upper()
    objetivo = objetivo or None

    ok, label = mano.seleccionar_tiempo(ojo, objetivo)
    lectura = ojo.leer_tiempo_actual(cfg.ZONA_TIEMPO_ACTUAL)

    print(f"\nLabel elegido: {label}")
    print(f"OCR tiempo actual: {lectura}")
    print(f"Resultado verificacion: {'OK' if ok else 'FALLO'}")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
