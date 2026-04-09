# Cambio Automático de Saldo con Teclado Numérico

## 🎯 Funcionalidad

El bot puede **cambiar automáticamente el saldo en la plataforma** sin intervención manual, usando:

1. **OCR visual** para verificar que el teclado está abierto
2. **Clicks aleatorios** en los botones numéricos
3. **Humanización** de las interacciones (latencias realistas)

## 🚀 Configuración Previa

### Paso 1: Configurar las Coordenadas del Teclado

Ejecuta el script interactivo para capturar las coordenadas:

```bash
source env/bin/activate
python tools/configurar_teclado.py
```

Este script te guiará para marcar:
- **Botones numéricos** (0-9)
- **Botón punto** (.)
- **Botón borrar** (backspace/delete)
- **Botón aceptar** (OK/confirmar)
- **Zona de detección** (donde aparece el texto "Ingrese nuevo saldo")
- **Zona de saldo** (donde está mostrado el saldo actual)

### Paso 2: Verificar Configuración

Después de ejecutar la configuración, verifica que se guardó correctamente:

```bash
python -c "from config.teclado_config import TECLADO_NUMERICO; from action.teclado_numerico import TecladoNumerico; t = TecladoNumerico(); t.mostrar_status()"
```

Deberías ver algo como:

```
📋 ESTADO DE CONFIGURACIÓN DEL TECLADO:
  Botones configurados: 13/13
  Botones OK: 0, 1, 2, 3, 4, 5, 6, 7, 8, 9, punto, borrar, aceptar
  Zona de detección: ✅ OK
```

## ⚙️ Flujo de Uso

### Uso Interactivo al Iniciar

Cuando ejecutes `python main.py`:

```bash
python main.py
```

El programa te preguntará:

```
👉 Introduce Saldo Inicial: 1000.50

💰 Saldo Inicial Registrado: $1000.50

¿Necesitas cambiar el saldo en la plataforma?
  [S] Sí, cambiar saldo
  [N] No, continuar con este saldo
  [Q] Salir de la sesión

👉 Opción: S
```

Si seleccionas **S**:

```
🔄 CAMBIO DE SALDO
==================================================
👉 Introduce nuevo saldo: 5000.00

⚠️ Verifica que:
  1. La plataforma está visible y enfocada
  2. El teclado numérico está configurado (tools/configurar_teclado.py)

Cambiando a: $5000.00

Presiona ENTER cuando esté listo para empezar...
```

### Proceso Automatizado

Una vez presionas ENTER:

```
🔄 Iniciando cambio de saldo a $5000.00...
  1️⃣ Click en zona de saldo @ (1720, 75)
  2️⃣ Verificando si teclado está abierto...
✅ Teclado abierto (detectado OCR: 'Calculadora')
  3️⃣ Escribiendo saldo...
📝 Escribiendo saldo: $5000.00
  Borrando contenido anterior...
  ✓ Click en 'borrar' @ (945, 510)
  ✓ Click en 'borrar' @ (943, 512)
  ✓ Click en 'borrar' @ (947, 508)
  Escribiendo dígitos...
  ✓ Click en '5' @ (745, 340)
  ✓ Click en '0' @ (725, 520)
  ✓ Click en '0' @ (722, 518)
  ✓ Click en '0' @ (728, 522)
  ✓ Click en 'punto' @ (765, 520)
  ✓ Click en '0' @ (723, 519)
  ✓ Click en '0' @ (726, 521)
  Confirmando (click en aceptar)...
  ✓ Click en 'aceptar' @ (965, 520)
✅ Saldo escrito: $5000.00
✅ Cambio de saldo completado
✅ Saldo actualizado a: $5000.00
```

## 🔍 Verificación Visual (OCR)

Para que el bot verifique que el teclado está abierto, busca la palabra **"Calculadora"**:

1. **OCR Lee automáticamente** la zona donde está el título
2. **Detecta "Calculadora"** → Teclado abierto ✅
3. **Si OCR falla** → Continúa de todas formas (fallback seguro)

Ejemplo visual:
```
┌─────────────────────────────┐
│ Calculadora  ← OCR DETECTA  │
├─────────────────────────────┤
│ $4.67                       │
│                             │
│ 7  8  9                    │
│ 4  5  6                    │
│ 1  2  3                    │
│ .  0  ← (X - borrar)       │
└─────────────────────────────┘
```

Si OCR tiene dificultades:
- Ajusta la "Zona de Detección" para que capture todo el título
- Verifica que la letra sea clara y visible
- Los mismos botones también funcionan como verificación visual indirecta

## 🎨 Humanización de Clicks

El bot realiza clicks **realistas**:

- ✅ Click en **posición aleatoria dentro del botón** (no siempre en el centro)
- ✅ **Latencia entre clicks** (0.1-0.3 segundos)
- ✅ **Pausa entre dígitos** (0.15-0.35 segundos)
- ✅ **Navegación suave** (no instantánea)

Esto hace que sea **indistinguible de un click humano**.

## 🐛 Troubleshooting

### Problema: "Botón no configurado"

```
❌ Botón '5' no configurado
```

**Solución**: Ejecuta nuevamente:
```bash
python tools/configurar_teclado.py
```

Y asegúrate de capturar TODOS los botones.

### Problema: "Teclado NO detectado"

```
⚠️ Teclado NO detectado (OCR: 'Loading platform...')
```

**Solución**:
1. La zona de detección debe capturar exactamente el título "Calculadora"
2. Asegúrate que en el script de configuración capturaste bien:
   - Esquina superior izquierda del texto "Calculadora"
   - Esquina inferior derecha del mismo texto
3. Si el OCR sigue sin detectarlo, **continúa de todas formas** (el bot tiene fallback)
4. Verifica que el título está visible y legible en la pantalla

### Problema: Clicks en posición incorrecta

Si los clicks van fuera del botón:
1. Recaptura las coordenadas con más precisión
2. Los clics deben estar **completamente dentro** del botón cuadrado

## 🔧 Configuración Avanzada

### Ajustar Palabras Clave de Detección

En `config/teclado_config.py`:

```python
"texto_esperar": ["Ingrese", "numerico", "saldo", "nuevo", "balance"]
```

### Ajustar Tolerancia de Click

En `action/teclado_numerico.py`:

```python
# Línea ~92 - Aumenta rango si los clics van fuera
x = random.randint(
    boton_coords['left'],
    boton_coords['left'] + boton_coords['width']
)
```

### Ajustar Latencia Entre Clicks

En `action/teclado_numerico.py`:

```python
# Línea ~99 - Cambiar latencia
time.sleep(random.uniform(0.1, 0.3))  # Cambiar a (0.3, 0.6) para más lento
```

## 📊 Ejemplo de Config Completa

Una vez configurado, `config/teclado_config.py` debe verse así:

```python
TECLADO_NUMERICO = {
    "botones": {
        "0": {"top": 515, "left": 720, "width": 50, "height": 50},
        "1": {"top": 285, "left": 640, "width": 50, "height": 50},
        "2": {"top": 285, "left": 720, "width": 50, "height": 50},
        "3": {"top": 285, "left": 800, "width": 50, "height": 50},
        "4": {"top": 345, "left": 640, "width": 50, "height": 50},
        "5": {"top": 345, "left": 720, "width": 50, "height": 50},
        "6": {"top": 345, "left": 800, "width": 50, "height": 50},
        "7": {"top": 405, "left": 640, "width": 50, "height": 50},
        "8": {"top": 405, "left": 720, "width": 50, "height": 50},
        "9": {"top": 405, "left": 800, "width": 50, "height": 50},
        "punto": {"top": 515, "left": 800, "width": 50, "height": 50},
        "borrar": {"top": 460, "left": 800, "width": 50, "height": 50},
        "aceptar": {"top": 515, "left": 880, "width": 50, "height": 50}
    },
    "verificacion_ocr": {
        "zona_deteccion": {"top": 60, "left": 20, "width": 280, "height": 40},
        "texto_esperar": ["Calculadora"]  # ← Detecta palabra "Calculadora"
    }
}
```

## 🚀 Próximo Paso

Una vez configurado, el bot puede usar esto **sin intervención manual**. Próximas mejoras:

- [ ] Integrar OCR de saldo actual para validar cambio
- [ ] Reintentos automáticos si falla un click
- [ ] Cambio de saldo durante la sesión con hotkey
