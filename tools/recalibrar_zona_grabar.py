#!/usr/bin/env python3
"""Recalibra solo la zona de grabación (ZONA_GRABAR_TL/BR) en config/config.py.

Uso:
  python tools/recalibrar_zona_grabar.py

Flujo:
  1) Coloca el mouse en esquina superior izquierda de la zona a grabar y pulsa ENTER.
  2) Coloca el mouse en esquina inferior derecha de la zona a grabar y pulsa ENTER.
  3) El script actualiza solo ZONA_GRABAR_TL y ZONA_GRABAR_BR.
"""

from __future__ import annotations

from pathlib import Path
import re

import pyautogui


def capturar_punto(texto: str) -> list[int]:
    print(f"\n{texto}")
    input("Pulsa ENTER para capturar la posicion actual del mouse...")
    x, y = pyautogui.position()
    punto = [int(x), int(y)]
    print(f"Capturado: {punto}")
    return punto


def actualizar_zona_grabar(config_path: Path, tl: list[int], br: list[int]) -> None:
    contenido = config_path.read_text(encoding="utf-8")

    patron_tl = r"^ZONA_GRABAR_TL\s*=\s*\[[^\]]*\]\s*$"
    patron_br = r"^ZONA_GRABAR_BR\s*=\s*\[[^\]]*\]\s*$"

    nuevo_tl = f"ZONA_GRABAR_TL = {tl}"
    nuevo_br = f"ZONA_GRABAR_BR = {br}"

    contenido, n_tl = re.subn(patron_tl, nuevo_tl, contenido, flags=re.MULTILINE)
    contenido, n_br = re.subn(patron_br, nuevo_br, contenido, flags=re.MULTILINE)

    if n_tl != 1 or n_br != 1:
        raise RuntimeError(
            "No se pudieron localizar exactamente las lineas ZONA_GRABAR_TL/ZONA_GRABAR_BR en config/config.py"
        )

    config_path.write_text(contenido, encoding="utf-8")


def main() -> int:
    repo_root = Path(__file__).resolve().parents[1]
    config_path = repo_root / "config" / "config.py"

    if not config_path.exists():
        print(f"No existe el archivo de configuracion: {config_path}")
        return 1

    print("=" * 62)
    print("RECALIBRAR ZONA DE GRABACIÓN")
    print("=" * 62)
    print(f"Archivo objetivo: {config_path}")
    print("Solo se actualizaran ZONA_GRABAR_TL y ZONA_GRABAR_BR")

    tl = capturar_punto("1) Mueve el mouse a la esquina SUPERIOR IZQUIERDA de la zona a grabar")
    br = capturar_punto("2) Mueve el mouse a la esquina INFERIOR DERECHA de la zona a grabar")

    # Normaliza por si el usuario capturo invertido.
    x1, y1 = tl
    x2, y2 = br
    tl_fix = [min(x1, x2), min(y1, y2)]
    br_fix = [max(x1, x2), max(y1, y2)]

    actualizar_zona_grabar(config_path, tl_fix, br_fix)

    width = br_fix[0] - tl_fix[0]
    height = br_fix[1] - tl_fix[1]

    print("\nZona de grabación actualizada correctamente")
    print(f"ZONA_GRABAR_TL = {tl_fix}")
    print(f"ZONA_GRABAR_BR = {br_fix}")
    print(f"Dimensiones: {width}x{height} pixels")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
