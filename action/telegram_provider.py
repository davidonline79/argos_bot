import telebot
from telebot.types import InlineKeyboardMarkup, InlineKeyboardButton

class TelegramProvider:
    def __init__(self, token, chat_id):
        self.bot = telebot.TeleBot(token)
        self.chat_id = chat_id

    def enviar_mensaje(self, texto):
        return self.bot.send_message(self.chat_id, texto, parse_mode='Markdown')

    def preguntar_confirmacion(self, panel_texto):
        markup = InlineKeyboardMarkup()
        # Aseguramos que los botones tengan el callback exacto
        markup.add(InlineKeyboardButton("🚀 ARMAR", callback_data="confirm_armar"))
        markup.add(InlineKeyboardButton("🛑 SALIR", callback_data="confirm_salir"))
        return self.bot.send_message(self.chat_id, panel_texto, reply_markup=markup, parse_mode='Markdown')

    def preguntar_resultado(self, senal, stake):
        markup = InlineKeyboardMarkup()
        markup.row(
            InlineKeyboardButton("✅ WIN", callback_data="res_W"),
            InlineKeyboardButton("❌ LOSS", callback_data="res_L"),
            InlineKeyboardButton("➖ E", callback_data="res_E")
        )
        texto = f"💰 *RESULTADO {senal}* (${stake:.2f})\nReporta el veredicto:"
        return self.bot.send_message(self.chat_id, texto, reply_markup=markup, parse_mode='Markdown')