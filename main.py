#!/usr/bin/env python3
"""Entry point limpio para arrancar ArgosBunker."""

import sys

from app.argos_bunker import ArgosBunker
from app.bootstrap import abrir_navegador_debug, cerrar_navegador_debug
from config import config as cfg


if __name__ == "__main__":
    try:
        cfg.validar_configuracion()
        abrir_navegador_debug()
        ArgosBunker().iniciar()
    except KeyboardInterrupt:
        pass
    finally:
        cerrar_navegador_debug()
    sys.exit()

