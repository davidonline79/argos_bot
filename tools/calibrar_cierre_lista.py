#!/usr/bin/env python3
"""Calibra zona para cerrar el desplegable de pares (clic aleatorio)."""

import json
from pathlib import Path

import pyautogui


def zona_desde_esquinas(x1, y1, x2, y2):
    return {
        "top": min(y1, y2),
        "left": min(x1, x2),
        "width": max(abs(x2 - x1), 1),
        "height": max(abs(y2 - y1), 1),
    }


def main():
    cfg_path = Path("config/config.json")
    with cfg_path.open() as f:
        data = json.load(f)

    print("=" * 60)
    print("CALIBRACION RAPIDA: ZONA_CERRAR_LISTA_PARES")
    print("=" * 60)
    print("1) Abre el desplegable de pares.")
    print("2) Captura la esquina TL de un recuadro seguro FUERA de la lista.")
    print("3) Captura la esquina BR de ese recuadro.")

    input("\nPulsa ENTER para capturar TL...")
    x1, y1 = pyautogui.position()
    print(f"TL: ({x1}, {y1})")

    input("Pulsa ENTER para capturar BR...")
    x2, y2 = pyautogui.position()
    print(f"BR: ({x2}, {y2})")

    zona = zona_desde_esquinas(x1, y1, x2, y2)
    centro = [int((x1 + x2) / 2), int((y1 + y2) / 2)]

    data["ZONA_CERRAR_LISTA_PARES"] = zona
    data["COORD_CERRAR_LISTA_PARES"] = centro

    with cfg_path.open("w") as f:
        json.dump(data, f, indent=4, ensure_ascii=False)

    print(f"\nGuardado: ZONA_CERRAR_LISTA_PARES = {zona}")
    print(f"Guardado: COORD_CERRAR_LISTA_PARES = {centro}")


if __name__ == "__main__":
    main()
