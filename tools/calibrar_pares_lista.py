#!/usr/bin/env python3
"""Calibra selector, zona de busqueda y 13 pares del desplegable."""

import json
import re
import sys

import cv2
import mss
import numpy as np
import pyautogui
import pytesseract

CONFIG_JSON = 'config/config.json'
NUM_PARES = 13


def esperar_enter(msg=""):
    print(f"\n>>> {msg}")
    print("    Posiciona el raton y pulsa ENTER cuando este listo...")
    input()
    x, y = pyautogui.position()
    print(f"    OK  ({x}, {y})")
    return x, y


def zona_desde_esquinas(x1, y1, x2, y2):
    return {
        "top": min(y1, y2),
        "left": min(x1, x2),
        "width": max(abs(x2 - x1), 1),
        "height": max(abs(y2 - y1), 1),
    }


def ocr_nombre(zona):
    sct = mss.mss()
    img = np.array(sct.grab(zona))
    gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
    resized = cv2.resize(gray, None, fx=3, fy=3, interpolation=cv2.INTER_CUBIC)
    _, thresh = cv2.threshold(resized, 0, 255, cv2.THRESH_BINARY_INV + cv2.THRESH_OTSU)
    return pytesseract.image_to_string(thresh, config='--oem 3 --psm 7').strip()


def ocr_pago(zona):
    sct = mss.mss()
    img = np.array(sct.grab(zona))
    gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
    resized = cv2.resize(gray, None, fx=3, fy=3, interpolation=cv2.INTER_CUBIC)
    for modo in [cv2.THRESH_BINARY_INV + cv2.THRESH_OTSU, cv2.THRESH_BINARY + cv2.THRESH_OTSU]:
        _, thresh = cv2.threshold(resized, 0, 255, modo)
        texto = pytesseract.image_to_string(thresh, config='--oem 3 --psm 7').strip()
        numeros = re.findall(r'\d+', texto)
        if numeros:
            valor = float(numeros[0])
            if 50.0 <= valor <= 100.0:
                return valor
    return None


def cargar_config():
    try:
        with open(CONFIG_JSON) as f:
            return json.load(f)
    except Exception:
        return {}


def guardar_config(data):
    with open(CONFIG_JSON, 'w') as f:
        json.dump(data, f, indent=4, ensure_ascii=False)


def main():
    print("=" * 64)
    print("CALIBRACION: selector + busqueda + 13 pares")
    print("=" * 64)
    print("- El flujo pide 2 puntos del boton selector (izq/dch).")
    print("- Luego pide 1 punto para cerrar la lista (clic fuera).")
    print("- Luego pide la zona de busqueda (TL/BR).")
    print("- Luego calibra 13 pares: clic + OCR nombre + OCR pago.")
    print("- Solo se operan pares con pago >= 92%.")
    input("\nPulsa ENTER para comenzar...")

    data = cargar_config()

    print("\n" + "-" * 64)
    print("PASO 1 - Boton selector (dos puntos)")
    print("-" * 64)
    x1, y1 = esperar_enter("Punto IZQ del boton selector (desplegable cerrado)")
    x2, y2 = esperar_enter("Punto DCH del boton selector (desplegable cerrado)")
    data['COORD_ABRIR_LISTA_PARES_IZQ'] = [x1, y1]
    data['COORD_ABRIR_LISTA_PARES_DCH'] = [x2, y2]
    data['COORD_ABRIR_LISTA_PARES'] = [int((x1 + x2) / 2), int((y1 + y2) / 2)]

    print("\n" + "-" * 64)
    print("PASO 2 - Punto para cerrar lista (clic fuera)")
    print("-" * 64)
    cx, cy = esperar_enter("Punto fuera de la lista para cerrarla")
    data['COORD_CERRAR_LISTA_PARES'] = [cx, cy]

    print("\n" + "-" * 64)
    print("PASO 3 - Zona de busqueda en la lista de pares")
    print("-" * 64)
    bx1, by1 = esperar_enter("Esquina TL del campo de busqueda")
    bx2, by2 = esperar_enter("Esquina BR del campo de busqueda")
    data['ZONA_BUSCAR_PAR_LISTA'] = zona_desde_esquinas(bx1, by1, bx2, by2)

    print("\n" + "-" * 64)
    print("PASO 4 - Calibracion de 13 pares")
    print("-" * 64)
    pares_lista = []
    i = 0
    while i < NUM_PARES:
        print(f"\nPAR {i + 1} / {NUM_PARES}")

        cx1, cy1 = esperar_enter(f"Par {i+1}: punto IZQ del boton completo")
        cx2, cy2 = esperar_enter(f"Par {i+1}: punto DCH del boton completo")
        zona_click = zona_desde_esquinas(cx1, cy1, cx2, cy2)
        coord_centro = [int((cx1 + cx2) / 2), int((cy1 + cy2) / 2)]

        nx1, ny1 = esperar_enter(f"Par {i+1}: TL del NOMBRE")
        nx2, ny2 = esperar_enter(f"Par {i+1}: BR del NOMBRE")
        zona_nombre = zona_desde_esquinas(nx1, ny1, nx2, ny2)

        px1, py1 = esperar_enter(f"Par {i+1}: TL del PAGO (%)")
        px2, py2 = esperar_enter(f"Par {i+1}: BR del PAGO (%)")
        zona_pago = zona_desde_esquinas(px1, py1, px2, py2)

        nombre = ocr_nombre(zona_nombre)
        pago = ocr_pago(zona_pago)
        tipo = 'OTC' if 'OTC' in nombre.upper() else 'NORMAL'
        print(f"    Nombre: [{nombre}]  Tipo: {tipo}")
        print(f"    Pago  : {pago}%")

        ok = input("    Correcto? (s/n): ").strip().lower()
        if ok != 's':
            print("    Repitiendo este par...")
            continue

        pares_lista.append({
            'coord': coord_centro,
            'zona_click': zona_click,
            'zona_ocr': zona_nombre,
            'zona_ocr_pago': zona_pago,
        })
        i += 1

    data['PARES_LISTA'] = pares_lista
    guardar_config(data)

    print("\n" + "=" * 64)
    print(f"Guardado en {CONFIG_JSON}")
    print(f"Pares calibrados: {len(pares_lista)}")
    print(f"Selector: IZQ={data['COORD_ABRIR_LISTA_PARES_IZQ']} DCH={data['COORD_ABRIR_LISTA_PARES_DCH']}")
    print(f"Cerrar lista: {data['COORD_CERRAR_LISTA_PARES']}")
    print(f"Zona busqueda: {data['ZONA_BUSCAR_PAR_LISTA']}")
    print("=" * 64)


if __name__ == '__main__':
    try:
        main()
    except KeyboardInterrupt:
        print("\nCalibracion cancelada.")
        sys.exit(0)
