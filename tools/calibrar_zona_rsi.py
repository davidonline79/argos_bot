#!/usr/bin/env python3
"""Calibra la zona donde se muestra el RSI en pantalla y valida OCR."""

import sys
import time
import json
import re
import os
from datetime import datetime
import pyautogui
import mss
import numpy as np
import cv2
import pytesseract

CONFIG_JSON = 'config/config.json'
DEBUG_BASE_DIR = 'logs/ocr_rsi_debug'


def capturar_con_enter(instruccion=""):
    print(f"\n📍 {instruccion}")
    print("   Posiciona el ratón exactamente...")
    print("   Presiona ENTER cuando esté listo...")
    input()
    x, y = pyautogui.position()
    print(f"   ✅ Capturado: ({x}, {y})")
    return x, y


def leer_rsi_zona(zona, guardar_debug=False, debug_dir=None):
    """Lee RSI de una zona y devuelve float [0..100] si fue posible."""
    sct = mss.mss()
    img = np.array(sct.grab(zona))
    gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
    resized = cv2.resize(gray, None, fx=4, fy=4, interpolation=cv2.INTER_CUBIC)

    variantes = [
        ("raw", resized),
        ("inv", cv2.bitwise_not(resized)),
    ]

    for base_name, base in (("bin", resized), ("inv_bin", cv2.bitwise_not(resized))):
        for suffix, modo in (("b", cv2.THRESH_BINARY + cv2.THRESH_OTSU),
                             ("bi", cv2.THRESH_BINARY_INV + cv2.THRESH_OTSU)):
            _, th = cv2.threshold(base, 0, 255, modo)
            variantes.append((f"{base_name}_{suffix}", th))

    for nombre, variante in variantes:
        if guardar_debug and debug_dir:
            cv2.imwrite(os.path.join(debug_dir, f"rsi_{nombre}.png"), variante)

        texto = pytesseract.image_to_string(
            variante,
            config='--oem 3 --psm 7 -c tessedit_char_whitelist=0123456789.,'
        ).strip()
        texto_norm = texto.replace(',', '.')
        m = re.search(r'\d+(?:\.\d+)?', texto_norm)
        if not m:
            continue

        try:
            valor = float(m.group(0))
            if 0.0 <= valor <= 100.0:
                return valor, texto, nombre
        except ValueError:
            continue

    return None, "", None


def main():
    print("=" * 60)
    print("🔧 CALIBRACIÓN: Zona OCR del RSI")
    print("=" * 60)
    print("\n⚠️ Recomendación:")
    print("   - Deja visible el valor numérico RSI en pantalla (ej: 28.7)")
    print("   - Evita que el cursor tape el número")

    input("\n👉 Presiona ENTER para empezar...")

    x1, y1 = capturar_con_enter("Esquina SUPERIOR IZQUIERDA del número RSI")
    x2, y2 = capturar_con_enter("Esquina INFERIOR DERECHA del número RSI")

    left = min(x1, x2)
    top = min(y1, y2)
    width = abs(x2 - x1)
    height = abs(y2 - y1)

    zona = {"top": top, "left": left, "width": width, "height": height}

    print("\n" + "=" * 60)
    print("📐 Zona calculada:")
    print(f"   left={left}, top={top}, width={width}, height={height}")
    print("=" * 60)

    print("\n🧪 Probando OCR RSI...")
    run_id = datetime.now().strftime('%Y%m%d_%H%M%S')
    debug_dir = os.path.join(DEBUG_BASE_DIR, run_id)
    os.makedirs(debug_dir, exist_ok=True)
    print(f"   📸 Capturas OCR se guardarán en: {debug_dir}")

    rsi_val = None
    lectura_raw = ""
    for intento in range(3):
        rsi_val, lectura_raw, modo = leer_rsi_zona(
            zona,
            guardar_debug=(intento == 0),
            debug_dir=debug_dir,
        )
        if rsi_val is not None:
            print(f"✅ RSI leído: {rsi_val:.1f}  (raw: '{lectura_raw}', modo: {modo})")
            break
        print(f"⚠️ Intento {intento + 1}: sin lectura válida")
        time.sleep(0.5)

    if rsi_val is None:
        print("\n❌ OCR no pudo leer RSI en esa zona.")
        print(f"   Revisa capturas en {debug_dir} y ajusta la zona.")
        continuar = input("¿Guardar igualmente? [S/N]: ").strip().upper()
        if continuar != 'S':
            print("Abortando.")
            return 1

    with open(CONFIG_JSON, 'r') as f:
        config = json.load(f)

    config['ZONA_RSI'] = zona

    with open(CONFIG_JSON, 'w') as f:
        json.dump(config, f, indent=4)

    print(f"\n✅ ZONA_RSI guardada en {CONFIG_JSON}")
    print("=" * 60)
    return 0


if __name__ == '__main__':
    sys.exit(main())
