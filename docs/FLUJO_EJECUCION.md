# Flujo de Ejecución del ArgosBunker

## 1. Punto de Entrada (`main.py`)
1. Adquiere un lock de instancia única para evitar múltiples ejecuciones
2. Valida la configuración básica
3. Verifica que el navegador externo de depuración esté activo
4. Inicia la instancia de `ArgosBunker`

## 2. Inicialización (`ArgosBunker.__init__`)
### 2.1. Configuración de Componentes
- **Percepción**: 
  - `BrowserEye` (ojo_radar): Interfaz con el navegador para obtener datos de precios en tiempo real
  - `AssetVerifier` (ojo_visual): Verificación de elementos visuales mediante OCR
- **Acción**:
  - `CyborgHand` (mano): Control del mouse para hacer clic en elementos específicos
  - `TecladoNumerico` (teclado): Envío de secuencias de teclado para modificar valores de apuesta
- **Estrategia**:
  - Selecciona estrategia basada en configuración o input del usuario
  - Inicializa estrategias específicas (Inercia, InerciaRSI, IAPedro, Vortex) con sus parámetros
  - Configura listener de Telegram para estrategias que lo requieran (IAPedro)
- **Análisis de Mercado**:
  - `MarketFilter`: Filtro de condiciones de mercado
  - `SRDetector`: Detector de niveles de soporte y resistencia
  - `HistoricoZonasSR`: Historial de zonas SR
  - `VelaSync`: Sincronización con marcos temporales de velas
- **Motores Especializados**:
  - `BunkerEngine`: Motor principal de estrategia
  - `CapturaEngine`: Motor de captura de datos
  - `VetoEngine`: Sistema de vetos de operaciones
  - `ResultadoValidator`: Validador de resultados de operaciones
  - `OperacionPipeline`: Pipeline de procesamiento de operaciones
- **Gestión y Estado**:
  - `SessionManager`: Gestión de sesión y entrada de saldo inicial
  - `MasanielloNormal`: Gestor de apuestas según algoritmo Masaniello
  - `ControlBridge`: Comunicación con consola de control externa
  - `ArgosLogger`: Sistema de logging
  - `TUIView`: Interfaz de usuario terminal
  - `RecolectorIA` y `SignalValidatorIA`: Componentes de IA para validación de señales

### 2.2. Estado de Sesión Inicial
- Variables de control de parada, pausa y comandos
- Contadores de operaciones, vueltas y estado del par actual
- Configuración de riesgos (stop loss, take profit de sesión)
- Estado inicial: "Inicializando sesión"

## 3. Ejecución Principal (`iniciar()`)

### 3.1. Preparación Inicial
1. Establece activo esperado en WebSocket
2. Registra tiempo de inicio de sesión
3. Muestra información de sincronización de velas
4. Obtiene saldo inicial mediante `SessionManager.pedir_saldo()`
5. Configura Masaniello con inputs interactivos:
   - Pregunta configuración Masaniello (totales/objetivo)
   - Pregunta riesgo de sesión (stop loss/take profit)
6. Inicializa gestor Masaniello
7. Publica estado inicial a través de control bridge
8. Activa lectura de teclas para controles en tiempo real
9. Selecciona par inicial aleatorio (OTC con payout >= 92%)
10. Valida sincronización del par inicial
11. Asegura configuración de tiempo de operación según estrategia
12. Inicializa `OperacionPipeline` con todos los componentes
13. Inicia captura de datos en background

### 3.2. Bucle Principal de Operaciones
El bucle principal continúa hasta que se solicita salida:

#### 3.2.1. Procesamiento de Comandos
- Verifica comandos desde consola de control (pausa, reanudación, cambio de par, configuración, parada)

#### 3.2.2. Actualización de Reloj de Velas
- Sincroniza estado de vela con el sistema
- Detecta eventos de apertura/cierre de velas

#### 3.2.3. Manejo de Pausa
- Procesa callbacks de pausa (teclado 'p' para pausar, 'r' para reanudar, 'q' para salir)
- Espera mientras está pausado si es necesario

#### 3.2.4. Rotación por Tiempo
- Verifica si se ha excedido el tiempo máximo en el par actual (10-15 minutos aleatorios)
- Si es así, rota a un nuevo par

#### 3.2.5. Procesamiento de Vuelta
1. Calcula stake usando el gestor Masaniello
2. Si el stake indica éxito de vuelta (string con "EXITOSA"):
   - Cierra la vuelta y actualiza historial
   - Si fue exitosa, rota par por vuelta ganada
   - Continúa al siguiente ciclo
3. Prepara importe en el teclado numerico
4. Recopila ticks WebSocket para disparo directo
5. Renderiza estado actual en UI
6. Verifica condiciones de detención de sesión (stop loss/take profit alcanzados)
7. Si se debe detener, pausa operativa y continúa
8. Vuelve a procesar comandos y verificar pausa
9. Valida/ajusta tiempo de operación según estrategia activa
10. Busca señal de entrada:
    - Genera señal desde la estrategia
    - Maneja casos especiales: "ROTAR_PAR" (estrategia estancada) o señal nula
    - Para Vortex: rota par si no hay señal por 3 minutos
11. Confirma disparo (puede solicitar interacción)
12. Marca operación como en curso
13. Ejecuta pipeline de operación:
    - Valida señal
    - Aplica vetos
    - Valida con IA
    - Ejecuta operación
    - Valida resultado
14. Procesa resultado de operación:
    - Incrementa contador de operaciones cerradas
    - Limpia estado de estrategia si es IAPedro
    - Verifica/sincroniza par post-operación
    - Actualiza contadores de primer disparo
    - Determina si se debe rotar par por resultados
    - Verifica condiciones de detención nuevamente
    - Calcula stake siguiente
    - Ejecuta periodo de descanso operativo

#### 3.2.6. Descanso Operativo
- Calcula tiempo de descanso aleatorio basado en estrategia
- Programa preparación de apuesta (stake) durante el descanso
- Programa preparación de foco antes del disparo
- Programa revisiones de panel de operaciones (probabilidad mayor tras pérdidas)
- Durante el descanso:
  - Procesa comandos de control
  - Prepara importe y verifica tiempo de operación en momentos programados
  - Prepara foco cuando faltan pocos segundos
  - Realiza revisiones de operaciones programadas
  - Aplica cambios de estrategia/par desde Telegram después de revisiones
  - Renderiza estado de descanso
- Finaliza descanso y continúa el bucle

### 3.3. Limpieza Final
- Marca solicitud de salida
- Registra evento de detención
- Publica estado final de detenido

## 4. Flujo de Control de Estado

### 4.1. Estados Operativos Principales
- "Inicializando sesión"
- "Seleccionando par inicial aleatorio" 
- "Saldo inicial registrado"
- Varias fases durante el procesamiento de operaciones (calculando stake, recopilando ticks, etc.)
- "Operativa detenida: [motivo]"
- "Descanso mercado: [segundos]s"
- "Revisando panel de operaciones"
- "Rotando a par: [nombre]"
- "Esperando senal de entrada"
- "Operacion en curso"
- "STANDBY" (espera inicial para activación manual)
- "DESCANSO"
- "DETENIDO"

### 4.2. Controles de Pausa
- Pausa manual mediante tecla 'p' o comando de consola
- Pausa automática al alcanzar límites de stop loss/take profit
- Pausa durante periodo de descanso
- Reanudación mediante tecla 'r' o comando de consola
- Salida mediante tecla 'q' o comando de consola

### 4.3. Mecanismos de Rotación de Par
1. Selección inicial aleatoria (OTC >= 92% payout)
2. Por tiempo en par excedido (10-15 min aleatorios)
3. Por estrategia estancada (Vortex sin señal > 3 min)
4. Por vuelta ganada
5. Por resultados desfavorables (2 pérdidas consecutivas o 3 totales en mismo par)
6. Por solicitud externa (consola de control o Telegram)
7. Por volatilidad o condiciones de mercado detectadas por vetos

## 5. Componentes Clave y Responsabilidades

### 5.1. Percepción
- **BrowserEye**: Conexión WebSocket al navegador para datos de precios en tiempo real
- **AssetVerifier**: Uso de OCR y template matching para leer información visual del interfaces

### 5.2. Acción
- **CyborgHand**: Control preciso del mouse para hacer clic en elementos específicos
- **TecladoNumerico**: Envío de secuencias de teclado para modificar valores de apuesta

### 5.3. Estrategias
Cada estrategia implementa:
- `generar_senal(ventana_ticks) -> Señal | None`
- Manejo interno de estado cuando es necesario
- Limpieza de estado entre operaciones (para IAPedro)

### 5.4. Gestión de Riesgo
- **Masaniello**: Algoritmo de progresión de apuestas para alcanzar objetivo con límite de pérdidas
- **Stop Loss/Take Profit de Sesión**: Límites globales de sesión
- **Vetos**: Filtros basados en SR, volatilidad, condiciones de mercado
- **Validación IA**: Segundo nivel de validación de señales usando modelos de ML

### 5.5. Infraestructura
- **ControlBridge**: Comunicación bidireccional con consola de control externa
- **Sistema de Logging**: Registro detallado de todas las operaciones y eventos
- **TUIView**: Interfaz de terminal en tiempo real showing estado, estadísticas y historial

## 6. Puntos de Extensión

1. **Nuevas Estrategias**: Añadir nuevos archivos en `core/estrategias/` siguiendo la interfaz base
2. **Nuevos Vetos**: Extender `VetoEngine` con nuevas condiciones de filtrado
3. **Mejoras de Percepción**: Mejorar `BrowserEye` o `AssetVerifier` para nuevos tipos de datos o interfaces
4. **Nuevos Componentes de IA**: Extender `RecolectorIA` y `SignalValidatorIA` para nuevos modelos o características
5. **Integraciones de Notificación**: Añadir más canales además de Telegram para alertas y control
6. **Mejoras de UI/UX**: Mejorar `TUIView` o añadir nuevas formas de visualización de datos