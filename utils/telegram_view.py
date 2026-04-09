from telebot.types import InlineKeyboardMarkup, InlineKeyboardButton

class TelegramView:
    @staticmethod
    def generar_panel_trading(vuelta, historial, pl_perc, pl_usd, stake, proy_win, proy_loss, tiempo, historial_vueltas, fase):
        txt_vueltas = "\n".join(historial_vueltas) if historial_vueltas else "Sin historial"
        
        # Panel con métricas avanzadas y proyecciones
        texto = (
            f"⏱️ **TIEMPO DE SESIÓN:** `{tiempo}`\n"
            f"📈 **MERCADO:** `{fase}`\n"
            f"─" * 15 + "\n"
            f"🔄 **VUELTA:** {vuelta} | `{historial.count('W')}W - {historial.count('L')}L`\n"
            f"📊 **ESTADO:** `{pl_perc:+.2f}%` (`${pl_usd:+.2f}`)\n"
            f"─" * 15 + "\n"
            f"🚨 **PRÓXIMO STAKE:** `$ {stake:.2f}`\n\n"
            f"✅ **SI GANA IRÁ A:** `{proy_win:+.2f}%` de la banca\n"
            f"❌ **SI PIERDE IRÁ A:** `{proy_loss:+.2f}%` de la banca\n"
            f"─" * 15 + "\n"
            f"📜 **RESUMEN SESIONES:**\n`{txt_vueltas}`"
        )
        
        markup = InlineKeyboardMarkup()
        markup.row(
            InlineKeyboardButton("🚀 ARMAR BÚNKER", callback_data="armar"),
            InlineKeyboardButton("🔍 RE-VERIFICAR", callback_data="check")
        )
        markup.row(InlineKeyboardButton("🛑 APAGAR SISTEMA", callback_data="salir"))
        return texto, markup

    @staticmethod
    def generar_menu_resultados(senal, stake):
        texto = f"💰 **OPERACIÓN {senal} EJECUTADA**\nImporte: `${stake:.2f}`\n\n¿Cuál fue el resultado?"
        markup = InlineKeyboardMarkup()
        markup.row(
            InlineKeyboardButton("✅ WIN", callback_data="W"),
            InlineKeyboardButton("❌ LOSS", callback_data="L")
        )
        markup.row(InlineKeyboardButton("🔍 RE-VERIFICAR PAR", callback_data="check"))
        return texto, markup

    @staticmethod
    def msg_estado(estado, extra=""):
        iconos = {
            "vision_confirmada": f"✅ **PAR DETECTADO:** `{extra}`\nWebSocket y Visión sincronizados.",
            "esperando_saldo": "💰 **BÚNKER REMOTO**\nIntroduce el saldo inicial para comenzar:",
            "escaneando": "📡 **Buscando punto de entrada...**",
            "error_par": "⚠️ **ERROR DE SINCRONIZACIÓN**\nOCR y WebSocket no coinciden. Re-intentando..."
        }
        return iconos.get(estado, "Procesando...")