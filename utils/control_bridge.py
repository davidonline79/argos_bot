"""Puente ligero entre el bot y una consola externa mediante JSON."""

from __future__ import annotations

import json
import os
import tempfile
import time


ROOT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LOGS_DIR = os.path.join(ROOT_DIR, "logs")
STATE_FILE = os.path.join(LOGS_DIR, "control_console_state.json")
COMMAND_FILE = os.path.join(LOGS_DIR, "control_console_command.json")


def _asegurar_logs_dir() -> None:
    os.makedirs(LOGS_DIR, exist_ok=True)


def _atomic_json_write(path: str, payload: dict) -> None:
    _asegurar_logs_dir()
    fd, temp_path = tempfile.mkstemp(prefix="argos_ctrl_", suffix=".json", dir=LOGS_DIR)
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as tmp:
            json.dump(payload, tmp, ensure_ascii=True, indent=2)
        os.replace(temp_path, path)
    finally:
        if os.path.exists(temp_path):
            try:
                os.remove(temp_path)
            except OSError:
                pass


def leer_json(path: str) -> dict | None:
    try:
        with open(path, "r", encoding="utf-8") as f:
            data = json.load(f)
        return data if isinstance(data, dict) else None
    except Exception:
        return None


class ControlBridge:
    def __init__(self, min_publish_interval: float = 0.33):
        self.min_publish_interval = max(0.05, float(min_publish_interval))
        self._ultimo_publish_ts = 0.0
        _asegurar_logs_dir()

    def publish_state(self, payload: dict, force: bool = False) -> None:
        ahora = time.time()
        if not force and (ahora - self._ultimo_publish_ts) < self.min_publish_interval:
            return
        self._ultimo_publish_ts = ahora
        data = dict(payload or {})
        data["updated_at"] = ahora
        _atomic_json_write(STATE_FILE, data)

    def read_command(self) -> dict | None:
        comando = leer_json(COMMAND_FILE)
        if not comando:
            return None
        try:
            os.remove(COMMAND_FILE)
        except OSError:
            pass
        return comando


def read_state() -> dict | None:
    return leer_json(STATE_FILE)


def send_command(command_type: str, data: dict | None = None) -> None:
    payload = {
        "id": time.time_ns(),
        "type": str(command_type or "").strip().lower(),
        "data": data or {},
        "created_at": time.time(),
    }
    _atomic_json_write(COMMAND_FILE, payload)