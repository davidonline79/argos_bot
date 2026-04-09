import os

# --- CONFIGURACIÓN DE TELEGRAM ---
# Usa variables de entorno para no exponer secretos en el repositorio.
TELEGRAM_TOKEN = os.getenv("TELEGRAM_TOKEN", "")
TELEGRAM_CHAT_ID = int(os.getenv("TELEGRAM_CHAT_ID", "719364198"))

# --- GESTIÓN DE RIESGO ---
PAYOUT = float(os.getenv("PAYOUT", "92"))

# --- CONFIGURACIÓN DINÁMICA ---
ACTIVO_ID = "AUDCAD_otc"

# Zonas de Clic (Gráfico)
ZONA_SEGURA_TL = [141, 242]
ZONA_SEGURA_BR = [1597, 1050]

# Zonas de Lectura (Nombre del Par)
ZONA_PAR_TL = [107, 79]
ZONA_PAR_BR = [238, 122]
