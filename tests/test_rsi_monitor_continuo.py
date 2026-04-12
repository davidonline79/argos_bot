#!/usr/bin/env python3
"""Monitor continuo de estado RSI por líneas (sin límite de muestras).

Lee la zona RSI en bucle y muestra:
- Estado actual: OVERBOUGHT / OVERSOLD / NEUTRAL / NONE
- Tiempo de lectura por iteración (ms)
- Promedios de latencia en ventana y global

Uso:
    python3 tests/test_rsi_monitor_continuo.py

Opciones por input:
- Intervalo entre lecturas (segundos)
- Tamaño de ventana para estadística local
"""

import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from config import config as cfg
from perception.vision import AssetVerifier


def _fmt_ms(x: float) -> str:
    return f"{x:.2f}ms"


def main() -> int:
    print("\nMONITOR CONTINUO RSI (LINEAS)")
    print("-" * 60)

    zona_rsi = getattr(cfg, "ZONA_RSI", None)
    if not zona_rsi:
        print("❌ ZONA_RSI no está calibrada en config.json")
        print("   Ejecuta: python3 tools/calibrar_zona_rsi.py")
        return 1

    raw_intervalo = input("Intervalo entre lecturas en segundos [default 0.20]: ").strip()
    raw_ventana = input("Ventana estadística (n lecturas) [default 50]: ").strip()

    intervalo = 0.20
    ventana_n = 50

    if raw_intervalo:
        try:
            intervalo = max(0.01, float(raw_intervalo))
        except ValueError:
            print("⚠️ Intervalo inválido, usando 0.20")

    if raw_ventana:
        try:
            ventana_n = max(5, int(raw_ventana))
        except ValueError:
            print("⚠️ Ventana inválida, usando 50")

    ojo = AssetVerifier()

    print("\nIniciando lectura continua. Ctrl+C para salir.\n")

    total = 0
    total_ms = 0.0
    conteo = {"OVERBOUGHT": 0, "OVERSOLD": 0, "NEUTRAL": 0, "NONE": 0}

    ventana = []
    ultimo_estado = None

    try:
        while True:
            t0 = time.perf_counter()
            estado = ojo.leer_estado_rsi_lineas()
            dt_ms = (time.perf_counter() - t0) * 1000.0

            total += 1
            total_ms += dt_ms

            estado_key = estado if estado in conteo else "NONE"
            conteo[estado_key] += 1

            ventana.append(dt_ms)
            if len(ventana) > ventana_n:
                ventana.pop(0)

            prom_global = total_ms / total
            prom_ventana = sum(ventana) / len(ventana)

            if estado != ultimo_estado:
                print(
                    f"[{total:06d}] estado={estado_key:<10} "
                    f"dt={_fmt_ms(dt_ms):>9} "
                    f"avg_win={_fmt_ms(prom_ventana):>9} "
                    f"avg_all={_fmt_ms(prom_global):>9}"
                )
                ultimo_estado = estado
            elif total % 25 == 0:
                print(
                    f"[{total:06d}] estado={estado_key:<10} "
                    f"dt={_fmt_ms(dt_ms):>9} "
                    f"avg_win={_fmt_ms(prom_ventana):>9} "
                    f"avg_all={_fmt_ms(prom_global):>9}"
                )

            time.sleep(intervalo)
    except KeyboardInterrupt:
        pass

    print("\nRESUMEN FINAL")
    print("-" * 60)
    print(f"Lecturas: {total}")
    if total > 0:
        print(f"Latencia media lectura: {_fmt_ms(total_ms / total)}")
    print(f"OVERBOUGHT: {conteo['OVERBOUGHT']}")
    print(f"OVERSOLD:   {conteo['OVERSOLD']}")
    print(f"NEUTRAL:    {conteo['NEUTRAL']}")
    print(f"NONE:       {conteo['NONE']}")

    print("\nEstimación carga del detector sobre 1 hilo:")
    if total > 0:
        coste_lectura = total_ms / total
        uso_cpu_aprox = min(100.0, (coste_lectura / (intervalo * 1000.0)) * 100.0)
        print(f"- Intervalo configurado: {intervalo:.3f}s")
        print(f"- Costo por lectura: {_fmt_ms(coste_lectura)}")
        print(f"- Ocupación teórica del bucle: {uso_cpu_aprox:.1f}%")
        print("  (aprox. del hilo de lectura, no del bot completo)")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
