"""Motor principal que gestiona la captura de datos y generación de señales."""

import time
from datetime import datetime
from typing import Optional, Tuple, List, Callable
from config import config as cfg
from core.cierres_vela import CierresVela
from core.vela_sync import VelaSync
from core.signal_service import SignalService


class BunkerEngine:
    """Motor principal que gestiona la captura de datos y generación de señales.
    
    Responsabilidades:
    1. Sincronización de velas vía WebSocket y OCR
    2. Coordinación con SignalService para generación de señales
    """
    
    def __init__(self, ojo_radar, ojo_visual, estrategia):
        self.ojo_radar = ojo_radar
        self.ojo_visual = ojo_visual
        self.estrategia = estrategia
        timeframe_seg = VelaSync.timeframe_to_seconds(getattr(cfg, "TIMEFRAME", "M1"))
        self._velas = CierresVela(timeframe_seg=timeframe_seg, max_cierres=50)
        self.ultimo_color_cierre_vela = None
        self.ultimo_ohlc_cerrada = None
        self.ultimo_color_cierre_vela_ocr = None
        self.ultimo_color_cierre_vela_ws = None
        self.ultima_fuente_color_vela = None
        
        # Servicio separado para generación de señales
        self.signal_service = SignalService(
            ojo_radar=ojo_radar,
            ojo_visual=ojo_visual,
            estrategia=estrategia,
            velas=self._velas,
            on_vela_cerrada=self._actualizar_estado_vela,
        )

    def _actualizar_estado_vela(self, ohlc, color_ocr, color_ws, color, fuente):
        """Callback invocado por SignalService al cerrar una vela."""
        self.ultimo_ohlc_cerrada = ohlc
        self.ultimo_color_cierre_vela_ocr = color_ocr
        self.ultimo_color_cierre_vela_ws = color_ws
        self.ultimo_color_cierre_vela = color
        self.ultima_fuente_color_vela = fuente

    def esperar_senal(self, pausa_callback=None, esperar_pausa_callback=None,
                     timeout_seg=8.0, ticks_iniciales=None) -> Tuple[Optional[str], Optional[str]]:
        """Espera una señal de entrada delegando a SignalService.
        
        Args:
            pausa_callback: Callback para verificar si debe pausar
            esperar_pausa_callback: Callback para ejecutar durante pausa
            timeout_seg: Timeout en segundos
            ticks_iniciales: Ticks iniciales para comenzar el análisis
            
        Returns:
            Tupla (senal, timestamp) o (None, None) si timeout
        """
        return self.signal_service.esperar_senal(
            pausa_callback=pausa_callback,
            esperar_pausa_callback=esperar_pausa_callback,
            timeout_seg=timeout_seg,
            ticks_iniciales=ticks_iniciales
        )

    def sincronizar_par(self):
        """Sincroniza OCR de plataforma con activos que realmente llegan por websocket."""
        return self.sincronizar_par_con_ws(max_intentos=5)

    def sincronizar_par_con_ws(self, max_intentos=5):
        """Reintenta hasta max_intentos validar par OCR contra WebSocket."""
        for intento in range(1, max_intentos + 1):
            par = self.ojo_visual.obtener_par_pantalla()
            if not par:
                print(f"⚠️ Intento {intento}/{max_intentos}: no se pudo leer par en pantalla")
                time.sleep(0.35)
                continue

            id_par = f"{par[:6]}_otc"
            cfg.ACTIVO_ID = id_par
            self.ojo_radar.activo_esperado = id_par

            if self.ojo_radar.confirmar_activo_en_websocket(id_par, ventana_seg=1.0):
                print(f"✅ Par sincronizado OCR↔WS: {id_par}")
                return True

            print(
                f"⚠️ Intento {intento}/{max_intentos}: {id_par} no aparece en websocket. "
                "Reintentando verificación..."
            )
            time.sleep(0.35)

        print("❌ Fallo de sincronización: no se encontró un par OCR en WebSocket tras 5 intentos")
        return False

    def ultimo_cierre_vela(self):
        """Retorna la última vela cerrada y su color si existe."""
        if self.ultimo_ohlc_cerrada is None:
            return None
        return {
            "ohlc": self.ultimo_ohlc_cerrada,
            "color": self.ultimo_color_cierre_vela,
            "color_ocr": self.ultimo_color_cierre_vela_ocr,
            "color_ws": self.ultimo_color_cierre_vela_ws,
            "fuente": self.ultima_fuente_color_vela,
        }