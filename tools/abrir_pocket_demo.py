#!/usr/bin/env python3
"""Abre PocketOption en modo demo para desarrollo y pruebas manuales.

Uso:
  python tools/abrir_pocket_demo.py

Opciones útiles:
  --url <url>           URL custom (por defecto demo quick high/low)
  --user-data-dir <dir> Perfil de Chromium para mantener sesión

Este script abre Chromium siempre con:
    --remote-debugging-port=9222

Este script mantiene el navegador abierto hasta Ctrl+C.
"""

from __future__ import annotations

import argparse
import os
import signal
import subprocess
import sys
import time


DEFAULT_URL = "https://pocketoption.com/es/cabinet/demo-quick-high-low/"


def construir_comando(args: argparse.Namespace) -> list[str]:
    cmd = [
        "chromium",
        "--remote-debugging-port=9222",
        f"--user-data-dir={args.user_data_dir}",
    ]
    cmd.append(args.url)
    return cmd


def main() -> int:
    parser = argparse.ArgumentParser(description="Abrir PocketOption demo para desarrollo")
    parser.add_argument("--url", default=DEFAULT_URL, help="URL a abrir")
    parser.add_argument(
        "--user-data-dir",
        default="/tmp/argos-dev-profile",
        help="Perfil de Chromium para mantener sesión",
    )
    args = parser.parse_args()

    os.makedirs(args.user_data_dir, exist_ok=True)
    cmd = construir_comando(args)

    print("=" * 64)
    print("POCKET DEMO DEV MODE")
    print("=" * 64)
    print(f"URL: {args.url}")
    print("Remote debugging: 127.0.0.1:9222")
    print(f"Perfil: {args.user_data_dir}")
    print("Comando:")
    print("  " + " ".join(cmd))
    print("\nPulsa Ctrl+C para cerrar.")

    try:
        proc = subprocess.Popen(cmd, start_new_session=True)
    except FileNotFoundError:
        print("❌ No se encontró 'chromium' en PATH.")
        print("   Instala Chromium o ajusta el comando en este script.")
        return 1
    except Exception as exc:
        print(f"❌ Error al abrir Chromium: {exc}")
        return 1

    try:
        while proc.poll() is None:
            time.sleep(0.5)
    except KeyboardInterrupt:
        pass
    finally:
        if proc.poll() is None:
            try:
                os.killpg(proc.pid, signal.SIGTERM)
            except Exception:
                proc.terminate()

    print("✅ Navegador cerrado.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
