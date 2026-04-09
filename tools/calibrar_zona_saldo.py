#!/usr/bin/env python3
"""Calibra la zona donde aparece el saldo en pantalla y verifica que OCR lo lee bien."""

import sys
import time
import json
import re
import pyautogui
import mss
import numpy as np
import cv2
import pytesseract

CONFIG_JSON = 'config/config.json'


def capturar_con_enter(instruccion=""):
    print(f"\n📍 {instruccion}")
    print("   Posiciona el ratón exactamente...")
    print("   Presiona ENTER cuando esté listo...")
    input()
    x, y = pyautogui.position()
    print(f"   ✅ Capturado: ({x}, {y})")
    return x, y


def leer_saldo_zona(zona, guardar_debug=False):
    """Lee el saldo de una zona dada y devuelve el valor numérico.
    
    Prueba múltiples modos de umbral para adaptarse a texto claro/oscuro.
    Si guardar_debug=True, guarda imágenes en /tmp/ para inspección.
    """
    sct = mss.mss()
    img = np.array(sct.grab(zona))
    gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)

    # Guardar imagen raw para debug
    if guardar_debug:
        cv2.imwrite('/tmp/saldo_raw.png', img)
        cv2.imwrite('/tmp/saldo_gray.png', gray)
        print("   📸 Imágenes guardadas en /tmp/saldo_raw.png y /tmp/saldo_gray.png")

    # Mejorar contraste con CLAHE
    clahe = cv2.createCLAHE(clipLimit=2.0, tileGridSize=(8, 8))
    enhanced = clahe.apply(gray)

    # Escalar para mejor OCR
    resized = cv2.resize(enhanced, None, fx=3, fy=3, interpolation=cv2.INTER_CUBIC)

    # Probar ambas polaridades de umbral (texto claro y texto oscuro)
    modos = [
        ('BINARY (texto oscuro)',     cv2.THRESH_BINARY     + cv2.THRESH_OTSU),
        ('BINARY_INV (texto claro)',  cv2.THRESH_BINARY_INV + cv2.THRESH_OTSU),
    ]

    for nombre_modo, modo in modos:
        _, thresh = cv2.threshold(resized, 0, 255, modo)
        if guardar_debug:
            cv2.imwrite(f'/tmp/saldo_thresh_{nombre_modo[:6]}.png', thresh)

        lectura = pytesseract.image_to_string(thresh, config='--oem 3 --psm 7')
        lectura_norm = lectura.replace(',', '.')
        numeros = re.findall(r'\d+\.\d+|\d+', lectura_norm)

        if numeros:
            try:
                valor = float(max(numeros, key=lambda x: float(x)))
                return valor, lectura.strip(), nombre_modo
            except ValueError:
                pass

        if guardar_debug:
            print(f"   [{nombre_modo}] raw: '{lectura.strip()}'")

    # Último intento: sin umbral, directo sobre escala de grises escalada
    lectura = pytesseract.image_to_string(resized, config='--oem 3 --psm 7')
    lectura_norm = lectura.replace(',', '.')
    numeros = re.findall(r'\d+\.\d+|\d+', lectura_norm)
    if numeros:
        try:
            valor = float(max(numeros, key=lambda x: float(x)))
            return valor, lectura.strip(), 'sin umbral'
        except ValueError:
            pass

    return None, lectura.strip(), None


def main():
    print("=" * 60)
    print("🔧 CALIBRACIÓN: Zona de Saldo en Pantalla")
    print("=" * 60)
    print("\n⚠️ Este script calibra la zona donde aparece el saldo")
    print("   para que el bot pueda detectar W/L automáticamente")
    print("\n🚀 Pasos:")
    print("   1. Asegúrate de que el saldo es visible en la plataforma")
    print("   2. Posiciona el ratón en la ESQUINA SUPERIOR IZQUIERDA")
    print("      del número de saldo")
    print("   3. Presiona ENTER")
    print("   4. Posiciona en la ESQUINA INFERIOR DERECHA del saldo")
    print("   5. Presiona ENTER")

    input("\n👉 Presiona ENTER para empezar...")

    x1, y1 = capturar_con_enter("Esquina SUPERIOR IZQUIERDA del saldo")
    x2, y2 = capturar_con_enter("Esquina INFERIOR DERECHA del saldo")

    left   = min(x1, x2)
    top    = min(y1, y2)
    width  = abs(x2 - x1)
    height = abs(y2 - y1)

    zona = {"top": top, "left": left, "width": width, "height": height}

    print("\n" + "=" * 60)
    print("📐 Zona calculada:")
    print(f"   left={left}, top={top}, width={width}, height={height}")
    print("=" * 60)

    # Verificar que OCR puede leer el saldo
    print("\n🧪 Probando lectura OCR (con imágenes de debug en /tmp/)...")
    saldo = None
    for intento in range(3):
        saldo, lectura_raw, modo_usado = leer_saldo_zona(zona, guardar_debug=(intento == 0))
        if saldo is not None:
            print(f"✅ OCR leyó: ${saldo:.2f}  (raw: '{lectura_raw}', modo: {modo_usado})")
            break
        else:
            print(f"⚠️ Intento {intento+1}: raw='{lectura_raw}'")
            time.sleep(0.5)

    if saldo is None:
        print("\n❌ OCR no pudo leer el saldo.")
        print("   Revisa las imágenes en /tmp/saldo_raw.png y /tmp/saldo_gray.png")
        print("   para ver qué está capturando el bot.")
        print("   Prueba a ampliar la zona o ajustar la posición.")
        continuar = input("¿Guardar igualmente? [S/N]: ").upper()
        if continuar != 'S':
            print("Abortando.")
            return 1

    # Guardar en config.json como ZONA_SALDO
    with open(CONFIG_JSON, 'r') as f:
        config = json.load(f)

    config['ZONA_SALDO'] = zona

    with open(CONFIG_JSON, 'w') as f:
        json.dump(config, f, indent=4)

    print(f"\n✅ ZONA_SALDO guardada en {CONFIG_JSON}")
    print("=" * 60)
    return 0


if __name__ == '__main__':
    sys.exit(main())
