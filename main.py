#!/usr/bin/env python3
"""Entry point limpio para arrancar ArgosBunker."""

import os
import sys

try:
    import fcntl
except Exception:
    fcntl = None

from app.argos_bunker import ArgosBunker
from app.bootstrap import asegurar_navegador_debug_activo
from config import config as cfg
from utils.entorno import preparar_entorno_operativo


_LOCK_FD = None


def _adquirir_lock_instancia_unica() -> bool:
    """Evita ejecutar más de una instancia del bot a la vez."""
    global _LOCK_FD
    if fcntl is None:
        return True

    root_dir = os.path.dirname(os.path.abspath(__file__))
    lock_dir = os.path.join(root_dir, "logs")
    os.makedirs(lock_dir, exist_ok=True)
    lock_path = os.path.join(lock_dir, "argos_bot.lock")

    fd = open(lock_path, "a+", encoding="utf-8")
    try:
        fcntl.flock(fd.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
    except OSError:
        fd.close()
        print("❌ Ya hay otra instancia del bot en ejecución. Cierra la anterior antes de abrir otra.")
        return False

    fd.seek(0)
    fd.truncate()
    fd.write(str(os.getpid()))
    fd.flush()
    _LOCK_FD = fd
    return True


if __name__ == "__main__":
    if not _adquirir_lock_instancia_unica():
        sys.exit(1)
    try:
        preparar_entorno_operativo()
        cfg.validar_configuracion()
        if asegurar_navegador_debug_activo() is None:
            sys.exit(1)
        ArgosBunker().iniciar()
    except KeyboardInterrupt:
        pass
    sys.exit()

