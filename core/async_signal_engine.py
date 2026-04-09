"""Integración de SignalBrain con flujo asincrónico (no-bloqueante)."""

import asyncio
import threading
from typing import Optional, Callable, List, Tuple
from queue import Queue

from core.signal_brain import SignalBrain, SignalPhase
from core.technical_indicators import TechnicalIndicators
from core.vela_sync import VelaSync


class AsyncSignalEngine:
    """Motor de señales que funciona en thread separado para no bloquear captura de pantalla.

    Características:
        - Ejecuta la máquina de estados en background
        - Muestreo cada 0.2 segundos (configurable)
        - Non-blocking: no interfiere con mss/pyautogui
        - Callback cuando se dispara una señal
    """

    def __init__(self, timeframe: str = "M1", sample_interval: float = 0.2):
        self.brain = SignalBrain()
        self.vela_sync = VelaSync(timeframe=timeframe)
        self.sample_interval = sample_interval

        # Buffers thread-safe
        self.price_queue = Queue(maxsize=1000)
        self.ohlc_queue = Queue(maxsize=100)

        # Control
        self.running = False
        self.worker_thread = None

        # Callbacks
        self.on_signal_ready = None  # callable(senal_direction: str)
        self.on_alert_triggered = None  # callable(zone: str)

    def set_callbacks(self,
                      on_signal_ready: Optional[Callable] = None,
                      on_alert_triggered: Optional[Callable] = None) -> None:
        """Registra callbacks para eventos."""
        if on_signal_ready:
            self.on_signal_ready = on_signal_ready
        if on_alert_triggered:
            self.on_alert_triggered = on_alert_triggered

    def feed_price(self, precio: float) -> None:
        """Alimenta un nuevo precio (non-blocking).

        Llamar desde el thread principal sin problemas.
        """
        try:
            self.price_queue.put_nowait(precio)
        except Exception:
            pass  # Queue llena, ignorar

    def feed_ohlc(self, open_: float, high: float, low: float, close: float) -> None:
        """Alimenta datos OHLC de una vela completa.

        Llamar cuando se cierra una vela.
        """
        try:
            self.ohlc_queue.put_nowait((open_, high, low, close))
        except Exception:
            pass

    def start(self) -> None:
        """Inicia el motor de señales en background thread."""
        if self.running:
            return

        self.running = True
        self.worker_thread = threading.Thread(target=self._worker_loop, daemon=True)
        self.worker_thread.start()

    def stop(self) -> None:
        """Detiene el motor de señales"""
        self.running = False
        if self.worker_thread:
            self.worker_thread.join(timeout=5)

    def _worker_loop(self) -> None:
        """Loop principal que se ejecuta en background thread."""
        precio_buffer = []
        ohlc_buffer = []

        while self.running:
            # Recopilar nuevos precios
            while not self.price_queue.empty():
                try:
                    precio = self.price_queue.get_nowait()
                    precio_buffer.append(precio)
                    # Limitar buffer a últimos 100 precios
                    if len(precio_buffer) > 100:
                        precio_buffer = precio_buffer[-100:]
                except Exception:
                    break

            # Recopilar nuevas velas OHLC
            while not self.ohlc_queue.empty():
                try:
                    ohlc = self.ohlc_queue.get_nowait()
                    ohlc_buffer.append(ohlc)
                    # Limitar buffer a últimas 20 velas
                    if len(ohlc_buffer) > 20:
                        ohlc_buffer = ohlc_buffer[-20:]
                except Exception:
                    break

            # Ejecutar state machine
            if precio_buffer:
                self._process_signal(precio_buffer, ohlc_buffer)

            # Muestreo según intervalo configurado
            asyncio.run(self._sleep(self.sample_interval))

    async def _sleep(self, seconds: float) -> None:
        """Sleep async-compatible."""
        await asyncio.sleep(seconds)

    def _process_signal(self, precios: List[float],
                        ohlc_data: List[Tuple[float, float, float, float]]) -> None:
        """Procesa la máquina de estados."""

        if self.brain.phase == SignalPhase.IDLE:
            # FASE 1: Detectar alerta
            if self.brain.check_alert(precios):
                if self.on_alert_triggered:
                    self.on_alert_triggered(self.brain.alert_rsi_zone)

        elif self.brain.phase == SignalPhase.ALERT:
            # FASE 2: Esperar y confirmar próxima vela
            if ohlc_data:
                open_, high, low, close = ohlc_data[-1]
                if self.brain.check_confirmation(open_, close):
                    # FASE 3: Verificar volatilidad
                    if self.brain.signal_ready_to_fire(ohlc_data):
                        # Listo para disparar
                        senal = self._infer_signal_direction()
                        if self.on_signal_ready:
                            self.on_signal_ready(senal)

        elif self.brain.phase == SignalPhase.READY_TO_FIRE:
            # Verificar ventana de disparo
            tiempo_vela = self.vela_sync.segundos_hasta_cierre()
            tiempo_desde_apertura = self.vela_sync.duracion_segundos - int(tiempo_vela)

            if self.brain.can_fire_now(tiempo_desde_apertura):
                if self.on_signal_ready:
                    senal = self._infer_signal_direction()
                    self.on_signal_ready(senal)
                    self.brain.mark_as_fired()

        elif self.brain.phase == SignalPhase.FIRED:
            # Verificar expiración
            if self.brain.has_expired():
                self.brain.reset()

    def _infer_signal_direction(self) -> str:
        """Infiere si la señal es CALL o PUT basado en la zona RSI.

        En sobreventa (OVERSOLD) → esperar inversión alcista → CALL
        En sobrecompra (OVERBOUGHT) → esperar inversión bajista → PUT
        """
        if self.brain.alert_rsi_zone == 'OVERSOLD':
            return 'CALL'
        elif self.brain.alert_rsi_zone == 'OVERBOUGHT':
            return 'PUT'
        return 'UNKNOWN'

    def get_estado(self) -> dict:
        """Retorna estado actual de la máquina de estados."""
        estado = self.brain.get_estado()
        estado['worker_running'] = self.running
        return estado

    def reset_manually(self) -> None:
        """Reset manual de la máquina de estados (para debug/testing)."""
        self.brain.reset()


# ====================================================================== #
#  EJEMPLO DE USO CON CALLBACKS                                          #
# ====================================================================== #

if __name__ == '__main__':
    engine = AsyncSignalEngine(timeframe="M1", sample_interval=0.2)

    def on_alert(zone):
        print(f"🚨 ALERTA: {zone}")

    def on_ready_fire(senal):
        print(f"🎯 SIGNAL READY: {senal}")

    engine.set_callbacks(
        on_alert_triggered=on_alert,
        on_signal_ready=on_ready_fire
    )

    engine.start()

    # Simular flujo de precios
    precios_simulados = [100 + i * 0.1 for i in range(50)]
    for p in precios_simulados:
        engine.feed_price(p)
        # Simular OHLC cada 5 precios
        if precios_simulados.index(p) % 5 == 0 and precios_simulados.index(p) > 0:
            o = precios_simulados[precios_simulados.index(p) - 5]
            c = p
            h = max(precios_simulados[precios_simulados.index(p) - 5:precios_simulados.index(p)])
            l = min(precios_simulados[precios_simulados.index(p) - 5:precios_simulados.index(p)])
            engine.feed_ohlc(o, h, l, c)

    import time
    time.sleep(2)
    engine.stop()
