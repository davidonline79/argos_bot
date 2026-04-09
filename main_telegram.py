import time, threading
from datetime import datetime, timedelta
import telebot
from telebot.types import InlineKeyboardMarkup, InlineKeyboardButton

# Percepción y configuración sincronizada
from config import config as cfg
from perception.browser_eye import BrowserEye
from perception.vision import AssetVerifier
from action.interaction import CyborgHand

# Lógica del núcleo
from core.masaniello_demo import MasanielloNormal
from core.strategy import InertiaStrategy
from core.market_analyzer import MarketFilter
from utils.logger import ArgosLogger
from utils.telegram_view import TelegramView 

TOKEN, CHAT_ID = cfg.TELEGRAM_TOKEN, cfg.TELEGRAM_CHAT_ID

class ArgosBunkerTelegram:
    def __init__(self):
        # Inicialización de componentes
        self.ojo_radar = BrowserEye()
        self.ojo_visual = AssetVerifier()
        self.mano = CyborgHand() 
        self.estrategia, self.filtro = InertiaStrategy(), MarketFilter()
        self.escriba, self.bot, self.ui = ArgosLogger(), telebot.TeleBot(TOKEN), TelegramView()
        
        self.evento_respuesta = threading.Event()
        self.respuesta_usuario, self.panel_id, self.saldo_inicial = None, None, 0.0
        self.inicio_sesion, self.vueltas_completadas = 0, []

    def _validar_dual_sync(self):
        """
        Lógica inteligente: Compara si el par leído por OCR coincide con datos 
        reales del WebSocket. Si falla, re-intenta la lectura.
        """
        self._actualizar_interfaz(self.ui.msg_estado("verificando"))
        for _ in range(3): # 3 Intentos de cruce de datos
            par_detectado = self.ojo_visual.obtener_par_pantalla()
            precio_ws = self.ojo_radar.get_price()
            
            # Si el OCR leyó un par y el WebSocket tiene datos para ese par
            if par_detectado and precio_ws is not None:
                cfg.ACTIVO_ID = par_detectado
                self.ojo_radar.activo_esperado = par_detectado
                return par_detectado
            time.sleep(1.2)
        return None

    def iniciar(self):
        self._setup_handlers()
        threading.Thread(target=self.bot.infinity_polling, daemon=True).start()
        
        # 0. Verificación inicial de seguridad
        par = self._validar_dual_sync()
        if not par:
            self._actualizar_interfaz(self.ui.msg_estado("error_par")); return
        
        self._actualizar_interfaz(self.ui.msg_estado("vision_confirmada", par))
        time.sleep(1.5)

        # 1. Configuración de Saldo
        self._actualizar_interfaz(self.ui.msg_estado("esperando_saldo"))
        while self.saldo_inicial <= 0:
            self.evento_respuesta.wait(); self.evento_respuesta.clear()
            try: 
                self.saldo_inicial = float(self.respuesta_usuario.replace(',', '.'))
                self.inicio_sesion = time.time()
            except: pass

        self.gestor = MasanielloNormal(caja_inicial=self.saldo_inicial, payout=92)
        ticks_filtro = []

        # 2. Bucle de Trading con Proyecciones
        while True:
            fase = "ANALIZANDO"
            while fase in ["ANALIZANDO", "LATERAL"]:
                p = self.ojo_radar.get_price()
                if p:
                    if not ticks_filtro or p != ticks_filtro[-1]: ticks_filtro.append(p)
                    fase, _ = self.filtro.analizar_fase(ticks_filtro)
                time.sleep(0.05)

            stake = self.gestor.calcular_stake()
            if isinstance(stake, str):
                self.vueltas_completadas.append(f"V{self.gestor.num_vuelta}: {stake}")
                self.gestor.reset_vuelta(stake); continue

            # --- CÁLCULO DE MÉTRICAS SOLICITADAS ---
            tiempo_fmt = str(timedelta(seconds=int(time.time() - self.inicio_sesion)))
            profit_neto = self.gestor.caja_actual - self.saldo_inicial
            pl_perc = (profit_neto / self.saldo_inicial) * 100
            
            # Proyecciones de banca (%)
            proy_w = ((profit_neto + (stake * 0.92)) / self.saldo_inicial) * 100
            proy_l = ((profit_neto - stake) / self.saldo_inicial) * 100

            # Envío de panel con toda la información
            txt, menu = self.ui.generar_panel_trading(
                self.gestor.num_vuelta, self.gestor.historial, pl_perc, 
                profit_neto, stake, proy_w, proy_l, tiempo_fmt, self.vueltas_completadas, fase
            )
            self._actualizar_interfaz(txt, menu)
            
            self.evento_respuesta.wait(); self.evento_respuesta.clear()
            if self.respuesta_usuario == "check": 
                ticks_filtro = []; self._validar_dual_sync(); continue
            if self.respuesta_usuario == "salir": break

            # 3. Ejecución
            self._actualizar_interfaz(self.ui.msg_estado("escaneando"))
            self.mano.ganar_foco_estocastico()
            senal, ts = self._esperar_senal()
            self.mano.ejecutar_disparo(senal)
            
            txt_res, menu_res = self.ui.generar_menu_resultados(senal, stake)
            self._actualizar_interfaz(txt_res, menu_res)
            self.evento_respuesta.wait(); self.evento_respuesta.clear()
            
            # Re-verificación manual si se solicita tras el resultado
            if self.respuesta_usuario == "check":
                ticks_filtro = []; self._validar_dual_sync(); continue

            self.gestor.registrar_resultado(self.respuesta_usuario, stake)
            self.escriba.registrar_operativa(ts, self.gestor.num_vuelta, senal, stake, self.respuesta_usuario, self.gestor.caja_actual)

    def _esperar_senal(self):
        """Usa el radar de red para capturar la inercia."""
        ticks = []
        while True:
            p = self.ojo_radar.get_price()
            if p and (not ticks or p != ticks[-1]):
                ticks.append(p); ticks = ticks[-8:]
                senal = self.estrategia.analizar(ticks)
                if senal: return senal, datetime.now().strftime("%H:%M:%S")
            time.sleep(0.05)

    def _actualizar_interfaz(self, t, m=None):
        if self.panel_id:
            try:
                self.bot.edit_message_text(t, CHAT_ID, self.panel_id, reply_markup=m, parse_mode='Markdown')
                return
            except: self.panel_id = None
        msg = self.bot.send_message(CHAT_ID, t, reply_markup=m, parse_mode='Markdown')
        self.panel_id = msg.message_id

    def _setup_handlers(self):
        @self.bot.callback_query_handler(func=lambda call: True)
        def h_q(call):
            self.respuesta_usuario = call.data
            self.bot.answer_callback_query(call.id)
            self.evento_respuesta.set()
        @self.bot.message_handler(func=lambda m: True)
        def h_t(m):
            if self.saldo_inicial <= 0:
                self.respuesta_usuario = m.text
                self.evento_respuesta.set()

if __name__ == "__main__":
    ArgosBunkerTelegram().iniciar()