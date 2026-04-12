#!/usr/bin/env python3
"""Ejemplo de configuración y uso de Telegram + Estrategias."""

import os

print("""
╔════════════════════════════════════════════════════════════════════════════╗
║           GUÍA: Telegram + Estrategias Múltiples en ArgosBunker          ║
╚════════════════════════════════════════════════════════════════════════════╝

┌─ PASO 1: Configuración de Variables de Entorno ─┐

Archivo ~/.bashrc o ~/.bash_profile:

    export TELEGRAM_TOKEN="TU_TOKEN_BOT_AQUI"
    # Obtén del @BotFather en Telegram
    # Formato: 123456789:ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefgh

    export TELEGRAM_CHAT_ID="719364198"
    # Tu ID de chat personal (obtén con @userinfobot)

Luego: source ~/.bashrc

┌─ PASO 2: Iniciando ArgosBunker con Telegram ─┐

$ python3 main.py

Verás en consola:
    ✅ Estrategia seleccionada: [1] Inercia
    📞 Telegram listener iniciado (chat_id=719364198)
    🔎 Buscando par objetivo...

┌─ PASO 3: Enviando Mensaje desde Telegram ─┐

Abre tu chat de Telegram y envía:

---( OPCIÓN A: REVERSIÓN )---------
ESTRATEGIA 1 (REVERSIÓN)
🟢 POSIBLE ENTRADA CALL

Activo: USDCHF-OTCpko
Expiración: de 1 a 4 minutos

⚠️ ESPERAR CIERRE DE VELA VERDE Y RSI DEBAJO DE 30.
---( OPCIÓN B: VOLUMÉTRICA )---------
ESTRATEGIA 2 (VOLUMÉTRICA)
🔴 POSIBLE ENTRADA PUT

Activo: USDBDT-OTCpko
Expiración: de 2 a 4 minutos

⚠️ ESPERAR CIERRE DE VELA ROJA.
---( FIN )---------------------------

┌─ PASO 4: Bot Detecta Automáticamente ─┐

En consola del bot verás:
    📩 Cambio detectado en Telegram: estrategia=reversion, par=USDCHF-OTCPKO

El cambio se aplica DURANTE EL PRÓXIMO DESCANSO (entre operaciones):
    📱 Aplicando cambio desde Telegram...
      🔄 Cambiando estrategia: inercia → reversion
      🔄 Buscando par: USDCHF-OTCPKO
      ✅ Par seleccionado: USDCHF-OTCPKO
    ✅ Cambio Telegram aplicado correctamente

┌─ PASO 5: Bot Opera con Nueva Estrategia ─┐

Siguientes velas con USDCHF-OTCpko:
    - Si vela cierra GREEN → CALL automático
    - Si vela cierra RED   → sin senal
    - Si vela cierra NEUTRAL → sin senal

O si seleccionaste VOLUMÉTRICA:
    - Si vela cierra RED   → PUT automático
    - Si vela cierra GREEN → sin senal
    - Si vela cierra NEUTRAL → sin senal

╔════════════════════════════════════════════════════════════════════════════╗
║                            EJEMPLOS PRÁCTICOS                              ║
╚════════════════════════════════════════════════════════════════════════════╝

🔹 EJEMPLO 1: Cambiar de Inercia a Reversión
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

Estado inicial:
    └─ [Estrategia] Inercia (EURUSD)

Envías por Telegram:
    └─ ESTRATEGIA 1 (REVERSIÓN)
       Activo: USDCHF-OTCpko

Bot sigue operando con Inercia hasta terminar operación...
Después, durante descanso:
    └─ Cambia a REVERSIÓN + USDCHF-OTCpko
    └─ Espera cierre GREEN para generar CALL

🔹 EJEMPLO 2: Cambiar de InerciRSI a Volumétrica
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

Estado inicial:
    └─ [Estrategia] InerciRSI (GBPUSD)

Envías por Telegram:
    └─ ESTRATEGIA 2 (VOLUMÉTRICA)
       Activo: USDBDT-OTCpko

Bot termina operación actual, luego:
    └─ Cambia a VOLUMÉTRICA + USDBDT-OTCpko
    └─ Espera cierre RED para generar PUT

🔹 EJEMPLO 3: Cambio Rápido Entre Estrategias
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

14:30 → Envías REVERSIÓN + USDCHF
14:32 → Envías VOLUMÉTRICA + USDBDT  ← Reemplaza mensaje anterior
14:35 → Bot aplica último mensaje (VOLUMÉTRICA + USDBDT)

╔════════════════════════════════════════════════════════════════════════════╗
║                        MONITOREO EN TIEMPO REAL                            ║
╚════════════════════════════════════════════════════════════════════════════╝

💡 TIPS para monitorear:

1. Abre consola del bot en una terminal:
    $ tail -f <nombre_del_log>

2. Busca estos patrones para confirmar cambio:
    $ grep "📩 Cambio detectado" <log>
    $ grep "📱 Aplicando cambio" <log>
    $ grep "✅ Cambio Telegram" <log>

3. Verifica estado en consola principal:
    - "Estrategia actual: ..." (muestra nombre actual)
    - "Par actual: ..." (muestra par actual)
    - Mensajes tipo "🟢 Nueva vela..." (confirma funcionamiento)

╔════════════════════════════════════════════════════════════════════════════╗
║                             TROUBLESHOOTING                                ║
╚════════════════════════════════════════════════════════════════════════════╝

❌ "⚠️ No se pudo inicializar Telegram listener"
   └─ Verifica: TELEGRAM_TOKEN válido + TELEGRAM_CHAT_ID correcto
   └─ Prueba: python3 -c "import telebot; telebot.TeleBot('token')"

❌ "📩 Cambio detectado..." pero no se aplica
   └─ Espera a próximo descanso (60-90 segundos entre operaciones)
   └─ O fuerza descanso del bot (Ctrl+P para pausar)

❌ "Par no encontrado en la lista"
   └─ Verifica que el par existe en tu plataforma
   └─ Comprueba si es OTC vs Normal correctamente

❌ "No se pudo sincronizar WS con el nuevo par"
   └─ Verifica conexión WebSocket
   └─ Intenta cambio nuevamente en próximo descanso

╔════════════════════════════════════════════════════════════════════════════╗
║                         CARACTERÍSTICAS CLAVE                              ║
╚════════════════════════════════════════════════════════════════════════════╝

✅ AUTOMÁTICO
   Todo se detecta y aplica sin intervención manual

✅ NO INTERRUMPE
   Respeta operaciones en curso; aplica en descanso

✅ FLEXIBLE
   Parser permite variaciones en formato de mensaje

✅ THREAD-SAFE
   Usa banderas compartidas, no causa race conditions

✅ SEGURO
   Valida par antes de cambiar + resincroniza WS

✅ OBSERVABLE
   Mensajes claros en consola durante cambio

╔════════════════════════════════════════════════════════════════════════════╗

Archivo de documentación completa:
└─ docs/TELEGRAM_ESTRATEGIAS.md

¡Ahora tu bot puede recibir múltiples estrategias via Telegram! 🚀
""")

# Mostrar estado actual
print("\n" + "="*80)
print("VERIFICACIÓN DE CONFIGURACIÓN ACTUAL")
print("="*80 + "\n")

telegram_token = os.getenv("TELEGRAM_TOKEN", "").strip()
telegram_chat_id = os.getenv("TELEGRAM_CHAT_ID", "").strip()

if telegram_token:
    print(f"✅ TELEGRAM_TOKEN está configurado (primeros 10 chars): {telegram_token[:10]}...")
else:
    print("❌ TELEGRAM_TOKEN NO configurado")
    print("   Utiliza: export TELEGRAM_TOKEN='tu_token'")

if telegram_chat_id:
    print(f"✅ TELEGRAM_CHAT_ID configurado: {telegram_chat_id}")
else:
    print("❌ TELEGRAM_CHAT_ID NO configurado")
    print("   Utiliza: export TELEGRAM_CHAT_ID='tu_id'")

print("\n" + "="*80)
