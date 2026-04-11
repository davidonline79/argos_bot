"""Bootstrap de arranque: apertura de navegador."""

import os
import signal
import subprocess
import socket
import random

POCKETOPTION_URL = "https://pocketoption.com/es/cabinet/demo-quick-high-low/"
_BROWSER_PROC = None
_DEBUG_PORT = None


def _get_free_ephemeral_port():
    """Obtiene un puerto libre aleatorio en el rango 49152-65535."""
    while True:
        port = random.randint(49152, 65535)
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
            try:
                s.bind(('127.0.0.1', port))
                return port
            except OSError:
                continue


def abrir_navegador_debug():
    """Abre Chromium en modo remote debugging apuntando a PocketOption en un puerto aleatorio."""
    global _BROWSER_PROC, _DEBUG_PORT
    _DEBUG_PORT = _get_free_ephemeral_port()
    
    # Exportar variable de entorno para que BrowserEye lo encuentre
    os.environ["ARGOS_DEBUGGER_ADDRESS"] = f"127.0.0.1:{_DEBUG_PORT}"

    cmd = [
        "chromium",
        f"--remote-debugging-port={_DEBUG_PORT}",
        "--kiosk",
        POCKETOPTION_URL,
    ]

    print(f"🚀 Abriendo navegador de trading en puerto dinámico {_DEBUG_PORT}...")
    print(
        f"   Comando: chromium --remote-debugging-port={_DEBUG_PORT} "
        "--kiosk"
    )
    print(f"   URL: {POCKETOPTION_URL}")
    print(f"✅ Panel de Control: Conexión BrowserEye configurada para 127.0.0.1:{_DEBUG_PORT}")

    try:
        _BROWSER_PROC = subprocess.Popen(
            cmd,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            start_new_session=True,
        )
    except Exception as exc:
        print(f"⚠️ No se pudo abrir Chromium automáticamente: {exc}")
        print("   Ábrelo manualmente con el comando indicado y luego continúa.")


def cerrar_navegador_debug():
    """Cierra Chromium abierto por Argos usando su puerto asignado."""
    global _BROWSER_PROC, _DEBUG_PORT
    try:
        if _BROWSER_PROC is not None and _BROWSER_PROC.poll() is None:
            try:
                os.killpg(_BROWSER_PROC.pid, signal.SIGTERM)
            except Exception:
                _BROWSER_PROC.terminate()
            _BROWSER_PROC = None

        if _DEBUG_PORT:
            subprocess.run(
                ["pkill", "-f", "--", f"--remote-debugging-port={_DEBUG_PORT}"],
                check=False,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
            )
        else:
            # Fallback seguro para limpiar restos si _DEBUG_PORT no se asignó
            subprocess.run(
                ["pkill", "-f", "chromium.*--remote-debugging-port="],
                check=False,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
            )
    except Exception as exc:
        print(f"⚠️ No se pudo cerrar Chromium automáticamente: {exc}")

