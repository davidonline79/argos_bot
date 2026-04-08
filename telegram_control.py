import telebot
from telebot.types import InlineKeyboardMarkup, InlineKeyboardButton
import time
import json
import random
import os
import pyautogui
from datetime import datetime
import threading

# Módulos Propios
from perception.vision import PriceEye 
from core.masaniello_demo import MasanielloNormal

# --- CONFIGURACIÓN CRÍTICA ---
TOKEN = "8392056776:AAESpc09rgeIfmB8DeR1J-oBoG6Qmgyln3A"
bot = telebot.TeleBot(TOKEN)

PATH_COORDS = "coords.json"
PATH_LOCK = "lock.json"

# Memoria compartida entre Telegram y el Motor de Trading
state = {
    "chat_id": None,
    "saldo_inicial": None,
    "accion_pendiente": None,
    "status": "ESPERANDO_INICIO" # ESPERANDO_INICIO, ESPERANDO_SALDO, OPERANDO
}

# =======================================================
# 📱 INTERFAZ DE TELEGRAM
# =======================================================

@bot.message_handler(commands=['start'])
def send_welcome(message):
    if state["chat_id"] is None:
        state["chat_id"] = message.chat.id
        bot.reply_to(message, "🛡️ BÚNKER ARGOS ACTIVADO.\nSoy tu asistente de trading. Eres el único usuario autorizado.")
        bot.send_message(message.chat.id, "👉 Escribe tu saldo inicial (solo el número, ej: 100):")
        state["status"] = "ESPERANDO_SALDO"
    elif state["chat_id"] == message.chat.id:
        bot.send_message(message.chat.id, "El sistema ya está activo contigo.")
    else:
        bot.reply_to(message, "⛔ ACCESO DENEGADO. Sistema bloqueado para este usuario.")

@bot.message_handler(func=lambda message: state["status"] == "ESPERANDO_SALDO" and message.chat.id == state["chat_id"])
def recibir_saldo(message):
    try:
        saldo = float(message.text.replace(',', '.'))
        state["saldo_inicial"] = saldo
        state["status"] = "OPERANDO"
        bot.send_message(message.chat.id, f"✅ Saldo inicial fijado en ${saldo:.2f}.\nIniciando motor Masaniello...")
    except ValueError:
        bot.send_message(message.chat.id, "❌ Formato incorrecto. Por favor, envía solo números (ej: 150.50).")

@bot.callback_query_handler(func=lambda call: call.message.chat.id == state["chat_id"])
def callback_query(call):
    if call.data == "CONFIRM":
        state["accion_pendiente"] = "CONFIRM"
        bot.edit_message_text(chat_id=call.message.chat.id, message_id=call.message.message_id, text="✅ Importe Confirmado. Buscando señal...")
    elif call.data in ["W", "L", "E"]:
        state["accion_pendiente"] = call.data
        resultado = "GANADA 🏆" if call.data == "W" else "PERDIDA ❌" if call.data == "L" else "EMPATE ➖"
        bot.edit_message_text(chat_id=call.message.chat.id, message_id=call.message.message_id, text=f"Resultado registrado: {resultado}")

def enviar_panel_confirmacion(stake, vuelta, pl_usd, pl_perc):
    markup = InlineKeyboardMarkup()
    markup.add(InlineKeyboardButton("✅ YA PUSE EL IMPORTE - ARMAR", callback_data="CONFIRM"))
    
    msg = (f"🔄 VUELTA: {vuelta}\n"
           f"📊 P/L: {pl_perc:+.2f}% (${pl_usd:+.2f})\n"
           f"──────────────\n"
           f"💰 PRÓXIMO STAKE: *${stake:.2f}*\n"
           f"──────────────\n"
           f"Ponlo en el broker y pulsa el botón.")
    
    bot.send_message(state["chat_id"], msg, reply_markup=markup, parse_mode="Markdown")

def enviar_panel_resultado(senal):
    markup = InlineKeyboardMarkup()
    markup.row(
        InlineKeyboardButton("🏆 WIN", callback_data="W"),
        InlineKeyboardButton("❌ LOSS", callback_data="L"),
        InlineKeyboardButton("➖ TIE", callback_data="E")
    )
    bot.send_message(state["chat_id"], f"🚀 ¡Disparo *{senal}* ejecutado!\n\n¿Cuál fue el resultado?", reply_markup=markup, parse_mode="Markdown")

# =======================================================
# 🛡️ MÓDULOS DE EVASIÓN Y FATIGA (PILAR 3)
# =======================================================
def latencia_cognitiva():
    retraso = random.gauss(0.22, 0.03)
    time.sleep(max(0.15, min(retraso, 0.35)))

def disparo_humanizado_combo(modificador, tecla):
    """Simula la presión física humana de una combinación (ej: Shift + W)"""
    # 1. Pulsamos Shift
    pyautogui.keyDown(modificador)
    time.sleep(random.uniform(0.03, 0.08)) # Retraso natural entre dedos
    
    # 2. Pulsamos la letra
    pyautogui.keyDown(tecla)
    time.sleep(random.uniform(0.05, 0.15)) # Tiempo de presión de la tecla
    
    # 3. Soltamos en orden inverso
    pyautogui.keyUp(tecla)
    time.sleep(random.uniform(0.01, 0.05))
    pyautogui.keyUp(modificador)

def aplicar_micro_jitter():
    if random.random() < 0.05:
        px_x, px_y = pyautogui.position()
        pyautogui.moveTo(px_x + random.choice([-1, 0, 1]), px_y + random.choice([-1, 0, 1]))

def verificar_candado():
    if os.path.exists(PATH_LOCK):
        with open(PATH_LOCK, 'r') as f:
            unlock_time = json.load(f).get("unlock_time", 0)
            if time.time() < unlock_time:
                restante = (unlock_time - time.time()) / 60
                print(f"🛑 SISTEMA EN FATIGA. Vuelve en {restante:.1f} min.")
                exit(0)

def bloquear_sistema():
    minutos = random.uniform(45, 60)
    with open(PATH_LOCK, 'w') as f:
        json.dump({"unlock_time": time.time() + (minutos * 60)}, f)
    if state["chat_id"]:
        bot.send_message(state["chat_id"], f"🔒 Límite de sesión alcanzado. Descansando {minutos:.1f} min por seguridad.")
    print(f"🔒 Bloqueado por {minutos:.1f} minutos.")

# =======================================================
# ⚙️ NÚCLEO OPERATIVO (MOTOR PRINCIPAL)
# =======================================================
def motor_trading():
    verificar_candado()
    try:
        with open(PATH_COORDS, 'r') as f:
            coords = json.load(f)
    except FileNotFoundError:
        print("❌ Error: Ejecuta calibrador.py primero.")
        os._exit(1)

    ojo = PriceEye()
    print("🤖 BÚNKER ARGOS INICIADO. Esperando órdenes en Telegram...")
    
    # 1. Esperar a que el usuario ponga /start y el saldo en Telegram
    while state["status"] != "OPERANDO":
        time.sleep(1)
        
    gestor = MasanielloNormal(caja_inicial=state["saldo_inicial"], payout=92)
    objetivo_global = state["saldo_inicial"] * 1.15
    limite_sesion = random.uniform(45, 60) * 60
    tiempo_inicio = time.time()
    
    bot.send_message(state["chat_id"], f"🎯 Meta del 15%: *${objetivo_global:.2f}*\n⏱️ Límite de sesión: {limite_sesion/60:.1f} min.", parse_mode="Markdown")

    while True:
        if time.time() - tiempo_inicio >= limite_sesion:
            bloquear_sistema()
            os._exit(0)

        if gestor.caja_actual >= objetivo_global:
            bot.send_message(state["chat_id"], f"🎉 ¡OBJETIVO SUPERADO!\n💰 Saldo final: ${gestor.caja_actual:.2f}")
            bloquear_sistema()
            os._exit(0)

        stake = gestor.calcular_stake()
        if isinstance(stake, str):
            gestor.reset_vuelta(stake)
            continue

        pl_usd = gestor.caja_actual - state["saldo_inicial"]
        pl_perc = (pl_usd / state["saldo_inicial"]) * 100

        # 2. Pedir confirmación en Telegram
        state["accion_pendiente"] = None
        enviar_panel_confirmacion(stake, gestor.num_vuelta, pl_usd, pl_perc)
        
        while state["accion_pendiente"] != "CONFIRM":
            time.sleep(0.5)
            if time.time() - tiempo_inicio >= limite_sesion:
                bloquear_sistema(); os._exit(0)

        # 3. Ganar Foco en Chrome (Clic estocástico en el Área Segura)
        print("🎯 Asegurando foco en el área segura de forma aleatoria...")
        z_segura = coords['zona_segura_grafico']
        x_min, y_min = z_segura['top_left']
        x_max, y_max = z_segura['bottom_right']
        
        # Elegimos una coordenada aleatoria dentro del área calibrada
        target_x = random.randint(min(x_min, x_max), max(x_min, x_max))
        target_y = random.randint(min(y_min, y_max), max(y_min, y_max))
        
        pyautogui.click(target_x, target_y)
        
        ticks = []
        bot.send_message(state["chat_id"], "📡 Escaneando inercia del mercado...")

        # 4. Caza de Señal
        while True:
            if time.time() - tiempo_inicio >= limite_sesion:
                bloquear_sistema(); os._exit(0)

            aplicar_micro_jitter()
            precio = ojo.get_price()
            if precio is None: 
                time.sleep(0.05); continue

            if not ticks or precio != ticks[-1]:
                ticks.append(precio)
                if len(ticks) > 10: ticks.pop(0)

            if len(ticks) >= 8:
                deltas = [ticks[i] - ticks[i-1] for i in range(1, len(ticks))]
                direcciones = [1 if d > 0 else (-1 if d < 0 else 0) for d in deltas]
                tendencia = sum(deltas[-7:-2])
                
                senal = None
                if tendencia < 0 and direcciones[-1] == -1 and direcciones[-2] == -1: senal = "PUT"
                elif tendencia > 0 and direcciones[-1] == 1 and direcciones[-2] == 1: senal = "CALL"

                if senal:
                    latencia_cognitiva()
                    
                    # DISPARO POR TECLADO COMBINADO (Pocket Option)
                    if senal == "CALL": 
                        disparo_humanizado_combo('shift', 'w')
                    else: 
                        disparo_humanizado_combo('shift', 's')
                    
                    # 5. Pedir Resultado en Telegram
                    state["accion_pendiente"] = None
                    enviar_panel_resultado(senal)
                    
                    while state["accion_pendiente"] not in ['W', 'L', 'E']:
                        time.sleep(0.5)
                    
                    gestor.registrar_resultado(state["accion_pendiente"], float(f"{stake:.2f}"))
                    break # Salir de la caza para nueva vuelta

            time.sleep(0.05)

if __name__ == "__main__":
    # Arrancar el hilo de Telegram y el hilo de Trading en paralelo
    threading.Thread(target=bot.infinity_polling, daemon=True).start()
    try:
        motor_trading()
    except KeyboardInterrupt:
        print("\n🛑 Apagado de emergencia.")
        os._exit(0)