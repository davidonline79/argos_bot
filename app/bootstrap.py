"""Bootstrap para gestionar el navegador externo de Argos."""

import json
import os
import random
import signal
import socket
import subprocess
import time
from pathlib import Path


POCKETOPTION_URL = "https://pocketoption.com/es/cabinet/demo-quick-high-low/"
ROOT_DIR = Path(__file__).resolve().parent.parent
LOGS_DIR = ROOT_DIR / "logs"
STATE_FILE = LOGS_DIR / "browser_launcher_state.json"
CONFIG_JSON = ROOT_DIR / "config" / "config.json"
SCRIPT_REL_PATH = Path("scripts") / "abrir_navegador_debug.py"


def _asegurar_logs_dir() -> None:
    """Asegura que el directorio de logs exista."""
    LOGS_DIR.mkdir(exist_ok=True)


def _persistir_debugger_address(address: str) -> None:
    """Guarda la dirección de debugging activa para reutilizarla en otros procesos."""
    try:
        cfg = {}
        if CONFIG_JSON.exists():
            with open(CONFIG_JSON, "r", encoding="utf-8") as f:
                cfg = json.load(f)
        cfg["ARGOS_DEBUGGER_ADDRESS"] = address
        with open(CONFIG_JSON, "w", encoding="utf-8") as f:
            json.dump(cfg, f, indent=4)
    except Exception as exc:
        print(f"⚠️ No se pudo persistir ARGOS_DEBUGGER_ADDRESS: {exc}")


def _persistir_estado_navegador(estado: dict) -> None:
    """Persiste el estado del navegador en archivo JSON."""
    _asegurar_logs_dir()
    with open(STATE_FILE, "w", encoding="utf-8") as f:
        json.dump(estado, f, indent=2)


def _leer_estado_navegador() -> dict | None:
    """Lee el estado del navegador desde archivo JSON."""
    try:
        with open(STATE_FILE, "r", encoding="utf-8") as f:
            data = json.load(f)
        return data if isinstance(data, dict) else None
    except Exception:
        return None


def _limpiar_estado_navegador(helper_pid: int | None = None) -> None:
    """Limpia el estado del navegador si corresponde al helper_pid especificado."""
    estado = _leer_estado_navegador()
    if helper_pid is not None and estado and int(estado.get("helper_pid", -1)) != int(helper_pid):
        return
    try:
        if STATE_FILE.exists():
            STATE_FILE.unlink()
    except Exception:
        pass


def _proceso_esta_vivo(pid: int | None) -> bool:
    """Verifica si un proceso está vivo por su PID."""
    if not pid or int(pid) <= 0:
        return False
    try:
        os.kill(int(pid), 0)
        return True
    except OSError:
        return False


def _debugger_address_activo(address: str, timeout: float = 0.35) -> bool:
    """Verifica si una dirección de debugger está activa y responde."""
    if not address or ":" not in address:
        return False
    host, port_txt = address.rsplit(":", 1)
    try:
        port = int(port_txt)
    except ValueError:
        return False

    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
        sock.settimeout(timeout)
        try:
            sock.connect((host, port))
            return True
        except OSError:
            return False


def _get_free_ephemeral_port() -> int:
    """Obtiene un puerto libre aleatorio en el rango 49152-65535."""
    while True:
        port = random.randint(49152, 65535)
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
            try:
                s.bind(("127.0.0.1", port))
                return port
            except OSError:
                continue


def obtener_navegador_debug_activo(silencioso: bool = False) -> dict | None:
    """Retorna estado del navegador auxiliar si el script lanzador sigue vivo."""
    estado = _leer_estado_navegador()
    if not estado:
        if not silencioso:
            print("❌ No hay registro de navegador externo activo.")
        return None

    helper_pid = int(estado.get("helper_pid", 0) or 0)
    debugger_address = str(estado.get("debugger_address", "")).strip()

    if not _proceso_esta_vivo(helper_pid):
        if not silencioso:
            print("❌ El script auxiliar del navegador no está en ejecución.")
        return None

    if not _debugger_address_activo(debugger_address):
        if not silencioso:
            print(f"❌ El navegador remoto no responde en {debugger_address}.")
        return None

    os.environ["ARGOS_DEBUGGER_ADDRESS"] = debugger_address
    _persistir_debugger_address(debugger_address)
    return estado


def asegurar_navegador_debug_activo() -> dict | None:
    """Impide arrancar el bot si el script auxiliar del navegador no está activo."""
    estado = obtener_navegador_debug_activo(silencioso=False)
    if estado is not None:
        return estado

    print("📌 Arranca primero el navegador externo y déjalo corriendo:")
    print(f"   python3 {SCRIPT_REL_PATH}")
    return None


def lanzar_navegador_debug(helper_pid: int | None = None) -> tuple[subprocess.Popen | None, dict | None]:
    """Lanza Chromium y registra el estado del script auxiliar."""
    port = _get_free_ephemeral_port()
    debugger_address = f"127.0.0.1:{port}"

    cmd = [
        "chromium",
        f"--remote-debugging-port={port}",
        "--remote-allow-origins=*",
        "--start-fullscreen",
        POCKETOPTION_URL,
    ]

    try:
        proc = subprocess.Popen(
            cmd,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            start_new_session=True,
        )
    except Exception as exc:
        print(f"⚠️ No se pudo abrir Chromium automáticamente: {exc}")
        return None, None

    limite = time.time() + 12.0
    while time.time() < limite:
        if proc.poll() is not None:
            print("⚠️ Chromium se cerró antes de habilitar el puerto remoto.")
            return None, None
        if _debugger_address_activo(debugger_address, timeout=0.2):
            estado = {
                "helper_pid": int(helper_pid or os.getpid()),
                "browser_pid": int(proc.pid),
                "debugger_address": debugger_address,
                "url": POCKETOPTION_URL,
                "started_at": time.time(),
            }
            os.environ["ARGOS_DEBUGGER_ADDRESS"] = debugger_address
            _persistir_debugger_address(debugger_address)
            _persistir_estado_navegador(estado)
            return proc, estado
        time.sleep(0.25)

    print(f"⚠️ Chromium no abrió a tiempo el puerto remoto {debugger_address}.")
    cerrar_navegador_debug(browser_pid=proc.pid, debugger_address=debugger_address, helper_pid=helper_pid)
    return None, None


def cerrar_navegador_debug(
    browser_pid: int | None = None,
    debugger_address: str | None = None,
    helper_pid: int | None = None,
) -> None:
    """Cierra Chromium y limpia el estado del lanzador auxiliar."""
    try:
        if browser_pid and _proceso_esta_vivo(browser_pid):
            try:
                os.killpg(int(browser_pid), signal.SIGTERM)
            except Exception:
                os.kill(int(browser_pid), signal.SIGTERM)

        if debugger_address and ":" in debugger_address:
            puerto = debugger_address.rsplit(":", 1)[-1]
            subprocess.run(
                ["pkill", "-f", "--", f"--remote-debugging-port={puerto}"],
                check=False,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
            )
    except Exception as exc:
        print(f"⚠️ No se pudo cerrar Chromium automáticamente: {exc}")
    finally:
        _limpiar_estado_navegador(helper_pid=helper_pid)