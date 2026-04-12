#!/usr/bin/env python3
"""Guía rápida: Escuchar señales desde grupo de Telegram."""

import os

print("""
╔════════════════════════════════════════════════════════════════════════════╗
║              GUÍA RÁPIDA: Bot Escuchando Grupo de Telegram                 ║
╚════════════════════════════════════════════════════════════════════════════╝

🎯 OBJETIVO: El bot escucha mensajes de un grupo y reacciona automáticamente

┌─ PASO 1: Crear Bot en Telegram ─┐

1. Abre @BotFather en Telegram
2. /newbot
   - Nombre: ArgosBotTrading (ej)
   - Username: argos_trading_bot (ej)
3. Obtén el TOKEN (copiar y guardar)

┌─ PASO 2: Crear Grupo de Telegram ─┐

1. Crea nuevo grupo
   - "📊 Grupo de Señales"
2. Agrega miembros (tú + otros traders)
3. IMPORTANTE: Guarda el ID del grupo

┌─ PASO 3: Agregar Bot al Grupo ─┐

En el grupo:
  - "Agregar miembro"
  - Busca "@argos_trading_bot" (tu usuario del bot)
  - Agrega
  - Mantenlo en el grupo (no lo sacará)

┌─ PASO 4: Obtener ID del Grupo ─┐

OPCIÓN A - Automático:
  1. En ~/.bashrc:
     export TELEGRAM_TOKEN="tu_token"
     export TELEGRAM_CHAT_ID="all"  # Escucha todos los grupos
  2. $ python3 main.py
  3. Envía mensaje en el grupo:
     ESTRATEGIA 1 (REVERSIÓN)
     Activo: EURUSD
  4. En consola aparece el ID real del grupo (anota)

OPCIÓN B - Manual (@getmyid_bot):
  1. Agrega @getmyid_bot al grupo
  2. /getgroupid
  3. Te muestra el ID (ej: -1001234567890)

┌─ PASO 5: Configurar el Bot ─┐

En ~/.bashrc:

    export TELEGRAM_TOKEN="123456789:ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefgh"
    export TELEGRAM_CHAT_ID="-1001234567890"  # ID del grupo
    
    # O múltiples grupos:
    # export TELEGRAM_CHAT_IDS="-1001111111111,-1002222222222"
    
    # O escuchar TODOS:
    # export TELEGRAM_CHAT_ID="all"

Luego: source ~/.bashrc

┌─ PASO 6: Inicia Bot ─┐

$ python3 main.py

En consola verás:
    📞 Telegram listener iniciado (chats/grupos: -1001234567890)

┌─ PASO 7: Envía Señales en Grupo ─┐

En tu grupo de Telegram, escribe:

  ESTRATEGIA 1 (REVERSIÓN)
  🟢 POSIBLE ENTRADA CALL
  Activo: USDCHF-OTCpko
  
  o
  
  ESTRATEGIA 2 (VOLUMÉTRICA)
  🔴 POSIBLE ENTRADA PUT
  Activo: USDBDT-OTCpko

El bot automáticamente:
  ✅ Detecta el mensaje
  ✅ Parsea estrategia + par
  ✅ Aplica en próximo descanso
  ✅ Continúa operando

┌─ PASO 8: Verifica Funcionamiento ─┐

En consola del bot verás:

    📩 📊 Grupo de Señales: ESTRATEGIA=reversion, PAR=USDCHF-OTCPKO
    📩 Cambio detectado en Telegram desde grupo -1001234567: ...
    
    [Durante próximo descanso]
    📱 Aplicando cambio desde Telegram...
      🔄 Cambiando estrategia: inercia → reversion
      ✅ Par seleccionado: USDCHF-OTCPKO
    ✅ Cambio Telegram aplicado correctamente

╔════════════════════════════════════════════════════════════════════════════╗
║                         CONFIGURACIONES COMUNES                            ║
╚════════════════════════════════════════════════════════════════════════════╝

┌─ Escuchar UN SOLO GRUPO ─┐
export TELEGRAM_TOKEN="123456789:ABCDEFGH..."
export TELEGRAM_CHAT_ID="-1001234567890"

┌─ Escuchar MÚLTIPLES GRUPOS (sin espacios) ─┐
export TELEGRAM_CHAT_IDS="-1001111111111,-1002222222222,-1003333333333"

┌─ Escuchar TODOS los grupos/chats ─┐
export TELEGRAM_CHAT_ID="all"
# O dejar vacío:
# export TELEGRAM_CHAT_ID=""

┌─ Chat DIRECTO (positivo) + GRUPO (negativo) ─┐
export TELEGRAM_CHAT_IDS="719364198,-1001234567890"
# - 719364198 = Mi chat directo
# - -1001234567890 = Mi grupo

╔════════════════════════════════════════════════════════════════════════════╗
║                           IMPORTANTE SABER                                 ║
╚════════════════════════════════════════════════════════════════════════════╝

✅ El bot NO envía mensajes: solo escucha
✅ TODOS en el grupo pueden ver los cambios
✅ El bot respeta la operación actual (aplica en próximo descanso)
✅ Funciona con múltiples traders enviando señales
✅ Escalable a varios grupos diferentes

⚠️  El bot DEBE estar en el grupo para escuchar
⚠️  Usa ID negativo para grupos (-100...), positivo para chats directos
⚠️  Si cambias de grupo, actualiza TELEGRAM_CHAT_ID y reinicia

╔════════════════════════════════════════════════════════════════════════════╗
║                            REFERENCIA RÁPIDA                               ║
╚════════════════════════════════════════════════════════════════════════════╝

| Elemento | Valor | Tipo |
|----------|-------|------|
| Chat Directo | 719364198 | Positivo |
| Grupo Normal | -1001234567890 | Negativo |
| Token Bot | 123456789:ABCDEFGH | String |
| Escuchar Todos | "all" | String |

╔════════════════════════════════════════════════════════════════════════════╗

📚 Documentación completa: docs/TELEGRAM_GRUPOS.md

¡Ya puedes operar desde un grupo de Telegram! 🚀
""")

print("\n" + "="*80)
print("ESTADO ACTUAL DE CONFIGURACIÓN")
print("="*80 + "\n")

telegram_token = os.getenv("TELEGRAM_TOKEN", "").strip()
chat_id = os.getenv("TELEGRAM_CHAT_ID", "").strip()
chat_ids = os.getenv("TELEGRAM_CHAT_IDS", "").strip()

if telegram_token:
    print(f"✅ TELEGRAM_TOKEN: {telegram_token[:10]}...{telegram_token[-5:]}")
else:
    print("❌ TELEGRAM_TOKEN: NO CONFIGURADO")
    print("   Usa: export TELEGRAM_TOKEN='tu_token'")

if chat_ids:
    print(f"✅ TELEGRAM_CHAT_IDS: {chat_ids}")
elif chat_id:
    if chat_id.lower() == "all":
        print("✅ TELEGRAM_CHAT_ID: 'all' (escuchando TODOS los grupos)")
    else:
        print(f"✅ TELEGRAM_CHAT_ID: {chat_id}")
else:
    print("⚠️  TELEGRAM_CHAT_ID: NO CONFIGURADO")
    print("   Usa: export TELEGRAM_CHAT_ID='tu_id_grupo'")
    print("   O: export TELEGRAM_CHAT_ID='all'")

print("\n" + "="*80)
