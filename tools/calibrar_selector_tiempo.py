#!/usr/bin/env python3
"""Calibra selector de tiempo (9 recuadros) y zonas auxiliares."""

import json
from pathlib import Path

import pyautogui


CONFIG_JSON = Path("config/config.json")
LABELS_DEFAULT = ["S3", "S15", "S30", "M1", "M3", "M5", "M30", "H1", "H4"]


def esperar_enter(msg):
    print(f"\n>>> {msg}")
    print("    Posiciona el raton y pulsa ENTER...")
    input()
    x, y = pyautogui.position()
    print(f"    OK ({x}, {y})")
    return x, y


def zona_desde_esquinas(x1, y1, x2, y2):
    return {
        "top": min(y1, y2),
        "left": min(x1, x2),
        "width": max(abs(x2 - x1), 1),
        "height": max(abs(y2 - y1), 1),
    }


def capturar_zona(nombre):
    x1, y1 = esperar_enter(f"{nombre}: esquina TL")
    x2, y2 = esperar_enter(f"{nombre}: esquina BR")
    return zona_desde_esquinas(x1, y1, x2, y2)


def main():
    data = {}
    if CONFIG_JSON.exists():
        with CONFIG_JSON.open() as f:
            data = json.load(f)

    print("=" * 64)
    print("CALIBRACION SELECTOR DE TIEMPO")
    print("=" * 64)
    print("1) Captura zona para abrir selector de tiempo")
    print("2) Captura zona donde se lee el tiempo actual")
    print("3) Captura 9 recuadros de tiempo")
    print("4) Captura zona fuera del panel para cerrarlo")
    input("\nPulsa ENTER para comenzar...")

    data["ZONA_ABRIR_SELECTOR_TIEMPO"] = capturar_zona("ZONA_ABRIR_SELECTOR_TIEMPO")
    data["ZONA_TIEMPO_ACTUAL"] = capturar_zona("ZONA_TIEMPO_ACTUAL")

    recuadros = []
    for idx, default_label in enumerate(LABELS_DEFAULT, start=1):
        label = input(f"\nLabel recuadro {idx} [{default_label}]: ").strip().upper() or default_label
        zona = capturar_zona(f"RECUADRO {label}")
        recuadros.append({"label": label, "zona_click": zona})
    data["TIEMPOS_RECUADROS"] = recuadros

    data["ZONA_CERRAR_SELECTOR_TIEMPO"] = capturar_zona("ZONA_CERRAR_SELECTOR_TIEMPO")

    with CONFIG_JSON.open("w") as f:
        json.dump(data, f, indent=4, ensure_ascii=False)

    print("\n✅ Guardado en config/config.json")


if __name__ == "__main__":
    main()
