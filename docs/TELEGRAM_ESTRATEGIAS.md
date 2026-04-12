# Guía de Integración Telegram + Estrategias

## Resumen

El bot ahora puede recibir mensajes de Telegram y **cambiar automáticamente de estrategia + par** sin interrumpir la sesión de trading. Simplemente envía un mensaje a tu chat de Telegram con el formato correcto, y el bot detectará el cambio.

## Nuevas Estrategias Disponibles

### 1. **REVERSIÓN** (ESTRATEGIA 1)
- **Señal**: CALL
- **Disparo**: Cuando la última vela cerrada es **GREEN**
- **Uso**: Anticipar reversión alcista desde niveles sobvendidos
- **Pares recomendados**: USDCHF-OTCpko, EURUSD, GBPUSD, etc.

### 2. **VOLUMÉTRICA** (ESTRATEGIA 2)
- **Señal**: PUT
- **Disparo**: Cuando la última vela cerrada es **RED**
- **Uso**: Anticipar reversión bajista desde niveles sobrecomprados
- **Pares recomendados**: USDBDT-OTCpko, USDNOK, USDSEK, etc.

## Cómo Usar Telegram

### Paso 1: Configurar Variables de Entorno

```bash
export TELEGRAM_TOKEN="tu_token_bot_aqui"      # Obtén de @BotFather en Telegram
export TELEGRAM_CHAT_ID="tu_chat_id_aqui"      # Tu ID de chat (ej: 719364198)
```

O agregándolas a tu archivo `.env` o `.bashrc`.

### Paso 2: Enviar Mensaje con Formato Correcto

Envía un mensaje a tu bot de Telegram con este formato **EXACTO**:

#### Para ESTRATEGIA 1 (REVERSIÓN):
```
ESTRATEGIA 1 (REVERSIÓN)
🟢 POSIBLE ENTRADA CALL

Activo: USDCHF-OTCpko
Expiración: de 1 a 4 minutos

⚠️ ESPERAR CIERRE DE VELA VERDE Y RSI DEBAJO DE 30.
```

#### Para ESTRATEGIA 2 (VOLUMÉTRICA):
```
ESTRATEGIA 2 (VOLUMÉTRICA)
🔴 POSIBLE ENTRADA PUT

Activo: USDBDT-OTCpko
Expiración: de 2 a 4 minutos

⚠️ ESPERAR CIERRE DE VELA ROJA.
```

### Paso 3: El Bot Detectará Automáticamente

El bot está escuchando continuamente en background. Cuando reciba un mensaje con:
- `ESTRATEGIA 1` o `ESTRATEGIA 2` 
- Un par válido (ej: `USDCHF-OTCpko`)

El bot hará:

1. **Durante el próximo descanso** (entre operaciones):
   - Cambiará a la nueva estrategia
   - Buscará el par en la lista de pares disponibles  
   - Seleccionará el nuevo par
   - Continuará operando con la nueva estrategia + par

2. **En consola verás**:
   ```
   📩 Cambio detectado en Telegram: estrategia=reversion, par=USDCHF-OTCPKO
   [durante descanso]
   📱 Aplicando cambio desde Telegram...
     🔄 Cambiando estrategia: inercia → reversion
     🔄 Buscando par: USDCHF-OTCPKO
     ✅ Par seleccionado: USDCHF-OTCPKO
   ✅ Cambio Telegram aplicado correctamente
   ```

## Parser de Mensajes

El parser es **flexible** y acepta variaciones:

✅ **Válido**: 
- `ESTRATEGIA 1 (REVERSIÓN)`
- `ESTRATEGIA 2 (VOLUMÉTRICA)`
- `Activo: USDCHF-OTCpko`
- `Par: GBPUSD-OTC`

❌ **Inválido**:
- Mensaje sin número de estrategia
- Número de estrategia 3+ (solo 1,2 soportadas)
- Sin especificar par/activo
- Formato no reconocido

## Integración en el Loop Principal

El cambio se aplica **durante los descansos** entre operaciones para:

1. **No interrumpir** una operación en curso
2. **Permitir sincronización** segura con la plataforma
3. **Resincronizar WS** con el nuevo par

Si arrives **durante una operación activa**, el cambio se queda **en espera** y se aplica en el próximo descanso.

## Estrategias Disponibles en Menú

Ahora tienes 4 estrategias en el menú inicial:

```
[1] Inercia   — Sigue el impulso del mercado
[2] InerciRSI — Inercia con filtro RSI
[3] Reversion — CALL en cierres verdes (reversión alcista)
[4] Volumetrica — PUT en cierres rojos (reversión bajista)
```

## Ejemplo de Uso Completo

### Escenario: Cambiar de Inercia a Reversión

1. **Bot iniciado**:
   ```
   ✅ Estrategia seleccionada: [2] InerciRSI
   🔄 Par actual: EURUSD
   ```

2. **Recibes mensaje en Telegram**:
   ```
   ESTRATEGIA 1 (REVERSIÓN)
   Activo: USDCHF-OTCpko
   ```

3. **Bot detecta**:
   ```
   📩 Cambio detectado en Telegram: estrategia=reversion, par=USDCHF-OTCPKO
   ```

4. **Durante próximo descanso**:
   ```
   📱 Aplicando cambio desde Telegram...
     🔄 Cambiando estrategia: inercirsi → reversion
     🔄 Buscando par: USDCHF-OTCPKO
     ✅ Par seleccionado: USDCHF-OTCPKO
     ✅ Sincronización WS exitosa
   ✅ Cambio Telegram aplicado correctamente
   ```

5. **Siguiente vela**:
   - Si cierre es GREEN → Genera CALL
   - Continúa normalmente

## Troubleshooting

| Problema | Solución |
|----------|----------|
| "⚠️ No se pudo inicializar Telegram listener" | Verifica TELEGRAM_TOKEN válido en variables de entorno |
| "📩 Cambio detectado..." pero sin aplicación | Espera al próximo descanso o acelera rotación |
| "Par no encontrado en la lista" | Verifica que el par existe en tu plataforma (OTC vs Normal) |
| "No se pudo sincronizar WS con el nuevo par" | Comprueba conexión a WebSocket; continúa manualmente |

## Notas de Implementación

- **Polling cada 10s**: El listener usa polling con timeout=10s (no agresivo)
- **Thread daemon**: No bloquea shutdown del bot
- **Sincronización thread-safe**: Usa banderas compartidas `_estrategia_pendiente` y `_par_pendiente`
- **Parser regex**: Detecta `ESTRATEGIA [12]` y campos `Activo:|Par:` (case-insensitive)
- **Aplicación demorada**: Respeta operaciones en curso; aplica en descanso

## Próximas Extensiones

Posibles mejoras futuras:
- [ ] Doble confirmación (dos mensajes iguales = aplicar)
- [ ] Cambio inmediato (con pausa forzada de sesión)
- [ ] Stopp/Resume sesión via Telegram
- [ ] Reportes periódicos via Telegram (wins/losses)
- [ ] Emoji indicators para estado de estrategia/par

---

**¡Tu bot está listo para operar múltiples estrategias via Telegram!** 🚀
