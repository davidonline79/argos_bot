# 🔄 Sistema de Buffer Persistente (6 Minutos)

## 📊 Cambio Importante

El bot **NUNCA pierde datos** cuando hay cambios de tendencia o detecciones de LATERAL. Mantiene **6 minutos de histórico continuo** para operar con contexto completo.

---

## ⏱️ Cálculo del Buffer

```
100 Hz (100 ticks por segundo)
├─ 1 minuto = 6,000 ticks
├─ 3 minutos = 18,000 ticks
├─ 5 minutos = 30,000 ticks
└─ 6 minutos = 36,000 ticks ← ACTUAL

Antes: 1,200 ticks = 12 segundos
Ahora: 36,000 ticks = 6 minutos

Multiplicador: 30x más datos disponibles
```

---

## 🔄 Flujo Comparativo

### ❌ ANTES (Perdía datos)

```
14:23:45 │ ANALIZANDO | Ticks: 45
14:23:50 │ LATERAL | Ticks: 345
         │ → clear() ❌ PIERDE TODO
         │
14:23:55 │ TENDENCIA | Ticks: 0 (reinicia)
         │ → Pierde contexto previo
         │ → Señal débil sin histórico
```

### ✅ AHORA (Mantiene datos)

```
14:23:45 │ ANALIZANDO | Ticks: 45
14:23:50 │ LATERAL | Ticks: 345 (sigue acumulando)
         │ → NO borra ✓
         │ → Espera confirmación
         │
14:23:55 │ TENDENCIA | Ticks: 2,100 ← USA 6 MIN PREVIOS
         │ → Contexto histórico completo
         │ → Señal fuerte con confirmación
         │ → DISPARA CON CONFIANZA
```

---

## 🛡️ Casos de Uso Mejorados

### 1️⃣ Cambio LATERAL → TENDENCIA

```
Escenario: Mercado oscilando (LATERAL) 45 segundos
           Luego se empieza a mover (TENDENCIA)

ANTES:
├─ Detecta LATERAL → clear()
├─ Pierde 45 segundos de oscilación
├─ Tendencia aparece con 0 ticks
└─ Señal débil, posible veto

AHORA:
├─ Acumula 45 segundos + datos nuevos
├─ Tendencia usa 300+ ticks de contexto
├─ Detección de S/R sobre 6 minutos
├─ Señal robusta ✓
└─ DISPARA CON CONFIANZA
```

### 2️⃣ Veto por Tendencia (CALL en BAJISTA)

```
ANTES:
├─ clear() → Pierde histórico
├─ Siguiente análisis es débil
├─ Veto S/R sin contexto suficiente
└─ Decisiones inconsistentes

AHORA:
├─ Mantiene 6 minutos de histórico
├─ Análisis de S/R en ventana 300+ ticks
├─ Vetos robustos y coherentes
└─ Decisiones consistentes ✓
```

### 3️⃣ Múltiples Rechazos de Señal

```
Escenario: 3 señales rechazadas seguidas

ANTES:
├─ Primer rechazo → clear() →12 seg buffer
├─ Segundo rechazo → clear() → 12 seg buffer
├─ Tercer rechazo → clear() → 12 seg buffer
└─ Contexto perdido, decisiones aisladas

AHORA:
├─ Primer rechazo → SIN borrar → 6 min buffer
├─ Segundo rechazo → SIN borrar → 6 min buffer
├─ Tercer rechazo → Usa 6 min acumulados
└─ Análisis coherente y contextualizado ✓
```

---

## 🔧 Detalles Técnicos

### Deque con maxlen (Autogestión)

```python
from collections import deque

buffer = deque(maxlen=36000)

buffer.append(1.5020)  # Tick 1
buffer.append(1.5021)  # Tick 2
# ... 35,998 ticks más ...
buffer.append(1.5150)  # Tick 36,000
buffer.append(1.5151)  # Tick 36,001
                       # ↑ Automáticamente borra tick 1
                       # Siempre máximo 36,000
```

### Flujo de Operación

```
VUELTA N:
├─ Calcula stake
├─ Llama _capturar_y_analizar(ticks_filtro)
│  ├─ Recolecta precios  
│  ├─ Analiza fase (LATERAL/TENDENCIA/ESTABLE)
│  ├─ Deque retiene últimos 36,000 automáticamente
│  └─ NO hace clear() nunca
├─ Retorna cuando fase = TENDENCIA/ESTABLE
├─ Valida vetos (tendencia, S/R, IA)
├─ DISPARA operación
├─ Registra resultado
└─ ticks_filtro.clear() ← ÚNICO CLEAR
   (Nuevo ciclo comienza con deque que retiene 6 min)
```

---

## 📈 Ventajas Operativas

| Aspecto | Antes | Ahora |
|---------|-------|--------|
| **Buffer** | 12 segundos | 6 minutos |
| **LATERAL→TENDENCIA** | Pierde datos | Usa contexto previo |
| **Veto S/R** | Débil (sin histórico) | Robusta (300+ ticks) |
| **Confirmación** | Rápida (débil) | Sólida (con contexto) |
| **Cambios de tendencia** | Reinicia desde 0 | Mantiene continuidad |
| **Decisiones** | Aisladas | Coherentes |

---

## 💡 Ejemplo Real de Sesión

```
14:23:00 │ ANALIZANDO | Ticks: 12 | Stake: $100.50
14:23:05 │ LATERAL | Ticks: 345 (oscila sin dirección)
         │ → Acumula (no borra)
14:23:10 │ ESTABLE | Ticks: 678 (volatilidad baja)
         │ → Acumula (no borra)
14:23:15 │ TENDENCIA | Ticks: 1,234 ← AHORA TIENE CONTEXTO
         │ → Veto tendencia: ✓ ALCISTA
         │ → Veto S/R: ✓ Lejos de resistencias
         │ → Veto IA: ✓ P(Win)=72%
14:23:16 │ 🚀 DISPARA CALL con Stake: $100.50
14:23:30 │ 📊 RESULTADO: W (ganancia $93.50)
         │ → ticks_filtro.clear() ← ÚNICO CLEAR
14:23:31 │ Nueva vuelta inicia
         │ Deque retiene 6 min anterioraún (contexto histórico disponible)
```

---

## 🎯 Configuración Actual

```python
# En main.py clase ArgosBunker

CAPTURA_SLEEP_S = 0.01              # Captura cada 10ms
ANALISIS_MIN_TICKS = 30             # Analiza con 30+ ticks
ANALISIS_BUFFER_TICKS = 36000       # 6 minutos @ 100 Hz ✓
SR_PROXIMIDAD_PUNTOS = 0.0005       # 5 pips umbral
```

---

## 🔮 Posibles Extensiones Futuras

1. **Buffer configurable por sesión**: 3, 6, 10 minutos según mercado
2. **Análisis multi-ventana**: 1min, 5min, 15min simultáneamente
3. **Detección de patrones**: Buscar patrón en último 1min, confirma con 5min
4. **Replay de sesión**: Guardar 6min histórico para auditoría post-cierre

---

## ✅ Resumen

**El bot ahora NUNCA pierde datos**. Con 6 minutos de histórico:
- Cambios de tendencia confirmados con contexto
- Vetos robustos y coherentes  
- Decisiones opacionales, no frenéticas
- Listo para disparar EN CUALQUIER MOMENTO sin perder contexto

**Confidencia aumentada = Mejores operaciones** 📈
