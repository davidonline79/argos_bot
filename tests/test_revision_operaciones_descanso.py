#!/usr/bin/env python3
"""Test manual del flujo de revisión de operaciones durante descanso.

Flujo probado por ciclo:
1) Click en botón Operaciones (abrir panel)
2) OCR de la última operación
3) Click en botón Operaciones (cerrar panel)

Mide tasa de éxito de apertura, lectura OCR y cierre.

Ejecutar:
    python3 tests/test_revision_operaciones_descanso.py
"""

import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from action.interaction import CyborgHand
from perception.vision import AssetVerifier
from config import config as cfg


def _zonas_configuradas() -> bool:
    return bool(getattr(cfg, "ZONA_BOTON_OPERACIONES", None)) and bool(getattr(cfg, "ZONA_ULTIMA_OPERACION", None))


def main() -> int:
    print("\nTEST REVISION OPERACIONES (DESCANSO)")
    print("-" * 60)

    if not _zonas_configuradas():
        print("❌ Faltan zonas en config.json:")
        print("   - ZONA_BOTON_OPERACIONES")
        print("   - ZONA_ULTIMA_OPERACION")
        print("   Ejecuta: python3 tools/calibrar_panel_operaciones.py")
        return 1

    ciclos_raw = input("Número de ciclos abrir/leer/cerrar [default 10]: ").strip()
    pausa_raw = input("Pausa entre ciclos en segundos [default 1.0]: ").strip()

    ciclos = 10
    pausa = 1.0

    if ciclos_raw:
        try:
            ciclos = max(1, int(ciclos_raw))
        except ValueError:
            print("⚠️ Ciclos inválido, usando 10")

    if pausa_raw:
        try:
            pausa = max(0.1, float(pausa_raw))
        except ValueError:
            print("⚠️ Pausa inválida, usando 1.0")

    mano = CyborgHand()
    ojo = AssetVerifier()

    print("\nColoca la plataforma visible en pantalla.")
    input("Pulsa ENTER para iniciar el test... ")

    ok_abrir = 0
    ok_ocr = 0
    ok_cerrar = 0
    conteo_estado = {"W": 0, "L": 0, "E": 0, "?": 0}

    for i in range(1, ciclos + 1):
        print(f"\n[{i}/{ciclos}] Revisando panel de operaciones...")

        # 1) Abrir
        abierto = mano.toggle_panel_operaciones()
        if abierto:
            ok_abrir += 1
        else:
            print("   ⚠️ No se pudo abrir panel")
            time.sleep(pausa)
            continue

        time.sleep(0.5)

        # 2) Leer OCR
        info = ojo.leer_ultima_operacion_historial()
        if info:
            ok_ocr += 1
            estado = info.get("estado_estimado")
            estado = estado if estado in ("W", "L", "E") else "?"
            conteo_estado[estado] += 1
            texto = (info.get("texto") or "").replace("\n", " | ")
            print(f"   OCR OK | RESULTADO={estado} | {texto}")
        else:
            conteo_estado["?"] += 1
            print("   ⚠️ OCR sin lectura válida")

        time.sleep(0.3)

        # 3) Cerrar
        cerrado = mano.toggle_panel_operaciones()
        if cerrado:
            ok_cerrar += 1
        else:
            print("   ⚠️ No se pudo cerrar panel")

        time.sleep(pausa)

    print("\nRESUMEN")
    print("-" * 60)
    print(f"Ciclos totales: {ciclos}")
    print(f"Aperturas OK:   {ok_abrir}/{ciclos}")
    print(f"Lecturas OCR:   {ok_ocr}/{ciclos}")
    print(f"Cierres OK:     {ok_cerrar}/{ciclos}")
    print(f"W: {conteo_estado['W']} | L: {conteo_estado['L']} | E: {conteo_estado['E']} | ?: {conteo_estado['?']}")

    ratio = (ok_ocr / ciclos) * 100.0 if ciclos > 0 else 0.0
    print(f"Tasa OCR válida: {ratio:.1f}%")

    if ok_abrir == ciclos and ok_cerrar == ciclos and ok_ocr >= max(1, int(ciclos * 0.7)):
        print("\n✅ Flujo robusto para usar durante descansos.")
        return 0

    print("\n⚠️ Flujo con fallos; recalibra zonas o aumenta pausa entre ciclos.")
    return 1


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except KeyboardInterrupt:
        print("\nCancelado por usuario.")
        raise SystemExit(0)
