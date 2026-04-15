"""Orquestador principal de la sesión ArgosBunker."""

import os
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

from core.masaniello import MasanielloNormal
from core.estrategias import cargar_estrategia, seleccionar_estrategia
from core.market_analyzer import MarketFilter, SRDetector
from core.historico_sr import HistoricoZonasSR
from core.vela_sync import VelaSync
from core.engine import BunkerEngine
from core.captura import CapturaEngine
from core.vetos import VetoEngine
from core.resultado import ResultadoValidator
from core.pipeline import OperacionPipeline
from utils.control_bridge import ControlBridge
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

        # Cargar estrategia
        if nombre_estrategia == "inercirsi":
            self.estrategia = cargar_estrategia(
                nombre_estrategia,
                ojo_visual=self.ojo_visual,
                usar_ocr_rsi=False,
                intervalo_lectura_rsi_seg=cfg.RSI_OCR_INTERVALO_SEG,
            )
        elif nombre_estrategia.lower() in {"vortex", "vortexstrategy"}:
            self.estrategia = cargar_estrategia(
                nombre_estrategia,
                **self._kwargs_vortex_para_par(cfg.ACTIVO_ID),
            )
        else:
            self.estrategia = cargar_estrategia(nombre_estrategia)
        self.filtro = MarketFilter(ventana_ticks=300)
        self.sr_detector = SRDetector(ventana_analisis=300, sensibilidad=10)
        self.historico_sr = HistoricoZonasSR(max_zonas=150, max_edad_seg=3600)

        # UI y logging
        self.ui = TUIView()
        self.escriba = ArgosLogger()
        self.control_bridge = ControlBridge()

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
        self.vela_sync = VelaSync(timeframe=cfg.TIMEFRAME, zona_horaria=cfg.ZONA_HORARIA)

        # Estado de sesión
        self.saldo_inicial = 0.0
        self.inicio_sesion = 0
        self.historial_vueltas = []
        self.operaciones_cerradas = 0
        self.primer_disparo = True
        self._stake_preparado = None
        self.estado_operativo = "Inicializando sesión"
        self._motivo_pausa = None
        self.pausa_activa = False
        self._stdin_fd = None
        self._stdin_original = None
        self._salir_solicitado = False
        self._ultimo_log_sin_senal_ts = 0.0
        self._sin_senal_desde_ts = time.time()
        self._tiempo_verificado_par_id = None
        self._tiempo_verificado_objetivo = None
        self._vela_inicio_actual = self.vela_sync.ahora_vela()
        self._vela_cierre_actual = self.vela_sync.proximo_cierre()

        # Rotación automática de par (cada 2 pérdidas)
        self._perdidas_rot = 0   # retrocompat: espejo de pérdidas consecutivas del par
        self._pares_usados: set = set()  # nombres de pares ya operados en esta sesión
        self._par_actual_id = cfg.ACTIVO_ID
        self._par_inicio_ts = time.time()
        self._par_tiempo_max_seg = random.randint(*self._rango_tiempo_rotacion_par())
        self._par_perdidas_consecutivas = 0
        self._par_perdidas_total = 0
        self._stop_loss_sesion_pct = float(cfg.STOP_LOSS_SESION_PCT)
        self._take_profit_sesion_pct = float(cfg.TAKE_PROFIT_SESION_PCT)
        self._ultimo_evento_control = "Bot inicializado"
        # Contador de rechazos consecutivos por RSI para rotar de par
        self._vetos_rsi_consecutivos = 0

    def _reset_control_par(self, par_id=None):
        """Resetea contadores del par actual tras una rotación/sincronización."""
        self._par_actual_id = par_id or cfg.ACTIVO_ID
        self._par_inicio_ts = time.time()
        self._sin_senal_desde_ts = self._par_inicio_ts
        self._par_tiempo_max_seg = random.randint(*self._rango_tiempo_rotacion_par())
        self._par_perdidas_consecutivas = 0
        self._par_perdidas_total = 0
        self._perdidas_rot = 0
        self._vetos_rsi_consecutivos = 0  # resetear al cambiar de par
        # Al cambiar de par, invalida cache de verificación de tiempo.
        self._tiempo_verificado_par_id = None
        self._tiempo_verificado_objetivo = None
        self._aplicar_parametros_vortex_por_par(self._par_actual_id)

    def _nombre_estrategia_actual(self) -> str:
        return str(getattr(getattr(self, 'estrategia', None), 'nombre', '')).lower()

    def _es_vortex(self) -> bool:
        nombre = self._nombre_estrategia_actual()
        return nombre in {"vortex", "vortexstrategy"}

    def _kwargs_vortex_para_par(self, par_id: str | None) -> dict:
        """Retorna kwargs Vortex con override opcional por par."""
        kwargs = {
            "min_move_5s": float(getattr(cfg, "VORTEX_MIN_MOVE_5S", 0.00022)),
            "spike_ratio_max": float(getattr(cfg, "VORTEX_SPIKE_RATIO_MAX", 3.0)),
        }

        mapa = getattr(cfg, "VORTEX_PARAMS_POR_PAR", {}) or {}
        if not isinstance(mapa, dict):
            return kwargs

        clave = self._normalizar_nombre_par(par_id)
        override = mapa.get(clave) if clave else None
        if isinstance(override, dict):
            if "min_move_5s" in override:
                kwargs["min_move_5s"] = float(override["min_move_5s"])
            if "spike_ratio_max" in override:
                kwargs["spike_ratio_max"] = float(override["spike_ratio_max"])

        return kwargs

    def _aplicar_parametros_vortex_por_par(self, par_id: str | None = None):
        """Actualiza parámetros de Vortex sin reinstanciar estrategia."""
        if not self._es_vortex():
            return

        params = self._kwargs_vortex_para_par(par_id or cfg.ACTIVO_ID)
        if hasattr(self.estrategia, "min_move_5s"):
            self.estrategia.min_move_5s = float(params["min_move_5s"])
        if hasattr(self.estrategia, "spike_ratio_max"):
            self.estrategia.spike_ratio_max = float(params["spike_ratio_max"])

        print(
            "⚙️ Vortex calibrado para par actual: "
            f"min_move_5s={self.estrategia.min_move_5s:.5f}, "
            f"spike_ratio_max={self.estrategia.spike_ratio_max:.2f}"
        )

    def _rango_tiempo_rotacion_par(self) -> tuple[int, int]:
        """Retorna rango (segundos) para rotación por permanencia en par."""
        if self._es_vortex():
            return 10 * 60, 15 * 60

        min_min = int(getattr(cfg, 'TIEMPO_CAMBIO_PAR_MIN_MIN', 10))
        max_min = int(getattr(cfg, 'TIEMPO_CAMBIO_PAR_MAX_MIN', 13))
        if max_min < min_min:
            max_min = min_min
        return min_min * 60, max_min * 60

    def _rango_descanso_operacion(self) -> tuple[int, int]:
        """Retorna rango de descanso post-operacion en segundos."""
        if self._es_vortex():
            return 60, 80
        return 60, 90

    @staticmethod
    def _preguntar_config_masaniello() -> tuple[int, int]:
        """Pregunta siempre configuración Masaniello. Default: 10/3."""
        totales_def = int(getattr(cfg, 'MASANIELLO_TOTALES', 10))
        objetivo_def = int(getattr(cfg, 'MASANIELLO_OBJETIVO', 3))
        if os.getenv("ARGOS_USE_CONTROL_CONSOLE", "0") == "1":
            print(f"✅ Masaniello configurado en {totales_def}/{objetivo_def} (modo consola)")
            return totales_def, objetivo_def

        while True:
            entrada = input(f"⚙️ Configuración Masaniello [totales/objetivo] (default {totales_def}/{objetivo_def}): ").strip()
            if not entrada:
                print(f"✅ Masaniello configurado en {totales_def}/{objetivo_def} (default)")
                return totales_def, objetivo_def

            partes = ArgosBunker._parse_entrada_par(entrada)

            try:
                if len(partes) != 2:
                    raise ValueError
                totales = int(partes[0])
                objetivo = int(partes[1])
                if totales <= 0 or objetivo <= 0 or objetivo > totales:
                    raise ValueError
                print(f"✅ Masaniello configurado en {totales}/{objetivo}")
                return totales, objetivo
            except Exception:
                print("⚠️ Formato inválido. Usa por ejemplo: 10/3")


    @staticmethod
    def _parse_entrada_par(entrada: str) -> list[str]:
        """Parsea entradas tipo 'a/b', 'a,b' o 'a b' en dos partes."""
        texto = str(entrada or "").strip()
        if not texto:
            return []
        if "/" in texto:
            return texto.split("/", 1)
        if "," in texto:
            return texto.split(",", 1)
        return texto.split()

    @staticmethod
    def _preguntar_riesgo_sesion() -> tuple[float, float]:
        """Pregunta stop-loss/take-profit de sesión con defaults de config."""
        sl_default = float(cfg.STOP_LOSS_SESION_PCT)
        tp_default = float(cfg.TAKE_PROFIT_SESION_PCT)

        if os.getenv("ARGOS_USE_CONTROL_CONSOLE", "0") == "1":
            print(
                f"✅ Riesgo sesión configurado en "
                f"{sl_default:.0f}% pérdida / {tp_default:.0f}% ganancia (modo consola)"
            )
            return sl_default, tp_default

        while True:
            entrada = input(
                f"⚙️ Riesgo sesión [%pérdida/%ganancia] "
                f"(default {sl_default:.0f}/{tp_default:.0f}): "
            ).strip()

            if not entrada:
                print(
                    f"✅ Riesgo sesión configurado en "
                    f"{sl_default:.0f}% pérdida / {tp_default:.0f}% ganancia (default)"
                )
                return sl_default, tp_default

            partes = ArgosBunker._parse_entrada_par(entrada)

            try:
                if len(partes) != 2:
                    raise ValueError
                sl = float(partes[0])
                tp = float(partes[1])
                if sl <= 0 or sl >= 100 or tp <= 0 or tp >= 100:
                    raise ValueError
                print(f"✅ Riesgo sesión configurado en {sl:.2f}% pérdida / {tp:.2f}% ganancia")
                return sl, tp
            except Exception:
                print("⚠️ Formato inválido. Usa por ejemplo: 20/15")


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

    def _leer_payout_par_actual(self) -> float | None:
        """Lee el payout del par actualmente visible en pantalla.

        Requiere que ZONA_PAYOUT_ACTUAL esté calibrada en config.json.
        Calibrar con: python tools/calibrar_zona_payout.py
        """
        zona = getattr(cfg, 'ZONA_PAYOUT_ACTUAL', None)
        if not zona:
            return None
        try:
            return self.ojo_visual.leer_pago_en_posicion_lista(zona)
        except Exception as e:
            print(f"⚠️ Error leyendo payout actual: {e}")
            return None

    def _seleccionar_par_inicial(self):
        """Selecciona el par al inicio de sesión con comportamiento humanizado.

        1. Lee el payout del par actual en pantalla (si zona calibrada en config.json).
        2. Si payout >= 92% y decisión aleatoria (30%): se queda en el par actual.
        3. En cualquier otro caso: rotación aleatoria OTC >= 92%.
        """
        payout_actual = self._leer_payout_par_actual()

        if payout_actual is not None and payout_actual >= 92.0:
            cfg.PAYOUT = payout_actual
            prob_mantener = float(getattr(cfg, 'PROB_MANTENER_PAR_INICIO', 0.30))
            if random.random() < prob_mantener:
                print(
                    f"✅ Payout actual {payout_actual:.0f}% ≥ 92%. "
                    f"Quedándome en el par actual (decisión aleatoria)."
                )
                if hasattr(self, 'gestor'):
                    self.gestor.actualizar_payout(payout_actual)
                time.sleep(random.uniform(0.5, 1.2))  # pausa humana antes de continuar
                return
            print(
                f"✅ Payout actual {payout_actual:.0f}% ≥ 92%. "
                f"Rotando de todos modos (comportamiento aleatorio)."
            )
        elif payout_actual is not None:
            print(f"⚠️ Payout actual {payout_actual:.0f}% < 92%. Buscando par con mejor payout.")
        else:
            print("ℹ️ Zona de payout no calibrada. Rotando a par aleatorio OTC ≥ 92%.")

        self._rotar_par(motivo="selección inicial aleatoria OTC ≥ 92%", excluir_actual=False)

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

        # Política por defecto: par OTC aleatorio con payout suficiente.
        # Si una estrategia necesita par específico, lo aplica por su propio flujo.
        elegido = random.choice(disponibles)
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

        # Para Vortex: no pre-verificar con datos históricos porque muta el buffer
        # interno de la estrategia. Ir directo al loop WS de esperar_senal.
        if not self._es_vortex():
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
        if self._procesar_comando_control():
            return self.pausa_activa
        tecla = self._leer_tecla_no_bloqueante()
        if tecla == 'q':
            self._salir_solicitado = True
            self.pausa_activa = False
            self._registrar_evento_control('Salida solicitada desde teclado')
            print("\n🛑 Salida solicitada por teclado (Q). Cerrando sesión...")
            return False
        if tecla == 'p' and not self.pausa_activa:
            self.pausa_activa = True
            self.ojo_radar.desconectar()
            self._motivo_pausa = self._motivo_pausa or "Pausa manual"
            self._registrar_evento_control('Pausa manual desde teclado')
            print("\n⏸️ SESIÓN PAUSADA. WebSockets desconectados temporalmente.")
            print("▶️ Pulsa 'R' para reanudar o 'Q' para salir.")
            return True
        if tecla == 'r' and self.pausa_activa:
            self.ojo_radar.conectar()
            return self._reanudar_operativa(origen='teclado')
        return self.pausa_activa

    def _pausar_operativa(self, motivo: str, ticks_len=0, stake=0.0):
        self.pausa_activa = True
        self.ojo_radar.desconectar()
        self._motivo_pausa = str(motivo)
        self.estado_operativo = f"Operativa detenida: {self._motivo_pausa}"
        self._registrar_evento_control(f"Operativa detenida: {self._motivo_pausa}")
        print(f"\n🛑 {self._motivo_pausa}.")
        print("⏸️ El bot sigue abierto y desconectado de la red temporalmente.")
        print("▶️ Pulsa 'R' para reconectar y reanudar o 'Q' para salir.")
        self._esperar_si_pausado(ticks_len=ticks_len, stake=stake)

    def _esperar_si_pausado(self, ticks_len=0, stake=0.0):
        while self.pausa_activa and not self._salir_solicitado:
            self._pausa_callback()
            if hasattr(self, 'gestor'):
                self._publicar_estado_control('PAUSADO', ticks_len, stake, 0.0, 0.0)
                self.ui.render(
                    "PAUSADO", ticks_len, self.gestor, self.saldo_inicial,
                    self.inicio_sesion, self.historial_vueltas, stake, 0.0, 0.0,
                    estado_operativo=(
                        f"Sesion pausada: {self._motivo_pausa} (R para reanudar)"
                        if self._motivo_pausa else "Sesion pausada (R para reanudar)"
                    ),
                    estrategia_actual=str(getattr(getattr(self, 'estrategia', None), 'nombre', '-')),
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

    def _actualizar_reloj_vela(self):
        """Sincroniza estado de vela con reloj del sistema y detecta eventos."""
        inicio = self.vela_sync.ahora_vela()
        if inicio != self._vela_inicio_actual:
            self._vela_inicio_actual = inicio
            self._vela_cierre_actual = self.vela_sync.proximo_cierre()
            print(
                f"🕯️ Nueva vela {self.vela_sync.timeframe}: "
                f"{inicio.strftime('%H:%M:%S')} → {self._vela_cierre_actual.strftime('%H:%M:%S')}"
            )

    def _info_vela(self) -> str:
        """Texto compacto del estado temporal de vela actual."""
        faltan = int(self.vela_sync.segundos_hasta_cierre())
        return f"Vela {self.vela_sync.timeframe} cierra en {faltan}s"

    def _tiempo_objetivo_operacion(self) -> str | None:
        """Retorna label de tiempo objetivo por estrategia (S3, S30, ...)."""
        nombre = self._nombre_estrategia_actual()
        if nombre in {"inercia", "inercirsi"}:
            return "S3"
        if nombre in {"vortex", "vortexstrategy"}:
            return "S30"
        return None

    def _duracion_operacion_seg(self) -> float:
        """Duración objetivo de operación en segundos para grabación/validación."""
        label = self._tiempo_objetivo_operacion()
        if label:
            try:
                return float(VelaSync.timeframe_to_seconds(label))
            except Exception:
                pass
        return float(max(1.0, getattr(cfg, 'RESULTADO_ESPERA_MINIMA_SEG', 3.0)))

    def _asegurar_tiempo_operacion(self) -> bool:
        """Verifica y ajusta el tiempo de operación según estrategia activa."""
        objetivo = self._tiempo_objetivo_operacion()
        if not objetivo:
            return True

        par_actual = str(self._par_actual_id or cfg.ACTIVO_ID or "").upper()
        if (
            self._tiempo_verificado_par_id == par_actual
            and self._tiempo_verificado_objetivo == objetivo
        ):
            # Ya fue verificado para este par y objetivo; no tocar selector.
            return True

        ok, _ = self.mano.seleccionar_tiempo(self.ojo_visual, objetivo)
        if ok:
            self._tiempo_verificado_par_id = par_actual
            self._tiempo_verificado_objetivo = objetivo
            self.estado_operativo = f"Tiempo de operacion verificado en {objetivo}"
            return True

        self.estado_operativo = f"No se pudo verificar tiempo {objetivo}"
        print(f"⚠️ No se pudo verificar/ajustar el tiempo a {objetivo} para la estrategia activa.")
        return False

    def _renderizar(self, fase, ticks, stake):
        profit_usd = self.gestor.caja_actual - self.saldo_inicial
        pw = ((profit_usd + stake * self.gestor.payout_rate) / self.saldo_inicial) * 100
        pl = ((profit_usd - stake) / self.saldo_inicial) * 100
        estrategia_actual = str(getattr(getattr(self, 'estrategia', None), 'nombre', '-'))
        self.ui.render(
            fase, len(ticks), self.gestor, self.saldo_inicial,
            self.inicio_sesion, self.historial_vueltas, stake, pw, pl,
            estado_operativo=f"{self.estado_operativo} | {self._info_vela()}",
            estrategia_actual=estrategia_actual,
        )
        self._publicar_estado_control(fase, len(ticks), stake, pw, pl)

    def _registrar_evento_control(self, mensaje: str):
        texto = str(mensaje or "").strip()
        if texto:
            self._ultimo_evento_control = texto

    def _publicar_estado_control(self, fase: str, ticks_len: int, stake: float, pw: float, pl: float, force: bool = False):
        gestor = getattr(self, 'gestor', None)
        saldo_actual = float(getattr(gestor, 'caja_actual', self.saldo_inicial or 0.0) or 0.0)
        saldo_inicial = float(self.saldo_inicial or 0.0)
        profit_usd = saldo_actual - saldo_inicial
        profit_pct = ((profit_usd / saldo_inicial) * 100.0) if saldo_inicial else 0.0
        historial = list(getattr(gestor, 'historial', []) or [])
        payload = {
            'bot_active': not self._salir_solicitado,
            'bot_pid': int(os.getpid()),
            'ws_conectado': self.ojo_radar.ws is not None,
            'pausa_activa': self.pausa_activa,
            'motivo_pausa': self._motivo_pausa,
            'session_time': time.strftime('%H:%M:%S', time.gmtime(max(0, int(time.time() - self.inicio_sesion)))) if self.inicio_sesion else '00:00:00',
            'saldo_actual': saldo_actual,
            'saldo_inicial': saldo_inicial,
            'profit_usd': profit_usd,
            'profit_pct': profit_pct,
            'vuelta': int(getattr(gestor, 'num_vuelta', 0) or 0),
            'estrategia': str(getattr(getattr(self, 'estrategia', None), 'nombre', '-')),
            'activo': str(getattr(cfg, 'ACTIVO_ID', '-')),
            'fase': str(fase or '-'),
            'ticks_len': int(ticks_len or 0),
            'stake': float(stake or 0.0),
            'pw_pct': float(pw or 0.0),
            'pl_escenario_pct': float(pl or 0.0),
            'estado_operativo': str(self.estado_operativo or '-'),
            'operaciones_cerradas': int(self.operaciones_cerradas or 0),
            'stop_loss_pct': float(self._stop_loss_sesion_pct),
            'take_profit_pct': float(self._take_profit_sesion_pct),
            'masaniello_totales': int(getattr(gestor, 'totales', 0) or 0),
            'masaniello_objetivo': int(getattr(gestor, 'objetivo', 0) or 0),
            'masaniello_casi_ganada_pct': float(getattr(gestor, 'umbral_casi_ganada_pct', 0.15)),
            'marcador': f"{historial.count('W')}W - {historial.count('L')}L",
            'historial_vueltas': ' | '.join(self.historial_vueltas[-5:]) if self.historial_vueltas else '-',
            'control_evento': self._ultimo_evento_control,
        }
        self.control_bridge.publish_state(payload, force=force)

    def _reanudar_operativa(self, origen: str = 'teclado') -> bool:
        self.pausa_activa = False
        self._motivo_pausa = None
        self._registrar_evento_control(f"Reanudacion desde {origen}")
        print("\n▶️ SESIÓN REANUDADA. Revalidando par activo...")
        if not self.engine.sincronizar_par():
            print("❌ No se pudo revalidar par tras la pausa.")
            self.pausa_activa = True
            self._motivo_pausa = 'No se pudo revalidar par'
            self._registrar_evento_control('Fallo al reanudar: revalidacion de par')
            return True
        print("✅ Par revalidado. Continuando...")
        return False

    def _procesar_comando_control(self):
        comando = self.control_bridge.read_command()
        if not comando:
            return False

        cmd_type = str(comando.get('type', '')).strip().lower()
        data = comando.get('data') or {}

        if cmd_type == 'pause' and not self.pausa_activa:
            self.pausa_activa = True
            self.ojo_radar.desconectar()
            self._motivo_pausa = 'Pausa desde consola'
            self._registrar_evento_control('Pausa solicitada desde consola')
            print("\n⏸️ SESIÓN PAUSADA y red desconectada desde consola.")
            return True

        if cmd_type == 'resume' and self.pausa_activa:
            self._registrar_evento_control('Reanudar solicitada desde consola')
            self.ojo_radar.conectar()
            return self._reanudar_operativa(origen='consola')

        if cmd_type == 'stop':
            self._salir_solicitado = True
            self.pausa_activa = False
            self._motivo_pausa = None
            self._registrar_evento_control('Parada solicitada desde consola')
            print("\n🛑 Salida solicitada desde consola.")
            return False

        if cmd_type in ('change_pair', 'cambiar_par'):
            if not self.pausa_activa:
                self._registrar_evento_control('Cambio de par rechazado: pausar antes')
                print("⚠️ Cambio de par desde consola requiere pausa activa.")
                return False
            try:
                self._registrar_evento_control('Cambio de par solicitado desde consola')
                self._rotar_par(motivo='solicitud desde consola', excluir_actual=True)
                self._registrar_evento_control(f"Par cambiado a {cfg.ACTIVO_ID}")
            except Exception as exc:
                self._registrar_evento_control(f"Error cambiando par desde consola: {exc}")
                print(f"⚠️ Error en cambio de par desde consola: {exc}")
            return False

        if cmd_type == 'config':
            mensajes = []
            try:
                def _to_float(valor):
                    txt = str(valor).strip().replace(',', '.')
                    return float(txt)

                def _to_int(valor):
                    txt = str(valor).strip().replace(',', '.')
                    return int(float(txt))

                if 'stop_loss_pct' in data:
                    sl = _to_float(data['stop_loss_pct'])
                    if 0 < sl < 100:
                        self._stop_loss_sesion_pct = sl
                        mensajes.append(f"SL={sl:.2f}%")
                    else:
                        mensajes.append('SL inválido (debe ser >0 y <100)')
                if 'take_profit_pct' in data:
                    tp = _to_float(data['take_profit_pct'])
                    if 0 < tp < 100:
                        self._take_profit_sesion_pct = tp
                        mensajes.append(f"TP={tp:.2f}%")
                    else:
                        mensajes.append('TP inválido (debe ser >0 y <100)')

                hay_masa = 'masaniello_totales' in data or 'masaniello_objetivo' in data
                if hay_masa:
                    totales = _to_int(data.get('masaniello_totales', getattr(self.gestor, 'totales', 10)))
                    objetivo = _to_int(data.get('masaniello_objetivo', getattr(self.gestor, 'objetivo', 3)))
                    if totales > 0 and objetivo > 0 and objetivo <= totales:
                        payout_pct = float(getattr(self.gestor, 'payout_rate', cfg.PAYOUT / 100.0) * 100.0)
                        saldo_base = float(getattr(self.gestor, 'caja_actual', self.saldo_inicial) or self.saldo_inicial)
                        # Preservar umbral casi_ganada actual o leer el nuevo del payload
                        nuevo_umbral = _to_float(data['masaniello_casi_ganada_pct']) if 'masaniello_casi_ganada_pct' in data else float(getattr(self.gestor, 'umbral_casi_ganada_pct', 0.15))
                        self.gestor = MasanielloNormal(
                            caja_inicial=saldo_base,
                            payout=payout_pct,
                            totales=totales,
                            objetivo=objetivo,
                            objetivo_ganancia_pct_total=self._take_profit_sesion_pct,
                            umbral_casi_ganada_pct=nuevo_umbral,
                        )
                        self._stake_preparado = None
                        mensajes.append(f"Masaniello reiniciado en {totales}/{objetivo}")
                    else:
                        mensajes.append('Masaniello inválido (objetivo debe ser <= totales)')
                elif 'masaniello_casi_ganada_pct' in data:
                    # Actualizar solo el umbral sin reiniciar el ciclo
                    nuevo_umbral = _to_float(data['masaniello_casi_ganada_pct'])
                    if 0 <= nuevo_umbral <= 5.0:
                        self.gestor.umbral_casi_ganada_pct = nuevo_umbral
                        mensajes.append(f"Umbral casi-ganada={nuevo_umbral:.2f}%")
                    else:
                        mensajes.append('Umbral casi-ganada inválido (debe ser entre 0 y 5)')
                if mensajes:
                    self.estado_operativo = 'Configuracion actualizada desde consola'
                    self._registrar_evento_control(' | '.join(mensajes))
                    print(f"\n⚙️ {' | '.join(mensajes)}")
            except Exception as exc:
                self._registrar_evento_control(f"Error aplicando configuracion: {exc}")
                print(f"⚠️ Error aplicando configuración desde consola: {exc}")
            return False

        return False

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

    def _ejecutar_descanso(self, ticks, stake_actual, stake_siguiente, ultimo_resultado: str = ''):
        """Aplica descanso operativo con preparación de importe y foco en ventanas aleatorias.

        Args:
            ultimo_resultado: 'W', 'L' o 'E' de la operación que acaba de cerrarse.
        """
        desc_min, desc_max = self._rango_descanso_operacion()
        tiempo_descanso_base = random.uniform(desc_min, desc_max)

        # --- Reacción profesional al resultado ---
        # Un profesional no hace dramas pero SÍ ajusta su ritmo internamente.
        if ultimo_resultado == 'L':
            # Pérdida: +25–40% de descanso. Asimilar sin prisa.
            factor_perdida = random.uniform(1.25, 1.40)
            tiempo_descanso_base *= factor_perdida
            # Micro-pausa inicial de asimilación (2–5s): el profesional procesa
            # lo que pasó antes de seguir. No hace nada visible, solo espera.
            pausa_asimilacion = random.uniform(2.0, 5.0)
            print(f"\n🧘 Asimilando resultado... ({pausa_asimilacion:.1f}s)")
            if hasattr(self, 'mano') and hasattr(self.mano, '_ir_a_zona_descanso'):
                try:
                    self.mano._ir_a_zona_descanso()
                except Exception:
                    pass
            time.sleep(pausa_asimilacion)
        elif ultimo_resultado == 'W':
            # Racha positiva (≥3 W consecutivos): pausa de ecuanimidad (1–3s).
            # El profesional retoma el ritmo sin euforia.
            racha_w = sum(1 for r in reversed(self.historial_vueltas[-10:])
                         if 'W' in str(r)) if self.historial_vueltas else 0
            if racha_w >= 3:
                pausa_racha = random.uniform(1.0, 3.0)
                print(f"\n📊 Racha de {racha_w} victorias — retomando con calma ({pausa_racha:.1f}s)")
                time.sleep(pausa_racha)

        tiempo_descanso = int(tiempo_descanso_base)
        segundo_preparacion = random.randint(20, 35)
        segundos_restantes_foco = random.randint(5, 10)
        revisar_operaciones = random.random() < float(getattr(cfg, 'PROB_REVISAR_OPERACIONES_DESCANSO', 0.25))
        intervalo_revision = int(getattr(cfg, 'INTERVALO_REVISION_OPERACIONES_DESCANSO_SEG', 25))

        # Un humano mira el historial COMO MUCHO una vez por descanso.
        # Planificamos el momento de esa unica revision dentro de una ventana
        # aleatoria (ni al principio ni al final del descanso).
        revisiones_programadas = []
        if revisar_operaciones and tiempo_descanso > 20:
            margen = max(6, tiempo_descanso // 6)
            ventana_inicio = margen
            ventana_fin = max(ventana_inicio + 1, tiempo_descanso - margen)
            jitter = int(random.gauss(0, 4))
            ts = min(ventana_fin, max(ventana_inicio, (ventana_inicio + ventana_fin) // 2 + jitter))
            revisiones_programadas = [ts]

        idx_revision = 0
        apuesta_preparada_en_descanso = False
        tiempo_verificado_en_descanso = False
        foco_preparado_en_descanso = False

        print(f"\n⏸️  Descansando mercado {tiempo_descanso}s antes de próxima operación...")
        print(f"⌨️  Preparación de apuesta programada al segundo {segundo_preparacion} del descanso")
        print(f"🎯 Preparación de foco programada cuando falten {segundos_restantes_foco}s")
        if revisiones_programadas:
            print(f"🧾 Revisión del panel programada en segundo: {revisiones_programadas[0]}")

        for seg_restantes in range(tiempo_descanso, 0, -1):
            self._procesar_comando_control()
            if self._salir_solicitado:
                break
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
                # Verificar/corregir tiempo de operación durante el descanso,
                # justo después de actualizar stake por Masaniello.
                self._asegurar_tiempo_operacion()
                tiempo_verificado_en_descanso = True
                apuesta_preparada_en_descanso = True

            # Fallback: si no hubo preparación de stake, verifica tiempo una vez
            # en la segunda mitad del descanso para llegar listo a la entrada.
            if (
                not tiempo_verificado_en_descanso
                and transcurridos >= max(5, tiempo_descanso // 2)
            ):
                self._asegurar_tiempo_operacion()
                tiempo_verificado_en_descanso = True

            if (
                not foco_preparado_en_descanso
                and seg_restantes <= segundos_restantes_foco
            ):
                # Preparación de foco desactivada por request del usuario
                # self.mano.ganar_foco_estocastico()
                foco_preparado_en_descanso = True

            if (
                revisar_operaciones
                and idx_revision < len(revisiones_programadas)
                and transcurridos >= revisiones_programadas[idx_revision]
            ):
                self._revisar_ultima_operacion_desde_panel()
                idx_revision += 1

            self.estado_operativo = f"Descanso mercado: {seg_restantes}s"
            profit_usd = self.gestor.caja_actual - self.saldo_inicial
            stake_render = stake_siguiente if stake_siguiente is not None else stake_actual
            pw_ = ((profit_usd + stake_render * self.gestor.payout_rate) / self.saldo_inicial) * 100
            pl_ = ((profit_usd - stake_render) / self.saldo_inicial) * 100
            self.ui.render(
                "DESCANSO", len(ticks), self.gestor, self.saldo_inicial,
                self.inicio_sesion, self.historial_vueltas, stake_render, pw_, pl_,
                estado_operativo=self.estado_operativo,
                estrategia_actual=str(getattr(getattr(self, 'estrategia', None), 'nombre', '-')),
            )
            self._publicar_estado_control('DESCANSO', len(ticks), stake_render, pw_, pl_)
            time.sleep(1.0)

        print("\n✅ Descanso completado. Continuando...")

    def _revisar_ultima_operacion_desde_panel(self):
        """Abre el panel de operaciones, lee la última fila y lo cierra.

        El panel se abre UNA vez. Con ~25% de probabilidad el bot se queda
        mirando un poco más (como si releyera) antes de cerrar, pero nunca
        cierra y vuelve a abrir: eso no es comportamiento humano natural.
        """
        zona_btn = getattr(cfg, 'ZONA_BOTON_OPERACIONES', None)
        zona_ult = getattr(cfg, 'ZONA_ULTIMA_OPERACION', None)
        if not zona_btn or not zona_ult:
            return

        print("\n🧾 Descanso: revisando última operación en panel...")
        self.estado_operativo = "Revisando panel de operaciones"

        abierto = self.mano.toggle_panel_operaciones()
        if not abierto:
            print("⚠️ No se pudo abrir panel de operaciones.")
            return

        try:
            # Pequeña pausa antes de leer (el panel necesita renderizarse)
            time.sleep(random.uniform(0.3, 0.7))

            info = self.ojo_visual.leer_ultima_operacion_historial()
            if info:
                estado = info.get('estado_estimado') or '?'
                texto = (info.get('texto') or '').replace('\n', ' | ')
                print(f"🔎 Última operación: estado≈{estado} | {texto}")
            else:
                print("⚠️ No se pudo leer la última operación del panel.")

            # Tiempo natural de lectura
            pausa_lectura = random.uniform(1.2, 2.8)

            # ~25%: se queda un rato más mirando, como si releyera
            if random.random() < 0.25:
                extra = random.uniform(1.5, 3.0)
                print(f"👀 Releyendo panel ({pausa_lectura + extra:.1f}s en total)...")
                pausa_lectura += extra

            # Mover a zona de descanso si la espera es > 2s
            if pausa_lectura > 2.0 and hasattr(self, 'mano') and hasattr(self.mano, '_ir_a_zona_descanso'):
                try:
                    self.mano._ir_a_zona_descanso()
                except Exception:
                    pass
            time.sleep(pausa_lectura)
        finally:
            self.mano.toggle_panel_operaciones()



    def iniciar(self):
        self.ojo_radar.activo_esperado = cfg.ACTIVO_ID
        self.inicio_sesion = time.time()
        self.estado_operativo = "Seleccionando par inicial aleatorio"
        print(
            f"🕒 Sincronización de velas activa: timeframe={self.vela_sync.timeframe} "
            f"({self.vela_sync.duracion_segundos}s), zona={cfg.ZONA_HORARIA}"
        )
        self._stake_preparado = None

        self.saldo_inicial = self.session.pedir_saldo()
        if self.saldo_inicial is None:
            return
        self.estado_operativo = "Saldo inicial registrado"
        print("✅ Continuando con saldo detectado (sin solicitud de cambio manual).")

        totales_masa, objetivo_masa = self._preguntar_config_masaniello()
        self._stop_loss_sesion_pct, self._take_profit_sesion_pct = self._preguntar_riesgo_sesion()
        umbral_casi_ganada = float(getattr(cfg, 'MASANIELLO_CASI_GANADA_PCT', 0.15))
        self.gestor = MasanielloNormal(
            caja_inicial=self.saldo_inicial,
            payout=cfg.PAYOUT,
            totales=totales_masa,
            objetivo=objetivo_masa,
            objetivo_ganancia_pct_total=self._take_profit_sesion_pct,
            umbral_casi_ganada_pct=umbral_casi_ganada,
        )
        self._publicar_estado_control('INICIO', 0, 0.0, 0.0, 0.0, force=True)

        # Activar lectura de teclas después de los inputs interactivos,
        # para no interferir con input() en algunos TTY.
        self._activar_lectura_teclas()

        # Humanización: pausa inicial simulando que el usuario revisa la pantalla
        if random.random() < 0.65:
            pausa = random.uniform(2.0, 5.5)
            print(f"👀 Revisando pantalla inicial... ({pausa:.1f}s)")
            if hasattr(self, 'mano') and hasattr(self.mano, '_ir_a_zona_descanso'):
                try:
                    self.mano._ir_a_zona_descanso()
                except Exception:
                    pass
            time.sleep(pausa)
# Foco desactivado por request del usuario
            # self.mano.ganar_foco_estocastico()

        # Selección inicial de par con lógica de payout humanizada
        self._seleccionar_par_inicial()

        # Verificación defensiva: debe quedar sincronizado tras selección inicial.
        if not self.engine.sincronizar_par():
            print("❌ No se pudo validar el par inicial tras selección aleatoria. Abortando sesión.")
            return

        # Validación temprana del tiempo objetivo al comenzar sesión.
        self._asegurar_tiempo_operacion()

        pipeline = OperacionPipeline(
            self.estrategia, self.vetos, self.validador_ia, self.resultado_validator,
            self.recolector, self.escriba, self.sr_detector, self.historico_sr
        )
        ticks = deque(maxlen=CapturaEngine.ANALISIS_BUFFER_TICKS)
        self.captura.iniciar_background()

        num_vuelta = 1
        try:
            while True:
                self._procesar_comando_control()
                if self._salir_solicitado:
                    break

                self._actualizar_reloj_vela()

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
                    vuelta_exitosa = "EXITOSA" in stake
                    num_vuelta = self._cerrar_vuelta(stake, registro_vuelta, num_vuelta)
                    self._stake_preparado = None
                    if vuelta_exitosa:
                        self._rotar_par(motivo="vuelta ganada", excluir_actual=True)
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
                    estrategia_actual=str(getattr(getattr(self, 'estrategia', None), 'nombre', '-')),
                )

                self._renderizar(fase, ticks, stake)

                motivo_detencion = self.session.debe_detener(
                    self.operaciones_cerradas,
                    self.saldo_inicial,
                    self.gestor,
                    inicio_sesion=self.inicio_sesion,
                    stop_loss_pct=self._stop_loss_sesion_pct,
                    take_profit_pct=self._take_profit_sesion_pct,
                )
                if motivo_detencion:
                    self._pausar_operativa(motivo_detencion, ticks_len=len(ticks), stake=stake)
                    if self._salir_solicitado:
                        break
                    continue

                if self._pausa_callback():
                    self._esperar_si_pausado(ticks_len=len(ticks), stake=stake)
                if self._salir_solicitado:
                    break

                # Validar tiempo de operación según estrategia activa.
                if not self._asegurar_tiempo_operacion():
                    time.sleep(0.3)
                    continue

                self.estado_operativo = "Buscando senal de entrada"
                senal = self._generar_senal(list(ticks))
                
                if senal == "ROTAR_PAR":
                    self._rotar_par(motivo="Estrategia estancada en riesgo > 15s", excluir_actual=True)
                    self._stake_preparado = None
                    self._sin_senal_desde_ts = time.time()
                    continue

                if not senal:
                    ahora = time.time()
                    if (ahora - self._ultimo_log_sin_senal_ts) >= 10:
                        print("⏸️ Sin señal válida. Continuando...")
                        self._ultimo_log_sin_senal_ts = ahora

                    # En Vortex: si no aparece señal por 3 minutos, rotar de par.
                    if self._es_vortex() and (ahora - self._sin_senal_desde_ts) >= (3 * 60):
                        mins = (ahora - self._sin_senal_desde_ts) / 60.0
                        self._rotar_par(motivo=f"Vortex sin señal por {mins:.1f} min", excluir_actual=True)
                        self._stake_preparado = None
                    continue

                self._sin_senal_desde_ts = time.time()

                if not self._confirmar_disparo(stake, fase, ticks):
                    break

                self.estado_operativo = "Operacion en curso"
                espera_minima = 40.0 if self._es_vortex() else None
                timeout_resultado = 75.0 if self._es_vortex() else None
                duracion_operacion_seg = self._duracion_operacion_seg()
                res = pipeline.ejecutar(
                    senal,
                    stake,
                    list(ticks),
                    self.gestor,
                    registro_vuelta,
                    espera_minima_seg_override=espera_minima,
                    max_intentos_seg_override=timeout_resultado,
                    duracion_operacion_seg_override=duracion_operacion_seg,
                )

                if res is None:
                    # Operación vetada: comprobar si fue por RSI
                    motivo_veto = getattr(pipeline, 'ultimo_motivo_veto', None) or ''
                    if 'RSI' in motivo_veto.upper():
                        self._vetos_rsi_consecutivos += 1
                        if self._vetos_rsi_consecutivos > 2:
                            print(
                                f"\n🔄 {self._vetos_rsi_consecutivos} rechazos consecutivos por RSI → cambiando de par"
                            )
                            self._rotar_par(motivo=f"RSI veto consecutivo x{self._vetos_rsi_consecutivos}", excluir_actual=True)
                            self._vetos_rsi_consecutivos = 0
                            self._stake_preparado = None
                    else:
                        self._vetos_rsi_consecutivos = 0
                    continue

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

                    motivo_detencion = self.session.debe_detener(
                        self.operaciones_cerradas,
                        self.saldo_inicial,
                        self.gestor,
                        inicio_sesion=self.inicio_sesion,
                        stop_loss_pct=self._stop_loss_sesion_pct,
                        take_profit_pct=self._take_profit_sesion_pct,
                    )
                    if motivo_detencion:
                        self._pausar_operativa(motivo_detencion, ticks_len=len(ticks), stake=stake)
                        if self._salir_solicitado:
                            break
                        continue

                    stake_siguiente = self.gestor.calcular_stake()
                    if isinstance(stake_siguiente, str):
                        num_vuelta = self._cerrar_vuelta(stake_siguiente, registro_vuelta, num_vuelta)
                        self._stake_preparado = None
                        stake_siguiente = self.gestor.calcular_stake()
                        if isinstance(stake_siguiente, str):
                            stake_siguiente = None

                    self._ejecutar_descanso(ticks, stake, stake_siguiente, ultimo_resultado=res)

        finally:
            self._salir_solicitado = True
            # Desconectar WebSocket explícitamente para que Argos Control
            # refleje ws_conectado=False en cuanto el bot se apague.
            try:
                self.ojo_radar.desconectar()
            except Exception:
                pass
            self._registrar_evento_control('Bot detenido')
            self._publicar_estado_control('DETENIDO', 0, 0.0, 0.0, 0.0, force=True)
            self.captura.detener_background()
            self._desactivar_lectura_teclas()
