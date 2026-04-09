#!/usr/bin/env python3
"""ArgosBunker – punto de entrada principal."""

import sys, time
from collections import deque
from config import config as cfg
from perception.browser_eye import BrowserEye
from perception.vision import AssetVerifier
from action.interaction import CyborgHand
from action.teclado_numerico import TecladoNumerico
from core.masaniello_demo import MasanielloNormal
from core.strategy import InertiaStrategy
from core.market_analyzer import MarketFilter, SRDetector
from core.historico_sr import HistoricoZonasSR
from core.engine import BunkerEngine
from core.captura import CapturaEngine
from core.vetos import VetoEngine
from core.resultado import ResultadoValidator
from utils.logger import ArgosLogger
from utils.tui_view import TUIView
from utils.operaciones_registro import RegistroVuelta
from utils.session_manager import SessionManager
from brain.recolector_datos import RecolectorIA
from brain.validator import SignalValidatorIA
from brain.features import extract_features

class ArgosBunker:
    SR_PROXIMIDAD_PUNTOS = 0.0005

    def __init__(self):
        # Percepción
        self.ojo_radar = BrowserEye()
        self.ojo_visual = AssetVerifier()

        # Acción
        self.mano = CyborgHand()
        self.teclado = TecladoNumerico()

        # Análisis de mercado
        self.estrategia = InertiaStrategy()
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
        self.vetos = VetoEngine(self.filtro, self.sr_detector, self.validador_ia,
                                self.SR_PROXIMIDAD_PUNTOS)
        self.resultado_validator = ResultadoValidator(self.ojo_visual, self.mano)
        self.session = SessionManager(self.teclado)

        # Estado de sesión
        self.saldo_inicial = 0.0
        self.inicio_sesion = 0
        self.historial_vueltas = []
        self.operaciones_cerradas = 0
        self.primer_disparo = True

    def _generar_senal(self, ticks):
        """Genera señal automática si hay suficientes ticks."""
        if len(ticks) < 30:
            return None
        senal, _ = self.engine.esperar_senal()
        return senal

    def _registrar_zonas_sr(self, ticks):
        """Detecta y archiva zonas S/R en el histórico."""
        soportes, resistencias = self.sr_detector.detectar_niveles(list(ticks))
        for s in soportes:
            self.historico_sr.agregar_zona("SOPORTE", s)
        for r in resistencias:
            self.historico_sr.agregar_zona("RESISTENCIA", r)

    def iniciar(self):
        self.ojo_radar.activo_esperado = cfg.ACTIVO_ID

        # Pedir saldo inicial
        self.saldo_inicial = self.session.pedir_saldo()
        if self.saldo_inicial is None:
            return
        self.inicio_sesion = time.time()

        # Ofrecer cambiar saldo antes de empezar
        self.saldo_inicial, salir = self.session.ofrecer_cambio_saldo(self.saldo_inicial)
        if salir:
            return

        self.gestor = MasanielloNormal(caja_inicial=self.saldo_inicial, payout=cfg.PAYOUT)
        ticks = deque(maxlen=CapturaEngine.ANALISIS_BUFFER_TICKS)

        self.captura.iniciar_background()

        num_vuelta = 1
        try:
            while True:
                registro_vuelta = RegistroVuelta(num_vuelta)
                stake = self.gestor.calcular_stake()

                # Vuelta completada
                if isinstance(stake, str):
                    ganancia = self.gestor.caja_actual - self.saldo_inicial
                    icono = "✅" if "EXITOSA" in stake else "❌"
                    self.historial_vueltas.append(f"{icono} ${ganancia:+.2f}")
                    print("\n" + registro_vuelta.resumen())
                    print(self.historico_sr.resumen())
                    self.gestor.reset_vuelta(stake)
                    num_vuelta += 1
                    continue

                # Capturar hasta confirmar fase válida
                fase, ticks = self.captura.capturar_hasta_fase(
                    ticks, self.gestor, self.saldo_inicial,
                    self.inicio_sesion, self.historial_vueltas,
                    stake_inicial=stake if self.primer_disparo else None,
                    primer_disparo=self.primer_disparo
                )

                profit_usd = self.gestor.caja_actual - self.saldo_inicial
                pw = ((profit_usd + stake * self.gestor.payout_rate) / self.saldo_inicial) * 100
                pl = ((profit_usd - stake) / self.saldo_inicial) * 100
                self.ui.render(fase, len(ticks), self.gestor, self.saldo_inicial,
                               self.inicio_sesion, self.historial_vueltas, stake, pw, pl)

                if self.session.debe_detener(self.operaciones_cerradas, self.saldo_inicial, self.gestor):
                    break

                if fase == "LATERAL":
                    print("\n⛔ LATERAL → Acumulando datos...")
                    continue

                if self.primer_disparo:
                    print(f"✅ MASANIELLO LISTO: ${stake:.2f} | {fase}")
                    print("⏭️ PRIMER DISPARO AUTOMÁTICO...")
                else:
                    print(f"\n💰 MASANIELLO: ${stake:.2f} | {fase} | Ticks: {len(ticks)}")
                    print("\n👉 [ENTER] Validar cambio de precio | [Q] Salir: ")
                    if input().lower() == 'q':
                        break

                senal = self._generar_senal(list(ticks))
                if not senal:
                    print("⏸️ Sin señal válida. Continuando...")
                    continue

                ts = time.strftime("%H:%M:%S")

                # Cascada de vetos
                aprobada, motivo, prob = self.vetos.validar_cascada(senal, list(ticks))
                if not aprobada:
                    print(f"\n🚫 VETO {motivo}")
                    continue

                if self.validador_ia.activo:
                    print(f"\n✅ IA OK — P(Win)={prob:.1%}")

                feats = extract_features(list(ticks))

                # Disparo + resultado automático
                registro_vuelta.agregar_operacion(senal, stake, "?")
                res = self.resultado_validator.validar(senal, stake)
                registro_vuelta.operaciones[-1].resultado = res

                if res in ['W', 'L']:
                    self.recolector.guardar_ejemplo(list(ticks), senal, res)
                    self.recolector.guardar_features_ejemplo(feats, senal, res)

                if res in ['W', 'L', 'E']:
                    self.operaciones_cerradas += 1

                self.gestor.registrar_resultado(res, float(f"{stake:.2f}"))
                self.escriba.registrar_operativa(
                    ts, self.gestor.num_vuelta, senal, stake, res, self.gestor.caja_actual)

                self._registrar_zonas_sr(ticks)

                if self.primer_disparo:
                    self.primer_disparo = False

        finally:
            self.captura.detener_background()


if __name__ == "__main__":
    try:
        cfg.validar_configuracion()
        ArgosBunker().iniciar()
    except KeyboardInterrupt:
        sys.exit()
