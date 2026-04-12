#!/usr/bin/env python3
"""Test manual: detectar color de vela cerrada y vela en formación.

Usa el stream real de precios (BrowserEye) y agrega velas por TIMEFRAME.
Muestra en vivo:
    - Color de la última vela cerrada (anterior).
    - Color de la vela que se está formando (actual).

Cuando cierra una vela, imprime OHLC + colores (WS/OCR).

Ejecutar:
    python3 tests/test_cierre_vela_color.py
"""

import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from config import config as cfg
from perception.browser_eye import BrowserEye
from perception.vision import AssetVerifier
from core.cierres_vela import CierresVela


def main() -> int:
    print("\nTEST CIERRE VELA COLOR")
    print("-" * 60)
    print(f"TIMEFRAME configurado: {getattr(cfg, 'TIMEFRAME', 'M1')}")

    timeframe_seg = {
        "M1": 60,
        "M5": 300,
        "M15": 900,
        "M30": 1800,
        "H1": 3600,
    }.get(getattr(cfg, "TIMEFRAME", "M1"), 60)

    max_cierres_raw = input("¿Cuántos cierres quieres observar? [default 3]: ").strip()
    max_cierres = 3
    if max_cierres_raw:
        try:
            max_cierres = max(1, int(max_cierres_raw))
        except ValueError:
            print("⚠️ valor inválido, usando 3")

    ojo_visual = AssetVerifier()
    ojo = None
    try:
        ojo = BrowserEye()
    except Exception as e:
        print("\n⚠️ BrowserEye no disponible (Selenium/Chrome debug).")
        print(f"   Motivo: {e.__class__.__name__}")
        print("   Continuando en modo OCR-only (sin OHLC/WS).")

        muestras_raw = input("¿Cuántas lecturas OCR en vivo? [default 20]: ").strip()
        intervalo_raw = input("Intervalo entre lecturas en segundos [default 0.7]: ").strip()
        muestras = 20
        intervalo = 0.7
        if muestras_raw:
            try:
                muestras = max(1, int(muestras_raw))
            except ValueError:
                pass
        if intervalo_raw:
            try:
                intervalo = max(0.1, float(intervalo_raw))
            except ValueError:
                pass

        print("\nModo OCR-only: leyendo colores en vivo...\n")
        for i in range(1, muestras + 1):
            color_anterior_ocr = ojo_visual.leer_color_ultima_vela_cerrada()
            color_actual_ocr = ojo_visual.leer_color_vela_actual()
            print(
                f"[{i:03d}/{muestras}] "
                f"anterior={color_anterior_ocr} "
                f"formando={color_actual_ocr}"
            )
            if i < muestras:
                time.sleep(intervalo)

        print("\n✅ Test finalizado (OCR-only).")
        return 0

    velas = CierresVela(timeframe_seg=timeframe_seg, max_cierres=100)

    print("\nEscuchando precios... Ctrl+C para cancelar.\n")

    vistos = 0
    t_ultimo_status = 0.0
    while vistos < max_cierres:
        p = ojo.get_price()
        if p is None:
            time.sleep(0.05)
            continue

        # Estado en vivo (cada ~0.7s): vela anterior cerrada y vela actual en formación
        ahora = time.time()
        if ahora - t_ultimo_status >= 0.7:
            color_anterior_ocr = ojo_visual.leer_color_ultima_vela_cerrada()
            color_actual_ocr = ojo_visual.leer_color_vela_actual()
            print(
                "[LIVE] "
                f"anterior={color_anterior_ocr} "
                f"formando={color_actual_ocr}"
            )
            t_ultimo_status = ahora

        cerrada = velas.registrar(p)
        if cerrada is not None:
            vistos += 1
            o, h, l, c = cerrada
            color_ws = velas.ultimo_cierre_color
            color_anterior_ocr = ojo_visual.leer_color_ultima_vela_cerrada()
            color_actual_ocr = ojo_visual.leer_color_vela_actual()
            color_final = color_anterior_ocr if color_anterior_ocr in ("GREEN", "RED", "NEUTRAL") else color_ws
            fuente = "OCR" if color_anterior_ocr in ("GREEN", "RED", "NEUTRAL") else "WS"
            print(
                f"[{vistos}/{max_cierres}] cierre vela -> "
                f"O={o:.6f} H={h:.6f} L={l:.6f} C={c:.6f} "
                f"ws={color_ws} ocr_anterior={color_anterior_ocr} "
                f"ocr_formando={color_actual_ocr} "
                f"final_anterior={color_final} fuente={fuente}"
            )

        time.sleep(0.01)

    print("\n✅ Test finalizado.")
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except KeyboardInterrupt:
        print("\nCancelado por usuario.")
        raise SystemExit(0)
