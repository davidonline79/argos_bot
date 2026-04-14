"""Orquestador principal de la sesión ArgosBunker."""

import os
import random
import select
import signal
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
from action.telegram_listener import TelegramStrategyListener
from core.masaniello_demo import MasanielloNormal
from core.strategy import InertiaStrategy  # noqa: F401 (retrocompat)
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
        
        # Crear listener Telegram si es necesario (para IAPedro)
        telegram_listener_local = None
        if nombre_estrategia.lower() == "iapedro":
            if cfg.TELEGRAM_TOKEN and str(cfg.TELEGRAM_TOKEN).strip():
                try:
                    chat_ids = getattr(cfg, 'TELEGRAM_CHAT_IDS', None) or cfg.TELEGRAM_CHAT_ID
                    chat_names = getattr(cfg, 'TELEGRAM_CHAT_NAMES', None) or getattr(cfg, 'TELEGRAM_CHAT_NAME', None)
                    telegram_listener_local = TelegramStrategyListener(
                        token=cfg.TELEGRAM_TOKEN,
                        chat_ids=chat_ids,
                        chat_names=chat_names,
                    )
                    telegram_listener_local.start()
                    print("✅ Listener Telegram iniciado para IAPedro")
                except Exception as e:
                    print(f"⚠️ No se pudo inicializar Telegram para IAPedro: {e}")
            else:
                print("⚠️ IAPedro requiere TELEGRAM_TOKEN configurado")
        
        # Cargar estrategia
        if nombre_estrategia == "inercirsi":
            self.estrategia = cargar_estrategia(
                nombre_estrategia,
                ojo_visual=self.ojo_visual,
                usar_ocr_rsi=False,
                intervalo_lectura_rsi_seg=cfg.RSI_OCR_INTERVALO_SEG,
            )
        elif nombre_estrategia.lower() == "iapedro":
            self.estrategia = cargar_estrategia(
                nombre_estrategia,
                telegram_listener=telegram_listener_local
            )
        elif nombre_estrategia.lower() in {"vortex", "vortexstrategy"}:
            self.estrategia = cargar_estrategia(
                nombre_estrategia,
                **self._kwargs_vortex_para_par(cfg.ACTIVO_ID),
            )
        else:
            self.estrategia = cargar_estrategia(nombre_estrategia)
        
        self.telegram_listener_local = telegram_listener_local  # Guardar referencia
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
        
        # Configuración de señales
        self._setup_signals()

        # Estado de sesión
        self.saldo_inicial = 0.0
        self.inicio_sesion = 0
        self.historial_vueltas = []
        self.operaciones_cerradas = 0
        self.primer_disparo = True
        self._stake_preparado = None
        self.estado_operativo = "Inicializando sesión"
        self._motivo_pausa = "Standby inicial"
        self.pausa_activa = True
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

        # Integración Telegram para cambios dinámicos de estrategia
        self._estrategia_pendiente = None
        self._par_pendiente = None
        self._telegram_listener = None
        if cfg.TELEGRAM_TOKEN and str(cfg.TELEGRAM_TOKEN).strip():
            try:
                # Permitir uno o múltiples chat_ids
                # Si TELEGRAM_CHAT_ID es una lista, pasar como lista
                # Si es un único valor, pasar como tal
                # Si es None/vacío, escuchar todos
                chat_ids = getattr(cfg, 'TELEGRAM_CHAT_IDS', None) or cfg.TELEGRAM_CHAT_ID
                chat_names = getattr(cfg, 'TELEGRAM_CHAT_NAMES', None) or getattr(cfg, 'TELEGRAM_CHAT_NAME', None)
                
                self._telegram_listener = TelegramStrategyListener(
                    token=cfg.TELEGRAM_TOKEN,
                    chat_ids=chat_ids,
                    chat_names=chat_names,
                    on_strategy_change=self._on_telegram_strategy_change
                )
                self._telegram_listener.start()
            except Exception as e:
                print(f"⚠️ No se pudo inicializar Telegram listener: {e}")

    def _reset_control_par(self, par_id=None):
        """Resetea contadores del par actual tras una rotación/sincronización."""
        self._par_actual_id = par_id or cfg.ACTIVO_ID
        self._par_inicio_ts = time.time()
        self._sin_senal_desde_ts = self._par_inicio_ts
        self._par_tiempo_max_seg = random.randint(*self._rango_tiempo_rotacion_par())
        self._par_perdidas_consecutivas = 0
        self._par_perdidas_total = 0
        self._perdidas_rot = 0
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
        if os.getenv("ARGOS_USE_CONTROL_CONSOLE", "0") == "1":
            print("✅ Masaniello configurado en 10/3 (modo consola)")
            return 10, 3

        while True:
            entrada = input("⚙️ Configuración Masaniello [totales/objetivo] (default 10/3): ").strip()
            if not entrada:
                print("✅ Masaniello configurado en 10/3 (default)")
                return 10, 3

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
                print("⚠️ Formato inválido. Usa por ejemplo: 11/3")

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

    def _on_telegram_strategy_change(self, estrategia: str, par: str, chat_id: int = None):
        """Callback invocado por TelegramStrategyListener cuando detecta cambio.
        
        Args:
            estrategia: Nombre de estrategia (ej: 'reversion')
            par: Nombre del par (ej: 'USDCHF-OTCPKO')
            chat_id: ID del chat/grupo de Telegram (opcional)
        """
        chat_info = f" desde grupo {chat_id}" if chat_id else ""
        print(f"📩 Cambio detectado en Telegram{chat_info}: estrategia={estrategia}, par={par}")
        self._estrategia_pendiente = estrategia.lower()
        self._par_pendiente = par.upper()

    def _aplicar_cambio_telegram(self):
        """Aplica el cambio de estrategia + par del mensaje Telegram.
        
        Llamado durante descanso para evitar interrumpir operación en curso.
        """
        if not self._estrategia_pendiente and not self._par_pendiente:
            return False

        print("\n📱 Aplicando cambio desde Telegram...")

        # Cambiar estrategia si es diferente
        if self._estrategia_pendiente:
            nombre_actual = str(getattr(self.estrategia, 'nombre', '')).lower()
            if nombre_actual != self._estrategia_pendiente:
                try:
                    print(f"  🔄 Cambiando estrategia: {nombre_actual} → {self._estrategia_pendiente}")
                    kwargs = {}
                    if self._estrategia_pendiente in {"vortex", "vortexstrategy"}:
                        kwargs = self._kwargs_vortex_para_par(cfg.ACTIVO_ID)
                    nueva_estrategia = cargar_estrategia(self._estrategia_pendiente, **kwargs)
                    self.estrategia = nueva_estrategia
                    self.engine.estrategia = nueva_estrategia
                    self._aplicar_parametros_vortex_por_par(cfg.ACTIVO_ID)
                    print(f"  ✅ Estrategia actualizada a: {self._estrategia_pendiente}")
                except Exception as e:
                    print(f"  ❌ Error al cambiar estrategia: {e}")
                    self._estrategia_pendiente = None
                    return False

        # Cambiar par si está especificado
        if self._par_pendiente:
            print(f"  🔄 Buscando par: {self._par_pendiente}")
            encontrado = self.mano.seleccionar_par_por_nombre(self.ojo_visual, self._par_pendiente)
            if encontrado:
                print(f"  ✅ Par seleccionado: {self._par_pendiente}")
                self._par_actual_id = self._par_pendiente
                self._reset_control_par(self._par_pendiente)
                self._stake_preparado = None
                if not self.engine.sincronizar_par():
                    print("  ⚠️ No se pudo sincronizar WS con el nuevo par")
            else:
                print(f"  ⚠️ Par no encontrado en la lista: {self._par_pendiente}")
                self._par_pendiente = None
                return False

        # Limpiar banderas
        self._estrategia_pendiente = None
        self._par_pendiente = None
        print("✅ Cambio Telegram aplicado correctamente\n")
        return True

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
            'umbral_satisfaccion_pct': float(getattr(gestor, 'umbral_satisfaccion_profit_pct', 0.25)),
            'masaniello_totales': int(getattr(gestor, 'totales', 0) or 0),
            'masaniello_objetivo': int(getattr(gestor, 'objetivo', 0) or 0),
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

    def _setup_signals(self):
        """Prepara el búnker para responder de manera inmediata a señales externas."""
        def handle_stop(sig, frame):
            if not self._salir_solicitado:
                print(f"\n⚡ Señal {sig} (Stop/Interrumpir) detectada. Cerrando sesión de inmediato...")
                self._salir_solicitado = True
        
        # Registrar para SIGINT (Ctrl+C) y SIGTERM (del sistema/consola)
        signal.signal(signal.SIGINT, handle_stop)
        signal.signal(signal.SIGTERM, handle_stop)

        # Señal de "despertar" (SIGUSR1) para Pausa/Reanudación instantánea
        def handle_wake(sig, frame):
            # No hace nada, el mero hecho de recibir la señal interrumpe el time.sleep()
            # y permite que el bucle continúe a la siguiente instrucción (_procesar_comando_control)
            pass

        if hasattr(signal, 'SIGUSR1'):
            signal.signal(signal.SIGUSR1, handle_wake)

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

                if 'umbral_satisfaccion_pct' in data:
                    umbral = _to_float(data['umbral_satisfaccion_pct'])
                    if 0 <= umbral < 5:
                        self.gestor.umbral_satisfaccion_profit_pct = umbral
                        mensajes.append(f"Umbral={umbral:.2f}%")
                    else:
                        mensajes.append('Umbral inválido (debe ser 0-5%)')

                hay_masa = 'masaniello_totales' in data or 'masaniello_objetivo' in data
                if hay_masa:
                    totales = _to_int(data.get('masaniello_totales', getattr(self.gestor, 'totales', 11)))
                    objetivo = _to_int(data.get('masaniello_objetivo', getattr(self.gestor, 'objetivo', 3)))
                    if totales > 0 and objetivo > 0 and objetivo <= totales:
                        payout_pct = float(getattr(self.gestor, 'payout_rate', cfg.PAYOUT / 100.0) * 100.0)
                        saldo_base = float(getattr(self.gestor, 'caja_actual', self.saldo_inicial) or self.saldo_inicial)
                        self.gestor = MasanielloNormal(
                            caja_inicial=saldo_base,
                            payout=payout_pct,
                            totales=totales,
                            objetivo=objetivo,
                            objetivo_ganancia_pct_total=self._take_profit_sesion_pct,
                        )
                        self._stake_preparado = None
                        mensajes.append(f"Masaniello reiniciado en {totales}/{objetivo}")
                    else:
                        mensajes.append('Masaniello inválido (objetivo debe ser <= totales)')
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

    def _ejecutar_descanso(self, ticks, stake_actual, stake_siguiente, resultado_operacion=None):
        """Aplica descanso operativo con preparación de importe y foco en ventanas aleatorias."""
        desc_min, desc_max = self._rango_descanso_operacion()
        tiempo_descanso = int(random.uniform(desc_min, desc_max))
        segundo_preparacion = random.randint(20, 35)
        segundos_restantes_foco = random.randint(5, 10)
        
        # LÓGICA SITUACIONAL: Probabilidad de revisar el panel según el resultado
        prob = 0.35 # Base
        if resultado_operacion == 'L':
            prob = 0.85 # Un humano suele revisar más tras una pérdida
        elif resultado_operacion == 'W':
            prob = 0.20 # Confiado, lo mira menos
            
        revisar_operaciones = random.random() < prob
        intervalo_revision = int(getattr(cfg, 'INTERVALO_REVISION_OPERACIONES_DESCANSO_SEG', 25))
        max_revisiones = int(getattr(cfg, 'MAX_REVISIONES_OPERACIONES_DESCANSO', 3))

        revisiones_programadas = []
        if revisar_operaciones:
            inicio = 8
            fin = max(9, tiempo_descanso - 8)
            if fin > inicio:
                t = inicio
                while t <= fin and len(revisiones_programadas) < max_revisiones:
                    jitter = random.randint(-3, 3)
                    ts = min(fin, max(inicio, t + jitter))
                    if not revisiones_programadas or ts > revisiones_programadas[-1]:
                        revisiones_programadas.append(ts)
                    t += max(8, intervalo_revision)

            # Fallback para descansos cortos: al menos una revisión.
            if not revisiones_programadas:
                revisiones_programadas = [max(5, tiempo_descanso // 2)]

        idx_revision = 0
        apuesta_preparada_en_descanso = False
        tiempo_verificado_en_descanso = False
        foco_preparado_en_descanso = False

        print(f"\n⏸️  Descansando mercado {tiempo_descanso}s antes de próxima operación...")
        print(f"⌨️  Preparación de apuesta programada al segundo {segundo_preparacion} del descanso")
        print(f"🎯 Preparación de foco programada cuando falten {segundos_restantes_foco}s")
        if revisiones_programadas:
            print(f"🧾 Revisiones de panel programadas en segundos: {revisiones_programadas}")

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
                print(f"\n🎯 Descanso: preparando foco para disparo ({seg_restantes}s restantes)")
                self.mano.ganar_foco_estocastico()
                foco_preparado_en_descanso = True

            if (
                revisar_operaciones
                and idx_revision < len(revisiones_programadas)
                and transcurridos >= revisiones_programadas[idx_revision]
            ):
                self._revisar_ultima_operacion_desde_panel()
                # Aplicar cambios de Telegram después de revisar operaciones
                self._aplicar_cambio_telegram()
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
            
            # Descanso reactivo: dormir en bloques de 0.1s para detectar cierre al instante
            for _ in range(10):
                if self._salir_solicitado:
                    break
                time.sleep(0.1)
            
            if self._salir_solicitado:
                break

        print("\n✅ Descanso completado. Continuando...")

    def _revisar_ultima_operacion_desde_panel(self):
        """Abre panel, lo mantiene visible un rato y lee última fila por OCR."""
        zona_btn = getattr(cfg, 'ZONA_BOTON_OPERACIONES', None)
        zona_ult = getattr(cfg, 'ZONA_ULTIMA_OPERACION', None)
        if not zona_btn or not zona_ult:
            return

        print("\n🧾 Descanso: revisando última operación en panel (comportamiento humano)...")
        self.estado_operativo = "Revisando panel de operaciones"

        abierto = self.mano.toggle_panel_operaciones()
        if not abierto:
            print("⚠️ No se pudo abrir panel de operaciones.")
            return

        try:
            time.sleep(random.uniform(0.35, 0.75))
            # Simular mirada humana leyendo la zona del historial antes/durante el proceso
            self.mano.mirada_humana(zona_ult, duracion=random.uniform(1.2, 2.8))
            
            info = self.ojo_visual.leer_ultima_operacion_historial()
            if info:
                estado = info.get('estado_estimado') or '?'
                texto = (info.get('texto') or '').replace('\n', ' | ')
                print(f"🔎 Última operación panel: estado≈{estado} | {texto}")
            else:
                print("⚠️ No se pudo leer la última operación del panel.")
            pausa_humana = random.uniform(1.4, 3.2)
            print(f"⏳ Manteniendo panel de operaciones abierto {pausa_humana:.1f}s")
            time.sleep(pausa_humana)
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
        self.gestor = MasanielloNormal(
            caja_inicial=self.saldo_inicial,
            payout=cfg.PAYOUT,
            totales=totales_masa,
            objetivo=objetivo_masa,
            objetivo_ganancia_pct_total=self._take_profit_sesion_pct,
        )
        self._publicar_estado_control('INICIO', 0, 0.0, 0.0, 0.0, force=True)

        self._activar_lectura_teclas()

        # Verificación inicial de payout (v2.0 - Lógica humana)
        payout_ini = self.ojo_visual.leer_payout_activo()
        if payout_ini and payout_ini >= 92:
            # Si el payout es óptimo, un humano no siempre rotaría al entrar
            if random.random() < 0.7:
                print(f"✅ Payout inicial óptimo ({payout_ini:.0f}%). Manteniendo par actual por comportamiento humano.")
                if hasattr(self, 'gestor'):
                    self.gestor.actualizar_payout(payout_ini)
                cfg.PAYOUT = payout_ini
            else:
                self._rotar_par(motivo="payout OK (>=92%) pero rotación humana aleatoria", excluir_actual=False)
        else:
            payout_str = f"{payout_ini:.0f}%" if payout_ini else "desconocido"
            self._rotar_par(motivo=f"payout inicial {payout_str} (<92%). Seleccionando par nuevo >=92%", excluir_actual=False)

        # --- FASE DE STANDBY (MODO INVISIBLE) ---
        # El bot se queda esperando aquí hasta que el usuario pulse 'R' o 'Resume'.
        # El WebSocket está desconectado en este punto.
        print("\n🕒 Búnker en STANDBY: red desconectada. Pulsa 'R' para activar la operativa.")
        
        while self.pausa_activa and not self._salir_solicitado:
            self._publicar_estado_control('STANDBY', 0, 0.0, 0.0, 0.0) # Mantener consola informada
            if self._procesar_comando_control():
                # Si una tecla/comando cambió el estado, salimos de este bucle local
                if not self.pausa_activa:
                    break
            time.sleep(0.5)
        
        if self._salir_solicitado:
            return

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
                    self._rotar_par(motivo="Estrategia estancada en RSI extremo > 2min", excluir_actual=True)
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

                if res in ['W', 'L', 'E']:
                    self.operaciones_cerradas += 1

                    # Si es IAPedro, limpiar estado para esperar siguiente señal
                    if hasattr(self.estrategia, 'limpiar_estado_operacion'):
                        self.estrategia.limpiar_estado_operacion()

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

                    self._ejecutar_descanso(ticks, stake, stake_siguiente, resultado_operacion=res)

        finally:
            self._salir_solicitado = True
            
            # Desconectar red
            self.ojo_radar.desconectar()
            self.captura.detener_background()
            
            if self._telegram_listener:
                self._telegram_listener.stop()
            if self.telegram_listener_local:
                self.telegram_listener_local.stop()
            self._desactivar_lectura_teclas()
            
            # Informar a la consola de que el bot ha terminado definitivamente
            self._registrar_evento_control('Bot detenido')
            self._publicar_estado_control('DETENIDO', 0, 0.0, 0.0, 0.0, force=True)
