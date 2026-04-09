import sys, time
from config import config as cfg
from perception.browser_eye import BrowserEye
from perception.vision import AssetVerifier
from action.interaction import CyborgHand
from core.masaniello_demo import MasanielloNormal
from core.strategy import InertiaStrategy
from core.market_analyzer import MarketFilter
from utils.logger import ArgosLogger
from utils.tui_view import TUIView
from core.engine import BunkerEngine
from brain.recolector_datos import RecolectorIA
from brain.validator import SignalValidatorIA
from brain.features import extract_features

class ArgosBunker:
    def __init__(self):
        # Inicialización de componentes externos
        self.ojo_radar = BrowserEye() 
        self.ojo_visual = AssetVerifier()
        self.mano = CyborgHand()
        self.estrategia = InertiaStrategy()
        self.filtro = MarketFilter()
        
        # Nuevos módulos externalizados
        self.engine = BunkerEngine(self.ojo_radar, self.ojo_visual, self.estrategia)
        self.ui = TUIView()
        self.recolector = RecolectorIA()
        self.escriba = ArgosLogger()
        self.validador = SignalValidatorIA(umbral=cfg.IA_UMBRAL_VETO)

        self.saldo_inicial, self.inicio_sesion, self.historial_vueltas = 0.0, 0, []
        self.operaciones_cerradas = 0

    def _debe_detener_sesion(self):
        if self.operaciones_cerradas >= cfg.MAX_OPERACIONES_SESION:
            print(f"🛑 Límite de operaciones alcanzado ({cfg.MAX_OPERACIONES_SESION}).")
            return True

        perdida_pct = ((self.saldo_inicial - self.gestor.caja_actual) / self.saldo_inicial) * 100
        if perdida_pct >= cfg.STOP_LOSS_SESION_PCT:
            print(f"🛑 Stop-loss de sesión alcanzado ({perdida_pct:.2f}%).")
            return True

        return False

    def iniciar(self):
        self.ojo_radar.activo_esperado = cfg.ACTIVO_ID
        try:
            self.saldo_inicial = float(input("👉 Introduce Saldo Inicial: "))
            self.inicio_sesion = time.time()
        except (TypeError, ValueError):
            print("❌ Saldo inválido. Debes introducir un número.")
            return

        if self.saldo_inicial <= 0:
            print("❌ Saldo inicial debe ser mayor que 0.")
            return

        self.gestor = MasanielloNormal(caja_inicial=self.saldo_inicial, payout=cfg.PAYOUT)
        ticks_filtro = []

        while True:
            fase = "ANALIZANDO"
            while fase in ["ANALIZANDO", "LATERAL"]:
                p = self.ojo_radar.get_price()
                if p is not None:
                    if not ticks_filtro or p != ticks_filtro[-1]:
                        ticks_filtro.append(p)
                        ticks_filtro = ticks_filtro[-240:]
                    fase, _ = self.filtro.analizar_fase(ticks_filtro)
                
                self.ui.render(fase, len(ticks_filtro), self.gestor, self.saldo_inicial, self.inicio_sesion, self.historial_vueltas)
                
                if fase == "LATERAL":
                    print(f"\n⚠️ LATERAL. [ENTER] Re-analizar | [V] Sincronizar par")
                    op_lat = input().strip().lower()
                    if op_lat == 'v':
                        self.engine.sincronizar_par()
                    ticks_filtro = []
                time.sleep(0.01)

            stake = self.gestor.calcular_stake()
            if isinstance(stake, str):
                ganancia = self.gestor.caja_actual - self.saldo_inicial
                icono = "✅" if "EXITOSA" in stake else "❌"
                self.historial_vueltas.append(f"{icono} ${ganancia:+.2f}")
                self.gestor.reset_vuelta(stake); continue

            # Proyecciones
            profit_usd = self.gestor.caja_actual - self.saldo_inicial
            pw = ((profit_usd + (stake * self.gestor.payout_rate)) / self.saldo_inicial) * 100
            pl = ((profit_usd - stake) / self.saldo_inicial) * 100

            self.ui.render(fase, len(ticks_filtro), self.gestor, self.saldo_inicial, self.inicio_sesion, self.historial_vueltas, stake, pw, pl)

            if self._debe_detener_sesion():
                break
            
            op = input("\n👉 [ENTER] Armar | [V] Sincronizar | [Q] Salir: ").lower()
            if op == 'q': break
            if op == 'v': 
                self.engine.sincronizar_par()
                ticks_filtro = []; continue

            senal, ts = self.engine.esperar_senal()

            # ─── Veto de IA ───────────────────────────────────────────────────────
            feats  = extract_features(ticks_filtro)
            vetado, prob = self.validador.veto(ticks_filtro, senal)
            if vetado:
                print(f"\n🤖 VETO IA — P(Win)={prob:.1%} < {cfg.IA_UMBRAL_VETO:.0%}. Señal descartada.")
                ticks_filtro = []
                continue

            if self.validador.activo:
                print(f"\n✅ IA APROBADA — P(Win)={prob:.1%}")

            self.mano.ganar_foco_estocastico()
            self.mano.ejecutar_disparo(senal)

            res = ""
            while res not in ['W', 'L', 'E', 'V']:
                res = input(f"📊 RESULTADO {senal} (W/L/E o 'V' sincronizar): ").upper()

            if res == 'V': self.engine.sincronizar_par(); ticks_filtro = []; continue

            if res in ['W', 'L']:
                self.recolector.guardar_ejemplo(ticks_filtro, senal, res)
                self.recolector.guardar_features_ejemplo(feats, senal, res)

            if res in ['W', 'L', 'E']:
                self.operaciones_cerradas += 1

            self.gestor.registrar_resultado(res, float(f"{stake:.2f}"))
            self.escriba.registrar_operativa(ts, self.gestor.num_vuelta, senal, stake, res, self.gestor.caja_actual)

if __name__ == "__main__":
    try:
        cfg.validar_configuracion()
        ArgosBunker().iniciar()
    except KeyboardInterrupt: sys.exit()