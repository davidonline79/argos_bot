import time, json, os, random
from datetime import datetime
from perception.vision import PriceEye 
from core.masaniello_demo import MasanielloNormal
from core.strategy import InertiaStrategy
from core.market_analyzer import MarketFilter 
from action.interaction import CyborgHand
from utils.logger import ArgosLogger
from utils.interface import ArgosInterface

class ArgosBunker:
    def __init__(self):
        with open("coords.json", 'r') as f: self.coords = json.load(f)
        self.ojo, self.mano = PriceEye(), CyborgHand(self.coords)
        self.estrategia, self.filtro = InertiaStrategy(), MarketFilter()
        self.escriba, self.interface = ArgosLogger(), ArgosInterface()
        self.saldo_inicial = 0.0

    def iniciar(self):
        try: self.saldo_inicial = float(input("👉 Saldo inicial: "))
        except: return

        self.gestor = MasanielloNormal(caja_inicial=self.saldo_inicial, payout=92)
        ticks_filtro = []
        fase = "ANALIZANDO"

        while True:
            # FILTRO MERCADO (Re-triggerable localmente)
            if not ticks_filtro:
                fase = "ANALIZANDO"

            while fase in ["ANALIZANDO", "LATERAL"]:
                print(f"⏳ Analizando mercado ({len(ticks_filtro)}/120 ticks)...", end='\r')
                p = self.ojo.get_price()
                if p:
                    if not ticks_filtro or p != ticks_filtro[-1]: ticks_filtro.append(p)
                    fase, _ = self.filtro.analizar_fase(ticks_filtro)
                
                if fase == "LATERAL":
                    print("\n⚠️ MERCADO LATERAL DETECTADO.")
                    input("👉 Cambia de par y presiona ENTER para re-verificar...")
                    ticks_filtro = []; fase = "ANALIZANDO"
                time.sleep(0.1)

            print(f"\n✅ Mercado operativo: {fase}")

            stake = self.gestor.calcular_stake()
            if isinstance(stake, str): self.gestor.reset_vuelta(stake); continue

            self.interface.mostrar_panel_proyecciones(self.gestor, self.saldo_inicial, stake)
            
            # OPCIÓN DE VERIFICAR MANUALMENTE CON 'V'
            opcion = input("👉 ENTER armar | 'V' re-verificar | 'Q' salir: ").lower()
            
            if opcion == 'q': break
            if opcion == 'v':
                ticks_filtro = []; fase = "ANALIZANDO"
                continue

            self.mano.ganar_foco_estocastico()
            senal, ts = self._esperar_senal()
            self.mano.ejecutar_disparo(senal)
            
            res = ""
            while res not in ['W', 'L', 'E', 'V']:
                res = input(f"💰 Resultado {senal} (W/L/E o 'V' para re-verificar): ").upper()
            
            if res == 'V':
                ticks_filtro = []; fase = "ANALIZANDO"
                continue

            self.gestor.registrar_resultado(res, float(f"{stake:.2f}"))
            self.escriba.registrar_operativa(ts, self.gestor.num_vuelta, senal, stake, res, self.gestor.caja_actual)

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
    ArgosBunker().iniciar()