"""Preparación del entorno operativo para ArgosBunker.

Ejecuta antes de conectar al mercado:
1. Mata ollama + llama → libera VRAM de la RTX 3050.
2. Drop caches del kernel → libera RAM de Page Cache.
3. Gestión térmica → espera si GPU > 75°C, continúa cuando baje de 65°C.
4. Nice priority → asegura latencia estable del bucle de 0.5s.
"""

import os
import subprocess
import time


# ---------------------------------------------------------------------------
# 1. VRAM — Matar ollama y cualquier proceso llama*
# ---------------------------------------------------------------------------

def _matar_procesos_ia() -> None:
    """Detiene ollama (servicio y proceso) y cualquier binario llama* activo."""
    print("🔴 Liberando VRAM — deteniendo procesos IA (ollama / llama)...")

    # Intentar parar ollama como servicio systemd (sin sudo para no bloquear)
    subprocess.run(
        ["systemctl", "--user", "stop", "ollama"],
        check=False,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )

    # pkill por nombre — cubre ollama serve, llama.cpp, llama-server, etc.
    for patron in ["ollama", "llama"]:
        result = subprocess.run(
            ["pkill", "-9", "-f", patron],
            check=False,
            capture_output=True,
        )
        n = result.returncode  # 0 = al menos un proceso matado; 1 = ninguno
        estado = "eliminado" if n == 0 else "no estaba corriendo"
        print(f"   [{patron}] {estado}")

    # Pequeña pausa para que el driver libere la VRAM en el contexto CUDA
    time.sleep(1.5)
    print("✅ VRAM liberada.")


# ---------------------------------------------------------------------------
# 2. RAM — Drop caches del kernel
# ---------------------------------------------------------------------------

def _limpiar_ram() -> None:
    """Libera Page Cache, dentries e inodes del kernel."""
    print("🧹 Liberando RAM — drop_caches nivel 3...")
    try:
        subprocess.run(
            ["sudo", "bash", "-c", "sync; echo 3 > /proc/sys/vm/drop_caches"],
            check=True,
            timeout=10,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
        print("✅ RAM liberada (drop_caches=3).")
    except subprocess.CalledProcessError as e:
        print(f"⚠️  drop_caches falló (código {e.returncode}). ¿Está sudo sin contraseña?")
    except subprocess.TimeoutExpired:
        print("⚠️  drop_caches tardó más de 10s. Continuando de todos modos.")
    except Exception as e:
        print(f"⚠️  drop_caches error inesperado: {e}")


# ---------------------------------------------------------------------------
# 3. GESTIÓN TÉRMICA — Temperatura GPU RTX 3050
# ---------------------------------------------------------------------------

_TEMP_PAUSA  = 75   # °C — pausa si la GPU supera este límite
_TEMP_RESUME = 65   # °C — reanuda cuando baje de este límite
_POLL_SEG    = 10   # segundos entre lecturas de temperatura


def _leer_temp_gpu() -> int | None:
    """Devuelve temperatura actual de la GPU en °C, o None si nvidia-smi falla."""
    try:
        out = subprocess.check_output(
            [
                "nvidia-smi",
                "--query-gpu=temperature.gpu",
                "--format=csv,noheader,nounits",
            ],
            timeout=5,
            stderr=subprocess.DEVNULL,
        ).decode().strip()
        return int(out.splitlines()[0])
    except Exception:
        return None


def _gestionar_temperatura_gpu() -> None:
    """Si GPU > _TEMP_PAUSA°C, bloquea hasta que baje de _TEMP_RESUME°C."""
    temp = _leer_temp_gpu()
    if temp is None:
        print("⚠️  nvidia-smi no disponible. Saltando control térmico.")
        return

    print(f"🌡️  GPU RTX 3050: {temp}°C", end="")

    if temp < _TEMP_PAUSA:
        print(f" — OK (umbral={_TEMP_PAUSA}°C).")
        return

    print(f" — ¡ALTA! Pausando hasta {_TEMP_RESUME}°C...")
    while True:
        time.sleep(_POLL_SEG)
        temp = _leer_temp_gpu() or _TEMP_PAUSA + 1
        print(f"   🌡️  GPU: {temp}°C", end="")
        if temp < _TEMP_RESUME:
            print(f" — temperatura OK. Continuando.")
            break
        print(f" — esperando...")


# ---------------------------------------------------------------------------
# 4. NICE PRIORITY — bucle de trading a alta prioridad de CPU
# ---------------------------------------------------------------------------

_NICE_OBJETIVO = -10   # -20 máximo (root), -10 requiere sudo o CAP_SYS_NICE


def _ajustar_prioridad_proceso() -> None:
    """Reduce el nice del proceso actual para mejorar latencia del bucle WS."""
    pid = os.getpid()
    actual = os.nice(0)   # lectura sin cambio
    print(f"⚙️  Ajustando prioridad PID {pid}: nice actual={actual} → objetivo={_NICE_OBJETIVO}")
    try:
        os.nice(_NICE_OBJETIVO - actual)   # delta relativo al nice actual
        nuevo = os.nice(0)
        print(f"✅ Prioridad ajustada: nice={nuevo}")
    except PermissionError:
        # Intentar con sudo renice como fallback
        try:
            subprocess.run(
                ["sudo", "renice", str(_NICE_OBJETIVO), "-p", str(pid)],
                check=True,
                timeout=5,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
            )
            print(f"✅ Prioridad ajustada (sudo renice): nice={_NICE_OBJETIVO}")
        except Exception as e:
            print(f"⚠️  No se pudo ajustar prioridad: {e}. Continuando con nice={actual}.")
    except Exception as e:
        print(f"⚠️  Error inesperado ajustando nice: {e}")


# ---------------------------------------------------------------------------
# PUNTO DE ENTRADA PRINCIPAL
# ---------------------------------------------------------------------------

def preparar_entorno_operativo() -> None:
    """Prepara hardware y sistema antes de conectar al mercado.

    Orden de ejecución:
        1. Matar ollama/llama → libera VRAM RTX 3050.
        2. Drop caches kernel → libera RAM (Page Cache).
        3. Control térmico GPU → pausa si T > 75°C.
        4. Prioridad CPU (nice) → estabiliza bucle de 0.5s.
    """
    separador = "─" * 52
    print(f"\n{separador}")
    print("  🚀  PREPARANDO ENTORNO OPERATIVO ARGOS ")
    print(f"{separador}")

    _matar_procesos_ia()
    print()
    _limpiar_ram()
    print()
    _gestionar_temperatura_gpu()
    print()
    _ajustar_prioridad_proceso()

    print(f"{separador}")
    print("  ✅  ENTORNO LISTO — conectando al mercado\n")
