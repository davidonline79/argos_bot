#!/usr/bin/env python3
"""Test manual de lectura RSI en pantalla.

Valida dos métodos de lectura:
1) Estado visual por líneas: OVERBOUGHT / OVERSOLD / NEUTRAL.
2) OCR numérico (si existe número visible del RSI).

Además guarda capturas de la zona RSI para depuración.

Ejecutar:
    python3 tests/test_rsi_ocr.py
"""

import os
import sys
import time
from pathlib import Path
from datetime import datetime

import cv2
import mss
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from config import config as cfg
from perception.vision import AssetVerifier


def guardar_captura_rsi(zona: dict, ruta_png: str) -> bool:
    """Guarda captura BGR de la zona RSI en disco."""
    try:
        sct = mss.mss()
        img = np.array(sct.grab(zona))
        bgr = cv2.cvtColor(img, cv2.COLOR_BGRA2BGR)
        return bool(cv2.imwrite(ruta_png, bgr))
    except Exception:
        return False


def main() -> int:
    print()
    print("TEST MANUAL: LECTURA RSI POR OCR / LINEAS")
    print("-" * 60)

    zona_rsi = getattr(cfg, "ZONA_RSI", None)
    if not zona_rsi:
        print("❌ ZONA_RSI no está calibrada en config.json")
        print("   Ejecuta: python3 tools/calibrar_zona_rsi.py")
        return 1

    print("✅ ZONA_RSI detectada:")
    print(f"   {zona_rsi}")

    muestras_raw = input("Número de muestras [default 20]: ").strip()
    intervalo_raw = input("Intervalo en segundos [default 0.5]: ").strip()

    muestras = 20
    intervalo = 0.5

    if muestras_raw:
        try:
            muestras = max(1, int(muestras_raw))
        except ValueError:
            print("⚠️ Muestras inválidas, usando 20")

    if intervalo_raw:
        try:
            intervalo = max(0.1, float(intervalo_raw))
        except ValueError:
            print("⚠️ Intervalo inválido, usando 0.5")

    ts = datetime.now().strftime("%Y%m%d_%H%M%S")
    out_dir = ROOT / "logs" / "rsi_test" / ts
    os.makedirs(out_dir, exist_ok=True)

    print()
    print("📸 Guardando capturas en:")
    print(f"   {out_dir}")
    print()
    input("Pulsa ENTER para iniciar lecturas...")

    ojo = AssetVerifier()

    conteo_estado = {
        "OVERBOUGHT": 0,
        "OVERSOLD": 0,
        "NEUTRAL": 0,
        "NONE": 0,
    }
    lecturas_numericas = []

    for i in range(1, muestras + 1):
        estado = ojo.leer_estado_rsi_lineas()
        valor = ojo.leer_rsi_pantalla()

        key_estado = estado if estado in conteo_estado else "NONE"
        conteo_estado[key_estado] += 1

        if valor is not None:
            lecturas_numericas.append(valor)

        archivo = out_dir / f"rsi_{i:03d}.png"
        ok_cap = guardar_captura_rsi(zona_rsi, str(archivo))

        valor_txt = f"{valor:.2f}" if valor is not None else "None"
        estado_txt = estado if estado is not None else "None"
        cap_txt = "OK" if ok_cap else "FAIL"

        print(
            f"[{i:03d}/{muestras}] estado={estado_txt:<10} "
            f"rsi_num={valor_txt:<6} captura={cap_txt}"
        )

        if i < muestras:
            time.sleep(intervalo)

    print()
    print("RESUMEN")
    print("-" * 60)
    print(f"OVERBOUGHT: {conteo_estado['OVERBOUGHT']}")
    print(f"OVERSOLD:   {conteo_estado['OVERSOLD']}")
    print(f"NEUTRAL:    {conteo_estado['NEUTRAL']}")
    print(f"NONE:       {conteo_estado['NONE']}")

    if lecturas_numericas:
        mn = min(lecturas_numericas)
        mx = max(lecturas_numericas)
        avg = sum(lecturas_numericas) / len(lecturas_numericas)
        print()
        print("OCR NUMERICO")
        print("-" * 60)
        print(f"Muestras válidas: {len(lecturas_numericas)}")
        print(f"Min: {mn:.2f}")
        print(f"Max: {mx:.2f}")
        print(f"Avg: {avg:.2f}")
    else:
        print()
        print("OCR NUMERICO")
        print("-" * 60)
        print("Sin lecturas numéricas válidas (normal si tu RSI no muestra número).")

    print()
    print(f"✅ Capturas y datos listos en: {out_dir}")
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except KeyboardInterrupt:
        print("\nCancelado por el usuario.")
        raise SystemExit(0)
