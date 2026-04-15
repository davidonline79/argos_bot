#!/usr/bin/env python3
"""Recalibra ZONA_FOCO_DESCANSO en config/config.json.

Uso:
  python tools/recalibrar_zona_foco.py

Flujo:
  1) Coloca el mouse en esquina superior izquierda de la zona de descanso y pulsa ENTER.
  2) Coloca el mouse en esquina inferior derecha de la zona de descanso y pulsa ENTER.
  3) El script actualiza ZONA_FOCO_DESCANSO en config.json.
"""

from __future__ import annotations

import json
from pathlib import Path

import pyautogui


def capturar_punto(texto: str) -> tuple[int, int]:
    print(f"\n{texto}")
    input("Pulsa ENTER para capturar la posicion actual del mouse...")
    x, y = pyautogui.position()
    print(f"Capturado: ({x}, {y})")
    return int(x), int(y)


def main() -> int:
    repo_root = Path(__file__).resolve().parents[1]
    config_path = repo_root / "config" / "config.json"

    if not config_path.exists():
        print(f"No existe el archivo de configuracion: {config_path}")
        return 1

    print("=" * 62)
    print("RECALIBRAR ZONA DE DESCANSO")
    print("=" * 62)
    print(f"Archivo objetivo: {config_path}")

    x1, y1 = capturar_punto("1) Mueve el mouse a la esquina superior izquierda")
    x2, y2 = capturar_punto("2) Mueve el mouse a la esquina inferior derecha")

    left = min(x1, x2)
    top = min(y1, y2)
    width = abs(x2 - x1)
    height = abs(y2 - y1)

    with open(config_path, "r") as f:
        cfg = json.load(f)

    cfg["ZONA_FOCO_DESCANSO"] = {
        "top": top,
        "left": left,
        "width": width,
        "height": height
    }

    with open(config_path, "w") as f:
        json.dump(cfg, f, indent=4, ensure_ascii=False)

    print("\nZona de descanso actualizada correctamente")
    print(f"ZONA_FOCO_DESCANSO: top={top}, left={left}, width={width}, height={height}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
