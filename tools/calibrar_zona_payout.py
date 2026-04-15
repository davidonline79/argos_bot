#!/usr/bin/env python3
"""Herramienta para calibrar la zona de payout del par actualmente seleccionado.

Uso:
    python tools/calibrar_zona_payout.py

Captura una región de pantalla donde aparece el porcentaje de payout del par actual
(ej: "92%") y guarda las coordenadas en config.json como ZONA_PAYOUT_ACTUAL.

Esto permite que el bot verifique el payout al inicio de sesión sin necesidad
de abrir el desplegable de pares.
"""

import json
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

try:
    import mss
    import numpy as np
    import cv2
    import pytesseract
    import pyautogui
except ImportError as e:
    print(f"❌ Dependencia no disponible: {e}")
    sys.exit(1)

CONFIG_PATH = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "config", "config.json")


def cargar_config():
    if os.path.exists(CONFIG_PATH):
        with open(CONFIG_PATH, "r") as f:
            return json.load(f)
    return {}


def guardar_config(cfg_data):
    os.makedirs(os.path.dirname(CONFIG_PATH), exist_ok=True)
    with open(CONFIG_PATH, "w") as f:
        json.dump(cfg_data, f, indent=2, ensure_ascii=False)


def capturar_zona(top, left, width, height):
    with mss.mss() as sct:
        zona = {"top": top, "left": left, "width": width, "height": height}
        img = np.array(sct.grab(zona))
        return img


def leer_payout_zona(zona):
    """Intenta leer el porcentaje de payout de una zona de pantalla."""
    with mss.mss() as sct:
        img = np.array(sct.grab(zona))

    gray = cv2.cvtColor(img, cv2.COLOR_BGRA2GRAY)
    resized = cv2.resize(gray, None, fx=3, fy=3, interpolation=cv2.INTER_CUBIC)

    for modo in [cv2.THRESH_BINARY_INV + cv2.THRESH_OTSU,
                 cv2.THRESH_BINARY + cv2.THRESH_OTSU]:
        _, thresh = cv2.threshold(resized, 0, 255, modo)
        texto = pytesseract.image_to_string(thresh, config="--oem 3 --psm 7").strip()
        import re
        numeros = re.findall(r'\d+', texto)
        if numeros:
            valor = float(numeros[0])
            if 50.0 <= valor <= 100.0:
                return valor

    return None


def pedir_coordenadas_ratón(mensaje):
    """Pide al usuario que mueva el ratón a una posición y presione Enter."""
    print(mensaje)
    print("  (Mueve el ratón a esa posición y presiona Enter)")
    input("  > ")
    x, y = pyautogui.position()
    print(f"  Posición capturada: ({x}, {y})")
    return x, y


def main():
    print("=" * 60)
    print("  CALIBRACIÓN DE ZONA DE PAYOUT DEL PAR ACTUAL")
    print("=" * 60)
    print()
    print("Esta herramienta captura la zona donde aparece el payout")
    print("del par actualmente seleccionado en la plataforma.")
    print()
    print("Asegúrate de que:")
    print("  1. La plataforma está visible y el par activo se muestra")
    print("  2. El porcentaje de payout es visible (ej: '92%')")
    print()

    cfg = cargar_config()

    # Pedir coordenadas TL (top-left)
    x_tl, y_tl = pedir_coordenadas_ratón(
        "1️⃣  Mueve el ratón a la ESQUINA SUPERIOR IZQUIERDA de la zona de payout:"
    )

    # Pedir coordenadas BR (bottom-right)
    x_br, y_br = pedir_coordenadas_ratón(
        "2️⃣  Mueve el ratón a la ESQUINA INFERIOR DERECHA de la zona de payout:"
    )

    # Calcular zona
    top    = min(y_tl, y_br)
    left   = min(x_tl, x_br)
    width  = abs(x_br - x_tl)
    height = abs(y_br - y_tl)

    if width <= 0 or height <= 0:
        print("❌ La zona capturada no es válida (ancho/alto = 0). Intenta de nuevo.")
        sys.exit(1)

    zona = {"top": top, "left": left, "width": width, "height": height}
    print(f"\n📐 Zona calculada: {zona}")

    # Test de lectura
    print("\n🔍 Probando lectura OCR de la zona...")
    time.sleep(0.5)
    payout_leido = leer_payout_zona(zona)

    if payout_leido is not None:
        print(f"✅ Payout leído correctamente: {payout_leido:.0f}%")
        if payout_leido < 50 or payout_leido > 100:
            print(f"⚠️  El valor {payout_leido:.0f}% parece incorrecto para un payout. Verifica la zona.")
    else:
        print("⚠️  No se pudo leer un valor de payout válido. La zona puede ser incorrecta.")
        print("   El bot seguirá funcionando pero sin verificación de payout al inicio.")

    # Confirmar guardado
    print()
    confirmar = input("💾 ¿Guardar esta zona en config.json? [S/N]: ").strip().upper()
    if confirmar != 'S':
        print("❌ Calibración cancelada.")
        sys.exit(0)

    cfg['ZONA_PAYOUT_ACTUAL'] = zona
    guardar_config(cfg)

    print()
    print("✅ ZONA_PAYOUT_ACTUAL guardada en config.json")
    print(f"   {zona}")
    print()
    print("🤖 El bot ahora verificará el payout del par al inicio")
    print("   de cada sesión. Si payout >= 92%, hay un 30% de")
    print("   probabilidad de quedarse en el par actual.")
    print()
    print("Para ajustar la probabilidad, edita config.json:")
    print('   "PROB_MANTENER_PAR_INICIO": 0.30  ← (0.0-1.0)')


if __name__ == "__main__":
    main()
