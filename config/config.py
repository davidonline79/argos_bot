import os
import json

_config_json = {}
try:
    with open(os.path.join(os.path.dirname(__file__), 'config.json')) as _f:
        _config_json = json.load(_f)
except Exception:
    pass

# --- CONFIGURACIÓN DE TELEGRAM ---
# Usa variables de entorno para no exponer secretos en el repositorio.
TELEGRAM_TOKEN = os.getenv("TELEGRAM_TOKEN", "")

# TELEGRAM_CHAT_ID: ID del chat/grupo a escuchar (ej: 719364198 para chat directo, -1001234567890 para grupo)
# Puede ser un único valor o una lista separada por comas para múltiples grupos
# Si es "all" o está vacío, escucha de TODOS los chats/grupos donde esté el bot
_telegram_chat_id_env = os.getenv(
    "TELEGRAM_CHAT_ID",
    str(_config_json.get("TELEGRAM_CHAT_ID", "719364198")),
).strip()

if _telegram_chat_id_env.lower() == "all" or not _telegram_chat_id_env:
    TELEGRAM_CHAT_ID = None  # Escucha todos
else:
    # Parse como lista si tiene comas, sino como single value
    if "," in _telegram_chat_id_env:
        TELEGRAM_CHAT_ID = [int(x.strip()) for x in _telegram_chat_id_env.split(",")]
    else:
        TELEGRAM_CHAT_ID = int(_telegram_chat_id_env)

# Alternativa: TELEGRAM_CHAT_IDS (más explícito para múltiples)
# Ej: export TELEGRAM_CHAT_IDS="719364198,-1001234567890,719364199"
_telegram_chat_ids_env = os.getenv("TELEGRAM_CHAT_IDS", "").strip()
if _telegram_chat_ids_env:
    TELEGRAM_CHAT_IDS = [int(x.strip()) for x in _telegram_chat_ids_env.split(",")]
else:
    TELEGRAM_CHAT_IDS = None

# Filtro opcional por nombre de chat/grupo de Telegram.
# Ej: export TELEGRAM_CHAT_NAME="POCKET - Asistente IA OTC"
TELEGRAM_CHAT_NAME = os.getenv(
    "TELEGRAM_CHAT_NAME",
    str(_config_json.get("TELEGRAM_CHAT_NAME", "")),
).strip() or None

# Alternativa múltiple por nombres separados por coma.
# Ej: export TELEGRAM_CHAT_NAMES="Grupo A,Grupo B"
_telegram_chat_names_env = os.getenv(
    "TELEGRAM_CHAT_NAMES",
    str(_config_json.get("TELEGRAM_CHAT_NAMES", "")),
).strip()
if _telegram_chat_names_env:
    TELEGRAM_CHAT_NAMES = [x.strip() for x in _telegram_chat_names_env.split(",") if x.strip()]
else:
    TELEGRAM_CHAT_NAMES = None

# Dirección del puerto de depuración remota de Chromium (persistida por bootstrap).
ARGOS_DEBUGGER_ADDRESS = os.getenv(
    "ARGOS_DEBUGGER_ADDRESS",
    _config_json.get("ARGOS_DEBUGGER_ADDRESS", "127.0.0.1:9222"),
)

# --- GESTIÓN DE RIESGO ---
PAYOUT                 = float(os.getenv("PAYOUT",                 "92"))
MAX_OPERACIONES_SESION = int(os.getenv("MAX_OPERACIONES_SESION", "25"))
STOP_LOSS_SESION_PCT   = float(os.getenv("STOP_LOSS_SESION_PCT",   "20"))
TAKE_PROFIT_SESION_PCT = float(os.getenv("TAKE_PROFIT_SESION_PCT", "15"))
RESULTADO_TIMEOUT_SEG = float(os.getenv("RESULTADO_TIMEOUT_SEG", "20"))
RESULTADO_ESPERA_MINIMA_SEG = float(os.getenv("RESULTADO_ESPERA_MINIMA_SEG", "3"))

# --- GRABACIÓN DE OPERACIONES (VIDEO) ---
GRABAR_OPERACIONES = os.getenv("GRABAR_OPERACIONES", "true").lower() == "true"
GRABAR_ADELANTO_SEG = float(os.getenv("GRABAR_ADELANTO_SEG", "0"))  # inmediato tras disparo (sin espera)
GRABAR_RETRASO_SEG = float(os.getenv("GRABAR_RETRASO_SEG", "6"))    # 3s operación + 3s espera post
CARPETA_VIDEOS = os.getenv("CARPETA_VIDEOS", "logs/videos_operaciones")

# Zona de grabación (calibrable con tools/recalibrar_zona_grabar.py)
# Si está vacía/None, graba toda la pantalla. Si tiene valores, graba solo esa región.
ZONA_GRABAR_TL = [576, 70]
ZONA_GRABAR_BR = [1827, 1059]
# --- MÓDULO DE VETO IA ---
# Umbral mínimo de P(Win) para permitir la operación [0.0 – 1.0]
IA_UMBRAL_VETO = float(os.getenv("IA_UMBRAL_VETO", "0.65"))

# --- ESTRATEGIA ---
ESTRATEGIA = os.getenv("ESTRATEGIA", _config_json.get("ESTRATEGIA", "inercia"))
RSI_OCR_INTERVALO_SEG = float(os.getenv(
    "RSI_OCR_INTERVALO_SEG",
    str(_config_json.get("RSI_OCR_INTERVALO_SEG", 0.20)),
))

# Parámetros Vortex (calibrables por entorno/config).
VORTEX_MIN_MOVE_5S = float(os.getenv(
    "VORTEX_MIN_MOVE_5S",
    str(_config_json.get("VORTEX_MIN_MOVE_5S", 0.00022)),
))
VORTEX_SPIKE_RATIO_MAX = float(os.getenv(
    "VORTEX_SPIKE_RATIO_MAX",
    str(_config_json.get("VORTEX_SPIKE_RATIO_MAX", 3.0)),
))
# Overrides por par normalizado, p.ej:
# {
#   "AUDCAD_OTC": {"min_move_5s": 0.00020, "spike_ratio_max": 3.2},
#   "CADJPY_OTC": {"min_move_5s": 0.00028}
# }
VORTEX_PARAMS_POR_PAR = _config_json.get("VORTEX_PARAMS_POR_PAR", {})
if not isinstance(VORTEX_PARAMS_POR_PAR, dict):
    VORTEX_PARAMS_POR_PAR = {}

# --- SINCRONIZACIÓN DE VELAS ---
TIMEFRAME = os.getenv("TIMEFRAME", _config_json.get("TIMEFRAME", "M1"))  # Ej: M1, S15, 3s, 1m, H1
ZONA_HORARIA = os.getenv("ZONA_HORARIA", _config_json.get("ZONA_HORARIA", "UTC"))

# --- CONFIGURACIÓN DINÁMICA ---
ACTIVO_ID = "AUDCAD_otc"

# Zonas de Clic (Gráfico)
ZONA_SEGURA_TL = [339, 151]
ZONA_SEGURA_BR = [1481, 931]
# Zonas de Lectura (Nombre del Par)
ZONA_PAR_TL = [107, 79]
ZONA_PAR_BR = [238, 122]

# Zona de lectura del saldo (calibrable con tools/calibrar_zona_saldo.py)
ZONA_SALDO = _config_json.get('ZONA_SALDO', None)

# Zona OCR del valor RSI en pantalla (calibrable en config.json)
# Formato: {"top": int, "left": int, "width": int, "height": int}
ZONA_RSI = _config_json.get('ZONA_RSI', None)

# Zona para detectar color de vela en gráfico (GREEN/RED/NEUTRAL) por visión.
# Debe cubrir el cuerpo de la vela más reciente.
ZONA_VELA_COLOR = _config_json.get('ZONA_VELA_COLOR', None)

# Zona para abrir/cerrar panel de "Operaciones" (botón toggle).
ZONA_BOTON_OPERACIONES = _config_json.get('ZONA_BOTON_OPERACIONES', None)
# Zona OCR de la fila de la última operación en el panel abierto.
ZONA_ULTIMA_OPERACION = _config_json.get('ZONA_ULTIMA_OPERACION', None)
# Zona OCR del payout del par seleccionado actualmente (sin abrir lista)
ZONA_PAYOUT_ACTIVO = _config_json.get('ZONA_PAYOUT_ACTIVO', None)
# Probabilidad de revisión humana aleatoria durante descansos [0..1].
PROB_REVISAR_OPERACIONES_DESCANSO = float(os.getenv(
    "PROB_REVISAR_OPERACIONES_DESCANSO",
    str(_config_json.get("PROB_REVISAR_OPERACIONES_DESCANSO", 0.85)),
))
# Frecuencia base (segundos) para revisar panel de operaciones durante descanso.
INTERVALO_REVISION_OPERACIONES_DESCANSO_SEG = int(os.getenv(
    "INTERVALO_REVISION_OPERACIONES_DESCANSO_SEG",
    str(_config_json.get("INTERVALO_REVISION_OPERACIONES_DESCANSO_SEG", 25)),
))
# Número máximo de revisiones por descanso.
MAX_REVISIONES_OPERACIONES_DESCANSO = int(os.getenv(
    "MAX_REVISIONES_OPERACIONES_DESCANSO",
    str(_config_json.get("MAX_REVISIONES_OPERACIONES_DESCANSO", 3)),
))

# --- CAMBIO AUTOMÁTICO DE PAR (cada 2 pérdidas) ---
# Ventana aleatoria (en minutos) para forzar cambio de par por tiempo.
TIEMPO_CAMBIO_PAR_MIN_MIN = int(os.getenv(
    "TIEMPO_CAMBIO_PAR_MIN_MIN",
    str(_config_json.get("TIEMPO_CAMBIO_PAR_MIN_MIN", 10)),
))
TIEMPO_CAMBIO_PAR_MAX_MIN = int(os.getenv(
    "TIEMPO_CAMBIO_PAR_MAX_MIN",
    str(_config_json.get("TIEMPO_CAMBIO_PAR_MAX_MIN", 13)),
))

# Dos puntos del botón que despliega el selector de pares (izquierda y derecha)
# Se usa un clic aleatorio dentro de ese rango para mayor robustez.
_coord_legacy = _config_json.get('COORD_ABRIR_LISTA_PARES', [0, 0])
COORD_ABRIR_LISTA_PARES_IZQ = _config_json.get('COORD_ABRIR_LISTA_PARES_IZQ', _coord_legacy)
COORD_ABRIR_LISTA_PARES_DCH = _config_json.get('COORD_ABRIR_LISTA_PARES_DCH', _coord_legacy)
# Punto fuera de la lista para cerrarla tras seleccionar par
COORD_CERRAR_LISTA_PARES = _config_json.get('COORD_CERRAR_LISTA_PARES', ZONA_SEGURA_TL)
# Zona fuera de la lista para cerrarla con clic aleatorio
_zona_cierre_default = {
    "top": int(COORD_CERRAR_LISTA_PARES[1]),
    "left": int(COORD_CERRAR_LISTA_PARES[0]),
    "width": 1,
    "height": 1,
}
ZONA_CERRAR_LISTA_PARES = _config_json.get('ZONA_CERRAR_LISTA_PARES', _zona_cierre_default)
# Zona de busqueda dentro del desplegable (input/filtro de pares)
ZONA_BUSCAR_PAR_LISTA = _config_json.get('ZONA_BUSCAR_PAR_LISTA', None)

# --- SELECTOR DE TIEMPO (9 RECUADROS) ---
ZONA_ABRIR_SELECTOR_TIEMPO = _config_json.get('ZONA_ABRIR_SELECTOR_TIEMPO', None)
ZONA_TIEMPO_ACTUAL = _config_json.get('ZONA_TIEMPO_ACTUAL', None)
ZONA_CERRAR_SELECTOR_TIEMPO = _config_json.get('ZONA_CERRAR_SELECTOR_TIEMPO', None)
TIEMPOS_RECUADROS = _config_json.get('TIEMPOS_RECUADROS', [
    {"label": "S3", "zona_click": {"top": 0, "left": 0, "width": 1, "height": 1}},
    {"label": "S15", "zona_click": {"top": 0, "left": 0, "width": 1, "height": 1}},
    {"label": "S30", "zona_click": {"top": 0, "left": 0, "width": 1, "height": 1}},
    {"label": "M1", "zona_click": {"top": 0, "left": 0, "width": 1, "height": 1}},
    {"label": "M3", "zona_click": {"top": 0, "left": 0, "width": 1, "height": 1}},
    {"label": "M5", "zona_click": {"top": 0, "left": 0, "width": 1, "height": 1}},
    {"label": "M30", "zona_click": {"top": 0, "left": 0, "width": 1, "height": 1}},
    {"label": "H1", "zona_click": {"top": 0, "left": 0, "width": 1, "height": 1}},
    {"label": "H4", "zona_click": {"top": 0, "left": 0, "width": 1, "height": 1}},
])
# Lista de 13 entradas:
# {"coord": [x,y], "zona_click": {...}, "zona_ocr": {...}, "zona_ocr_pago": {...}}
# Refleja el orden real en el desplegable (mezcla de OTC y normales).
# El tipo OTC se detecta automáticamente por OCR (texto contiene "OTC").
PARES_LISTA = _config_json.get(
    'PARES_LISTA',
    [{
        "coord": [0, 0],
        "zona_click": {"top": 0, "left": 0, "width": 1, "height": 1},
        "zona_ocr": {"top": 0, "left": 0, "width": 150, "height": 20},
        "zona_ocr_pago": {"top": 0, "left": 0, "width": 50, "height": 20},
    }] * 13,
)


def validar_configuracion():
    from core.vela_sync import VelaSync

    if PAYOUT <= 0 or PAYOUT >= 100:
        raise ValueError("PAYOUT debe estar entre 0 y 100")

    if MAX_OPERACIONES_SESION <= 0:
        raise ValueError("MAX_OPERACIONES_SESION debe ser mayor que 0")

    if STOP_LOSS_SESION_PCT <= 0 or STOP_LOSS_SESION_PCT >= 100:
        raise ValueError("STOP_LOSS_SESION_PCT debe estar entre 0 y 100")

    if TAKE_PROFIT_SESION_PCT <= 0 or TAKE_PROFIT_SESION_PCT >= 100:
        raise ValueError("TAKE_PROFIT_SESION_PCT debe estar entre 0 y 100")

    if RESULTADO_TIMEOUT_SEG <= 0:
        raise ValueError("RESULTADO_TIMEOUT_SEG debe ser mayor que 0")

    if RESULTADO_ESPERA_MINIMA_SEG < 0:
        raise ValueError("RESULTADO_ESPERA_MINIMA_SEG no puede ser negativo")

    if not (0.0 < IA_UMBRAL_VETO < 1.0):
        raise ValueError("IA_UMBRAL_VETO debe estar entre 0.0 y 1.0")

    if RSI_OCR_INTERVALO_SEG <= 0:
        raise ValueError("RSI_OCR_INTERVALO_SEG debe ser mayor que 0")

    if VORTEX_MIN_MOVE_5S <= 0:
        raise ValueError("VORTEX_MIN_MOVE_5S debe ser mayor que 0")

    if VORTEX_SPIKE_RATIO_MAX <= 1.0:
        raise ValueError("VORTEX_SPIKE_RATIO_MAX debe ser mayor que 1.0")

    if not (0.0 <= PROB_REVISAR_OPERACIONES_DESCANSO <= 1.0):
        raise ValueError("PROB_REVISAR_OPERACIONES_DESCANSO debe estar entre 0.0 y 1.0")

    if INTERVALO_REVISION_OPERACIONES_DESCANSO_SEG <= 0:
        raise ValueError("INTERVALO_REVISION_OPERACIONES_DESCANSO_SEG debe ser mayor que 0")

    if MAX_REVISIONES_OPERACIONES_DESCANSO <= 0:
        raise ValueError("MAX_REVISIONES_OPERACIONES_DESCANSO debe ser mayor que 0")

    # Valida formato de timeframe (S/M/H), incluyendo segundos.
    VelaSync.timeframe_to_seconds(TIMEFRAME)

    if TIEMPO_CAMBIO_PAR_MIN_MIN <= 0 or TIEMPO_CAMBIO_PAR_MAX_MIN <= 0:
        raise ValueError("TIEMPO_CAMBIO_PAR_MIN_MIN/MAX_MIN deben ser mayores que 0")
    if TIEMPO_CAMBIO_PAR_MIN_MIN > TIEMPO_CAMBIO_PAR_MAX_MIN:
        raise ValueError("TIEMPO_CAMBIO_PAR_MIN_MIN no puede ser mayor que MAX_MIN")

    for nombre, zona in (
        ("ZONA_SEGURA_TL", ZONA_SEGURA_TL),
        ("ZONA_SEGURA_BR", ZONA_SEGURA_BR),
        ("ZONA_PAR_TL", ZONA_PAR_TL),
        ("ZONA_PAR_BR", ZONA_PAR_BR),
    ):
        if not isinstance(zona, list) or len(zona) != 2:
            raise ValueError(f"{nombre} debe ser una lista de dos enteros")
        if not all(isinstance(x, int) for x in zona):
            raise ValueError(f"{nombre} debe contener enteros")

    if not isinstance(TIEMPOS_RECUADROS, list) or len(TIEMPOS_RECUADROS) != 9:
        raise ValueError("TIEMPOS_RECUADROS debe contener exactamente 9 recuadros")
