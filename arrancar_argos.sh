#!/usr/bin/env bash

set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
VENV_PY="$ROOT_DIR/.venv/bin/python"
FALLBACK_PY="$ROOT_DIR/env/bin/python"

has_python_module() {
  local python_bin="$1"
  local module_name="$2"

  [[ -x "$python_bin" ]] || return 1

  "$python_bin" - <<PY >/dev/null 2>&1
import importlib.util
raise SystemExit(0 if importlib.util.find_spec("$module_name") is not None else 1)
PY
}

pick_python_bin() {
  if [[ -x "$VENV_PY" ]]; then
    printf '%s\n' "$VENV_PY"
    return 0
  fi
  if [[ -x "$FALLBACK_PY" ]]; then
    printf '%s\n' "$FALLBACK_PY"
    return 0
  fi
  printf '%s\n' "python3"
}

pick_bot_python_bin() {
  if has_python_module "$VENV_PY" selenium; then
    printf '%s\n' "$VENV_PY"
    return 0
  fi
  if has_python_module "$FALLBACK_PY" selenium; then
    printf '%s\n' "$FALLBACK_PY"
    return 0
  fi
  if command -v python3 >/dev/null 2>&1 && python3 - <<'PY' >/dev/null 2>&1
import importlib.util
raise SystemExit(0 if importlib.util.find_spec('selenium') is not None else 1)
PY
  then
    printf '%s\n' "python3"
    return 0
  fi
  return 1
}

PYTHON_BIN="$(pick_python_bin)"
BOT_PYTHON_BIN=""

BROWSER_SCRIPT="$ROOT_DIR/scripts/abrir_navegador_debug.py"
CONSOLE_SCRIPT="$ROOT_DIR/scripts/consola_argos.py"
BOT_SCRIPT="$ROOT_DIR/main.py"

console_status() {
  pgrep -f "python.*consola_argos\.py" >/dev/null 2>&1
}

bot_status() {
  pgrep -f "python.*main\.py" >/dev/null 2>&1
}

print_usage() {
  cat <<'EOF'
Uso:
  ./arrancar_argos.sh navegador
  ./arrancar_argos.sh cerrar-navegador
  ./arrancar_argos.sh consola
  ./arrancar_argos.sh bot
  ./arrancar_argos.sh todo
  ./arrancar_argos.sh estado
  ./arrancar_argos.sh ayuda

Sin argumentos, muestra un menu interactivo.
EOF
}

browser_status() {
  cd "$ROOT_DIR"
  "$PYTHON_BIN" - <<'PY'
from app.bootstrap import obtener_navegador_debug_activo

estado = obtener_navegador_debug_activo(silencioso=True)
if not estado:
    raise SystemExit(1)

print(f"ACTIVO {estado.get('debugger_address', '')}")
PY
}

show_status() {
  if salida="$(browser_status 2>/dev/null)"; then
    printf 'Navegador externo: %s\n' "$salida"
  else
    printf 'Navegador externo: INACTIVO\n'
  fi
}

start_browser() {
  if salida="$(browser_status 2>/dev/null)"; then
    printf 'El navegador externo ya esta activo: %s\n' "$salida"
    return 0
  fi

  printf 'Arrancando navegador externo...\n'
  cd "$ROOT_DIR"
  nohup "$PYTHON_BIN" "$BROWSER_SCRIPT" > "$ROOT_DIR/logs/browser_launcher.out" 2>&1 &

  for _ in $(seq 1 30); do
    if salida="$(browser_status 2>/dev/null)"; then
      printf 'Navegador externo listo: %s\n' "$salida"
      return 0
    fi
    sleep 1
  done

  printf 'No se pudo confirmar el navegador externo. Revisa logs/browser_launcher.out\n' >&2
  return 1
}

stop_browser() {
  if ! salida="$(browser_status 2>/dev/null)"; then
    printf 'El navegador externo ya esta parado.\n'
    return 0
  fi

  printf 'Cerrando navegador externo (%s)...\n' "$salida"
  cd "$ROOT_DIR"
  "$PYTHON_BIN" - <<'PY'
from app.bootstrap import obtener_navegador_debug_activo, cerrar_navegador_debug

estado = obtener_navegador_debug_activo(silencioso=True)
if not estado:
    raise SystemExit(0)

cerrar_navegador_debug(
    browser_pid=estado.get('browser_pid'),
    debugger_address=estado.get('debugger_address'),
    helper_pid=estado.get('helper_pid'),
)
PY
}

start_bot() {
  if bot_status; then
    printf 'El bot ya esta activo. No se lanzara otra instancia.\n'
    return 0
  fi

  if ! BOT_PYTHON_BIN="$(pick_bot_python_bin)"; then
    printf 'No encuentro un Python con selenium instalado para arrancar el bot.\n' >&2
    printf 'Instalalo en .venv o en env, o ajusta arrancar_argos.sh.\n' >&2
    return 1
  fi

  if pgrep -f "$CONSOLE_SCRIPT" >/dev/null 2>&1; then
    export ARGOS_USE_CONTROL_CONSOLE=1
    printf 'Modo consola activo: el bot arrancara con configuracion por defecto y control externo.\n'
  else
    unset ARGOS_USE_CONTROL_CONSOLE || true
  fi

  cd "$ROOT_DIR"
  exec "$BOT_PYTHON_BIN" "$BOT_SCRIPT"
}

start_console() {
  if console_status; then
    printf 'La consola de control ya esta abierta.\n'
    return 0
  fi

  printf 'Abriendo consola de control...\n'
  cd "$ROOT_DIR"
  nohup "$PYTHON_BIN" "$CONSOLE_SCRIPT" > "$ROOT_DIR/logs/control_console.out" 2>&1 &
}

start_all() {
  start_browser
  start_console
  start_bot
}

interactive_menu() {
  printf '\nQue quieres arrancar?\n'
  printf '  1. Navegador\n'
  printf '  2. Cerrar navegador\n'
  printf '  3. Consola\n'
  printf '  4. Bot\n'
  printf '  5. Todo\n'
  printf '  6. Estado\n'
  printf '  7. Salir\n\n'
  read -r -p 'Opcion: ' opcion

  case "$opcion" in
    1) start_browser ;;
    2) stop_browser ;;
    3) start_console ;;
    4) start_bot ;;
    5) start_all ;;
    6) show_status ;;
    7) exit 0 ;;
    *)
      printf 'Opcion invalida.\n' >&2
      exit 1
      ;;
  esac
}

case "${1:-}" in
  "") interactive_menu ;;
  navegador) start_browser ;;
  cerrar-navegador) stop_browser ;;
  consola) start_console ;;
  bot) start_bot ;;
  todo) start_all ;;
  estado) show_status ;;
  ayuda|-h|--help) print_usage ;;
  *)
    print_usage >&2
    exit 1
    ;;
esac