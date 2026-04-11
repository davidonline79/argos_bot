#!/usr/bin/env python3
"""Recalibra SOLO la zona ZONA_TIEMPO_ACTUAL en config.json y verifica OCR."""
import json
import pathlib
import sys
import time
import pyautogui

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))

cfg_path = pathlib.Path("config/config.json")
data = json.load(open(cfg_path))

print("=" * 60)
print("RECALIBRAR ZONA_TIEMPO_ACTUAL")
print("=" * 60)
print()
print("Abre la plataforma y deja visible el recuadro donde")
print("aparece el tiempo restante (ej: 00:05:00).")
print()
input("Posiciona el cursor en la esquina SUPERIOR-IZQUIERDA y pulsa ENTER...")
time.sleep(0.3)
x1, y1 = pyautogui.position()
print(f"  TL: ({x1}, {y1})")

input("Ahora posiciona el cursor en la esquina INFERIOR-DERECHA y pulsa ENTER...")
time.sleep(0.3)
x2, y2 = pyautogui.position()
print(f"  BR: ({x2}, {y2})")

zona = {
    "top": min(y1, y2),
    "left": min(x1, x2),
    "width": abs(x2 - x1),
    "height": abs(y2 - y1)
}
print(f"\nZONA_TIEMPO_ACTUAL = {zona}")

data["ZONA_TIEMPO_ACTUAL"] = zona
with open(cfg_path, "w") as f:
    json.dump(data, f, indent=4, ensure_ascii=False)

print("\n✓ Guardado en config.json")
print("\n--- Verificando OCR ---")

# Guardar screenshot para revisar visualmente
import mss
import numpy as np
try:
    import cv2
    with mss.mss() as sct:
        cap = np.array(sct.grab(zona))
    dbg = pathlib.Path("tools/debug_zona_tiempo.png")
    cv2.imwrite(str(dbg), cap)
    print(f"  Screenshot guardado → {dbg}")
    print(f"  (ábrelo: confirma que el tiempo HH:MM:SS sea visible)")
except Exception as e:
    print(f"  (screenshot no guardado: {e})")

from perception.vision import AssetVerifier
ojo = AssetVerifier()
resultado = ojo.leer_tiempo_actual(zona)
print(f"OCR resultado: '{resultado}'")

if resultado and ':' in resultado:
    print("✓ OCR OK")
else:
    print("✗ OCR inválido — abre tools/debug_zona_tiempo.png y verifica la zona")
