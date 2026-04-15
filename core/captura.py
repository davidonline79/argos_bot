"""Captura continua de precios y análisis de fase de mercado con 5 hilos paralelos."""

import time
import threading
from queue import Queue, Empty


class CapturaEngine:
    """Gestiona captura de ticks en background y análisis multi-hilo con paralelismo."""

    CAPTURA_SLEEP_S = 0.01      # 100 Hz
    ANALISIS_MIN_TICKS = 30
    ANALISIS_BUFFER_TICKS = 36000  # 6 minutos a 100 Hz

    def __init__(self, ojo_radar, filtro, ui):
        self.ojo_radar = ojo_radar
        self.filtro = filtro
        self.ui = ui

        self._activo = False
        self._threads = {}
        self._fase_cache = None
        self._analisis_queue = Queue(maxsize=1)  # Último análisis de fase
        self._ticks_ref = None  # Referencia compartida para análisis en paralelo
        
        # Colas para diferentes análisis en paralelo
        self._sr_queue = Queue(maxsize=1)  # Soporte/Resistencia
        self._stats_queue = Queue(maxsize=1)  # Estadísticas/volatilidad
        
        # Monitor de salud
        self._thread_health = {}

    # ------------------------------------------------------------------ #
    # 5 Threads en background: captura + 4 análisis en paralelo            #
    # ------------------------------------------------------------------ #

    def iniciar_background(self):
        """Arranca 5 hilos paralelos dedicados a recolección y análisis."""
        self._activo = True
        
        # HILO 1: Captura pura (CRÍTICO - nunca debe parar)
        self._threads['captura'] = threading.Thread(
            target=self._loop_captura_pura, daemon=True, name='CAPTURA-100Hz'
        )
        
        # HILO 2: Análisis de fase
        self._threads['analisis_fase'] = threading.Thread(
            target=self._loop_analisis_fase, daemon=True, name='ANALISIS-FASE'
        )
        
        # HILO 3: Análisis S/R
        self._threads['analisis_sr'] = threading.Thread(
            target=self._loop_analisis_sr, daemon=True, name='ANALISIS-SR'
        )
        
        # HILO 4: Estadísticas
        self._threads['estadisticas'] = threading.Thread(
            target=self._loop_estadisticas, daemon=True, name='ESTADISTICAS'
        )
        
        # HILO 5: Monitor de salud
        self._threads['health'] = threading.Thread(
            target=self._loop_health_monitor, daemon=True, name='HEALTH-MONITOR'
        )
        
        # Iniciar todos los hilos
        for t in self._threads.values():
            t.start()
            
        print("✅ 5 hilos de recolección iniciados: CAPTURA-100Hz, ANALISIS-FASE, ANALISIS-SR, ESTADISTICAS, HEALTH-MONITOR")

    def detener_background(self):
        """Detiene todos los hilos de captura."""
        self._activo = False
        for t in self._threads.values():
            t.join(timeout=0.5)

    def _loop_captura_pura(self):
        """HILO 1: Captura pura de precios a 100Hz, sin bloqueos. SIEMPRE ACTIVO."""
        errores_consecutivos = 0
        MAX_ERRORES_LOG = 50  # loguear si hay 50 errores seguidos (~0.5s de fallos)
        while self._activo:
            try:
                self.ojo_radar.get_price()
                errores_consecutivos = 0
            except Exception as exc:
                errores_consecutivos += 1
                if errores_consecutivos == MAX_ERRORES_LOG:
                    print(
                        f"⚠️ [CAPTURA] {MAX_ERRORES_LOG} errores consecutivos en get_price: {exc}"
                    )
                elif errores_consecutivos % (MAX_ERRORES_LOG * 10) == 0:
                    print(
                        f"⚠️ [CAPTURA] {errores_consecutivos} errores acumulados. Último: {exc}"
                    )
            time.sleep(self.CAPTURA_SLEEP_S)

    def _loop_analisis_fase(self):
        """HILO 2: Análisis de fase en background, no bloquea captura."""
        while self._activo:
            try:
                if self._ticks_ref and len(self._ticks_ref) >= self.ANALISIS_MIN_TICKS:
                    fase, _ = self.filtro.analizar_fase(list(self._ticks_ref))
                    try:
                        self._analisis_queue.put_nowait((fase, time.time()))
                    except Exception:
                        pass
            except Exception:
                pass
            time.sleep(0.05)  # Analiza cada 50ms en paralelo
    
    def _loop_analisis_sr(self):
        """HILO 3: Análisis de Soporte/Resistencia en paralelo."""
        while self._activo:
            try:
                if self._ticks_ref and len(self._ticks_ref) >= self.ANALISIS_MIN_TICKS:
                    soportes, resistencias = self.filtro.sr_detector.detectar_niveles(list(self._ticks_ref)) \
                        if hasattr(self.filtro, 'sr_detector') else ([], [])
                    try:
                        self._sr_queue.put_nowait((soportes, resistencias, time.time()))
                    except Exception:
                        pass
            except Exception:
                pass
            time.sleep(0.1)  # Cada 100ms
    
    def _loop_estadisticas(self):
        """HILO 4: Cálculo de volatilidad y tendencias en paralelo."""
        while self._activo:
            try:
                if self._ticks_ref and len(self._ticks_ref) >= self.ANALISIS_MIN_TICKS:
                    ticks_list = list(self._ticks_ref)
                    if len(ticks_list) > 1:
                        # Volatilidad: desv estándar
                        volatilidad = 0
                        if len(ticks_list) > 1:
                            avg = sum(ticks_list) / len(ticks_list)
                            varianza = sum((x - avg) ** 2 for x in ticks_list) / len(ticks_list)
                            volatilidad = varianza ** 0.5
                        
                        # Tendencia: comparar últimos 10 vs anteriores 10
                        tendencia = 'NEUTRA'
                        if len(ticks_list) > 20:
                            ref = sum(ticks_list[-10:]) / 10
                            prev = sum(ticks_list[-20:-10]) / 10
                            if ref > prev * 1.0005:
                                tendencia = 'SUBA'
                            elif ref < prev * 0.9995:
                                tendencia = 'BAJA'
                        
                        try:
                            self._stats_queue.put_nowait((volatilidad, tendencia, time.time()))
                        except Exception:
                            pass
            except Exception:
                pass
            time.sleep(0.15)  # Cada 150ms
    
    def _loop_health_monitor(self):
        """HILO 5: Monitor de salud de los hilos (verifica que captura nunca se detiene)."""
        while self._activo:
            try:
                # Verificar que el hilo de captura está vivo
                if 'captura' in self._threads:
                    t = self._threads['captura']
                    if not t.is_alive():
                        print("⚠️ ALERTA: Hilo de captura se detuvo. Reiniciando...")
                        self._threads['captura'] = threading.Thread(
                            target=self._loop_captura_pura, daemon=True, name='CAPTURA-100Hz'
                        )
                        self._threads['captura'].start()
                
                # Contar hilos activos
                hilos_activos = sum(1 for t in self._threads.values() if t.is_alive())
                self._thread_health['activos'] = hilos_activos
                self._thread_health['timestamp'] = time.time()
                
            except Exception:
                pass
            time.sleep(1.0)  # Revisa cada segundo

    # ------------------------------------------------------------------ #
    # Captura con análisis en paralelo (no bloqueante)                     #
    # ------------------------------------------------------------------ #

    def capturar_hasta_fase(self, ticks, gestor, saldo_inicial,
                            inicio_sesion, historial_vueltas,
                            stake_inicial=None, primer_disparo=False,
                            pausa_callback=None, esperar_pausa_callback=None,
                            estado_operativo="", modo_directo_ws=False,
                            estrategia_actual=""):
        """Captura ticks con análisis en paralelo sin bloquear.

        Aprovecha el hilo de análisis que corre en background.
        El main loop no se bloquea esperando análisis.
        """
        self._ticks_ref = ticks  # Referencia compartida para análisis en paralelo
        contador_render = 0

        while True:
            if pausa_callback and pausa_callback():
                if esperar_pausa_callback:
                    esperar_pausa_callback(
                        ticks_len=len(ticks),
                        stake=(stake_inicial or 0),
                    )

            # Alimentar deque con nuevos precios del WebSocket
            p = self.ojo_radar.get_price()
            if p is not None:
                if not ticks or p != ticks[-1]:
                    ticks.append(p)

            # Obtener último análisis sin bloquear
            try:
                fase, _ = self._analisis_queue.get(block=False)
                self._fase_cache = fase
            except Empty:
                fase = self._fase_cache or "ANALIZANDO"

            if modo_directo_ws and len(ticks) >= self.ANALISIS_MIN_TICKS:
                return fase, ticks

            # Renderizar UI cada ~0.1s
            contador_render += 1
            if contador_render >= 10:
                contador_render = 0
                profit_usd = gestor.caja_actual - saldo_inicial
                stake_show = stake_inicial or 0
                pw = (
                    (profit_usd + (stake_show * gestor.payout_rate)) / saldo_inicial * 100
                    if stake_show and saldo_inicial > 0 else 0
                )
                pl = (
                    (profit_usd - stake_show) / saldo_inicial * 100
                    if stake_show and saldo_inicial > 0 else 0
                )
                self.ui.render(
                    fase, len(ticks), gestor, saldo_inicial,
                    inicio_sesion, historial_vueltas,
                    stake=stake_show, pw=pw, pl=pl,
                    estado_operativo=estado_operativo,
                    estrategia_actual=estrategia_actual,
                )

            if fase in ["TENDENCIA", "ESTABLE"]:
                if stake_inicial is not None and primer_disparo:
                    print()
                return fase, ticks

            time.sleep(self.CAPTURA_SLEEP_S)
