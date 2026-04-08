import time
import json
import threading
from datetime import datetime
import telebot

from perception.vision import PriceEye 
from core.masaniello_demo import MasanielloNormal
from core.strategy import InertiaStrategy
from action.interaction import CyborgHand
from utils.logger import ArgosLogger
from utils.telegram_view import TelegramView # <--- Importamos la nueva vista

with open("config.json", "r") as f: config = json.load(f)
TOKEN, CHAT_ID = config["TELEGRAM_TOKEN"], config["TELEGRAM_CHAT_ID"]

class ArgosBunkerTelegram:
    def __init__(self):
        # Inicialización de componentes (Inyección de dependencias)
        self.ojo = PriceEye()
        self.mano = CyborgHand(json.load(open('coords.json')))
        self.estrategia = InertiaStrategy()
        self.escriba = ArgosLogger()
        self.bot = telebot.TeleBot(TOKEN)
        self.ui = TelegramView() # <--- Instanciamos la vista
        
        self.evento_respuesta = threading.Event()
        self.respuesta_usuario, self.panel_id, self.saldo_inicial = None, None, 0.0

    def _actualizar_interfaz(self, texto, markup=None):
        """Mantiene un único mensaje editándolo constantemente."""
        try:
            if self.panel_id:
                self.bot.edit_message_text(texto, CHAT_ID, self.panel_id, reply_markup=markup, parse_mode='Markdown')
            else:
                msg = self.bot.send_message(CHAT_ID, texto, reply_markup=markup, parse_mode='Markdown')
                self.panel_id = msg.message_id
        except Exception:
            msg = self.bot.send_message(CHAT_ID, texto, reply_markup=markup, parse_mode='Markdown')
            self.panel_id = msg.message_id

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

    def gestionar_entrada_saldo(self):
        self._actualizar_interfaz(self.ui.msg_estado("esperando_saldo"))
        while self.saldo_inicial <= 0:
            self.evento_respuesta.wait(); self.evento_respuesta.clear()
            try:
                self.saldo_inicial = float(self.respuesta_usuario.replace(',', '.'))
            except:
                self._actualizar_interfaz(self.ui.msg_estado("error_saldo"))

    def iniciar(self):
        self._setup_handlers()
        threading.Thread(target=self.bot.infinity_polling, kwargs={'skip_pending': True}, daemon=True).start()
        
        self.gestionar_entrada_saldo()
        self.gestor = MasanielloNormal(caja_inicial=self.saldo_inicial, payout=92)
        
        while self.gestor.caja_actual < (self.saldo_inicial * 1.15):
            stake = self.gestor.calcular_stake()
            if isinstance(stake, str):
                self.gestor.reset_vuelta(stake); continue

            # 1. Mostrar Panel (Delegado a la Vista)
            pl_usd = self.gestor.caja_actual - self.saldo_inicial
            pl_perc = (pl_usd / self.saldo_inicial) * 100
            proy_win = ((pl_usd + (stake * 0.92)) / self.saldo_inicial) * 100
            proy_loss = ((pl_usd - stake) / self.saldo_inicial) * 100
            
            txt, menu = self.ui.generar_panel_trading(self.gestor.num_vuelta, self.gestor.historial, pl_perc, pl_usd, stake, proy_win, proy_loss)
            self._actualizar_interfaz(txt, menu)

            # Espera de acción
            self.evento_respuesta.wait(); self.evento_respuesta.clear()
            if self.respuesta_usuario == "salir": break

            # 2. Operación
            self._actualizar_interfaz(self.ui.msg_estado("escaneando"))
            self.mano.ganar_foco_estocastico()
            senal, ts = self._esperar_senal()
            
            self.mano.ejecutar_disparo(senal)
            self._actualizar_interfaz(self.ui.msg_estado("disparado") + senal)

            # 3. Resultados
            txt_res, menu_res = self.ui.generar_menu_resultados(senal, stake)
            self._actualizar_interfaz(txt_res, menu_res)
            
            self.evento_respuesta.wait(); self.evento_respuesta.clear()
            if self.respuesta_usuario == "salir": break

            self.gestor.registrar_resultado(self.respuesta_usuario, stake)
            self.escriba.registrar_operativa(ts, self.gestor.num_vuelta, senal, stake, self.respuesta_usuario, self.gestor.caja_actual)
            
            self._actualizar_interfaz(f"✅ Saldo: *${self.gestor.caja_actual:.2f}*")
            time.sleep(1.5)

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