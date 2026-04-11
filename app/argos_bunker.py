"""Orquestador principal de la sesión ArgosBunker."""

import random
import select
import sys
import time
from collections import deque

try:
    import termios
    import tty
except ImportError:
    termios = None
    tty = None

from config import config as cfg
from perception.browser_eye import BrowserEye
from perception.vision import AssetVerifier
from action.interaction import CyborgHand
from action.teclado_numerico import TecladoNumerico
from core.masaniello_demo import MasanielloNormal
from core.strategy import InertiaStrategy  # noqa: F401 (retrocompat)
from core.estrategias import cargar_estrategia, seleccionar_estrategia
from core.market_analyzer import MarketFilter, SRDetector
from core.historico_sr import HistoricoZonasSR
from core.engine import BunkerEngine
from core.captura import CapturaEngine
from core.vetos import VetoEngine
from core.resultado import ResultadoValidator
from core.pipeline import OperacionPipeline
from app.bootstrap import cerrar_navegador_debug
from utils.logger import ArgosLogger
from utils.tui_view import TUIView
from utils.operaciones_registro import RegistroVuelta
from utils.session_manager import SessionManager
from brain.recolector_datos import RecolectorIA
from brain.validator import SignalValidatorIA


class ArgosBunker:
    """Controla el ciclo completo de trading de la sesión."""

    SR_PROXIMIDAD_PUNTOS = 0.0005

    def __init__(self):
        # Percepción
        self.ojo_radar = BrowserEye()
        self.ojo_visual = AssetVerifier()

        # Acción
        self.mano = CyborgHand()
        self.teclado = TecladoNumerico()

        # Análisis de mercado
        nombre_estrategia = seleccionar_estrategia()
        self.estrategia = cargar_estrategia(nombre_estrategia)
        self.filtro = MarketFilter(ventana_ticks=300)
        self.sr_detector = SRDetector(ventana_analisis=300, sensibilidad=10)
        self.historico_sr = HistoricoZonasSR(max_zonas=150, max_edad_seg=3600)

        # UI y logging
        self.ui = TUIView()
        self.escriba = ArgosLogger()

        # IA
        self.recolector = RecolectorIA()
        self.validador_ia = SignalValidatorIA(umbral=cfg.IA_UMBRAL_VETO)

        # Motores especializados
        self.engine = BunkerEngine(self.ojo_radar, self.ojo_visual, self.estrategia)
        self.captura = CapturaEngine(self.ojo_radar, self.filtro, self.ui)
        self.vetos = VetoEngine(self.sr_detector, self.validador_ia,
                                self.SR_PROXIMIDAD_PUNTOS)
        self.resultado_validator = ResultadoValidator(self.ojo_visual, self.mano, self.teclado)
        self.session = SessionManager(self.teclado, self.ojo_visual)

        # Estado de sesión
        self.saldo_inicial = 0.0
        self.inicio_sesion = 0
        self.historial_vueltas = []
        self.operaciones_cerradas = 0
        self.primer_disparo = True
        self._stake_preparado = None
        self.estado_operativo = "Inicializando sesión"
        self.pausa_activa = False
        self._stdin_fd = None
        self._stdin_original = None
        self._salir_solicitado = False

        # Rotación automática de par (cada 2 pérdidas)
        self._perdidas_rot = 0   # retrocompat: espejo de pérdidas consecutivas del par
        self._pares_usados: set = set()  # nombres de pares ya operados en esta sesión
        self._par_actual_id = cfg.ACTIVO_ID
        self._par_inicio_ts = time.time()
        self._par_tiempo_max_seg = random.randint(600, 780)  # 10-13 min
        self._par_perdidas_consecutivas = 0
        self._par_perdidas_total = 0

    def _reset_control_par(self, par_id=None):
        """Resetea contadores del par actual tras una rotación/sincronización."""
        self._par_actual_id = par_id or cfg.ACTIVO_ID
        self._par_inicio_ts = time.time()
        self._par_tiempo_max_seg = random.randint(600, 780)
        self._par_perdidas_consecutivas = 0
        self._par_perdidas_total = 0
        self._perdidas_rot = 0

    def _debe_rotar_por_tiempo(self):
        """Indica si ya se excedió el tiempo máximo aleatorio en el par actual."""
        transcurrido = time.time() - self._par_inicio_ts
        return transcurrido >= self._par_tiempo_max_seg

    def _actualizar_control_par_por_resultado(self, res):
        """Actualiza pérdidas del par y devuelve motivo de rotación si aplica."""
        if res == 'L':
            self._par_perdidas_consecutivas += 1
            self._par_perdidas_total += 1
        elif res in ('W', 'E'):
            self._par_perdidas_consecutivas = 0

        self._perdidas_rot = self._par_perdidas_consecutivas

        if self._par_perdidas_consecutivas >= 2:
            return "2 pérdidas seguidas en el mismo par"
        if self._par_perdidas_total >= 3:
            return "3 pérdidas acumuladas en el mismo par"
        return None

    @staticmethod
    def _normalizar_nombre_par(nombre: str | None) -> str | None:
        if not nombre:
            return None
        limpio = str(nombre).upper().replace('/', '').replace(' ', '')
        if limpio.endswith('OTC') and not limpio.endswith('_OTC'):
            limpio = limpio[:-3] + '_OTC'
        return limpio

    def _rotar_par(self, motivo="criterio de rotación", excluir_actual: bool = False):
        """Escanea la lista de pares, filtra por tipo y elige uno no operado aún."""
        es_otc = cfg.ACTIVO_ID.endswith('_otc')
        etiqueta = "OTC" if es_otc else "Normal"
        self.estado_operativo = f"Escaneando lista de pares ({etiqueta})"
        print(f"\n🔄 Escaneando lista para cambio de par ({etiqueta})... Motivo: {motivo}")

        # Captura OCR de los 13 pares con la lista abierta
        pares = self.mano.capturar_pares_lista(self.ojo_visual)

        # Candidatos del tipo correcto (OTC o Normal) con pago >= 92%
        candidatos = [
            p for p in pares
            if p['es_otc'] == es_otc and (p.get('pago') is None or p['pago'] >= 92.0)
        ]

        if excluir_actual:
            actual_norm = self._normalizar_nombre_par(cfg.ACTIVO_ID)
            candidatos = [
                p for p in candidatos
                if self._normalizar_nombre_par(p.get('nombre')) != actual_norm
            ]

        # Excluir ya usados; si no queda ninguno, reiniciar el histórico
        disponibles = [p for p in candidatos if p['nombre'] not in self._pares_usados]
        if not disponibles:
            print("♻️  Todos los pares del tipo ya fueron operados. Reiniciando historial.")
            self._pares_usados.clear()
            disponibles = candidatos

        if not disponibles:
            print("⚠️ No se encontraron pares del tipo requerido en la lista. Cerrando desplegable.")
            self._perdidas_rot = 0
            return

        nombre_estrategia = str(getattr(getattr(self, 'estrategia', None), 'nombre', '')).lower()
        if nombre_estrategia == 'inercia':
            elegido = random.choice(disponibles)
        else:
            elegido = disponibles[0]
        nombre = elegido['nombre'] or f"pos{elegido['indice']+1}"
        pago   = elegido.get('pago')
        pago_str = f"  pago={pago:.0f}%" if pago is not None else ""
        print(f"✅ Par elegido: {nombre} (posición {elegido['indice']+1}/13{pago_str})")
        self.estado_operativo = f"Cambiando a par: {nombre}"

        # La lista ya está abierta tras capturar_pares_lista
        self.mano.click_en_par(elegido)
        if elegido['nombre']:
            self._pares_usados.add(elegido['nombre'])

        # Actualizar payout en Masaniello si se leyó correctamente
        if pago is not None and hasattr(self, 'gestor'):
            self.gestor.actualizar_payout(pago)
            cfg.PAYOUT = pago
            print(f"💰 Payout actualizado a {pago:.0f}%")

        time.sleep(0.5)
        if not self.engine.sincronizar_par():
            print("⚠️ No se pudo sincronizar el nuevo par. Continuando de todas formas.")
        self._reset_control_par(cfg.ACTIVO_ID)

    def _generar_senal(self, ticks):
        if len(ticks) < 30:
            return None

        ventana = list(ticks)[-30:]
        senal = self.estrategia.generar_senal(ventana)
        if senal:
            return senal

        senal, _ = self.engine.esperar_senal(
            pausa_callback=self._pausa_callback,
            esperar_pausa_callback=self._esperar_si_pausado,
            timeout_seg=8.0,
            ticks_iniciales=ventana,
        )
        return senal

    def _activar_lectura_teclas(self):
        if termios is None or tty is None:
            return
        if not sys.stdin.isatty():
            return
        try:
            self._stdin_fd = sys.stdin.fileno()
            self._stdin_original = termios.tcgetattr(self._stdin_fd)
            tty.setcbreak(self._stdin_fd)
        except Exception:
            self._stdin_fd = None
            self._stdin_original = None

    def _desactivar_lectura_teclas(self):
        if self._stdin_fd is None or self._stdin_original is None or termios is None:
            return
        try:
            termios.tcsetattr(self._stdin_fd, termios.TCSADRAIN, self._stdin_original)
        except Exception:
            pass

    def _leer_tecla_no_bloqueante(self):
        if self._stdin_fd is None:
            return None
        try:
            ready, _, _ = select.select([sys.stdin], [], [], 0)
            if ready:
                return sys.stdin.read(1).lower()
        except Exception:
            return None
        return None

    def _pausa_callback(self):
        tecla = self._leer_tecla_no_bloqueante()
        if tecla == 'q':
            self._salir_solicitado = True
            self.pausa_activa = False
            print("\n🛑 Salida solicitada por teclado (Q). Cerrando sesión...")
            return False
        if tecla == 'p' and not self.pausa_activa:
            self.pausa_activa = True
            print("\n⏸️ SESIÓN PAUSADA. Puedes cambiar par o hacer ajustes.")
            print("▶️ Pulsa 'R' para reanudar o 'Q' para salir.")
            return True
        if tecla == 'r' and self.pausa_activa:
            self.pausa_activa = False
            print("\n▶️ SESIÓN REANUDADA. Revalidando par activo...")
            if not self.engine.sincronizar_par():
                print("❌ No se pudo revalidar par tras la pausa.")
                self.pausa_activa = True
                return True
            print("✅ Par revalidado. Continuando...")
            return False
        return self.pausa_activa

    def _esperar_si_pausado(self, ticks_len=0, stake=0.0):
        while self.pausa_activa and not self._salir_solicitado:
            self._pausa_callback()
            if hasattr(self, 'gestor'):
                self.ui.render(
                    "PAUSADO", ticks_len, self.gestor, self.saldo_inicial,
                    self.inicio_sesion, self.historial_vueltas, stake, 0.0, 0.0,
                    estado_operativo="Sesion pausada (R para reanudar)",
                )
            time.sleep(0.1)

    def _cerrar_vuelta(self, stake_msg, registro_vuelta, num_vuelta):
        conteos = registro_vuelta.contar_resultados()
        w = conteos.get("W", 0)
        l = conteos.get("L", 0)
        e = conteos.get("E", 0)
        icono = "✅" if "EXITOSA" in stake_msg else "❌"
        detalle = f"{w}W {l}L"
        if e > 0:
            detalle += f" {e}E"
        self.historial_vueltas.append(f"{icono}{num_vuelta}. {detalle}")
        print("\n" + registro_vuelta.resumen())
        print(self.historico_sr.resumen())
        self.gestor.reset_vuelta(stake_msg)
        return num_vuelta + 1

    def _renderizar(self, fase, ticks, stake):
        profit_usd = self.gestor.caja_actual - self.saldo_inicial
        pw = ((profit_usd + stake * self.gestor.payout_rate) / self.saldo_inicial) * 100
        pl = ((profit_usd - stake) / self.saldo_inicial) * 100
        self.ui.render(
            fase, len(ticks), self.gestor, self.saldo_inicial,
            self.inicio_sesion, self.historial_vueltas, stake, pw, pl,
            estado_operativo=self.estado_operativo,
        )

    @staticmethod
    def _fmt_stake(stake: float) -> str:
        return f"{stake:.0f}" if stake == int(stake) else f"{stake:.2f}"

    def _confirmar_disparo(self, stake, fase, ticks):
        s = self._fmt_stake(stake)
        if self.primer_disparo:
            print(f"✅ MASANIELLO LISTO: ${s} | {fase}")
            print("⏭️ PRIMER DISPARO AUTOMÁTICO...")
        else:
            print(f"\n💰 MASANIELLO AUTO: ${s} | {fase} | Ticks: {len(ticks)}")
        return True

    def _preparar_importe(self, stake):
        stake_redondeado = float(f"{stake:.2f}")
        if self._stake_preparado == stake_redondeado:
            return True

        importe_pantalla = self.teclado.leer_importe_actual()
        if importe_pantalla is not None and abs(importe_pantalla - stake_redondeado) < 0.01:
            print(f"✅ Importe en pantalla ya es ${self._fmt_stake(stake_redondeado)}, no hace falta cambiarlo")
            self._stake_preparado = stake_redondeado
            self.estado_operativo = "Importe preparado, esperando oportunidad"
            return True

        print(f"⌨️  Preparando importe antes de la entrada: ${self._fmt_stake(stake_redondeado)}")
        ok = self.teclado.cambiar_saldo(stake_redondeado)
        if ok:
            self._stake_preparado = stake_redondeado
            self.estado_operativo = "Importe preparado, esperando oportunidad"
            return True

        print("⚠️ No se pudo preparar el importe. Reintentando en el siguiente ciclo...")
        self.estado_operativo = "Error preparando importe"
        return False

    def _verificar_par_post_operacion(self):
        par_ok = self.ojo_visual.confirmar_par_actual()
        ws_ok = self.ojo_radar.confirmar_activo_en_websocket(cfg.ACTIVO_ID, ventana_seg=0.4)

        if par_ok and ws_ok:
            self.estado_operativo = "Operacion cerrada y par verificado"
            return True

        print("⚠️ Par desincronizado tras cierre de operación. Intentando resincronizar...")
        ok = self.engine.sincronizar_par()
        self.estado_operativo = (
            "Operacion cerrada, par resincronizado" if ok
            else "Fallo de verificacion de par"
        )
        return ok

    def _ejecutar_descanso(self, ticks, stake_actual, stake_siguiente):
        """Aplica descanso operativo con preparación de importe y foco en ventanas aleatorias."""
        tiempo_descanso = int(random.uniform(60, 90))
        segundo_preparacion = random.randint(20, 35)
        segundos_restantes_foco = random.randint(5, 10)
        apuesta_preparada_en_descanso = False
        foco_preparado_en_descanso = False

        print(f"\n⏸️  Descansando mercado {tiempo_descanso}s antes de próxima operación...")
        print(f"⌨️  Preparación de apuesta programada al segundo {segundo_preparacion} del descanso")
        print(f"🎯 Preparación de foco programada cuando falten {segundos_restantes_foco}s")

        for seg_restantes in range(tiempo_descanso, 0, -1):
            transcurridos = tiempo_descanso - seg_restantes
            if (
                not apuesta_preparada_en_descanso
                and stake_siguiente is not None
                and transcurridos >= segundo_preparacion
            ):
                print(
                    f"\n⌨️  Descanso: preparando apuesta para próxima entrada "
                    f"(${self._fmt_stake(stake_siguiente)})"
                )
                self._preparar_importe(stake_siguiente)
                apuesta_preparada_en_descanso = True

            if (
                not foco_preparado_en_descanso
                and seg_restantes <= segundos_restantes_foco
            ):
                print(f"\n🎯 Descanso: preparando foco para disparo ({seg_restantes}s restantes)")
                self.mano.ganar_foco_estocastico()
                foco_preparado_en_descanso = True

            self.estado_operativo = f"Descanso mercado: {seg_restantes}s"
            profit_usd = self.gestor.caja_actual - self.saldo_inicial
            stake_render = stake_siguiente if stake_siguiente is not None else stake_actual
            pw_ = ((profit_usd + stake_render * self.gestor.payout_rate) / self.saldo_inicial) * 100
            pl_ = ((profit_usd - stake_render) / self.saldo_inicial) * 100
            self.ui.render(
                "DESCANSO", len(ticks), self.gestor, self.saldo_inicial,
                self.inicio_sesion, self.historial_vueltas, stake_render, pw_, pl_,
                estado_operativo=self.estado_operativo,
            )
            time.sleep(1.0)

        print("\n✅ Descanso completado. Continuando...")

    def iniciar(self):
        self.ojo_radar.activo_esperado = cfg.ACTIVO_ID
        self._activar_lectura_teclas()
        self.inicio_sesion = time.time()
        self.estado_operativo = "Validando par inicial"

        if not self.engine.sincronizar_par():
            print("❌ No se pudo validar el par activo contra WebSocket. Abortando sesión.")
            return
        self._reset_control_par(cfg.ACTIVO_ID)
        self._stake_preparado = None

        self.saldo_inicial = self.session.pedir_saldo()
        if self.saldo_inicial is None:
            return
        self.estado_operativo = "Saldo inicial registrado"
        print("✅ Continuando con saldo detectado (sin solicitud de cambio manual).")

        self.gestor = MasanielloNormal(caja_inicial=self.saldo_inicial, payout=cfg.PAYOUT)
        # Actualiza/cambia par al entrar para empezar sesión en un par fresco.
        self._rotar_par(motivo="actualización inicial al entrar", excluir_actual=True)
        pipeline = OperacionPipeline(
            self.estrategia, self.vetos, self.validador_ia, self.resultado_validator,
            self.recolector, self.escriba, self.sr_detector, self.historico_sr
        )
        ticks = deque(maxlen=CapturaEngine.ANALISIS_BUFFER_TICKS)
        self.captura.iniciar_background()

        num_vuelta = 1
        try:
            while True:
                if self._salir_solicitado:
                    break

                if self._pausa_callback():
                    self._esperar_si_pausado()
                if self._salir_solicitado:
                    break

                # Rotación por permanencia máxima en el mismo par (10-13 min aleatorios)
                if self._debe_rotar_por_tiempo():
                    mins = (time.time() - self._par_inicio_ts) / 60.0
                    self._rotar_par(motivo=f"tiempo en par agotado ({mins:.1f} min)")
                    self._stake_preparado = None
                    continue

                registro_vuelta = RegistroVuelta(num_vuelta)
                self.estado_operativo = "Calculando stake"
                stake = self.gestor.calcular_stake()

                if isinstance(stake, str):
                    num_vuelta = self._cerrar_vuelta(stake, registro_vuelta, num_vuelta)
                    self._stake_preparado = None
                    continue

                if not self._preparar_importe(stake):
                    time.sleep(0.5)
                    continue

                self.estado_operativo = "Recopilando ticks WS para disparo directo"
                fase, ticks = self.captura.capturar_hasta_fase(
                    ticks, self.gestor, self.saldo_inicial, self.inicio_sesion,
                    self.historial_vueltas,
                    stake_inicial=stake if self.primer_disparo else None,
                    primer_disparo=self.primer_disparo,
                    pausa_callback=self._pausa_callback,
                    esperar_pausa_callback=self._esperar_si_pausado,
                    estado_operativo=self.estado_operativo,
                    modo_directo_ws=True,
                )

                self._renderizar(fase, ticks, stake)

                if self.session.debe_detener(self.operaciones_cerradas, self.saldo_inicial, self.gestor):
                    break

                if not self._confirmar_disparo(stake, fase, ticks):
                    break

                if self._pausa_callback():
                    self._esperar_si_pausado(ticks_len=len(ticks), stake=stake)
                if self._salir_solicitado:
                    break

                self.estado_operativo = "Buscando senal de entrada"
                senal = self._generar_senal(list(ticks))
                if not senal:
                    print("⏸️ Sin señal válida. Continuando...")
                    continue

                self.estado_operativo = "Operacion en curso"
                res = pipeline.ejecutar(senal, stake, list(ticks), self.gestor, registro_vuelta)

                if res in ['W', 'L', 'E']:
                    self.operaciones_cerradas += 1

                    if not self._verificar_par_post_operacion():
                        print("❌ No se pudo verificar/sincronizar el par tras la operación. Pausando sesión.")
                        self.pausa_activa = True

                    if self.primer_disparo:
                        self.primer_disparo = False

                    motivo_rotacion = self._actualizar_control_par_por_resultado(res)
                    if motivo_rotacion:
                        self._rotar_par(motivo=motivo_rotacion)

                    if self.session.debe_detener(self.operaciones_cerradas, self.saldo_inicial, self.gestor):
                        break

                    stake_siguiente = self.gestor.calcular_stake()
                    if isinstance(stake_siguiente, str):
                        num_vuelta = self._cerrar_vuelta(stake_siguiente, registro_vuelta, num_vuelta)
                        self._stake_preparado = None
                        stake_siguiente = self.gestor.calcular_stake()
                        if isinstance(stake_siguiente, str):
                            stake_siguiente = None

                    self._ejecutar_descanso(ticks, stake, stake_siguiente)

        finally:
            self.captura.detener_background()
            self._desactivar_lectura_teclas()
            if self._salir_solicitado:
                cerrar_navegador_debug()
