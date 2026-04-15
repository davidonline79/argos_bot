"""Servicio separado para la generación y espera de señales de trading."""

import time
from datetime import datetime
from typing import Optional, Tuple, List, Callable


class SignalService:
    """Servicio responsable de esperar y generar señales de trading.
    
    Encapsula la lógica anteriormente en BunkerEngine.esperar_senal.
    """
    
    def __init__(self, ojo_radar, ojo_visual, estrategia, velas):
        self.ojo_radar = ojo_radar
        self.ojo_visual = ojo_visual
        self.estrategia = estrategia
        self._velas = velas
        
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
                        ultima_fuente_color_vela = 'OCR'
                    else:
                        color = color_ws
                        ultima_fuente_color_vela = 'WS'

                    # Guardar estado para compatibilidad (si es necesario externamente)
                    # En una refactorización completa, estos serían propiedades del servicio
                    # pero por ahora mantenemos compatibilidad con el uso existente
                    # Nota: Estas asignaciones asumen que el motor las necesita; si no, eliminar.
                    try:
                        # Intentamos acceder al motor a través de alguna referencia
                        # Por simplicidad, asumimos que el motor tiene estos atributos
                        # Esta es unaLimitación temporal; idealmente el motor no debería depender de estos
                        # pero para no romper compatibilidad, los dejamos comentados
                        # self.ultimo_ohlc_cerrada = vela_cerrada
                        # self.ultimo_color_cierre_vela_ocr = color_ocr
                        # self.ultimo_color_cierre_vela_ws = color_ws
                        # self.ultimo_color_cierre_vela = color
                        # self.ultima_fuente_color_vela = ultima_fuente_color_vela
                        pass
                    except AttributeError:
                        # Si no existen los atributos, continuamos
                        pass
                    
                    self.estrategia.registrar_cierre_vela(open_, high, low, close, color)
                
                senal = self.estrategia.generar_senal(ticks)
                if senal:
                    return senal, datetime.now().strftime("%H:%M:%S")
            time.sleep(0.01)

        return None, None