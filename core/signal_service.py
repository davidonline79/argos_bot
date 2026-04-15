"""Servicio separado para la generación y espera de señales de trading."""

import time
from datetime import datetime
from typing import Optional, Tuple, List, Callable


class SignalService:
    """Servicio responsable de esperar y generar señales de trading.
    
    Encapsula la lógica anteriormente en BunkerEngine.esperar_senal.
    """
    
    def __init__(self, ojo_radar, ojo_visual, estrategia, velas, on_vela_cerrada=None):
        self.ojo_radar = ojo_radar
        self.ojo_visual = ojo_visual
        self.estrategia = estrategia
        self._velas = velas
        # Callback opcional para notificar vela cerrada al motor externo:
        # on_vela_cerrada(ohlc, color_ocr, color_ws, color, fuente)
        self.on_vela_cerrada = on_vela_cerrada
        
    def esperar_senal(self, pausa_callback=None, esperar_pausa_callback=None,
                     timeout_seg=8.0, ticks_iniciales=None) -> Tuple[Optional[str], Optional[str]]:
        """Espera una señal de entrada con timeout para no bloquear el loop principal.
        
        Args:
            pausa_callback: Callback para verificar si debe pausar
            esperar_pausa_callback: Callback para ejecutar durante pausa
            timeout_seg: Timeout en segundos
            ticks_iniciales: Ticks iniciales para comenzar el análisis
            
        Returns:
            Tupla (senal, timestamp) o (None, None) si timeout
        """
        ticks = list(ticks_iniciales or [])[-8:]
        t0 = time.time()
        while (time.time() - t0) < timeout_seg:
            if pausa_callback and pausa_callback():
                if esperar_pausa_callback:
                    esperar_pausa_callback(ticks_len=len(ticks), stake=0.0)

            p = self.ojo_radar.get_price()
            if p is not None and (not ticks or p != ticks[-1]):
                ticks.append(p)
                ticks = ticks[-8:]  # Mantener solo los últimos 8 ticks
                self.estrategia.registrar_tick(p)
                vela_cerrada = self._velas.registrar(p)
                if vela_cerrada is not None:
                    open_, high, low, close = vela_cerrada
                    color_ws = self._velas.ultimo_cierre_color
                    color_ocr = None
                    if self.ojo_visual is not None:
                        try:
                            color_ocr = self.ojo_visual.leer_color_ultima_vela_cerrada()
                        except Exception:
                            color_ocr = None

                    # Prioridad solicitada: OCR primero, fallback a cálculo por precios.
                    if color_ocr in ('GREEN', 'RED', 'NEUTRAL'):
                        color = color_ocr
                        fuente = 'OCR'
                    else:
                        color = color_ws
                        fuente = 'WS'

                    # Notificar al motor externo si hay callback registrado
                    if self.on_vela_cerrada is not None:
                        try:
                            self.on_vela_cerrada(vela_cerrada, color_ocr, color_ws, color, fuente)
                        except Exception:
                            pass

                    self.estrategia.registrar_cierre_vela(open_, high, low, close, color)
                
                senal = self.estrategia.generar_senal(ticks)
                if senal:
                    return senal, datetime.now().strftime("%H:%M:%S")
            time.sleep(0.01)

        return None, None