# Escuchar Señales desde Grupo de Telegram

## Resumen

El bot ahora escucha **mensajes de grupo de Telegram** y reacciona automáticamente a las señales. No necesitas enviarle mensajes directos; simplemente agrega el bot a un grupo y continúa enviando señales.

## Configuración Rápida

### Opción 1: Un Solo Grupo

```bash
# ID del grupo (números negativos para grupos)
export TELEGRAM_TOKEN="tu_token_bot"
export TELEGRAM_CHAT_ID="-1001234567890"  # Grupo
```

### Opción 2: Múltiples Grupos

```bash
export TELEGRAM_TOKEN="tu_token_bot"
export TELEGRAM_CHAT_IDS="719364198,-1001234567890,719364199"  # Varios grupos/chats
```

### Opción 3: Escuchar TODOS los Grupos

```bash
export TELEGRAM_TOKEN="tu_token_bot"
export TELEGRAM_CHAT_ID="all"  # O dejarlo vacío
```

## Cómo Obtener IDs de Telegram

### Chat Directo (positivo)
1. Abre [@userinfobot](https://t.me/userinfobot) en Telegram
2. "/start"
3. Tu ID aparecerá: ej `719364198`

### Grupo (negativo + ID extenso)
**Opción A - Automático via Bot**:
1. Agrega el bot al grupo
2. En consola del bot verás:
   ```
   📞 Telegram listener iniciado (escuchando TODOS los chats/grupos)
   ```
3. Envía un mensaje cualquiera al grupo
4. En consola aparecerá:
   ```
   📩 NombreDelGrupo: ESTRATEGIA=...
   ```
   El `-10012345...` es el ID del grupo

**Opción B - Manual**:
1. Usa [@getmyid_bot](https://t.me/getmyid_bot)
2. Agrega el bot a tu grupo
3. Envía "/getgroupid" en el grupo
4. Te mostrará el grupo ID (ej: `-1001234567890`)

## Estructura de IDs

| Tipo | Formato | Ejemplo |
|------|---------|---------|
| Chat Directo | Positivo | `719364198` |
| Grupo Normal | Negativo | `-1001234567890` |
| Supergrup | -100 + ID | `-1001234567890` |

## Flujo Operativo

### Scenario: Grupo de Señales

```
┌─── GRUPO TELEGRAM ────────────────────┐
│  📊 Grupo de Trading                  │
│                                       │
│  Usuario: "ESTRATEGIA 1 (REVERSIÓN)"  │
│           "Activo: USDCHF-OTCpko"     │
│                                       │
│  Bot Argos (en el grupo): ✅ Present  │
└───────────────────────────────────────┘
         │
         │ Detecta mensaje
         ↓
   📞 Listener Telegram
         │
         │ Parsea ESTRATEGIA + PAR
         ↓
   🤖 ArgosBunker
         │
         │ Aplica durante próximo descanso
         ↓
   ✅ Operación con nueva estrategia + par
```

### Consola Output

Usuario envia en grupo:
```
ESTRATEGIA 2 (VOLUMÉTRICA)
Activo: USDBDT-OTCpko
```

Bot imprime:
```
📩 📊 Grupo de Trading: ESTRATEGIA=volumetrica, PAR=USDBDT-OTCPKO
📩 Cambio detectado en Telegram desde grupo -1001234567: estrategia=volumetrica, par=USDBDT-OTCPKO
```

## Casos de Uso

### 1. Un Grupo para Múltiples Traders
```bash
# TODOS contribuyen señales al grupo
export TELEGRAM_CHAT_ID="all"  # Escucha cualquier grupo donde esté el bot
```

### 2. Dos Grupos Separados
```bash
# Grupo REVERSIÓN y Grupo VOLUMÉTRICA
export TELEGRAM_CHAT_IDS="-1001111111111,-1002222222222"
```

### 3. Mixto: Chat Directo + Grupos
```bash
# Mi ID + dos grupos
export TELEGRAM_CHAT_IDS="719364198,-1001234567890,-1009876543210"
```

## Requisitos para el Bot

Para que el bot **vea los mensajes en grupo**:

1. ✅ Debe estar agregado al grupo
2. ✅ Debe tener permisos para leer mensajes
3. ✅ **NO necesita ser admin** (los admins opcionales)
4. ✅ Solo se comporta como oyente (no envía mensajes)

## Agregando Bot al Grupo

### Paso 1: Obtén el Token
```bash
# De @BotFather
# Formato: 123456789:ABCDEFGHIJKLMN...
```

### Paso 2: Crea el Bot en Telegram
1. Abre [@BotFather](https://t.me/botfather)
2. `/newbot`
3. Nombre + Username
4. Obtén el token

### Paso 3: Agrega a Grupo
1. Abre tu grupo de Telegram
2. "Agregar Miembro"
3. Busca tu bot por username (@tu_bot)
4. "Agregar"

### Paso 4: Verifica que funciona
```bash
# En tu grupo envía:
ESTRATEGIA 1 (REVERSIÓN)
Activo: EURUSD

# En consola del bot debe aparecer:
📩 NombreDelGrupo: ESTRATEGIA=reversion, PAR=EURUSD
```

## Troubleshooting

| Problema | Solución |
|----------|----------|
| "📞 Telegram listener iniciado pero no detecta mensajes" | Verifica que el bot esté en el grupo. Envía un mensaje de prueba. |
| "ESTRATEGIA=... pero sin chat_id log" | El bot puede no tener permisos. Agrega como admin temporal. |
| "ID del grupo incorrecto" | Usa la opción "Escuchar TODOS" primero para ver IDs reales. |
| "Bot ignora mensajes del grupo" | Verifica TELEGRAM_CHAT_ID/CHAT_IDS coincida con ID real del grupo |
| Múltiples grupos, solo uno funciona | Usa `TELEGRAM_CHAT_IDS` con comas, sin espacios |

## Variables de Entorno Válidas

```bash
# Opción 1: Un chat/grupo específico
export TELEGRAM_CHAT_ID="719364198"          # Chat directo
export TELEGRAM_CHAT_ID="-1001234567890"     # Grupo

# Opción 2: Múltiples chats/grupos (comas, sin espacios)
export TELEGRAM_CHAT_ID="719364198,-1001234567890,-1009876543210"

# Opción 3: Escuchar TODOS
export TELEGRAM_CHAT_ID="all"
export TELEGRAM_CHAT_ID=""  # Vacío = todos

# Opción 4: Variable alternativa (más clara)
export TELEGRAM_CHAT_IDS="719364198,-1001234567890"
```

## Ejemplo Completo

### Setup Inicial

```bash
# 1. Obtén token de @BotFather
export TELEGRAM_TOKEN="123456789:ABCDEFGHIJKLMNOPQRSTUVWXYZ"

# 2. Obtén ID de tu grupo (agrega bot al grupo primero)
# Usa "all" para escuchar todos inicialmente
export TELEGRAM_CHAT_ID="all"

# 3. Inicia bot
python3 main.py

# 4. En tu grupo de Telegram, envía:
# ESTRATEGIA 1 (REVERSIÓN)
# Activo: USDCHF-OTCpko

# 5. En consola verás confirmación
# 📩 Mi Grupo de Trading: ESTRATEGIA=reversion, PAR=USDCHF-OTCPKO
```

## Ventajas vs Chat Directo

| Aspecto | Chat Directo | Grupo |
|--------|--|--|
| **Múltiples usuarios** | Requiere coordinación | Todos pueden enviar señales |
| **Historial** | Privado | Visible para todos |
| **Notificaciones** | Solo para ti | Todos recibiremos cambios |
| **Escalabilidad** | Limitado | Ilimitado |

---

**Ahora tu bot escucha cualquier grupo de Telegram y reacciona automáticamente a las señales!** 📢🤖

