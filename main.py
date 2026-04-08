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
from utils.interface import ArgosInterface  # <--- NUEVO

PATH_LOCK = "lock.json"

class ArgosBunker:
    def __init__(self):
        self._verificar_fatiga()
        with open("coords.json", 'r') as f: self.coords = json.load(f)
        self.ojo = PriceEye()
        self.mano = CyborgHand(self.coords)
        self.estrategia = InertiaStrategy()
        self.escriba = ArgosLogger()
        self.interface = ArgosInterface()  # <--- NUEVO
        
        self.limite_sesion_seg = random.uniform(45, 60) * 60
        self.inicio_sesion = time.time()
        self.saldo_inicial = 0.0

    def _verificar_fatiga(self):
        """Si existe un candado activo, el sistema no arranca."""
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
        saldo_input = float(input("👉 Saldo inicial: "))
        self.saldo_inicial = saldo_input
        self.gestor = MasanielloNormal(caja_inicial=saldo_input, payout=92)
        objetivo = saldo_input * 1.15
        
        print(f"🎯 Objetivo: ${objetivo:.2f} | Sesión: {self.limite_sesion_seg/60:.1f} min.")

        while True:
            if time.time() - self.inicio_sesion >= self.limite_sesion_seg:
                self._bloquear_por_seguridad("LÍMITE DE TIEMPO ALCANZADO")

            if self.gestor.caja_actual >= objetivo:
                self._bloquear_por_seguridad("META DIARIA ALCANZADA")

            stake = self.gestor.calcular_stake()
            if isinstance(stake, str):
                self.gestor.reset_vuelta(stake)
                continue

            # --- LLAMADA A LA INTERFAZ EXTERNALIZADA ---
            self.interface.mostrar_panel_proyecciones(self.gestor, self.saldo_inicial, stake)
            
            input("✅ Presiona ENTER para armar (Confirmación humana)...")
            
            self.mano.ganar_foco_estocastico()
            senal, ts = self._esperar_senal()
            
            self.mano.ejecutar_disparo(senal)
            res = input(f"💰 Resultado {senal} (W/L/E): ").upper()
            
            self.gestor.registrar_resultado(res, stake)
            self.escriba.registrar_operativa(ts, self.gestor.num_vuelta, senal, stake, res, self.gestor.caja_actual)

    def _esperar_senal(self):
        ticks = []
        while True:
            if time.time() - self.inicio_sesion >= self.limite_sesion_seg:
                self._bloquear_por_seguridad("LÍMITE DE TIEMPO DURANTE ESCANEO")

            p = self.ojo.get_price()
            if p:
                if not ticks or p != ticks[-1]:
                    self.escriba.registrar_precio(p)
                    ticks.append(p)
                    if len(ticks) > 8: ticks.pop(0)
                
                # Monitor visual externalizado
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
        print("\n🛑 Apagado de emergencia.")