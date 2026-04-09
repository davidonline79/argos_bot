#!/usr/bin/env python3
"""Versión refactorizada de main.py con flujo mejorado."""

import sys, time, threading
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
    ANALISIS_BUFFER_TICKS = 36000  # 6 minutos de histórico (360 seg * 100 Hz)
    SR_PROXIMIDAD_PUNTOS = 0.0005  # ~5 pips en pares FX de 5 decimales

    def __init__(self):
        self.ojo_radar = BrowserEye() 
        self.ojo_visual = AssetVerifier()
        self.mano = CyborgHand()
        self.teclado = TecladoNumerico()  # Teclado numérico para cambiar saldo
        self.estrategia = InertiaStrategy()
        self.filtro = MarketFilter(ventana_ticks=300)
        self.sr_detector = SRDetector(ventana_analisis=300, sensibilidad=10)
        
        self.engine = BunkerEngine(self.ojo_radar, self.ojo_visual, self.estrategia)
        self.ui = TUIView()
        self.recolector = RecolectorIA()
        self.escriba = ArgosLogger()
        self.validador = SignalValidatorIA(umbral=cfg.IA_UMBRAL_VETO)

        self.saldo_inicial, self.inicio_sesion, self.historial_vueltas = 0.0, 0, []
        self.operaciones_cerradas = 0
        
        # Estado de operación y captura en background
        self.captura_activa = False
        self.thread_captura = None
        self.registro_vuelta_actual = None
        self.primer_disparo = True
        
        # Histórico de zonas críticas de S/R (límite de memoria)
        self.historico_sr = HistoricoZonasSR(max_zonas=150, max_edad_seg=3600)

    def _caputra_background(self):
        """Thread que captura precios continuamente en background."""
        while self.captura_activa:
            p = self.ojo_radar.get_price()
            if p is not None:
                # No mantener deque local, solo actualizar para uso externo
                pass
            time.sleep(self.CAPTURA_SLEEP_S)

    def _capturar_y_analizar(self, ticks_filtro, stake_inicial=None):
        """Captura continua sin parar + análisis inmediato de fase.
        
        Si stake_inicial se proporciona, lo muestra mientras se prepara (para primer disparo).
        """
        contador_render = 0
        while True:
            p = self.ojo_radar.get_price()
            if p is not None:
                if not ticks_filtro or p != ticks_filtro[-1]:
                    ticks_filtro.append(p)

            if len(ticks_filtro) >= self.ANALISIS_MIN_TICKS:
                fase, _ = self.filtro.analizar_fase(list(ticks_filtro))
            else:
                fase = "ANALIZANDO"

            # Mostrar UI cada N iteraciones para no saturar pantalla
            contador_render += 1
            if contador_render >= 10:  # Cada ~0.1s
                contador_render = 0
                
                # Mostrar UI con el importe (stake) visible durante preparación
                profit_usd = self.gestor.caja_actual - self.saldo_inicial if hasattr(self, 'gestor') else 0
                pw = ((profit_usd + (stake_inicial * self.gestor.payout_rate)) / self.saldo_inicial * 100) if stake_inicial and hasattr(self, 'gestor') and self.saldo_inicial > 0 else 0
                pl = ((profit_usd - stake_inicial) / self.saldo_inicial * 100) if stake_inicial and hasattr(self, 'gestor') and self.saldo_inicial > 0 else 0
                
                self.ui.render(
                    fase,
                    len(ticks_filtro),
                    self.gestor if hasattr(self, 'gestor') else None,
                    self.saldo_inicial,
                    self.inicio_sesion,
                    self.historial_vueltas,
                    stake=stake_inicial if stake_inicial else 0,
                    pw=pw,
                    pl=pl
                )

            if fase in ["TENDENCIA", "ESTABLE"]:
                if stake_inicial is not None and self.primer_disparo:
                    print()  # Nueva línea después del carriage return
                return fase, ticks_filtro

            if fase == "LATERAL":
                print("\n⛔ LATERAL. Acumulando datos para confirmar tendencia...")
                # NO borrar datos - seguir acumulando para confirmar cambio
                continue

            time.sleep(self.CAPTURA_SLEEP_S)

    def _veto_por_sr(self, senal, ticks_filtro):
        if not ticks_filtro:
            return False

        precio_actual = ticks_filtro[-1]
        soportes, resistencias = self.sr_detector.detectar_niveles(ticks_filtro)

        if senal == 'CALL' and self.sr_detector.cerca_de_nivel(
            precio_actual, resistencias, self.SR_PROXIMIDAD_PUNTOS):
            return True

        if senal == 'PUT' and self.sr_detector.cerca_de_nivel(
            precio_actual, soportes, self.SR_PROXIMIDAD_PUNTOS):
            return True

        return False

    def _veto_por_tendencia(self, senal, ticks_filtro):
        """Rechaza señal si no está a favor de la tendencia real."""
        if not ticks_filtro or len(ticks_filtro) < 100:
            return False
        
        direccion = self.filtro.detectar_direccion_tendencia(list(ticks_filtro))
        
        if direccion == "ALCISTA" and senal == "CALL":
            return False
        
        if direccion == "BAJISTA" and senal == "PUT":
            return False
        
        return True

    def _generar_senal_automatica(self, ticks_filtro):
        """Genera señal automáticamente."""
        if len(ticks_filtro) < 30:
            return None
        senal, _ = self.engine.esperar_senal()
        return senal
    
    def _validar_senal_cascada(self, senal, ticks_filtro):
        """Valida cascada de vetos."""
        if self._veto_por_tendencia(senal, ticks_filtro):
            direccion = self.filtro.detectar_direccion_tendencia(ticks_filtro)
            print(f"\n🚫 VETO TENDENCIA — {senal} vs {direccion}.")
            return False
        
        if self._veto_por_sr(senal, ticks_filtro):
            print("\n[VETO S/R] Proximidad a zona crítica.")
            return False
        
        return True
    
    def _mostrar_historico_sr(self):
        """Muestra el histórico de zonas S/R importante."""
        print(self.historico_sr.resumen())

    def _validar_resultado_automatico(self, senal, stake_valor, max_intentos=60):
        """Valida automáticamente W/L leyendo el saldo de la plataforma.
        
        1. Lee saldo antes de disparo
        2. Ejecuta disparo
        3. Espera a que se complete (polling cada 1s, max 60s)
        4. Lee saldo después
        5. Compara y determina W/L automáticamente
        
        Returns: 'W', 'L', o 'E' (empate)
        """
        # 1. Leer saldo ANTES
        saldo_antes = self.ojo_visual.obtener_saldo_pantalla()
        if saldo_antes is None:
            print("⚠️ No se pudo leer saldo inicial - validación manual")
            res = ""
            while res not in ['W', 'L', 'E']:
                res = input(f"\n📊 {senal} (W/L/E): ").upper()
            return res
        
        print(f"💰 Saldo ANTES: ${saldo_antes:.2f}")
        
        # 2. Ejecutar disparo
        self.mano.ganar_foco_estocastico()
        self.mano.ejecutar_disparo(senal)
        
        # 3. Esperar a que complete (máx 60 segundos, polling cada 1s)
        print(f"⏳ Esperando resultado de operación (máx 60s)...")
        saldo_despues = None
        
        for intento in range(max_intentos):
            time.sleep(1)
            saldo_despues = self.ojo_visual.obtener_saldo_pantalla()
            
            if saldo_despues is not None and abs(saldo_despues - saldo_antes) > 0.01:
                # Saldo cambió significativamente = operación completada
                break
            
            # Mostrar progreso cada 5 segundos
            if (intento + 1) % 5 == 0:
                print(f"  {intento + 1}s... ", end='', flush=True)
        
        if saldo_despues is None or abs(saldo_despues - saldo_antes) <= 0.01:
            print("\n⚠️ No se pudo detectar cambio de saldo - validación manual")
            res = ""
            while res not in ['W', 'L', 'E']:
                res = input(f"\n📊 {senal} (W/L/E): ").upper()
            return res
        
        print(f"\n💰 Saldo DESPUÉS: ${saldo_despues:.2f}")
        diferencia = saldo_despues - saldo_antes
        print(f"📊 Cambio: ${diferencia:+.2f}")
        
        # 4. Comparar y determinar resultado
        if diferencia > 0:  # Win
            resultado = 'W'
            print(f"✅ GANADA AUTOMÁTICA (${diferencia:+.2f})")
        elif diferencia < 0:  # Loss
            resultado = 'L'
            print(f"❌ PÉRDIDA AUTOMÁTICA (${diferencia:+.2f})")
        else:  # Empate
            resultado = 'E'
            print(f"➖ EMPATE")
        
        return resultado

    def _oferecer_cambiar_saldo(self):
        """Pregunta al usuario si desea cambiar el saldo en la plataforma.
        
        Returns:
            bool: True si el usuario desea salir, False si continúa
        """
        print(f"\n💰 Saldo Inicial Registrado: ${self.saldo_inicial:.2f}")
        print("\n¿Necesitas cambiar el saldo en la plataforma?")
        print("  [S] Sí, cambiar saldo")
        print("  [N] No, continuar con este saldo")
        print("  [Q] Salir de la sesión")
        
        opcion = input("\n👉 Opción: ").upper().strip()
        
        if opcion == 'S':
            self._cambiar_saldo_interactivo()
            return False
        elif opcion == 'Q':
            print("👋 Sesión cancelada")
            return True
        else:
            print("✅ Continuando...")
            return False
    
    def _cambiar_saldo_interactivo(self):
        """Cambia el saldo en la plataforma de forma interactiva."""
        print(f"\n🔄 CAMBIO DE SALDO")
        print(f"{'='*50}")
        
        try:
            nuevo_saldo = float(input("👉 Introduce nuevo saldo: "))
        except (TypeError, ValueError):
            print("❌ Saldo inválido")
            return False
        
        if nuevo_saldo <= 0:
            print("❌ Saldo debe ser > 0")
            return False
        
        print(f"\n⚠️ Verifica que:")
        print(f"  1. La plataforma está visible y enfocada")
        print(f"  2. El teclado numérico está configurado (tools/configurar_teclado.py)")
        print(f"\nCambiando de: ${self.saldo_inicial:.2f} → ${nuevo_saldo:.2f}")
        
        input("\nPresiona ENTER cuando esté listo para empezar...")
        
        # Ejecutar cambio de saldo
        if self.teclado.cambiar_saldo(nuevo_saldo):
            self.saldo_inicial = nuevo_saldo
            print(f"\n✅ Saldo actualizado a: ${self.saldo_inicial:.2f}")
            return True
        else:
            print(f"\n❌ Error al cambiar saldo")
            print("⚠️ Continuando de todas formas con el saldo registrado")
            return False

    def _debe_detener_sesion(self):
        if self.operaciones_cerradas >= cfg.MAX_OPERACIONES_SESION:
            print(f"🛑 Límite de operaciones alcanzado ({cfg.MAX_OPERACIONES_SESION}).")
            return True

        if hasattr(self, 'saldo_inicial') and self.saldo_inicial > 0:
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
            print("❌ Saldo inválido.")
            return

        if self.saldo_inicial <= 0:
            print("❌ Saldo debe ser > 0.")
            return
        
        # Ofrecer cambiar saldo si es necesario
        if self._oferecer_cambiar_saldo():
            return  # Usuario decidió salir
        
        self.gestor = MasanielloNormal(caja_inicial=self.saldo_inicial, payout=cfg.PAYOUT)
        ticks_filtro = deque(maxlen=self.ANALISIS_BUFFER_TICKS)
        
        # Iniciar captura en background
        self.captura_activa = True
        self.thread_captura = threading.Thread(target=self._caputra_background, daemon=True)
        self.thread_captura.start()
        
        num_vuelta = 1
        while True:
            self.registro_vuelta_actual = RegistroVuelta(num_vuelta)
            
            # Calcular stake primero (para primer disparo, mostrarlo mientras se prepara)
            stake = self.gestor.calcular_stake()
            
            # Si stake es string, vuelta terminó - saltar a reset
            if isinstance(stake, str):
                ganancia = self.gestor.caja_actual - self.saldo_inicial
                icono = "✅" if "EXITOSA" in stake else "❌"
                self.historial_vueltas.append(f"{icono} ${ganancia:+.2f}")
                print("\n" + self.registro_vuelta_actual.resumen())
                self._mostrar_historico_sr()
                self.gestor.reset_vuelta(stake)
                num_vuelta += 1
                continue
            
            # Para primera vuelta, mostrar Masaniello en preparación
            fase, ticks_filtro = self._capturar_y_analizar(ticks_filtro, stake_inicial=stake if self.primer_disparo else None)

            profit_usd = self.gestor.caja_actual - self.saldo_inicial
            pw = ((profit_usd + (stake * self.gestor.payout_rate)) / self.saldo_inicial) * 100
            pl = ((profit_usd - stake) / self.saldo_inicial) * 100

            self.ui.render(fase, len(ticks_filtro), self.gestor, self.saldo_inicial, 
                          self.inicio_sesion, self.historial_vueltas, stake, pw, pl)

            if self._debe_detener_sesion():
                break
            
            if fase == "LATERAL":
                print("\n⛔ LATERAL → Acumulando datos para entrada a tendencia...")
                # NO borrar ticks_filtro - mantener histórico para confirmar cambio
                continue
            
            # Para vueltas que no sean la primera, mostrar Masaniello aquí
            if not self.primer_disparo:
                print(f"\n💰 MASANIELLO: ${stake:.2f} | {fase} | Ticks: {len(ticks_filtro)}")
            else:
                # Primer disparo ya mostró el Masaniello durante preparación
                print(f"✅ MASANIELLO LISTO: ${stake:.2f} | {fase}")
            
            # PRIMER DISPARO
            if self.primer_disparo:
                print(f"⏭️ PRIMER DISPARO AUTOMÁTICO...")
                senal = self._generar_senal_automatica(list(ticks_filtro))
                if not senal:
                    print(f"⏸️ Esperando señal...")
                    time.sleep(0.5)
                    continue
            else:
                # VALIDACIÓN MANUAL
                print(f"\n👉 [ENTER] Validar cambio de precio | [Q] Salir: ")
                op = input().lower()
                if op == 'q':
                    break
                
                senal = self._generar_senal_automatica(list(ticks_filtro))
                if not senal:
                    print(f"⏸️ Sin señal válida aún. Continuando...")
                    # NO borrar - seguir acumulando datos
                    continue

            ts = time.strftime("%H:%M:%S")
            if not self._validar_senal_cascada(senal, list(ticks_filtro)):
                # NO borrar datos - seguir acumulando para próxima señal
                continue
            
            feats = extract_features(list(ticks_filtro))
            vetado, prob = self.validador.veto(list(ticks_filtro), senal)
            if vetado:
                print(f"\n🤖 VETO IA — P(Win)={prob:.1%}.")
                ticks_filtro.clear()
                continue
            
            if self.validador.activo:
                print(f"\n✅ IA OK — P(Win)={prob:.1%}")
            
            # Ejecutar disparo y validar automáticamente W/L
            self.registro_vuelta_actual.agregar_operacion(senal, stake, "?")
            res = self._validar_resultado_automatico(senal, stake)
            self.registro_vuelta_actual.operaciones[-1].resultado = res
            
            if res in ['W', 'L']:
                self.recolector.guardar_ejemplo(list(ticks_filtro), senal, res)
                self.recolector.guardar_features_ejemplo(feats, senal, res)
            
            if res in ['W', 'L', 'E']:
                self.operaciones_cerradas += 1
            
            self.gestor.registrar_resultado(res, float(f"{stake:.2f}"))
            self.escriba.registrar_operativa(ts, self.gestor.num_vuelta, senal, stake, res, self.gestor.caja_actual)
            
            # Detectar y guardar zonas S/R en histórico
            soportes, resistencias = self.sr_detector.detectar_niveles(list(ticks_filtro))
            for soporte in soportes:
                self.historico_sr.agregar_zona("SOPORTE", soporte)
            for resistencia in resistencias:
                self.historico_sr.agregar_zona("RESISTENCIA", resistencia)
            
            if self.primer_disparo:
                self.primer_disparo = False
            
            # NO clear() - mantener buffer continuamente (deque maneja overflow automáticamente)
        
        self.captura_activa = False


if __name__ == "__main__":
    try:
        cfg.validar_configuracion()
        ArgosBunker().iniciar()
    except KeyboardInterrupt:
        sys.exit()
