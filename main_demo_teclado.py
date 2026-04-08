import time
import json
import random
import os
import pyautogui
from datetime import datetime
from perception.vision import PriceEye 
from core.masaniello_demo import MasanielloNormal

PATH_COORDS = "coords.json"

def cargar_coords():
    try:
        with open(PATH_COORDS, 'r') as f:
            return json.load(f)
    except FileNotFoundError:
        print(f"❌ Error: No se encuentra {PATH_COORDS}.")
        exit(1)

# --- NUEVA FUNCIÓN: DISPARO POR TECLADO COMBINADO ---
def disparo_humanizado_combo(modificador, tecla):
    """Simula la presión física humana de una combinación (ej: Shift + W)"""
    # Retraso cognitivo antes de reaccionar (150ms a 350ms)
    time.sleep(random.uniform(0.15, 0.35))
    
    # Pulsamos Shift
    pyautogui.keyDown(modificador)
    time.sleep(random.uniform(0.03, 0.08)) # Retraso natural entre dedos
    
    # Pulsamos la letra
    pyautogui.keyDown(tecla)
    time.sleep(random.uniform(0.05, 0.15)) # Tiempo de presión de la tecla
    
    # Soltamos en orden inverso
    pyautogui.keyUp(tecla)
    time.sleep(random.uniform(0.01, 0.05))
    pyautogui.keyUp(modificador)

def formatear_tiempo(segundos):
    m, s = divmod(int(segundos), 60)
    h, m = divmod(m, 60)
    return f"{h:02d}:{m:02d}:{s:02d}"

def inicializar_logs():
    if not os.path.exists("registro_precios.csv"):
        with open("registro_precios.csv", "w") as f:
            f.write("Timestamp,Precio_Detectado\n")
    if not os.path.exists("registro_operativa.csv"):
        with open("registro_operativa.csv", "w") as f:
            f.write("Timestamp,Vuelta,Señal,Stake,Resultado,Saldo_Actual,Tiempo_Operando\n")

def ejecutar_bunker():
    coords = cargar_coords()
    ojo = PriceEye()
    inicializar_logs()
    
    print("🤖 --- BÚNKER ARGOS INICIADO --- 🤖")
    print("Modo: Control Manual de Stake | Logger: ON | Objetivo: 15%")
    print("-" * 75)
    
    while True:
        try:
            saldo_input = float(input("👉 Introduce tu saldo inicial (ej. 100.00): "))
            break
        except ValueError:
            print("❌ Formato incorrecto. Usa números.")

    # Inicializamos el gestor con el payout del 92%
    gestor = MasanielloNormal(caja_inicial=saldo_input, payout=92)
    objetivo_global = saldo_input * 1.15
    tiempo_inicio = time.time()
    
    print(f"\n🎯 META DE BENEFICIO (15%): ${objetivo_global:.2f}")
    
    while True:
        # 1. VERIFICACIÓN STOP WIN (15% o superior)
        if gestor.caja_actual >= objetivo_global:
            tiempo_total = formatear_tiempo(time.time() - tiempo_inicio)
            print("\n" + "🌟" * 30)
            print(f"🎉 ¡OBJETIVO ALCANZADO O SUPERADO! 🎉")
            print(f"💰 Saldo Final: ${gestor.caja_actual:.2f}")
            print(f"📈 Beneficio: ${gestor.caja_actual - saldo_input:.2f}")
            print(f"⏱️ Tiempo total: {tiempo_total}")
            print("🌟" * 30)
            break

        # 2. CÁLCULO DE PRÓXIMO STAKE
        stake = gestor.calcular_stake()
        
        # Manejo de abortos (Riesgo 20% o Fin de Ciclo)
        if isinstance(stake, str):
            gestor.reset_vuelta(stake)
            continue

        # 3. INTERRUPCIÓN HUMANA: CONFIGURAR IMPORTE
        print("\n" + "─" * 40)
        print(f"📝 PASO 1: Pon el importe en el broker: ${stake:.2f}")
        print(f"📊 Riesgo acumulado en vuelta: ${gestor.perdida_acumulada:.2f} / ${gestor.limite_perdida_vuelta:.2f}")
        input(f"✅ Presiona ENTER cuando el importe esté listo para empezar a buscar señal...")
        
        # --- GANAR FOCO EN ÁREA SEGURA ---
        print("🎯 Asegurando foco en el área segura de forma aleatoria...")
        z_segura = coords['zona_segura_grafico']
        x_min, y_min = z_segura['top_left']
        x_max, y_max = z_segura['bottom_right']
        
        target_x = random.randint(min(x_min, x_max), max(x_min, x_max))
        target_y = random.randint(min(y_min, y_max), max(y_min, y_max))
        pyautogui.click(target_x, target_y)
        
        print(f"\n📡 Escaneando mercado... (Operando: {formatear_tiempo(time.time() - tiempo_inicio)})")
        ticks = []
        
        # 4. BUCLE DE CAZA DE SEÑAL
        while True:
            precio = ojo.get_price()
            
            # --- MONITOR DE RAYOS X ---
            # Ahora imprimirá SIEMPRE el precio (o 'None') en la misma línea
            print(f"👁️ Leyendo precio: {precio}  |  Ticks en inercia: {len(ticks)}/8      ", end='\r', flush=True)

            if precio is None: 
                time.sleep(0.05)
                continue

            # Registro de ticks para inercia
            if not ticks or precio != ticks[-1]:
                now_str = datetime.now().strftime("%H:%M:%S.%f")[:-3]
                with open("registro_precios.csv", "a") as f:
                    f.write(f"{now_str},{precio}\n")

                ticks.append(precio)
                if len(ticks) > 10: ticks.pop(0)

            # Lógica de disparo (Inercia de ticks)
            if len(ticks) >= 8:
                deltas = [ticks[i] - ticks[i-1] for i in range(1, len(ticks))]
                direcciones = [1 if d > 0 else (-1 if d < 0 else 0) for d in deltas]
                tendencia_previa = sum(deltas[-7:-2])
                
                señal = None
                if tendencia_previa < 0 and direcciones[-1] == -1 and direcciones[-2] == -1:
                    señal = "PUT"
                elif tendencia_previa > 0 and direcciones[-1] == 1 and direcciones[-2] == 1:
                    señal = "CALL"

                if señal:
                    now_str_signal = datetime.now().strftime("%H:%M:%S.%f")[:-3]
                    print("\n") # Limpia la línea del monitor de precio
                    print(f"🚀 SEÑAL: {señal} | Ejecutando disparo por teclado...")
                    
                    # DISPARO POR TECLADO COMBINADO
                    if señal == "CALL":
                        disparo_humanizado_combo('shift', 'w')
                    else:
                        disparo_humanizado_combo('shift', 's')
                    
                    # VEREDICTO MANUAL
                    veredicto = ""
                    while veredicto not in ['W', 'L', 'E']:
                        veredicto = input(f"💰 Resultado de ${stake:.2f} (W/L/E): ").strip().upper()
                    
                    gestor.registrar_resultado(veredicto, float(f"{stake:.2f}"))
                    
                    # Log de operativa
                    with open("registro_operativa.csv", "a") as f:
                        t_op = formatear_tiempo(time.time() - tiempo_inicio)
                        f.write(f"{now_str_signal},{gestor.num_vuelta},{señal},{stake:.2f},{veredicto},{gestor.caja_actual:.2f},{t_op}\n")
                    
                    break # Volver al bucle maestro para siguiente operación o Reset

            time.sleep(0.05)

if __name__ == "__main__":
    try:
        ejecutar_bunker()
    except KeyboardInterrupt:
        print("\n\n🛑 APAGADO MANUAL DETECTADO.")