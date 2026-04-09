# Validación Automática de Resultados W/L

## 🎯 Qué Cambió

Antes:
- El usuario debía ingresar manualmente si ganó (W), perdió (L) o empató (E) después de cada operación
- Proceso lento y propenso a errores manuales

Ahora:
- El bot **detecta automáticamente W/L comparando el saldo antes y después** de cada operación
- No requiere intervención del usuario después de ejecutar el disparo
- Validación por OCR en la plataforma en tiempo real

## ⚙️ Cómo Funciona

### Flujo Automático

1. **Leer Saldo ANTES**: 
   - Lee el saldo actual de la pantalla usando OCR
   - Ej: `Saldo ANTES: $1000.50`

2. **Ejecutar Disparo**:
   - El bot hace clic en CALL/PUT automáticamente
   - `self.mano.ejecutar_disparo(senal)`

3. **Esperar Resultado** (máx 60 segundos):
   - Polling del saldo cada 1 segundo
   - Espera a que el saldo cambie (diferencia > $0.01)
   - Muestra progreso: "5s... 10s... 15s..."

4. **Leer Saldo DESPUÉS**:
   - Una vez que el saldo cambia, lo registra
   - Ej: `Saldo DESPUÉS: $1050.50`

5. **Comparar y Determinar**:
   - Si diferencia > 0: **W** (Ganancia) → `✅ GANADA AUTOMÁTICA`
   - Si diferencia < 0: **L** (Pérdida) → `❌ PÉRDIDA AUTOMÁTICA`
   - Si diferencia ≈ 0: **E** (Empate) → `➖ EMPATE`

### Ejemplo de Ejecución

```
⏭️ PRIMER DISPARO AUTOMÁTICO...
✅ MASANIELLO LISTO: $10.50 | TENDENCIA
✅ IA OK — P(Win)=78.5%

💰 Saldo ANTES: $1000.50
⏳ Esperando resultado de operación (máx 60s)...
  5s...   10s...   15s...   20s... 

💰 Saldo DESPUÉS: $1010.30
📊 Cambio: +$9.80
✅ GANADA AUTOMÁTICA (+$9.80)

✅ MASANIELLO: $21.00 | TENDENCIA | Ticks: 342
```

## 🔧 Configuración (Opcional)

### Ajustar la Zona del Saldo

Si tu plataforma muestra el saldo en una ubicación diferente (no esquina superior derecha), edita el archivo de configuración:

**config/config.json**:
```json
{
  "ZONA_SALDO": {
    "top": 30,
    "left": 1620,
    "width": 300,
    "height": 80
  }
}
```

O **config/config.py**:
```python
ZONA_SALDO = {
    "top": 30,
    "left": 1620,
    "width": 300,
    "height": 80
}
```

### Ajustar el Tiempo Máximo de Espera

Si tus operaciones tardan más de 60 segundos, edita en `main.py`:

```python
# Línea ~187
res = self._validar_resultado_automatico(senal, stake, max_intentos=100)  # 100 segundos
```

### Fallback a Manual

Si el OCR falla (no puede leer el saldo), el bot **automáticamente vuelve a pedir W/L/E manual**:

```
⚠️ No se pudo leer saldo inicial - validación manual
📊 CALL (W/L/E): 
```

## 🐛 Troubleshooting

### Problema: OCR no detecta el saldo

**Solución**:
1. Verifica que tu pantalla esté clara y bien iluminada
2. Ajusta la zona ZONA_SALDO en config.json
3. Aumenta la resolución de captura en vision.py

### Problema: Tarda mucho en detectar cambio

**Solución**:
- Esperan máx 60 segundos, pero normalmente tarda 5-20 segundos
- Si es más lento, aumenta `max_intentos` a 120 (2 minutos)

### Problema: Detecta cambios incorrectos (falsos positivos)

**Solución**:
- La tolerancia está configurada en 0.01 USD
- Si tienes cambios muy pequeños, ajusta en `vision.py`:
```python
if abs(saldo_despues - saldo_antes) > 0.01:  # Cambiar 0.01 a 0.05, por ejemplo
```

## ✨ Ventajas

✅ **Más rápido**: No esperas a que el usuario escriba  
✅ **Menos errores**: OCR es más preciso que entrada manual  
✅ **Mejor logging**: Registra saldos exactos antes/después  
✅ **Fallback inteligente**: Vuelve a manual si falla OCR  
✅ **Compatible**: Funciona con cualquier plataforma (ajustando ZONA_SALDO)

## 📊 Integración con Modules Existentes

- ✅ **Masaniello**: Registra W/L automáticamente en el gestor
- ✅ **Logger**: Anota saldos exactos en logs
- ✅ **Historial S/R**: Guarda zonas después de cada operación
- ✅ **Brain IA**: Recolecta ejemplos para entrenar modelo

## 🔄 Código Relevante

```python
# En _validar_resultado_automatico():
1. saldo_antes = self.ojo_visual.obtener_saldo_pantalla()
2. self.mano.ejecutar_disparo(senal)  # CALL o PUT
3. # Esperar hasta 60 segundos
4. saldo_despues = self.ojo_visual.obtener_saldo_pantalla()
5. diferencia = saldo_despues - saldo_antes
6. resultado = 'W' if diferencia > 0 else ('L' if diferencia < 0 else 'E')
7. return resultado
```

## 🚀 Próximas Mejoras (Opcional)

- [ ] Integrar read de saldo desde API de la plataforma (más confiable que OCR)
- [ ] Webhook para recibir confirmación de operación
- [ ] Machine learning para predict time-to-completion
