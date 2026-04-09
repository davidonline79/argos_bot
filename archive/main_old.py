import sys, time, threading
from collections import deque
from config import config as cfg
from perception.browser_eye import BrowserEye
from perception.vision import AssetVerifier
from action.interaction import CyborgHand
from core.masaniello_demo import MasanielloNormal
from core.strategy import InertiaStrategy
from core.market_analyzer import MarketFilter, SRDetector
from utils.logger import ArgosLogger
from utils.tui_view import TUIView
from utils.operaciones_registro import RegistroVuelta
from core.engine import BunkerEngine
from brain.recolector_datos import RecolectorIA
from brain.validator import SignalValidatorIA
from brain.features import extract_features

class ArgosBunker:
    CAPTURA_SLEEP_S = 0.01     # 100 Hz - captura agresiva sin parar
    ANALISIS_MIN_TICKS = 30    # Analiza tan pronto como tenga 30+ ticks
    ANALISIS_BUFFER_TICKS = 1200  # Acumula más historia para S/R largo plazo
    SR_PROXIMIDAD_PUNTOS = 0.0005  # ~5 pips en pares FX de 5 decimales

    def __init__(self):
        # Inicialización de componentes externos
        self.ojo_radar = BrowserEye() 
        self.ojo_visual = AssetVerifier()
        self.mano = CyborgHand()
        self.estrategia = InertiaStrategy()
        self.filtro = MarketFilter(ventana_ticks=300)
        self.sr_detector = SRDetector(ventana_analisis=300, sensibilidad=10)
        
        # Nuevos módulos externalizados
        self.engine = BunkerEngine(self.ojo_radar, self.ojo_visual, self.estrategia)
        self.ui = TUIView()
        self.recolector = RecolectorIA()
        self.escriba = ArgosLogger()
        self.validador = SignalValidatorIA(umbral=cfg.IA_UMBRAL_VETO)

        self.saldo_inicial, self.inicio_sesion, self.historial_vueltas = 0.0, 0, []
        self.operaciones_cerradas = 0
        
        # Estado de operación y captura en background
        self.ticks_captura_bg = deque(maxlen=self.ANALISIS_BUFFER_TICKS)
        self.captura_activa = False
        self.thread_captura = None
        self.registro_vuelta_actual = None
        self.primer_disparo = True

    def _caputra_background(self):
        """Thread que captura precios continuamente en background.
        Actualiza self.ticks_captura_bg sin parar, incluso durante validaciones.
        """
        while self.captura_activa:
            p = self.ojo_radar.get_price()
            if p is not None:
                if not self.ticks_captura_bg or p != self.ticks_captura_bg[-1]:
                    self.ticks_captura_bg.append(p)
            time.sleep(self.CAPTURA_SLEEP_S)

    def _capturar_y_analizar(self, ticks_filtro):
        """Captura continua sin parar + análisis inmediato de fase.
        Usa deque con maxlen para limitar memoria sin crecimiento descontrolado.
        Devuelve (fase, ticks_filtro) cuando hay suficientes datos y está listo para operar.
        """
        while True:
            # Captura agresiva: cada 0.01s sin parar
            p = self.ojo_radar.get_price()
            if p is not None:
                # deque con maxlen descarta automáticamente el más antiguo al llegar al límite
                if not ticks_filtro or p != ticks_filtro[-1]:
                    ticks_filtro.append(p)

            # Análisis inmediato si tenemos datos suficientes
            if len(ticks_filtro) >= self.ANALISIS_MIN_TICKS:
                fase, _ = self.filtro.analizar_fase(list(ticks_filtro))
            else:
                fase = "ANALIZANDO"

            self.ui.render(
                fase,
                len(ticks_filtro),
                self.gestor,
                self.saldo_inicial,
                self.inicio_sesion,
                self.historial_vueltas,
            )

            # Si está en TENDENCIA/ESTABLE, estamos listos para operar
            if fase in ["TENDENCIA", "ESTABLE"]:
                return fase, ticks_filtro

            # Si está LATERAL, da opción de continuar o sincronizar
            if fase == "LATERAL":
                print("\n⚠️ LATERAL. [ENTER] Continuar análisis | [V] Sincronizar par")
                op_lat = input().strip().lower()
                if op_lat == 'v':
                    self.engine.sincronizar_par()
                ticks_filtro.clear()
                continue

            time.sleep(self.CAPTURA_SLEEP_S)

    def _veto_por_sr(self, senal, ticks_filtro):
        if not ticks_filtro:
            return False

        precio_actual = ticks_filtro[-1]
        soportes, resistencias = self.sr_detector.detectar_niveles(ticks_filtro)

        if senal == 'CALL' and self.sr_detector.cerca_de_nivel(
            precio_actual,
            resistencias,
            self.SR_PROXIMIDAD_PUNTOS,
        ):
            return True

        if senal == 'PUT' and self.sr_detector.cerca_de_nivel(
            precio_actual,
            soportes,
            self.SR_PROXIMIDAD_PUNTOS,
        ):
            return True

        return False

    def _veto_por_tendencia(self, senal, ticks_filtro):
        """Rechaza señal si no está a favor de la tendencia real.
        
        CALL solo es válido en tendencia ALCISTA.
        PUT solo es válido en tendencia BAJISTA.
        """
        if not ticks_filtro or len(ticks_filtro) < 100:
            return False  # No veto si no hay datos
        
        direccion = self.filtro.detectar_direccion_tendencia(list(ticks_filtro))
        
        # Si la tendencia es alcista y viene CALL → OK
        if direccion == "ALCISTA" and senal == "CALL":
            return False
        
        # Si la tendencia es bajista y viene PUT → OK
        if direccion == "BAJISTA" and senal == "PUT":
            return False
        
        # Cualquier otro caso = veto (señal contraria a tendencia o indeterminada)
        return True

    def _generar_senal_automatica(self, ticks_filtro):
        """Genera señal automáticamente sin esperar input usuario.
        Retorna la dirección (CALL/PUT) o None si no hay señal válida.
        """
        if len(ticks_filtro) < 30:
            return None
        
        senal, _ = self.engine.esperar_senal()
        return senal
    
    def _validar_senal_cascada(self, senal, ticks_filtro):
        """Valida cascada de vetos. Retorna True si señal es válida."""
        # Veto Tendencia
        if self._veto_por_tendencia(senal, ticks_filtro):
            direccion = self.filtro.detectar_direccion_tendencia(ticks_filtro)
            print(f"\n🚫 VETO TENDENCIA — {senal} vs {direccion}. Señal contraria.")
            return False
        
        # Veto S/R
        if self._veto_por_sr(senal, ticks_filtro):
            print("\n[VETO S/R] Proximidad a zona crítica.")
            return False
        
        return True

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
        # Usar deque con maxlen para limitar memoria automáticamente
        ticks_filtro = deque(maxlen=self.ANALISIS_BUFFER_TICKS)

        while True:
            fase, ticks_filtro = self._capturar_y_analizar(ticks_filtro)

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
            
            # ══════ BLOQUEO SI LATERAL (SIN BYPASS MANUAL) ══════════════════════════
            if fase == "LATERAL":
                print("\n⛔ MERCADO EN LATERAL → NO OPERAR. [ENTER] para continuar análisis.")
                input()
                continue

            op = input("\n👉 [ENTER] Armar | [V] Sincronizar | [Q] Salir: ").lower()
            if op == 'q': break
            if op == 'v': 
                self.engine.sincronizar_par()
                ticks_filtro.clear()
                continue

            senal, ts = self.engine.esperar_senal()

            # ─── Veto Tendencia: Solo opera a favor de dirección real ───────
            if self._veto_por_tendencia(senal, list(ticks_filtro)):
                direccion = self.filtro.detectar_direccion_tendencia(list(ticks_filtro))
                print(f"\n🚫 VETO TENDENCIA — {senal} vs {direccion}. Señal contraria.")
                ticks_filtro.clear()
                continue

            # ─── Veto S/R: Seguridad geométrica ───────────────────────────────
            if self._veto_por_sr(senal, list(ticks_filtro)):
                print("\n[VETO S/R] Proximidad a zona crítica.")
                ticks_filtro.clear()
                continue

            # ─── Veto de IA ───────────────────────────────────────────────────────
            feats  = extract_features(list(ticks_filtro))
            vetado, prob = self.validador.veto(list(ticks_filtro), senal)
            if vetado:
                print(f"\n🤖 VETO IA — P(Win)={prob:.1%} < {cfg.IA_UMBRAL_VETO:.0%}. Señal descartada.")
                ticks_filtro.clear()
                continue

            if self.validador.activo:
                print(f"\n✅ IA APROBADA — P(Win)={prob:.1%}")

            self.mano.ganar_foco_estocastico()
            self.mano.ejecutar_disparo(senal)

            res = ""
            while res not in ['W', 'L', 'E', 'V']:
                res = input(f"📊 RESULTADO {senal} (W/L/E o 'V' sincronizar): ").upper()

            if res == 'V': self.engine.sincronizar_par(); ticks_filtro.clear(); continue

            if res in ['W', 'L']:
                self.recolector.guardar_ejemplo(list(ticks_filtro), senal, res)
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