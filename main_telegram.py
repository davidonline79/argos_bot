import time, json, threading
from datetime import datetime, timedelta
import telebot
from telebot.types import InlineKeyboardMarkup, InlineKeyboardButton

from perception.vision import PriceEye 
from core.masaniello_demo import MasanielloNormal
from core.strategy import InertiaStrategy
from core.market_analyzer import MarketFilter
from action.interaction import CyborgHand
from utils.logger import ArgosLogger
from utils.telegram_view import TelegramView 

with open("config.json", "r") as f: config = json.load(f)
TOKEN, CHAT_ID = config["TELEGRAM_TOKEN"], config["TELEGRAM_CHAT_ID"]

class ArgosBunkerTelegram:
    def __init__(self):
        self.ojo = PriceEye()
        self.mano = CyborgHand(json.load(open('coords.json')))
        self.estrategia = InertiaStrategy()
        self.filtro = MarketFilter()
        self.escriba = ArgosLogger()
        self.bot = telebot.TeleBot(TOKEN)
        self.ui = TelegramView() 
        
        self.evento_respuesta = threading.Event()
        self.respuesta_usuario, self.panel_id, self.saldo_inicial = None, None, 0.0
        self.inicio_sesion, self.historial_vueltas = time.time(), ""

    def _actualizar_interfaz(self, texto, markup=None):
        """Blindaje total: Edita si puede, y solo envía nuevo si el anterior desapareció."""
        if self.panel_id:
            try:
                self.bot.edit_message_text(texto, CHAT_ID, self.panel_id, reply_markup=markup, parse_mode='Markdown')
                return 
            except telebot.apihelper.ApiTelegramException as e:
                if "message is not modified" in e.description: return # Evita spam si el texto es igual
                if "message to edit not found" in e.description: self.panel_id = None # Reintenta si se borró
        
        try:
            msg = self.bot.send_message(CHAT_ID, texto, reply_markup=markup, parse_mode='Markdown')
            self.panel_id = msg.message_id
        except Exception as e: print(f"Error de red: {e}")

    def _setup_handlers(self):
        @self.bot.callback_query_handler(func=lambda call: call.from_user.id == CHAT_ID)
        def handle_query(call):
            self.respuesta_usuario = call.data
            self.bot.answer_callback_query(call.id)
            self.evento_respuesta.set()

        @self.bot.message_handler(func=lambda message: message.chat.id == CHAT_ID)
        def handle_text(message):
            if self.saldo_inicial <= 0:
                self.respuesta_usuario = message.text
                try: self.bot.delete_message(CHAT_ID, message.message_id)
                except: pass
                self.evento_respuesta.set()

    def iniciar(self):
        self._setup_handlers()
        threading.Thread(target=self.bot.infinity_polling, kwargs={'skip_pending': True}, daemon=True).start()
        
        self._actualizar_interfaz(self.ui.msg_estado("esperando_saldo"))
        while self.saldo_inicial <= 0:
            self.evento_respuesta.wait(); self.evento_respuesta.clear()
            try:
                self.saldo_inicial = float(self.respuesta_usuario.replace(',', '.'))
                self.inicio_sesion = time.time()
            except: self._actualizar_interfaz(self.ui.msg_estado("error_saldo"))

        self.gestor = MasanielloNormal(caja_inicial=self.saldo_inicial, payout=92)
        ticks_filtro = []
        ultimo_update_ticks = -1 

        while self.gestor.caja_actual < (self.saldo_inicial * 1.15):
            # --- 1. FILTRO DE MERCADO (SIN SPAM) ---
            fase = "ANALIZANDO"
            while fase in ["ANALIZANDO", "LATERAL"]:
                p = self.ojo.get_price()
                if p:
                    if not ticks_filtro or p != ticks_filtro[-1]:
                        ticks_filtro.append(p)
                    fase, _ = self.filtro.analizar_fase(ticks_filtro)
                
                if fase == "LATERAL":
                    markup = InlineKeyboardMarkup().add(InlineKeyboardButton("🔍 RE-VERIFICAR", callback_data="check"))
                    self._actualizar_interfaz(self.ui.msg_estado("mercado_lateral"), markup)
                    self.evento_respuesta.wait(); self.evento_respuesta.clear()
                    ticks_filtro = []; fase = "ANALIZANDO"; ultimo_update_ticks = -1
                else:
                    # SOLO actualiza cada 20 ticks para no saturar Telegram
                    actuales = len(ticks_filtro)
                    if actuales % 20 == 0 and actuales != ultimo_update_ticks:
                        progreso = f"\nProgreso: `{actuales}/120` ticks"
                        self._actualizar_interfaz(self.ui.msg_estado("analizando_mercado") + progreso)
                        ultimo_update_ticks = actuales
                time.sleep(0.1)

            # --- 2. PANEL DE TRADING ---
            stake = self.gestor.calcular_stake()
            if isinstance(stake, str):
                res_vuelta = stake.replace("_", "\n")
                if not self.historial_vueltas.endswith(f"{res_vuelta}\n"):
                    self.historial_vueltas += f"{res_vuelta}\n"
                self.gestor.reset_vuelta(stake); continue

            tiempo_fmt = str(timedelta(seconds=int(time.time() - self.inicio_sesion)))
            pl_usd = self.gestor.caja_actual - self.saldo_inicial
            pl_perc = (pl_usd / self.saldo_inicial) * 100
            proy_win = ((pl_usd + (stake * 0.92)) / self.saldo_inicial) * 100
            proy_loss = ((pl_usd - stake) / self.saldo_inicial) * 100

            txt, menu = self.ui.generar_panel_trading(
                self.gestor.num_vuelta, self.gestor.historial, pl_perc, 
                pl_usd, stake, proy_win, proy_loss, tiempo_fmt, self.historial_vueltas, fase
            )
            self._actualizar_interfaz(txt, menu)

            self.evento_respuesta.wait(); self.evento_respuesta.clear()
            if self.respuesta_usuario == "salir": break
            if self.respuesta_usuario == "check":
                ticks_filtro = []; fase = "ANALIZANDO"; ultimo_update_ticks = -1; continue

            # --- 3. OPERACIÓN ---
            self._actualizar_interfaz(self.ui.msg_estado("escaneando"))
            self.mano.ganar_foco_estocastico()
            senal, ts = self._esperar_senal()
            
            self.mano.ejecutar_disparo(senal)
            txt_res, menu_res = self.ui.generar_menu_resultados(senal, stake)
            self._actualizar_interfaz(txt_res, menu_res)
            
            self.evento_respuesta.wait(); self.evento_respuesta.clear()
            if self.respuesta_usuario == "salir": break
            if self.respuesta_usuario == "check":
                ticks_filtro = []; fase = "ANALIZANDO"; ultimo_update_ticks = -1; continue

            self.gestor.registrar_resultado(self.respuesta_usuario, stake)
            self.escriba.registrar_operativa(ts, self.gestor.num_vuelta, senal, stake, self.respuesta_usuario, self.gestor.caja_actual)
            
            self._actualizar_interfaz(f"✅ Saldo: *${self.gestor.caja_actual:.2f}*")
            time.sleep(1)

        self._actualizar_interfaz(self.ui.msg_estado("apagado"))

    def _esperar_senal(self):
        ticks = []
        while True:
            p = self.ojo.get_price()
            if p:
                if not ticks or p != ticks[-1]:
                    ticks.append(p); ticks = ticks[-8:]
                senal = self.estrategia.analizar(ticks)
                if senal: return senal, datetime.now().strftime("%H:%M:%S")
            time.sleep(0.05)

if __name__ == "__main__":
    try: ArgosBunkerTelegram().iniciar()
    except KeyboardInterrupt: pass