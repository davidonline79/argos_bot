import time
import json
import os
import random
from datetime import datetime

# Importaciones Modulares
from perception.vision import PriceEye 
from core.masaniello_demo import MasanielloNormal
from core.strategy import InertiaStrategy
from action.interaction import CyborgHand
from utils.logger import ArgosLogger
from utils.interface import ArgosInterface

PATH_LOCK = "lock.json"

class ArgosBunker:
    def __init__(self):
        self._verificar_fatiga()
        with open("coords.json", 'r') as f: self.coords = json.load(f)
        self.ojo = PriceEye()
        self.mano = CyborgHand(self.coords)
        self.estrategia = InertiaStrategy()
        self.escriba = ArgosLogger()
        self.interface = ArgosInterface()
        
        self.limite_sesion_seg = random.uniform(45, 60) * 60
        self.inicio_sesion = time.time()
        self.saldo_inicial = 0.0

    def _verificar_fatiga(self):
        if os.path.exists(PATH_LOCK):
            with open(PATH_LOCK, 'r') as f:
                unlock_time = json.load(f).get("unlock_time", 0)
                if time.time() < unlock_time:
                    restante = (unlock_time - time.time()) / 60
                    print(f"🛑 SISTEMA EN FATIGA. Bloqueado {restante:.1f} min.")
                    exit(0)

    def _bloquear_por_seguridad(self, motivo):
        minutos = random.uniform(45, 60)
        with open(PATH_LOCK, 'w') as f:
            json.dump({"unlock_time": time.time() + (minutos * 60)}, f)
        print(f"\n🔒 {motivo}. Sistema bloqueado {minutos:.1f} min.")
        exit(0)

    def iniciar(self):
        try:
            saldo_input = float(input("👉 Saldo inicial: "))
        except ValueError:
            print("❌ Saldo inválido.")
            return

        self.saldo_inicial = saldo_input
        self.gestor = MasanielloNormal(caja_inicial=saldo_input, payout=92)
        objetivo = saldo_input * 1.15
        
        print(f"🎯 Objetivo: ${objetivo:.2f} | Sesión: {self.limite_sesion_seg/60:.1f} min.")

        while True:
            # 1. Verificaciones de seguridad
            if time.time() - self.inicio_sesion >= self.limite_sesion_seg:
                self._bloquear_por_seguridad("LÍMITE DE TIEMPO ALCANZADO")

            if self.gestor.caja_actual >= objetivo:
                self._bloquear_por_seguridad("META DIARIA ALCANZADA")

            # 2. Cálculo de Stake
            stake = self.gestor.calcular_stake()
            if isinstance(stake, str):
                self.gestor.reset_vuelta(stake)
                continue

            # 3. Mostrar Panel y CAPTURAR SALIDA
            self.interface.mostrar_panel_proyecciones(self.gestor, self.saldo_inicial, stake)
            
            opcion = input("👉 ENTER para armar | 'Q' para salir: ").strip().lower()
            if opcion == 'q':
                print("\n👋 Salida segura confirmada. ¡Hasta pronto!")
                return # Finaliza el bot inmediatamente

            # 4. Proceso de Caza
            self.mano.ganar_foco_estocastico()
            senal, ts = self._esperar_senal()
            
            # 5. Disparo y Veredicto
            self.mano.ejecutar_disparo(senal)
            
            veredicto = ""
            while veredicto not in ['W', 'L', 'E', 'Q']:
                veredicto = input(f"💰 Resultado {senal} (W/L/E o 'Q' para salir): ").strip().upper()
            
            if veredicto == 'Q':
                print("\n👋 Operación abortada. Saliendo...")
                return

            # 6. Registro (Solo si no salimos)
            self.gestor.registrar_resultado(veredicto, float(f"{stake:.2f}"))
            self.escriba.registrar_operativa(ts, self.gestor.num_vuelta, senal, stake, veredicto, self.gestor.caja_actual)

    def _esperar_senal(self):
        ticks = []
        while True:
            p = self.ojo.get_price()
            if p:
                if not ticks or p != ticks[-1]:
                    self.escriba.registrar_precio(p)
                    ticks.append(p)
                    if len(ticks) > 8: ticks.pop(0)
                
                self.interface.monitor_visual(p, len(ticks))
                senal = self.estrategia.analizar(ticks)
                if senal: 
                    print(f"\n🔥 DISPARANDO {senal}")
                    return senal, datetime.now().strftime("%H:%M:%S")
            time.sleep(0.05)

if __name__ == "__main__":
    try:
        ArgosBunker().iniciar()
    except KeyboardInterrupt:
        print("\n\n🛑 APAGADO DE EMERGENCIA (Ctrl+C).")