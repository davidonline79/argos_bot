#!/usr/bin/env python3
"""Entry point limpio para arrancar ArgosBunker."""

import sys

from app.argos_bunker import ArgosBunker
from app.bootstrap import abrir_navegador_debug, esperar_confirmacion_ventana
from config import config as cfg


if __name__ == "__main__":
    try:
        cfg.validar_configuracion()
        abrir_navegador_debug()
        esperar_confirmacion_ventana()
        ArgosBunker().iniciar()
    except KeyboardInterrupt:
        sys.exit()

