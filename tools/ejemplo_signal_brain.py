#!/usr/bin/env python3
"""
Ejemplo práctico de integración de SignalBrain en el bot existente.

Este script muestra cómo incorporar la lógica de señal sin interrumpir
el flujo de captura y ejecución existentes.
"""

import sys
sys.path.insert(0, '/media/argos/chemita/argos_bot')

from datetime import datetime
from core.async_signal_engine import AsyncSignalEngine
from core.signal_brain import SignalPhase


class ArgosBotWithSignalBrain:
    """Versión extendida del bot Argos con soporte de SignalBrain."""

    def __init__(self, timeframe: str = "M1"):
        # Inicializar motor de señales
        self.signal_engine = AsyncSignalEngine(timeframe=timeframe, sample_interval=0.2)

        # Estado
        self.ultima_senal = None
        self.ultima_senal_tiempo = None
        self.operaciones_por_senal = []

        # Registrar callbacks
        self.signal_engine.set_callbacks(
            on_alert_triggered=self._on_alert,
            on_signal_ready=self._on_signal_ready
        )

    def _on_alert(self, zone: str) -> None:
        """Callback cuando se detecta alerta de RSI."""
        ts = datetime.now().strftime("%H:%M:%S")
        print(f"\n[{ts}] 🚨 ALERTA RSI: {zone}")
        if zone == 'OVERBOUGHT':
            print("   → Esperando vela ROJA para confirmar caída")
        else:
            print("   → Esperando vela VERDE para confirmar subida")

    def _on_signal_ready(self, senal: str) -> None:
        """Callback cuando la señal está lista para disparar."""
        ts = datetime.now().strftime("%H:%M:%S")
        print(f"\n[{ts}] 🎯 SIGNAL READY: {senal}")
        self.ultima_senal = senal
        self.ultima_senal_tiempo = ts

        # AQUÍ INTEGRAR CON OPERATIVA EXISTENTE
        # 1. Cambiar stake con teclado numérico
        # 2. Disparar con CyborgHand.ejecutar_disparo(senal)
        # 3. Esperar resultado con ResultadoValidator

    def iniciar(self) -> None:
        """Inicia el motor de señales."""
        self.signal_engine.start()
        print("✓ Signal Brain iniciado en background")

    def detener(self) -> None:
        """Detiene el motor de señales."""
        self.signal_engine.stop()
        print("✓ Signal Brain detenido")

    def procesar_precio(self, precio: float) -> None:
        """Procesa un nuevo precio (llamar en loop principal sin bloqueo)."""
        self.signal_engine.feed_price(precio)

    def procesar_vela_cerrada(self, open_: float, high: float, low: float, close: float) -> None:
        """Procesa vela cerrada (llamar cuando cierra vela)."""
        self.signal_engine.feed_ohlc(open_, high, low, close)

    def obtener_estado_senal(self) -> dict:
        """Devuelve estado actual del motor de señales."""
        return self.signal_engine.get_estado()

    def mostrar_dashboard(self) -> None:
        """Imprime dashboard con estado actual."""
        estado = self.obtener_estado_senal()
        print("\n" + "=" * 60)
        print("📊 SIGNAL BRAIN DASHBOARD")
        print("=" * 60)
        print(f"Estado: {estado['phase']}")
        print(f"Zona RSI: {estado['alert_rsi_zone']}")
        if self.ultima_senal:
            print(f"Última señal: {self.ultima_senal} ({self.ultima_senal_tiempo})")
        print("=" * 60)


# ============================================================================ #
#  DEMOSTRACIÓN                                                              #
# ============================================================================ #

def demo_simulado():
    """Demostración con datos simulados."""
    print("\n" + "=" * 70)
    print("DEMOSTRACIÓN: Integración de SignalBrain en Argos Bot")
    print("=" * 70)

    bot = ArgosBotWithSignalBrain(timeframe="M1")
    bot.iniciar()

    # Simular captura de precios (sobrecompra)
    print("\n1️⃣  Capturando precios en sobrecompra...")
    precios_sobrecompra = [100 + i * 0.6 for i in range(30)]
    
    for i, precio in enumerate(precios_sobrecompra):
        bot.procesar_precio(precio)
        if (i + 1) % 10 == 0:
            print(f"   {i+1} precios procesados: {precio:.2f}")

    # Simular vela de confirmación ROJA (cierre < apertura)
    print("\n2️⃣  Vela de confirmación cerrada como ROJA...")
    bot.procesar_vela_cerrada(
        open_=106.0,
        high=107.0,
        low=105.0,
        close=105.5  # Roja: close < open
    )

    # Mostrar estado
    bot.mostrar_dashboard()

    # Simular vela pequeña (pasa filtro volatilidad)
    print("\n3️⃣  Vela confirma tamaño normal (pasa volatilidad)...")
    bot.procesar_vela_cerrada(
        open_=105.5,
        high=105.8,
        low=105.2,
        close=105.7
    )

    print("\n✅ Demo completada")
    bot.detener()


def demo_flujo_operativo():
    """Demostración del flujo operativo completo."""
    print("\n" + "=" * 70)
    print("FLUJO OPERATIVO COMPLETO")
    print("=" * 70)

    bot = ArgosBotWithSignalBrain(timeframe="M1")
    bot.iniciar()

    print("""
    Secuencia:
    ---------
    1. Signal Brain detecta RSI extremo + Zig Zag
    2. Espera siguiente vela para confirmar dirección
    3. Valida que vela tenga tamaño normal (no "mucha vela")
    4. EMITE SEÑAL READY cuando todo OK
    5. Disparo ocurre en primeros 10 segundos de vela siguiente
    6. Operación expira 3 segundos después del disparo
    """)

    print("🔄 Simulando flujo...\n")

    estado = bot.obtener_estado_senal()
    print(f"Estado inicial: {estado['phase']}")

    bot.detener()


# ============================================================================ #
#  INTEGRACIÓN CON CÓDIGO EXISTENTE                                          #
# ============================================================================ #

def ejemplo_integracion_main():
    """Cómo integrar SignalBrain en main.py."""
    print("""
# En main.py, en la clase ArgosBunker:

def __init__(self):
    # ... código existente ...
    
    # Añadir motor de señales
    self.signal_brain = AsyncSignalEngine(timeframe=cfg.TIMEFRAME)
    self.signal_brain.set_callbacks(
        on_signal_ready=self._handle_signal_ready
    )

def iniciar(self):
    self.signal_brain.start()
    # ... loop existente ...

def _handle_signal_ready(self, senal):
    # Ejecutar operación con senal (CALL/PUT)
    self.teclado.cambiar_saldo(stake)
    self.mano.ejecutar_disparo(senal)
    res = self.resultado_validator.validar(senal, stake)

def capturar_loop(self):
    # En tu loop principal:
    while True:
        precios = capturar_precios()  # mss
        for precio in precios:
            self.signal_brain.feed_price(precio)
        
        if vela_cerrada:
            self.signal_brain.feed_ohlc(o, h, l, c)
""")


if __name__ == '__main__':
    demo_simulado()
    print("\n" + "-" * 70)
    demo_flujo_operativo()
