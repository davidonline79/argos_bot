import time
from datetime import datetime
from config import config as cfg
from queue import Queue, Empty
import threading
from core.cierres_vela import CierresVela
from core.vela_sync import VelaSync

class BunkerEngine:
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

    def esperar_senal(self, pausa_callback=None, esperar_pausa_callback=None,
                     timeout_seg=8.0, ticks_iniciales=None):
        """Captura ultra-veloz de señales de red con timeout para no bloquear el loop."""
        ticks = list(ticks_iniciales or [])[-8:]
        t0 = time.time()
        while (time.time() - t0) < timeout_seg:
            if pausa_callback and pausa_callback():
                if esperar_pausa_callback:
                    esperar_pausa_callback(ticks_len=len(ticks), stake=0.0)

            p = self.ojo_radar.get_price()
            if p is not None and (not ticks or p != ticks[-1]):
                ticks.append(p); ticks = ticks[-8:]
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
                        self.ultima_fuente_color_vela = 'OCR'
                    else:
                        color = color_ws
                        self.ultima_fuente_color_vela = 'WS'

                    self.ultimo_ohlc_cerrada = vela_cerrada
                    self.ultimo_color_cierre_vela_ocr = color_ocr
                    self.ultimo_color_cierre_vela_ws = color_ws
                    self.ultimo_color_cierre_vela = color
                    self.estrategia.registrar_cierre_vela(open_, high, low, close, color)
                senal = self.estrategia.generar_senal(ticks)
                if senal: return senal, datetime.now().strftime("%H:%M:%S")
            time.sleep(0.01)

        return None, None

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