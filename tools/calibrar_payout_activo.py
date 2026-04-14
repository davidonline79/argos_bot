#!/usr/bin/env python3
"""Calibra la zona donde aparece el payout activo (ej: 92%) y verifica que OCR lo lee bien."""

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


def leer_payout_zona(zona, guardar_debug=False):
    """Lee el payout de una zona dada y devuelve el valor numérico.
    
    Prueba múltiples modos de umbral para adaptarse a texto claro/oscuro.
    """
    sct = mss.mss()
    img = np.array(sct.grab(zona))
    gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)

    # Guardar imagen raw para debug
    if guardar_debug:
        cv2.imwrite('/tmp/payout_raw.png', img)
        cv2.imwrite('/tmp/payout_gray.png', gray)
        print("   📸 Imágenes guardadas en /tmp/payout_raw.png y /tmp/payout_gray.png")

    # Mejorar contraste con CLAHE
    clahe = cv2.createCLAHE(clipLimit=2.0, tileGridSize=(8, 8))
    enhanced = clahe.apply(gray)

    # Escalar para mejor OCR
    resized = cv2.resize(enhanced, None, fx=3, fy=3, interpolation=cv2.INTER_CUBIC)

    # Probar ambas polaridades de umbral
    modos = [
        ('BINARY (texto oscuro)',     cv2.THRESH_BINARY     + cv2.THRESH_OTSU),
        ('BINARY_INV (texto claro)',  cv2.THRESH_BINARY_INV + cv2.THRESH_OTSU),
    ]

    for nombre_modo, modo in modos:
        _, thresh = cv2.threshold(resized, 0, 255, modo)
        if guardar_debug:
            cv2.imwrite(f'/tmp/payout_thresh_{nombre_modo[:6]}.png', thresh)

        lectura = pytesseract.image_to_string(thresh, config='--oem 3 --psm 7')
        numeros = re.findall(r'\d+', lectura)

        if numeros:
            try:
                # El payout suele ser un número entre 50 y 100
                valor = float(numeros[0])
                if 50 <= valor <= 100:
                    return valor, lectura.strip(), nombre_modo
            except ValueError:
                pass

        if guardar_debug:
            print(f"   [{nombre_modo}] raw: '{lectura.strip()}'")

    return None, None, None


def main():
    print("=" * 60)
    print("🔧 CALIBRACIÓN: Zona de Payout Activo")
    print("=" * 60)
    print("\n⚠️ Este script calibra la zona donde aparece el payout (ej: 92%)")
    print("   para que el bot pueda verificarlo antes de cada disparo.")
    print("\n🚀 Pasos:")
    print("   1. Asegúrate de que el par activo muestra su payout en pantalla")
    print("   2. Posiciona el ratón en la ESQUINA SUPERIOR IZQUIERDA del número")
    print("   3. Presiona ENTER")
    print("   4. Posiciona en la ESQUINA INFERIOR DERECHA del número")
    print("   5. Presiona ENTER")

    input("\n👉 Presiona ENTER para empezar...")

    x1, y1 = capturar_con_enter("Esquina SUPERIOR IZQUIERDA del Payout")
    x2, y2 = capturar_con_enter("Esquina INFERIOR DERECHA del Payout")

    left   = min(x1, x2)
    top    = min(y1, y2)
    width  = abs(x2 - x1)
    height = abs(y2 - y1)

    zona = {"top": top, "left": left, "width": width, "height": height}

    print("\n" + "=" * 60)
    print("📐 Zona calculada:")
    print(f"   left={left}, top={top}, width={width}, height={height}")
    print("=" * 60)

    # Verificar lectura
    print("\n🧪 Probando lectura OCR...")
    payout = None
    for intento in range(3):
        payout, lectura_raw, modo_usado = leer_payout_zona(zona, guardar_debug=(intento == 0))
        if payout is not None:
            print(f"✅ OCR leyó: {payout:.0f}%  (modo: {modo_usado})")
            break
        else:
            print(f"⚠️ Intento {intento+1}: Fallido. Reintenta posicionar mejor si persiste.")
            time.sleep(0.5)

    if payout is None:
        print("\n❌ OCR no pudo leer un payout válido (entre 50 y 100).")
        continuar = input("¿Guardar igualmente? [S/N]: ").upper()
        if continuar != 'S':
            print("Abortando.")
            return 1

    # Guardar en config.json
    try:
        with open(CONFIG_JSON, 'r') as f:
            config = json.load(f)
        
        config['ZONA_PAYOUT_ACTIVO'] = zona
        
        with open(CONFIG_JSON, 'w') as f:
            json.dump(config, f, indent=4)
            
        print(f"\n✅ ZONA_PAYOUT_ACTIVO guardada en {CONFIG_JSON}")
    except Exception as e:
        print(f"❌ Error al guardar config: {e}")
        return 1

    print("=" * 60)
    return 0


if __name__ == '__main__':
    sys.exit(main())
