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
TELEGRAM_CHAT_ID = int(os.getenv("TELEGRAM_CHAT_ID", "719364198"))

# --- GESTIÓN DE RIESGO ---
PAYOUT                 = float(os.getenv("PAYOUT",                 "92"))
MAX_OPERACIONES_SESION = int(os.getenv("MAX_OPERACIONES_SESION", "25"))
STOP_LOSS_SESION_PCT   = float(os.getenv("STOP_LOSS_SESION_PCT",   "20"))
TAKE_PROFIT_SESION_PCT = float(os.getenv("TAKE_PROFIT_SESION_PCT", "15"))

# --- MÓDULO DE VETO IA ---
# Umbral mínimo de P(Win) para permitir la operación [0.0 – 1.0]
IA_UMBRAL_VETO = float(os.getenv("IA_UMBRAL_VETO", "0.65"))

# --- ESTRATEGIA ---
ESTRATEGIA = os.getenv("ESTRATEGIA", _config_json.get("ESTRATEGIA", "inercia"))

# --- SINCRONIZACIÓN DE VELAS ---
TIMEFRAME = os.getenv("TIMEFRAME", _config_json.get("TIMEFRAME", "M1"))  # M1, M5, M15, M30, H1
ZONA_HORARIA = os.getenv("ZONA_HORARIA", _config_json.get("ZONA_HORARIA", "UTC"))

# --- CONFIGURACIÓN DINÁMICA ---
ACTIVO_ID = "AUDCAD_otc"

# Zonas de Clic (Gráfico)
ZONA_SEGURA_TL = [141, 242]
ZONA_SEGURA_BR = [1597, 1050]

# Zonas de Lectura (Nombre del Par)
ZONA_PAR_TL = [107, 79]
ZONA_PAR_BR = [238, 122]

# Zona de lectura del saldo (calibrable con tools/calibrar_zona_saldo.py)
ZONA_SALDO = _config_json.get('ZONA_SALDO', None)


def validar_configuracion():
    if PAYOUT <= 0 or PAYOUT >= 100:
        raise ValueError("PAYOUT debe estar entre 0 y 100")

    if MAX_OPERACIONES_SESION <= 0:
        raise ValueError("MAX_OPERACIONES_SESION debe ser mayor que 0")

    if STOP_LOSS_SESION_PCT <= 0 or STOP_LOSS_SESION_PCT >= 100:
        raise ValueError("STOP_LOSS_SESION_PCT debe estar entre 0 y 100")

    if TAKE_PROFIT_SESION_PCT <= 0 or TAKE_PROFIT_SESION_PCT >= 100:
        raise ValueError("TAKE_PROFIT_SESION_PCT debe estar entre 0 y 100")

    if not (0.0 < IA_UMBRAL_VETO < 1.0):
        raise ValueError("IA_UMBRAL_VETO debe estar entre 0.0 y 1.0")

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
