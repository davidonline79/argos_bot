#!/usr/bin/env python3
"""Lanzador persistente del navegador de trading para Argos."""

import os
import signal
import sys
import time

ROOT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT_DIR not in sys.path:
    sys.path.insert(0, ROOT_DIR)

from app.bootstrap import (
    cerrar_navegador_debug,
    lanzar_navegador_debug,
    obtener_navegador_debug_activo,
)


_detener = False


def _manejar_senal(_sig, _frame):
    global _detener
    _detener = True


def main() -> int:
    global _detener

    signal.signal(signal.SIGINT, _manejar_senal)
    signal.signal(signal.SIGTERM, _manejar_senal)

    estado_existente = obtener_navegador_debug_activo(silencioso=True)
    if estado_existente:
        print("ℹ️ Ya hay un navegador externo de Argos activo.")
        print(f"   Debugger: {estado_existente.get('debugger_address')}")
        print("   No se abrirá otra instancia.")
        return 0

    helper_pid = os.getpid()
    browser_proc, estado = lanzar_navegador_debug(helper_pid=helper_pid)
    if browser_proc is None or estado is None:
        return 1

    print("✅ Navegador externo de Argos activo.")
    print(f"   Debugger: {estado.get('debugger_address')}")
    print("   Deja este script corriendo mientras uses el bot.")
    print("   Ctrl+C aquí cerrará también el navegador.")

    try:
        while not _detener:
            if browser_proc.poll() is not None:
                print("⚠️ El navegador se cerró. Finalizando script auxiliar.")
                return 1
            time.sleep(1.0)
        return 0
    finally:
        cerrar_navegador_debug(
            browser_pid=browser_proc.pid if browser_proc else None,
            debugger_address=estado.get('debugger_address') if estado else None,
            helper_pid=helper_pid,
        )


if __name__ == "__main__":
    sys.exit(main())