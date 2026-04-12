# Setup: Estrategia IAPedro

## ¿Qué es IAPedro?

**IAPedro** es una estrategia "metadinámica" que escucha tu chat personal de Telegram y alterna automáticamente entre 4 estrategias:

- **ESTRATEGIA 1**: REVERSIÓN ALCISTA - CALL cuando vela cierra GREEN
- **ESTRATEGIA 2**: REVERSIÓN BAJISTA - PUT cuando vela cierra RED
- **ESTRATEGIA 3**: VOLUMÉTRICA ALCISTA - CALL cuando vela cierra GREEN
- **ESTRATEGIA 4**: VOLUMÉTRICA BAJISTA - PUT cuando vela cierra RED

El bot espera tus mensajes, ejecuta la estrategia que le indiques, y cuando termina la operación descarta el mensaje anterior y espera el siguiente.

---

## 1. Requisitos Previos

Necesitas:
1. **Token de Bot Telegram** - Obtenido de [@BotFather](https://t.me/botfather)
2. **Tu ID de Chat Personal** - Tu ID único de usuario Telegram (número positivo)
3. **Token guardado en config** - En `config/config.json` o variable de entorno

---

## 2. Obtener TELEGRAM_TOKEN

1. Abre Telegram y busca [@BotFather](https://t.me/botfather)
2. Envía `/start` y después `/newbot`
3. Sigue las instrucciones (nombre, nombre de usuario)
4. BotFather te enviará un token como:
   ```
   Use this token to access the HTTP API:
   123456789:ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefgh
   ```
5. **Copia este token exactamente** - lo necesitarás en el paso 4

---

## 3. Obtener Tu TELEGRAM_CHAT_ID

### Opción A: Verificador ID Online
1. Abre [@userinfobot](https://t.me/userinfobot) en Telegram
2. Te dirá tu ID (número positivo como `719364198`)
3. **Anota este número**

### Opción B: Script Python
```bash
cd /mnt/b3359696-c6a4-4d3c-a7a2-462c6c1685cb/argos_bot
python3 -c "from telebot import TeleBot; bot = TeleBot('TU_TOKEN_AQUI'); print(bot.get_me())"
```

---

## 4. Configurar en config.json

Edita `config/config.json` y añade estas líneas:

```json
{
  "TELEGRAM_TOKEN": "123456789:ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefgh",
  "TELEGRAM_CHAT_ID": "719364198"
}
```

**Cambia los valores por los tuyos.**

### Alternativa: Variables de Entorno
```bash
export TELEGRAM_TOKEN="123456789:ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefgh"
export TELEGRAM_CHAT_ID="719364198"
python3 main.py
```

---

## 5. Usar IAPedro

### En el menú de estrategias:
```
=== Seleccionar Estrategia ===
1. Inercia
2. InerciRSI
3. Reversion
4. Volumetrica
5. IAPedro          ← ¡Tu nueva estrategia!

Elige [1-5]: 5
```

### Durante la ejecución:
1. El bot inicia y abre Telegram en segundo plano
2. **Envía un mensaje a tu propio chat** (TÚ mismo, no a un grupo):
   ```
   ESTRATEGIA 1
   Activo: EURUSD
   ```
   o
   ```
   ESTRATEGIA 2
   Par: GBPUSD
   ```

3. El bot:
   - **Detecta tu mensaje** en Telegram
   - **Carga la estrategia** (REVERSIÓN o VOLUMÉTRICA)
   - **Ejecuta la operación** con ese Par
   - **Espera el siguiente mensaje** después de cerrar

### Format válidos:
```
ESTRATEGIA 1
Activo: EURUSD

---

ESTRATEGIA 2
Par: USDJPY

---

ESTRATEGIA 1
Activo EURUSD  (sin ':' también funciona)

---

estrategia 1     (minúsculas también funciona)
par: eurusd
```

---

## 6. Comportamientos Especiales

### Descartar Mensajes Viejos
- Mensajes de **más de 5 minutos** se descartan automáticamente
- El bot siempre usa el **último mensaje válido**

### Limpiar Después de Operación
- Cuando una operación **cierra (W/L/E)**, el mensaje se descarta
- El bot **espera un nuevo mensaje** para la siguiente operación
- **No hay cola** de mensajes esperando

### Cambiar de Estrategia Mid-Trade
- Si envías `ESTRATEGIA 2` durante una operación REVERSIÓN en curso
- El bot **carga VOLUMÉTRICA** en el próximo tick
- Pero **sigue con la operación actual** (no cancela)

---

## 7. Validación y Testing

Para verificar que IAPedro está correctamente instalado:

```bash
cd /mnt/b3359696-c6a4-4d3c-a7a2-462c6c1685cb/argos_bot
python3 tests/test_ia_pedro_strategy.py
```

**Resultado esperado:**
```
=== Pruebas de IAPedro Strategy ===

Estrategias disponibles: ['Inercia', 'InerciRSI', 'Reversion', 'Volumetrica', 'IAPedro']
✓ IAPedro está en el menú de estrategias
✓ Estrategia IAPedro cargada correctamente
✓ IAPedro implementa todos los métodos requeridos de la interfaz
✓ IAPedro consultó el listener sin errores
✓ limpiar_estado_operacion() limpia el estado del listener

✅ Todas las pruebas pasaron exitosamente
```

---

## 8. Solución de Problemas

### ❌ Error: "TELEGRAM_TOKEN not configured"
**Solución**: Verifica que `config/config.json` tiene la clave exacta `TELEGRAM_TOKEN`

### ❌ Error: "ImportError: cannot import name 'EstrategiaIAPedro'"
**Solución**: Ejecuta:
```bash
cd /mnt/b3359696-c6a4-4d3c-a7a2-462c6c1685cb/argos_bot
python3 -c "from core.estrategias import cargar_estrategia; print(cargar_estrategia('IAPedro'))"
```

### ⚠️ "Bot no recibe mensajes"
1. Verifica que usaste tu ID personal, no un grupo
2. Verifica que los mensajes tienen formato correcto:
   ```
   ESTRATEGIA [1 o 2]
   [Activo|Par]: [SIMBOLO]
   ```
3. Restart el bot con `Ctrl+C` y ejecuta de nuevo

### ⚠️ "Mensaje demasiado viejo"
- Después de 5 minutos sin nueva señal, messages se descartan
- Envía un nuevo mensaje para continuar

---

## 9. Flujo Completo Ejemplo

```
✅ Inicio: seleccionar IAPedro
📱 Bot abre listener Telegram
⏳ Bot espera tu mensaje...

👤 TÚ ENVÍAS en Telegram:
   Activo: EURUSD

🤖 BOT DETECTA:
   "IAPedro: Cambiando a estrategia REVERSIÓN (par: EURUSD)"

📈 BOT EJECUTA:
   - Carga REVERSIÓN
   ESTRATEGIA 1
   - Genera CALL (si vela GREEN)
   - Ejecuta operación
   o
   ```
   ESTRATEGIA 2
   Par: GBPUSD
   ```
   o
   ```
   ESTRATEGIA 3
   ```
   o
   ESTRATEGIA 4
   Par: CHFJPY
   ```

   "IAPedro: Limpiando estado. Esperando siguiente señal..."
   - Descarta mensaje anterior
   - Resetea estrategia


👤 TÚ ENVÍAS:
   ESTRATEGIA 2
   ESTRATEGIA 1
   Par: GBPUSD

```

---


### Cambiar timeout (por defecto 5 minutos)
En `core/estrategias/ia_pedro.py`, línea 37:
```python
```

### Usar múltiples estrategias
Actualmente soporta solo REVERSIÓN (1) y VOLUMÉTRICA (2).

### Logs detallados
IAPedro imprime logs como:
```
⚠️ IAPedro: Mensaje de Telegram demasiado viejo...
❌ IAPedro: Error cargando estrategia...
🧹 IAPedro: Limpiando estado de operación
```

Busca estos en la salida del terminal.

---

## 11. Resumen Rápido

| Paso | Acción |
|------|--------|
| 1 | Obtén token de @BotFather |
| 2 | Obtén tu Chat ID de @userinfobot |
| 3 | Edita `config/config.json` con ambos valores |
| 4 | Ejecuta `python3 main.py` |
| 5 | Selecciona opción `5. IAPedro` |
| 6 | Envía mensajes a tu chat personal: `ESTRATEGIA [1-4]\nActivo: EURUSD` |
| 7 | Bot ejecuta, opera, espera siguiente |

¡Listo! 🚀
