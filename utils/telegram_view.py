from telebot.types import InlineKeyboardMarkup, InlineKeyboardButton

class TelegramView:
    """Se encarga exclusivamente de la estética y los componentes de Telegram."""
    
    @staticmethod
    def generar_panel_trading(vuelta, historial, pl_perc, pl_usd, stake, proy_win, proy_loss):
        wins = historial.count('W')
        losses = historial.count('L')
        
        texto = (
            f"🔄 VUELTA: {vuelta} | Marcador: {wins}W - {losses}L\n"
            f"📊 ESTADO ACTUAL: {pl_perc:+.2f}% (${pl_usd:+.2f})\n"
            f"💰 PRÓXIMO STAKE: ${stake:.2f}\n"
            f"📈 SI GANA IRÁ A: {proy_win:+.2f}%\n"
            f"📉 SI PIERDE IRÁ A: {proy_loss:+.2f}%\n\n"
            f"¿Armar el búnker?"
        )
        
        markup = InlineKeyboardMarkup()
        markup.add(InlineKeyboardButton("🚀 ARMAR", callback_data="armar"),
                   InlineKeyboardButton("🛑 PARAR BOT", callback_data="salir"))
        return texto, markup

    @staticmethod
    def generar_menu_resultados(senal, stake):
        texto = f"💰 *RESULTADO {senal}* (${stake:.2f}):"
        markup = InlineKeyboardMarkup()
        markup.row(InlineKeyboardButton("✅ WIN", callback_data="W"),
                   InlineKeyboardButton("❌ LOSS", callback_data="L"),
                   InlineKeyboardButton("➖ E", callback_data="E"))
        markup.add(InlineKeyboardButton("🛑 PARAR", callback_data="salir"))
        return texto, markup

    @staticmethod
    def msg_estado(estado):
        iconos = {
            "escaneando": "📡 *Escaneando inercia...*",
            "disparado": "🔥 *DISPARO EJECUTADO:* ",
            "esperando_saldo": "💰 *BÚNKER ARGOS*\nEscribe el *Saldo Inicial*:",
            "error_saldo": "⚠️ *Error:* Escribe un número válido:",
            "apagado": "🛑 *SISTEMA APAGADO.*"
        }
        return iconos.get(estado, "Cargando...")