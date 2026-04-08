from telebot.types import InlineKeyboardMarkup, InlineKeyboardButton

class TelegramView:
    """Se encarga exclusivamente de la estética y los componentes de Telegram."""
    
    @staticmethod
    def generar_panel_trading(vuelta, historial, pl_perc, pl_usd, stake, proy_win, proy_loss, tiempo, historial_vueltas, fase):
        txt_historial = historial_vueltas.replace("_", "\n").strip() if historial_vueltas else "-"
        
        texto = (
            f"⏳ TIEMPO: `{tiempo}` | 📈 MERCADO: *{fase}*\n"
            f"📜 HISTORIAL:\n{txt_historial}\n"
            f"─" * 15 + "\n"
            f"🔄 VUELTA: {vuelta} | Marcador: {historial.count('W')}W - {historial.count('L')}L\n"
            f"📊 ESTADO ACTUAL: {pl_perc:+.2f}% (${pl_usd:+.2f})\n\n"
            f"🚨 **IMPORTE A OPERAR:**\n"
            f"👉   `$ {stake:.2f}`   👈\n\n"
            f"📈 SI GANA IRÁ A: {proy_win:+.2f}%\n"
            f"📉 SI PIERDE IRÁ A: {proy_loss:+.2f}%\n"
            f"─" * 15 + "\n¿Armar el búnker?"
        )
        
        markup = InlineKeyboardMarkup()
        markup.row(
            InlineKeyboardButton("🚀 ARMAR", callback_data="armar"),
            InlineKeyboardButton("🔍 VERIFICAR", callback_data="check"),
            InlineKeyboardButton("🛑 PARAR", callback_data="salir")
        )
        return texto, markup

    @staticmethod
    def generar_menu_resultados(senal, stake):
        texto = f"💰 **RESULTADO {senal}**\nOperado: `{stake:.2f}`"
        markup = InlineKeyboardMarkup()
        markup.row(InlineKeyboardButton("✅ WIN", callback_data="W"),
                   InlineKeyboardButton("❌ LOSS", callback_data="L"),
                   InlineKeyboardButton("➖ E", callback_data="E"))
        markup.row(
            InlineKeyboardButton("🔍 VERIFICAR", callback_data="check"),
            InlineKeyboardButton("🛑 PARAR", callback_data="salir")
        )
        return texto, markup

    @staticmethod
    def msg_estado(estado, extra=""):
        # LLAVES SINCRONIZADAS CON EL CONTROLADOR
        iconos = {
            "esperando_saldo": "💰 *BÚNKER ARGOS*\nEscribe el *Saldo Inicial* en el chat:",
            "error_saldo": "⚠️ *Error:* Escribe un número válido:",
            "analizando_mercado": "⏳ *Analizando salud del mercado...*\nEspera a completar 120 ticks.",
            "mercado_lateral": "⚠️ *MERCADO LATERAL*\nNo es seguro operar. Cambia de par y pulsa Verificar.",
            "escaneando": "📡 *Escaneando inercia...*",
            "disparado": f"🔥 *DISPARO EJECUTADO:* {extra}",
            "apagado": "🛑 *SISTEMA APAGADO.*"
        }
        return iconos.get(estado, "Procesando...")