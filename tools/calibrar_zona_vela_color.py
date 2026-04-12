#!/usr/bin/env python3
"""Calibra la zona para detectar color de vela (GREEN/RED) por vision.

Guarda ZONA_VELA_COLOR en config/config.json.
"""

import sys
import json
import time
import os
from datetime import datetime

import pyautogui
import mss
import numpy as np
import cv2

CONFIG_JSON = 'config/config.json'
DEBUG_BASE_DIR = 'logs/vela_color_debug'


def capturar_con_enter(instruccion=""):
    print(f"\n📍 {instruccion}")
    print("   Posiciona el ratón exactamente...")
    print("   Presiona ENTER cuando esté listo...")
    input()
    x, y = pyautogui.position()
    print(f"   ✅ Capturado: ({x}, {y})")
    return x, y


def detectar_color_en_zona(zona, debug_dir=None):
    """Devuelve (color, red_count, green_count) usando mascaras HSV."""
    sct = mss.mss()
    img = np.array(sct.grab(zona))
    bgr = cv2.cvtColor(img, cv2.COLOR_BGRA2BGR)
    hsv = cv2.cvtColor(bgr, cv2.COLOR_BGR2HSV)

    red1 = cv2.inRange(hsv, np.array([0, 70, 60]), np.array([12, 255, 255]))
    red2 = cv2.inRange(hsv, np.array([165, 70, 60]), np.array([180, 255, 255]))
    red = cv2.bitwise_or(red1, red2)
    green = cv2.inRange(hsv, np.array([35, 60, 60]), np.array([95, 255, 255]))

    kernel = np.ones((2, 2), np.uint8)
    red = cv2.morphologyEx(red, cv2.MORPH_OPEN, kernel)
    green = cv2.morphologyEx(green, cv2.MORPH_OPEN, kernel)

    red_count = int(np.count_nonzero(red))
    green_count = int(np.count_nonzero(green))
    total = max(1, bgr.shape[0] * bgr.shape[1])
    min_pix = max(10, int(total * 0.01))

    color = None
    if red_count >= min_pix or green_count >= min_pix:
        ratio = (green_count + 1) / (red_count + 1)
        if ratio >= 1.25:
            color = 'GREEN'
        elif ratio <= (1 / 1.25):
            color = 'RED'
        else:
            color = 'NEUTRAL'

    if debug_dir:
        cv2.imwrite(os.path.join(debug_dir, 'vela_raw.png'), bgr)
        cv2.imwrite(os.path.join(debug_dir, 'vela_mask_red.png'), red)
        cv2.imwrite(os.path.join(debug_dir, 'vela_mask_green.png'), green)

    return color, red_count, green_count


def main():
    print('=' * 60)
    print('🔧 CALIBRACION: Zona color de vela (OCR/vision)')
    print('=' * 60)
    print('\n⚠️ Recomendacion:')
    print('   - Puedes seleccionar la columna completa donde aparecen las velas')
    print('   - Deben verse claramente vela actual y vela cerrada anterior')
    print('   - Evita incluir paneles de texto o controles externos')

    input('\n👉 Presiona ENTER para empezar...')

    x1, y1 = capturar_con_enter('Esquina SUPERIOR IZQUIERDA de la vela')
    x2, y2 = capturar_con_enter('Esquina INFERIOR DERECHA de la vela')

    left = min(x1, x2)
    top = min(y1, y2)
    width = abs(x2 - x1)
    height = abs(y2 - y1)

    zona = {'top': top, 'left': left, 'width': width, 'height': height}

    print('\n' + '=' * 60)
    print('📐 Zona calculada:')
    print(f"   left={left}, top={top}, width={width}, height={height}")
    print('=' * 60)

    run_id = datetime.now().strftime('%Y%m%d_%H%M%S')
    debug_dir = os.path.join(DEBUG_BASE_DIR, run_id)
    os.makedirs(debug_dir, exist_ok=True)

    print('\n🧪 Probando deteccion de color (3 lecturas)...')
    print(f"   📸 Capturas debug en: {debug_dir}")

    ultimo_color = None
    for i in range(1, 4):
        color, r, g = detectar_color_en_zona(zona, debug_dir=debug_dir if i == 1 else None)
        ultimo_color = color
        print(f"   intento {i}: color={color} red_px={r} green_px={g}")
        time.sleep(0.3)

    if ultimo_color is None:
        print('\n❌ No se detecto color con confianza en la zona.')
        print('   Ajusta la zona para incluir mejor el cuerpo de la vela.')
        continuar = input('¿Guardar igualmente? [S/N]: ').strip().upper()
        if continuar != 'S':
            print('Abortando.')
            return 1

    with open(CONFIG_JSON, 'r') as f:
        config = json.load(f)

    config['ZONA_VELA_COLOR'] = zona

    with open(CONFIG_JSON, 'w') as f:
        json.dump(config, f, indent=4)

    print(f"\n✅ ZONA_VELA_COLOR guardada en {CONFIG_JSON}")
    print('=' * 60)
    return 0


if __name__ == '__main__':
    sys.exit(main())
