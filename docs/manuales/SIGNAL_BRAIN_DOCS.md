"""
================================================================================
                    SIGNAL BRAIN - DOCUMENTACIÓN TÉCNICA
================================================================================

DESCRIPCIÓN GENERAL
===================
SignalBrain es un motor de análisis técnico basado en máquina de estados que
implementa lógica compleja de trading con 3 fases de validación:

1. DETECCIÓN DE ALERTA (Zig Zag + RSI)
2. CONFIRMACIÓN DE DIRECCIÓN (Color de vela)
3. FILTRO DE VOLATILIDAD (Tamaño relativo de vela)

El motor está diseñado para funcionar de forma asincrónica sin bloquear
procesos críticos como captura de pantalla (mss) o ejecución de órdenes (pyautogui).


COMPONENTES
===========

1. TechnicalIndicators (core/technical_indicators.py)
   - RSI (Relative Strength Index): Momentum de 14 períodos
   - Zig Zag: Detector de picos y valles
   - Análisis de velas: Color y tamaño de cuerpo
   
2. SignalBrain (core/signal_brain.py)
   - Máquina de estados de 3 fases
   - Validación de señales
   - Control de ventanas de disparo
   
3. AsyncSignalEngine (core/async_signal_engine.py)
   - Ejecución en thread separado
   - Interface no-bloqueante con callbacks
   - Gestión de buffers thread-safe


FASES DE LA MÁQUINA DE ESTADOS
================================

FASE 1: ALERTA (SignalPhase.ALERT)
──────────────────────────────────
Condiciones:
  ✓ Zig Zag detecta un nuevo vértice (HIGH o LOW)
  ✓ RSI está en zona extrema:
    • SI vértice es HIGH → RSI > 70 (SOBRECOMPRA)
    • SI vértice es LOW  → RSI < 30 (SOBREVENTA)

Método: brain.check_alert(precios: List[float]) → bool

Ejemplo:
    precios = [100, 101, 102, 103, 104, 105, 104, 103]  # Sobrecompra
    alerta = brain.check_alert(precios)
    
    if alerta:
        print(f"Zona RSI: {brain.alert_rsi_zone}")  # "OVERBOUGHT"


FASE 2: CONFIRMACIÓN (Validación de vela)
───────────────────────────────────────────
Condiciones:
  En SOBRECOMPRA (alert_rsi_zone == 'OVERBOUGHT'):
    ✓ Vela de confirmación DEBE ser ROJA (close < open)
    
  En SOBREVENTA (alert_rsi_zone == 'OVERSOLD'):
    ✓ Vela de confirmación DEBE ser VERDE (close > open)

Método: brain.check_confirmation(open_price, close_price) → bool

Ejemplo:
    # Tras alertarse en sobrecompra
    confirmado = brain.check_confirmation(open_price=110, close_price=105)
    if confirmado:
        print("✓ Vela roja confirma sobrecompra")


FASE 3: FILTRO DE VOLATILIDAD
──────────────────────────────
Umbral: Vela de confirmación > 150% del promedio de últimas 5 velas
        Si se supera → RECHAZAR SEÑAL (mucha volatilidad)

Método: brain.is_too_volatile(ohlc_data: List[Tuple]) → bool

Ejemplo:
    ohlc_data = [
        (100, 102, 98, 101),   # Vela 1: cuerpo = 1
        (101, 103, 99, 102),   # Vela 2: cuerpo = 1
        (102, 104, 100, 103),  # Vela 3: cuerpo = 1
        (103, 105, 101, 104),  # Vela 4: cuerpo = 1
        (104, 106, 102, 105),  # Vela 5: cuerpo = 1 (promedio = 1)
        (105, 110, 100, 108.5) # Vela 6: cuerpo = 3.5 (> 150% * 1)
    ]
    
    if brain.is_too_volatile(ohlc_data):
        print("✗ Vela demasiado grande, señal rechazada")


VENTANA DE DISPARO
===================
Requisitos:
  • Estado: SignalPhase.READY_TO_FIRE
  • Tiempo: Solo en primeros 10 segundos de una vela
  • Expiración: 3 segundos después del disparo (mark_as_fired)

Métodos:
  - brain.can_fire_now(segundos_desde_apertura) → bool
  - brain.mark_as_fired() → None
  - brain.has_expired() → bool

Ejemplo:
    if brain.phase == SignalPhase.READY_TO_FIRE:
        tiempo_vela = sync.segundos_hasta_cierre()
        tiempo_desde_apertura = 60 - tiempo_vela
        
        if brain.can_fire_now(tiempo_desde_apertura):
            # EJECUTAR OPERACIÓN
            brain.mark_as_fired()
            
            # Esperar a que expire
            if brain.has_expired():
                brain.reset()


INTEGRACIÓN ASINCRÓNICA
=======================
AsyncSignalEngine maneja la máquina de estados en thread separado
sin bloquear operaciones críticas:

    from core.async_signal_engine import AsyncSignalEngine
    
    engine = AsyncSignalEngine(timeframe="M1", sample_interval=0.2)
    
    # Registrar callbacks
    def on_alert(zone):
        print(f"🚨 ALERTA: {zone}")
    
    def on_ready(senal):
        print(f"🎯 SIGNAL: {senal}")
    
    engine.set_callbacks(
        on_alert_triggered=on_alert,
        on_signal_ready=on_ready
    )
    
    engine.start()
    
    # En loop principal (sin bloqueo):
    nuevos_precios = capturar_precios()  # mss
    for precio in nuevos_precios:
        engine.feed_price(precio)
    
    # Cuando cierra vela:
    o, h, l, c = obtener_vela_cerrada()
    engine.feed_ohlc(o, h, l, c)
    
    engine.stop()


CONFIGURACIÓN DE INDICADORES
=============================
RSI_PERIODO = 14          # Período del RSI
RSI_SOBRECOMPRA = 70      # Umbral superior
RSI_SOBREVENTA = 30       # Umbral inferior

ZIG_ZAG_MIN = 5.0         # % mínimo de cambio
ZIG_ZAG_MAX = 6.0         # % máximo de cambio
ZIG_ZAG_TICKS = 3         # Puntos mínimos entre vértices

VOLATILITY_THRESHOLD = 1.5    # 150% del promedio
VOLATILITY_LOOKBACK = 5       # Últimas 5 velas

FIRE_WINDOW_SECONDS = 10      # Ventana de disparo
EXPIRATION_SECONDS = 3        # Tiempo de expiración


EJEMPLO COMPLETO
================

from core.signal_brain import SignalBrain, SignalPhase
from core.async_signal_engine import AsyncSignalEngine

# Crear engine
engine = AsyncSignalEngine(timeframe="M1")

# Loop de trading
engine.start()

while True:
    # Capturar precios (sin bloqueo)
    precios = obtener_precios()  # mss
    
    for precio in precios:
        engine.feed_price(precio)
    
    # Cada vela cerrada
    if vela_cerrada:
        engine.feed_ohlc(open, high, low, close)
    
    # Verificar estado (opcional)
    estado = engine.get_estado()
    if estado['phase'] == 'READY_TO_FIRE':
        # Listo para operar
        pass

engine.stop()


TESTING
=======
Incluidos 21 tests exhaustivos:
  • RSI en sobrecompra/sobreventa
  • Zig Zag detecta picos/valles
  • Validación de colores de vela
  • Filtro de volatilidad
  • Estado machine transitions
  • Ventana de disparo
  • Expiración de operaciones

Ejecutar:
    pytest tests/test_signal_brain.py -v


NOTAS DE IMPLEMENTACIÓN
=======================
• Thread-safe: Usa Queue para comunicación entre threads
• Non-blocking: No interfiere con mss/pyautogui
• Flexible: Callbacks permiten integración con cualquier broker
• Determinístico: Máquina de estados predecible
• Testeable: 100% de cobertura con tests


LICENCIA
========
Propietario - Argos Trading Bot
================================================================================
"""

if __name__ == '__main__':
    print(__doc__)
