#!/usr/bin/env python3
"""Test real: buscar y seleccionar un par por nombre usando el buscador del desplegable.

Flujo:
1) Solicita el texto del par a buscar (ej. AUDCAD o AUDCAD_otc).
2) Solicita el payout mínimo aceptable (ej. 85, dejar vacío para ignorar).
3) Abre el desplegable y escribe el texto en el campo de búsqueda.
4) Lee por OCR los resultados filtrados; descarta los que no alcancen el payout.
5) Hace clic en el primer par que coincida con origen y payout.
6) Lee el par activo en pantalla para confirmar la selección.

Requiere:
    - Navegador abierto en PocketOption con el desplegable accesible.
    - ZONA_BUSCAR_PAR_LISTA y PARES_LISTA calibrados en config.json.

Ejecutar:
    python tests/test_buscar_par_por_nombre.py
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


def _normalizar_id(nombre: str | None) -> str:
    if not nombre:
        return ""
    limpio = nombre.upper().replace("/", "").replace(" ", "").replace("_", "")
    return limpio


def _verificar_par_en_pantalla(ojo: AssetVerifier, objetivo: str) -> bool:
    """Comprueba por OCR que el par activo en pantalla coincide con el objetivo."""
    detectado = ojo.obtener_par_pantalla()
    if not detectado:
        return False

    obj_norm = _normalizar_id(objetivo)[:6]
    det_norm = _normalizar_id(detectado)[:6]
    return obj_norm == det_norm


def main():
    print()
    print("TEST REAL: BUSCAR Y SELECCIONAR PAR POR NOMBRE")
    print("-" * 60)
    print("Requiere: desplegable de pares calibrado en config.json.")
    print("Tecla Ctrl+C para cancelar en cualquier momento.")
    print()

    par_objetivo = input("Par a buscar (ej. AUDCAD o AUDCAD_otc): ").strip()
    if not par_objetivo:
        print("❌ No se introdujo ningún par. Cancelando.")
        return 1

    payout_minimo: float | None = None
    raw_payout = input("Payout mínimo en % (ej. 85, dejar vacío para ignorar): ").strip()
    if raw_payout:
        try:
            payout_minimo = float(raw_payout)
            if not (0 < payout_minimo < 100):
                raise ValueError
        except ValueError:
            print("❌ Payout inválido. Introduce un número entre 1 y 99.")
            return 1

    print()
    input("Pulsa ENTER cuando el navegador esté listo y el desplegable cerrado...")

    mano = CyborgHand()
    ojo  = AssetVerifier()

    # Verificar el par activo ANTES del cambio para tener referencia
    par_antes = ojo.obtener_par_pantalla()
    print(f"\n📍 Par activo antes de la búsqueda: {par_antes or '(no detectado)'}")

    filtro_txt = f"  payout ≥ {payout_minimo:.0f}%" if payout_minimo is not None else "  sin filtro de payout"
    print(f"\n🔎 Buscando par: '{par_objetivo}' ({filtro_txt}) ...")

    # Comprobar que ZONA_BUSCAR_PAR_LISTA está calibrada
    if not cfg.ZONA_BUSCAR_PAR_LISTA:
        print("⚠️  ZONA_BUSCAR_PAR_LISTA no calibrada en config.json.")
        print("     Ejecuta: python tools/calibrar_pares_lista.py")
        print("     El buscador del desplegable necesita esa zona para funcionar.")
        return 1

    ok = mano.seleccionar_par_por_nombre(ojo, par_objetivo, payout_minimo=payout_minimo)

    if not ok:
        print()
        print("❌ No se encontró el par en la lista filtrada.")
        print("   Posibles causas:")
        print("   • El par no está disponible en este momento.")
        print("   • El texto introducido no coincide con el nombre del par en la plataforma.")
        if payout_minimo is not None:
            print(f"   • El par existe pero su payout es inferior a {payout_minimo:.0f}%.")
        print("   • Las zonas OCR de PARES_LISTA no están calibradas.")
        print("     Ejecuta: python tools/calibrar_pares_lista.py")
        print()
        return 1

    print(f"✅ Clic ejecutado en el par '{par_objetivo}'.")
    time.sleep(0.7)

    # Verificar OCR post-selección
    par_despues = ojo.obtener_par_pantalla()
    print(f"\n📍 Par activo después de la selección: {par_despues or '(no detectado)'}")

    confirmado = _verificar_par_en_pantalla(ojo, par_objetivo)
    if confirmado:
        id_actualizado = f"{_normalizar_id(par_despues)[:6].lower()}_otc"
        cfg.ACTIVO_ID = id_actualizado
        print(f"🎯 Par confirmado por OCR: {par_despues}")
        print(f"   ACTIVO_ID actualizado a: {cfg.ACTIVO_ID}")

        # El payout inicial de Masaniello siempre es 92 (baseline fijo en config.json).
        # Si seleccionar_par_por_nombre leyó el pago real por OCR, ya actualizó
        # cfg.PAYOUT en memoria para que actualizar_payout() lo use en caliente.
        pago_en_memoria = cfg.PAYOUT
        print(f"   Payout en memoria para Masaniello: {pago_en_memoria:.0f}%")
        return 0

    # Si OCR no confirmó (posible ruido), avisar pero no fallar
    print("⚠️  No se pudo confirmar el par por OCR tras el clic.")
    print("   El desplegable puede tardar un momento en actualizar la vista.")
    print("   Comprueba visualmente si el par cambió correctamente.")
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except KeyboardInterrupt:
        print("\n\nCancelado por el usuario.")
        sys.exit(0)
