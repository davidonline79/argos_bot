#!/usr/bin/env python3
"""Calibra zonas del panel de Operaciones para revisión OCR durante descansos.

Guarda en config/config.json:
- ZONA_BOTON_OPERACIONES
- ZONA_ULTIMA_OPERACION
"""

import json
import sys
import pyautogui

CONFIG_JSON = "config/config.json"


def capturar_punto(msg: str):
    print(f"\n📍 {msg}")
    print("   Coloca el ratón y pulsa ENTER...")
    input()
    x, y = pyautogui.position()
    print(f"   ✅ ({x}, {y})")
    return x, y


def construir_zona(p1, p2):
    x1, y1 = p1
    x2, y2 = p2
    left = min(x1, x2)
    top = min(y1, y2)
    width = max(1, abs(x2 - x1))
    height = max(1, abs(y2 - y1))
    return {"top": int(top), "left": int(left), "width": int(width), "height": int(height)}


def main():
    print("=" * 60)
    print("🔧 CALIBRACIÓN PANEL OPERACIONES")
    print("=" * 60)
    print("\n1) Primero calibramos el BOTÓN de Operaciones (zona clic).")
    print("2) Después calibramos la zona OCR de la ÚLTIMA operación.")

    input("\n👉 Pulsa ENTER para comenzar...")

    print("\n--- BOTÓN OPERACIONES ---")
    b1 = capturar_punto("Esquina superior izquierda del botón Operaciones")
    b2 = capturar_punto("Esquina inferior derecha del botón Operaciones")
    zona_boton = construir_zona(b1, b2)

    print("\n--- ÚLTIMA OPERACIÓN (OCR) ---")
    print("Abre manualmente el panel Operaciones antes de capturar esta zona.")
    u1 = capturar_punto("Esquina superior izquierda de la fila más reciente")
    u2 = capturar_punto("Esquina inferior derecha de la fila más reciente")
    zona_ultima = construir_zona(u1, u2)

    with open(CONFIG_JSON, "r", encoding="utf-8") as f:
        cfg = json.load(f)

    cfg["ZONA_BOTON_OPERACIONES"] = zona_boton
    cfg["ZONA_ULTIMA_OPERACION"] = zona_ultima

    with open(CONFIG_JSON, "w", encoding="utf-8") as f:
        json.dump(cfg, f, indent=4)

    print("\n✅ Guardado en config/config.json")
    print(f"   ZONA_BOTON_OPERACIONES: {zona_boton}")
    print(f"   ZONA_ULTIMA_OPERACION:  {zona_ultima}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
