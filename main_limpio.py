import time
import json
import random
import os
import pyautogui
from datetime import datetime
from perception.vision import PriceEye 
from core.masaniello_demo import MasanielloNormal

PATH_COORDS = "coords.json"

class ArgosBunker:
    def __init__(self):
        """Inicializa los componentes principales del Búnker."""
        self.coords = self._cargar_coords()
        self.ojo = PriceEye()
        self.gestor = None
        self.objetivo_global = 0.0
        self.tiempo_inicio = None
        
        self._inicializar_logs()

    # ==========================================
    # ⚙️ CONFIGURACIÓN Y UTILIDADES
    # ==========================================
    def _cargar_coords(self):
        try:
            with open(PATH_COORDS, 'r') as f:
                return json.load(f)
        except FileNotFoundError:
            print(f"❌ Error: No se encuentra {PATH_COORDS}.")
            exit(1)

    def _inicializar_logs(self):
        if not os.path.exists("registro_precios.csv"):
            with open("registro_precios.csv", "w") as f:
                f.write("Timestamp,Precio_Detectado\n")
        if not os.path.exists("registro_operativa.csv"):
            with open("registro_operativa.csv", "w") as f:
                f.write("Timestamp,Vuelta,Señal,Stake,Resultado,Saldo_Actual,Tiempo_Operando\n")

    def _formatear_tiempo(self, segundos):
        m, s = divmod(int(segundos), 60)
        h, m = divmod(m, 60)
        return f"{h:02d}:{m:02d}:{s:02d}"

    def _registrar_precio(self, precio):
        now_str = datetime.now().strftime("%H:%M:%S.%f")[:-3]
        with open("registro_precios.csv", "a") as f:
            f.write(f"{now_str},{precio}\n")

    def _registrar_operativa(self, timestamp, senal, stake, veredicto):
        t_op = self._formatear_tiempo(time.time() - self.tiempo_inicio)
        with open("registro_operativa.csv", "a") as f:
            f.write(f"{timestamp},{self.gestor.num_vuelta},{senal},{stake:.2f},{veredicto},{self.gestor.caja_actual:.2f},{t_op}\n")

    # ==========================================
    # 🛡️ MÓDULO DE EVASIÓN Y CONTROL FÍSICO
    # ==========================================
    def _disparo_humanizado_combo(self, modificador, tecla):
        """Simula la presión física humana de un atajo de teclado."""
        time.sleep(random.uniform(0.15, 0.35)) # Retraso cognitivo
        pyautogui.keyDown(modificador)
        time.sleep(random.uniform(0.03, 0.08)) # Retraso entre dedos
        pyautogui.keyDown(tecla)
        time.sleep(random.uniform(0.05, 0.15)) # Presión de tecla
        pyautogui.keyUp(tecla)
        time.sleep(random.uniform(0.01, 0.05))
        pyautogui.keyUp(modificador)

    def _ejecutar_disparo(self, senal):
        print(f"🚀 SEÑAL: {senal} | Ejecutando disparo por teclado...")
        if senal == "CALL":
            self._disparo_humanizado_combo('shift', 'w')
        else:
            self._disparo_humanizado_combo('shift', 's')

    def _ganar_foco_estocastico(self):
        """Hace un clic aleatorio dentro de la zona segura para devolver el foco a Chrome."""
        print("🎯 Asegurando foco en el área segura de forma aleatoria...")
        z_segura = self.coords['zona_segura_grafico']
        x_min, y_min = z_segura['top_left']
        x_max, y_max = z_segura['bottom_right']
        
        target_x = random.randint(min(x_min, x_max), max(x_min, x_max))
        target_y = random.randint(min(y_min, y_max), max(y_min, y_max))
        pyautogui.click(target_x, target_y)

    # ==========================================
    # 🧠 MÓDULO DE ESTRATEGIA (INERCIA)
    # ==========================================
    def _analizar_inercia(self, ticks):
        """Evalúa el array de ticks y devuelve 'CALL', 'PUT' o None."""
        if len(ticks) < 8:
            return None
            
        deltas = [ticks[i] - ticks[i-1] for i in range(1, len(ticks))]
        direcciones = [1 if d > 0 else (-1 if d < 0 else 0) for d in deltas]
        tendencia_previa = sum(deltas[-7:-2])
        
        if tendencia_previa < 0 and direcciones[-1] == -1 and direcciones[-2] == -1:
            return "PUT"
        elif tendencia_previa > 0 and direcciones[-1] == 1 and direcciones[-2] == 1:
            return "CALL"
            
        return None

    def _escanear_mercado(self):
        """Bucle dedicado exclusivamente a cazar la señal visual."""
        print(f"\n📡 Escaneando mercado... (Operando: {self._formatear_tiempo(time.time() - self.tiempo_inicio)})")
        ticks = []
        
        while True:
            precio = self.ojo.get_price()
            print(f"👁️ Leyendo precio: {precio}  |  Ticks en inercia: {len(ticks)}/8      ", end='\r', flush=True)

            if precio is None: 
                time.sleep(0.05)
                continue

            if not ticks or precio != ticks[-1]:
                self._registrar_precio(precio)
                ticks.append(precio)
                if len(ticks) > 10: 
                    ticks.pop(0)

            senal = self._analizar_inercia(ticks)
            if senal:
                print("\n") # Limpiar la línea del monitor
                now_str_signal = datetime.now().strftime("%H:%M:%S.%f")[:-3]
                return senal, now_str_signal

            time.sleep(0.05)

    # ==========================================
    # 🔄 NÚCLEO DE ORQUESTACIÓN
    # ==========================================
    def iniciar(self):
        """Flujo principal y estado de la aplicación."""
        print("🤖 --- BÚNKER ARGOS INICIADO --- 🤖")
        print("Modo: Control Manual de Stake | Logger: ON | Arquitectura: Limpia")
        print("-" * 75)
        
        while True:
            try:
                saldo_input = float(input("👉 Introduce tu saldo inicial (ej. 100.00): "))
                break
            except ValueError:
                print("❌ Formato incorrecto. Usa números.")

        self.gestor = MasanielloNormal(caja_inicial=saldo_input, payout=92)
        self.objetivo_global = saldo_input * 1.15
        self.tiempo_inicio = time.time()
        
        print(f"\n🎯 META DE BENEFICIO (15%): ${self.objetivo_global:.2f}")
        
        self._ciclo_operativo(saldo_input)

    def _ciclo_operativo(self, saldo_inicial):
        """Gestiona el bucle de operaciones del Masaniello."""
        while True:
            # 1. Verificación de Stop Win
            if self.gestor.caja_actual >= self.objetivo_global:
                self._imprimir_resumen_final(saldo_inicial)
                break

            # 2. Cálculo de Stake
            stake = self.gestor.calcular_stake()
            if isinstance(stake, str):
                self.gestor.reset_vuelta(stake)
                continue

            # 3. Intervención Humana
            print("\n" + "─" * 40)
            print(f"📝 PASO 1: Pon el importe en el broker: ${stake:.2f}")
            print(f"📊 Riesgo acumulado en vuelta: ${self.gestor.perdida_acumulada:.2f} / ${self.gestor.limite_perdida_vuelta:.2f}")
            input("✅ Presiona ENTER cuando el importe esté listo para empezar a buscar señal...")
            
            # 4. Preparación y Caza
            self._ganar_foco_estocastico()
            senal, timestamp_senal = self._escanear_mercado()
            
            # 5. Ejecución
            self._ejecutar_disparo(senal)
            
            # 6. Resolución
            veredicto = ""
            while veredicto not in ['W', 'L', 'E']:
                veredicto = input(f"💰 Resultado de ${stake:.2f} (W/L/E): ").strip().upper()
            
            self.gestor.registrar_resultado(veredicto, float(f"{stake:.2f}"))
            self._registrar_operativa(timestamp_senal, senal, stake, veredicto)

    def _imprimir_resumen_final(self, saldo_inicial):
        tiempo_total = self._formatear_tiempo(time.time() - self.tiempo_inicio)
        print("\n" + "🌟" * 30)
        print(f"🎉 ¡OBJETIVO ALCANZADO O SUPERADO! 🎉")
        print(f"💰 Saldo Final: ${self.gestor.caja_actual:.2f}")
        print(f"📈 Beneficio: ${self.gestor.caja_actual - saldo_inicial:.2f}")
        print(f"⏱️ Tiempo total: {tiempo_total}")
        print("🌟" * 30)

if __name__ == "__main__":
    try:
        bunker = ArgosBunker()
        bunker.iniciar()
    except KeyboardInterrupt:
        print("\n\n🛑 APAGADO MANUAL DETECTADO.")