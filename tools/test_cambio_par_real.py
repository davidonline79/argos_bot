#!/usr/bin/env python3
"""Test real de cambio de par.

Flujo:
1) Abre lista y cambia al primer par OTC disponible.
2) Pide una posicion manual (1..N).
3) Si ese par no es OTC, NO cambia.
4) Si es OTC, ejecuta el cambio.
"""

import sys
import time
from pathlib import Path

import pyautogui

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from action.interaction import CyborgHand
from perception.vision import AssetVerifier
from config import config as cfg


def _fmt_nombre(par):
    return par.get("nombre") or f"pos{par.get('indice', -1) + 1}"


def _mostrar_lista(pares):
    print("\nLista detectada:")
    for p in pares:
        idx = p["indice"] + 1
        nombre = _fmt_nombre(p)
        tipo = "OTC" if p.get("es_otc") else "NORMAL"
        pago = p.get("pago")
        pago_txt = f"{pago:.0f}%" if isinstance(pago, (int, float)) else "N/A"
        print(f"  {idx:2d}. {nombre:<20} | {tipo:<6} | pago={pago_txt}")


def _capturar_lista(mano, ojo):
    pares = mano.capturar_pares_lista(ojo)
    if not pares:
        print("❌ No se detectaron pares en la lista.")
        return None
    _mostrar_lista(pares)
    return pares


def main():
    print("=" * 64)
    print("TEST REAL: CAMBIO DE PAR CONTROLADO")
    print("=" * 64)
    print("- Paso 1: cambia al primer OTC detectado.")
    print("- Paso 2: pides posicion manual.")
    print("- Regla: si el par en esa posicion NO es OTC, NO se cambia.")
    print()
    input("Pulsa ENTER para comenzar (desplegable cerrado)...")

    mano = CyborgHand()
    ojo = AssetVerifier()

    # 1) Cambio inicial al primer OTC
    pares = _capturar_lista(mano, ojo)
    if not pares:
        return 1

    candidatos_otc = [p for p in pares if p.get("es_otc")]
    if not candidatos_otc:
        print("❌ No hay pares OTC detectados. Cancelando test.")
        pyautogui.press("esc")
        return 1

    primero = candidatos_otc[0]
    print(f"\n🔁 Cambio inicial -> {_fmt_nombre(primero)} (pos {primero['indice'] + 1})")
    mano.click_en_par(primero)
    time.sleep(0.8)
    print("✅ Cambio inicial ejecutado.")

    # 2) Seleccion manual por posicion
    input("\nPulsa ENTER para abrir lista y elegir posicion manual...")
    pares2 = _capturar_lista(mano, ojo)
    if not pares2:
        return 1

    try:
        pos = int(input(f"\nElige posicion 1..{len(pares2)}: ").strip())
    except ValueError:
        print("❌ Posicion invalida.")
        pyautogui.press("esc")
        return 1

    if pos < 1 or pos > len(pares2):
        print("❌ Posicion fuera de rango.")
        pyautogui.press("esc")
        return 1

    elegido = pares2[pos - 1]
    nombre = _fmt_nombre(elegido)
    tipo = "OTC" if elegido.get("es_otc") else "NORMAL"
    print(f"\nSeleccionado: {nombre} | tipo={tipo}")

    if not elegido.get("es_otc"):
        print("⛔ Bloqueado: el par elegido NO es OTC. No se realiza cambio.")
        pyautogui.press("esc")
        return 0

    print("✅ Es OTC. Ejecutando cambio...")
    mano.click_en_par(elegido)
    time.sleep(0.8)

    # Actualizar ACTIVO_ID solo para referencia local del test
    nombre_norm = (elegido.get("nombre") or "").replace("/", "").replace(" ", "").upper()
    if len(nombre_norm) >= 6:
        cfg.ACTIVO_ID = f"{nombre_norm[:6]}_otc"

    print("🎯 Cambio manual OTC ejecutado correctamente.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
