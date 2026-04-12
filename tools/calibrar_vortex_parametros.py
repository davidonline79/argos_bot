#!/usr/bin/env python3
"""Calibra umbrales iniciales de Vortex con datasets de features.

Uso:
  .venv/bin/python tools/calibrar_vortex_parametros.py
"""

from __future__ import annotations

import csv
import glob
import json
from pathlib import Path


def _percentil(sorted_vals: list[float], q: float) -> float:
    if not sorted_vals:
        return 0.0
    idx = int((q / 100.0) * (len(sorted_vals) - 1))
    idx = max(0, min(len(sorted_vals) - 1, idx))
    return sorted_vals[idx]


def cargar_series_features(pattern: str = "data/dataset_argos_features_*.csv") -> tuple[list[float], list[float]]:
    vola_5 = []
    velocidad = []

    for fp in glob.glob(pattern):
        with open(fp, newline="", encoding="utf-8") as f:
            reader = csv.DictReader(f)
            for row in reader:
                try:
                    v5 = abs(float(row.get("vola_5", "") or 0.0))
                    vel = abs(float(row.get("velocidad", "") or 0.0))
                except ValueError:
                    continue
                if v5 > 0:
                    vola_5.append(v5)
                if vel > 0:
                    velocidad.append(vel)

    vola_5.sort()
    velocidad.sort()
    return vola_5, velocidad


def recomendar_parametros(vola_5: list[float], velocidad: list[float]) -> dict:
    if not vola_5:
        return {
            "VORTEX_MIN_MOVE_5S": 0.00022,
            "VORTEX_SPIKE_RATIO_MAX": 3.0,
        }

    # Regla robusta: usar p35 de vola_5 como umbral anti-consolidación.
    min_move_5s = _percentil(vola_5, 35)

    # Para spike ratio, mantenemos baseline 3.0 para OTC y solo subimos si hay
    # mucha asimetría entre p95 y p50 en velocidad.
    spike_ratio = 3.0
    if velocidad:
        p50 = _percentil(velocidad, 50)
        p95 = _percentil(velocidad, 95)
        if p50 > 0 and (p95 / p50) > 12:
            spike_ratio = 3.2

    return {
        "VORTEX_MIN_MOVE_5S": round(min_move_5s, 8),
        "VORTEX_SPIKE_RATIO_MAX": round(spike_ratio, 2),
    }


def main() -> None:
    root = Path(__file__).resolve().parents[1]
    vola_5, velocidad = cargar_series_features(str(root / "data" / "dataset_argos_features_*.csv"))
    rec = recomendar_parametros(vola_5, velocidad)

    print("== Calibración Vortex ==")
    print(f"muestras_vola_5: {len(vola_5)}")
    print(f"muestras_velocidad: {len(velocidad)}")

    if vola_5:
        print(f"vola_5 p35: {_percentil(vola_5, 35):.8f}")
        print(f"vola_5 p50: {_percentil(vola_5, 50):.8f}")
        print(f"vola_5 p75: {_percentil(vola_5, 75):.8f}")

    if velocidad:
        print(f"velocidad p50: {_percentil(velocidad, 50):.8f}")
        print(f"velocidad p95: {_percentil(velocidad, 95):.8f}")

    print("\nRecomendación config.json:")
    print(json.dumps({
        "VORTEX_MIN_MOVE_5S": rec["VORTEX_MIN_MOVE_5S"],
        "VORTEX_SPIKE_RATIO_MAX": rec["VORTEX_SPIKE_RATIO_MAX"],
        "VORTEX_PARAMS_POR_PAR": {
            "AUDCAD_OTC": {
                "min_move_5s": rec["VORTEX_MIN_MOVE_5S"],
                "spike_ratio_max": rec["VORTEX_SPIKE_RATIO_MAX"],
            },
            "CADJPY_OTC": {
                "min_move_5s": rec["VORTEX_MIN_MOVE_5S"],
                "spike_ratio_max": rec["VORTEX_SPIKE_RATIO_MAX"],
            },
        },
    }, indent=2))


if __name__ == "__main__":
    main()
