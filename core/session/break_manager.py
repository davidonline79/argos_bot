"""Gestiona la lógica de descanso operativo y sus componentes."""

import time
import random
from typing import Optional, List
from dataclasses import dataclass


class BreakManager:
    """Orquesta el periodo de descanso operativo delegando a componentes especializados."""
    
    def __init__(self, cfg, mano, ojo_visual, teclado, gestor, ui, control_bridge, 
                 session_state, event_manager=None):
        self.cfg = cfg
        self.mano = mano
        self.ojo_visual = ojo_visual
        self.teclado = teclado
        self.gestor = gestor
        self.ui = ui
        self.control_bridge = control_bridge
        self.session_state = session_state
        self.event_manager = event_manager
        
        # Inicializamos los componentes especializados
        self.stake_preparer = StakePreparer(teclado)
        self.time_verifier = TimeVerifier()
        self.panel_reviewer = PanelReviewer(mano, ojo_visual)
        self.focus_preparer = FocusPreparer(mano)
        
    def ejecutar_descanso(self, ticks, stake_actual: float, stake_siguiente: Optional[float]):
        """Ejecuta el periodo de descanso operativo.
        
        Args:
            ticks: Los ticks recopilados actualmente
            stake_actual: El stake de la operación actual
            stake_siguiente: El stake previsto para la próxima operación (puede ser None)
        """
        # Obtenemos configuración de descanso
        desc_min, desc_max = self._rango_descanso_operacion()
        tiempo_descanso = int(random.uniform(desc_min, desc_max))
        
        # Programamos eventos aleatorios dentro del descanso
        segundo_preparacion = random.randint(20, 35)
        segundos_restantes_foco = random.randint(5, 10)
        
        # Determinamos si revisaremos operaciones durante el descanso
        revisar_operaciones = random.random() < float(getattr(self.cfg, 'PROB_REVISAR_OPERACIONES_DESCANSO', 0.35))
        intervalo_revision = int(getattr(self.cfg, 'INTERVALO_REVISION_OPERACIONES_DESCANSO_SEG', 25))
        max_revisiones = int(getattr(self.cfg, 'MAX_REVISIONES_OPERACIONES_DESCANSO', 3))
        
        revisiones_programadas = self._programar_revisiones(tiempo_descanso, revisar_operaciones, 
                                                          inicio=8, fin=max(9, tiempo_descanso - 8),
                                                          intervalo=intervalo_revision, max_reves=max_revisiones)
        
        # Estado de seguimiento durante el descanso
        apuesta_preparada_en_descanso = False
        tiempo_verificado_en_descanso = False
        foco_preparado_en_descanso = False
        idx_revision = 0
        
        print(f"\n⏸️  Descansando mercado {tiempo_descanso}s antes de próxima operación...")
        print(f"⌨️  Preparación de apuesta programada al segundo {segundo_preparacion} del descanso")
        print(f"🎯 Preparación de foco programada cuando falten {segundos_restantes_foco}s")
        if revisiones_programadas:
            print(f"🧾 Revisiones de panel programadas en segundos: {revisiones_programadas}")
        
        # Bucle principal del descanso
        for seg_restantes in range(tiempo_descanso, 0, -1):
            # Procesamos eventos de control (consola, telegram, etc.)
            self._procesar_eventos_control()
            if self.session_state._salir_solicitado:
                break
                
            transcurridos = tiempo_descanso - seg_restantes
            
            # Preparación de apuesta (stake)
            if (not apuesta_preparada_en_descanso and 
                stake_siguiente is not None and 
                transcurridos >= segundo_preparacion):
                print(
                    f"\n⌨️  Descanso: preparando apuesta para próxima entrada "
                    f"(${self._fmt_stake(stake_siguiente)})"
                )
                self.stake_preparer.preparar_importe(stake_siguiente)
                # Verificar tiempo de operación después de preparar stake
                self.time_verifier.verificar_y_correccion_tiempo_operacion(self.session_state, self.mano, self.ojo_visual)
                tiempo_verificado_en_descanso = True
                apuesta_preparada_en_descanso = True
            
            # Fallback: verificación de tiempo si no hubo preparación de stake
            if (not tiempo_verificado_en_descanso and 
                transcurridos >= max(5, tiempo_descanso // 2)):
                self.time_verifier.verificar_y_correccion_tiempo_operacion(self.session_state, self.mano, self.ojo_visual)
                tiempo_verificado_en_descanso = True
            
            # Preparación de foco desactivada por request del usuario
            # self.focus_preparer.preparar_foco()
            foco_preparado_en_descanso = True
            
            # Revisión de operaciones desde el panel
            if (revisar_operaciones and 
                idx_revision < len(revisiones_programadas) and 
                transcurridos >= revisiones_programadas[idx_revision]):
                self.panel_reviewer.revisar_ultima_operacion()
                # Aplicar cambios de Telegram después de revisar operaciones
                if self.event_manager:
                    self.event_manager.process_queue()  # Procesar eventos pendientes de Telegram
                idx_revision += 1
            
            # Actualizamos estado y renderizamos UI
            self._actualizar_estado_y_renderizar(seg_restantes, ticks, stake_actual, stake_siguiente)
            time.sleep(1.0)
        
        print("\n✅ Descanso completado. Continuando...")
    
    def _programar_revisiones(self, tiempo_total: int, activar: bool, inicio: int, fin: int, 
                            intervalo: int, max_reves: int) -> List[int]:
        """Programa los momentos en los que se revisarán las operaciones."""
        if not activar or fin <= inicio:
            return []
            
        revisiones = []
        t = inicio
        while t <= fin and len(revisiones) < max_reves:
            jitter = random.randint(-3, 3)
            ts = min(fin, max(inicio, t + jitter))
            if not revisiones or ts > revisiones[-1]:
                revisiones.append(ts)
            t += max(8, intervalo)
        
        # Fallback para descansos cortos
        if not revisiones:
            revisiones = [max(5, tiempo_total // 2)]
        return revisiones
    
    def _actualizar_estado_y_renderizar(self, seg_restantes: int, ticks, stake_actual: float, stake_siguiente: Optional[float]):
        """Actualiza el estado operativo y renderiza la UI."""
        self.session_state.estado_operativo = f"Descanso mercado: {seg_restantes}s"
        profit_usd = self.gestor.caja_actual - self.session_state.saldo_inicial
        stake_render = stake_siguiente if stake_siguiente is not None else stake_actual
        pw_ = ((profit_usd + stake_render * self.gestor.payout_rate) / self.session_state.saldo_inicial) * 100
        pl_ = ((profit_usd - stake_render) / self.session_state.saldo_inicial) * 100
        
        estrategia_actual = str(getattr(getattr(self.session_state, 'estrategia', None), 'nombre', '-'))
        self.ui.render(
            "DESCANSO", len(ticks), self.gestor, self.session_state.saldo_inicial,
            self.session_state.inicio_sesion, self.session_state.historial_vueltas, stake_render, pw_, pl_,
            estado_operativo=self.session_state.estado_operativo,
            estrategia_actual=estrategia_actual,
        )
        self._publicar_estado_control('DESCANSO', len(ticks), stake_render, pw_, pl_)
    
    def _procesar_eventos_control(self):
        """Procesa eventos de control desde diversas fuentes."""
        # Procesamos eventos pendientes si tenemos event manager
        if self.event_manager:
            self.event_manager.process_queue()
            
        # Procesamos comandos de consola directamente (manteniendo compatibilidad)
        comando = self.control_bridge.read_command()
        if comando:
            self._procesar_comando_control(comando)
    
    def _procesar_comando_control(self, comando):
        """Procesa un comando de control (mantenido por compatibilidad)."""
        # Delegamos a métodos existentes en ArgosBunker por ahora
        # En una refactorización futura, esto podría delegarse al EventManager
        if hasattr(self, '_procesar_comando_control_original'):
            self._procesar_comando_control_original(comando)
    
    def _rango_descanso_operacion(self) -> tuple[int, int]:
        """Obtiene el rango de descanso operativo según la estrategia activa."""
        if not self.cfg:
            return (60, 90)  # default
            
        # Determinamos si somos Vortex
        es_vortex = False
        if hasattr(self.session_state, 'estrategia') and self.session_state.estrategia:
            nombre = str(getattr(self.session_state.estrategia, 'nombre', '')).lower()
            es_vortex = nombre in {"vortex", "vortexstrategy"}
        
        if es_vortex:
            return 60, 80
        return 60, 90
    
    def _fmt_stake(self, stake: float) -> str:
        """Formatea un stake para su visualización."""
        return f"{stake:.0f}" if stake == int(stake) else f"{stake:.2f}"


class StakePreparer:
    """Responsable exclusivo de preparar el importe en pantalla."""
    
    def __init__(self, teclado):
        self.teclado = teclado
        self._stake_preparado: Optional[float] = None
        
    def preparar_importe(self, stake: float) -> bool:
        """Prepara el importe en pantalla antes de una operación."""
        stake_redondeado = float(f"{stake:.2f}")
        if self._stake_preparado == stake_redondeado:
            return True

        importe_pantalla = self.teclado.leer_importe_actual()
        if importe_pantalla is not None and abs(importe_pantalla - stake_redondeado) < 0.01:
            print(f"✅ Importe en pantalla ya es ${self._fmt_stake(stake_redondeado)}, no hace falta cambiarlo")
            self._stake_preparado = stake_redondeado
            return True

        print(f"⌨️  Preparando importe antes de la entrada: ${self._fmt_stake(stake_redondeado)}")
        ok = self.teclado.cambiar_saldo(stake_redondeado)
        if ok:
            self._stake_preparado = stake_redondeado
            return True

        print("⚠️ No se pudo preparar el importe. Reintentando en el siguiente ciclo...")
        return False
        
    @staticmethod
    def _fmt_stake(stake: float) -> str:
        return f"{stake:.0f}" if stake == int(stake) else f"{stake:.2f}"


class TimeVerifier:
    """Responsable exclusivo de verificar y corregir el tiempo de operación."""
    
    def __init__(self):
        pass
        
    def verificar_y_correccion_tiempo_operacion(self, session_state, mano, ojo_visual) -> bool:
        """Verifica y ajusta el tiempo de operación según estrategia activa."""
        objetivo = self._tiempo_objetivo_operacion(session_state)
        if not objetivo:
            return True

        par_actual = str(session_state._par_actual_id or session_state.cfg.ACTIVO_ID or "").upper()
        if (
            session_state._tiempo_verificado_par_id == par_actual
            and session_state._tiempo_verificado_objetivo == objetivo
        ):
            # Ya fue verificado para este par y objetivo; no tocar selector.
            return True

        ok, _ = mano.seleccionar_tiempo(ojo_visual, objetivo)
        if ok:
            session_state._tiempo_verificado_par_id = par_actual
            session_state._tiempo_verificado_objetivo = objetivo
            session_state.estado_operativo = f"Tiempo de operación verificado en {objetivo}"
            return True

        session_state.estado_operativo = f"No se pudo verificar tiempo {objetivo}"
        print(f"⚠️ No se pudo verificar/ajustar el tiempo a {objetivo} para la estrategia activa.")
        return False
    
    def _tiempo_objetivo_operacion(self, session_state) -> Optional[str]:
        """Retorna label de tiempo objetivo por estrategia (S3, S30, ...)."""
        nombre = self._nombre_estrategia_actual(session_state)
        if nombre in {"inercia", "inercirsi"}:
            return "S3"
        if nombre in {"vortex", "vortexstrategy"}:
            return "S30"
        return None
    
    def _nombre_estrategia_actual(self, session_state) -> str:
        return str(getattr(getattr(session_state, 'estrategia', None), 'nombre', '')).lower()


class PanelReviewer:
    """Responsable exclusivo de revisar operaciones desde el panel."""
    
    def __init__(self, mano, ojo_visual):
        self.mano = mano
        self.ojo_visual = ojo_visual
        
    def revisar_ultima_operacion(self):
        """Abre panel, lo mantiene visible un rato y lee última fila por OCR."""
        zona_btn = getattr(self.cfg, 'ZONA_BOTON_OPERACIONES', None) if hasattr(self, 'cfg') else None
        zona_ult = getattr(self.cfg, 'ZONA_ULTIMA_OPERACION', None) if hasattr(self, 'cfg') else None
        if not zona_btn or not zona_ult:
            return

        print("\n🧾 Descanso: revisando última operación en panel (comportamiento humano)...")
        # Asumimos que tenemos acceso a session_state a través de algún medio
        # Por ahora, imprimimos directamente como lo hacía el método original
        print("Revisando panel de operaciones...")  # Simplificado para evitar dependencias circulares
        
        # En una implementación completa, necesitaríamos pasar el contexto necesario
        # Este es un placeholder para demostrar el concepto
        try:
            abierto = self.mano.toggle_panel_operaciones()
            if not abierto:
                print("⚠️ No se pudo abrir panel de operaciones.")
                return

            time.sleep(random.uniform(0.35, 0.75))
            info = self.ojo_visual.leer_ultima_operacion_historial()
            if info:
                estado = info.get('estado_estimado') or '?'
                texto = (info.get('texto') or '').replace('\n', ' | ')
                print(f"🔎 Última operación panel: estado≈{estado} | {texto}")
            else:
                print("⚠️ No se pudo leer la última operación del panel.")
            pausa_humana = random.uniform(1.4, 3.2)
            print(f"⏳ Manteniendo panel de operaciones abierto {pausa_humana:.1f}s")
            if pausa_humana > 2.0 and hasattr(self.mano, '_ir_a_zona_descanso'):
                try:
                    self.mano._ir_a_zona_descanso()
                except Exception:
                    pass
            time.sleep(pausa_humana)
        finally:
            self.mano.toggle_panel_operaciones()


class FocusPreparer:
    """Responsable exclusivo de preparar el foco estocástico."""
    
    def __init__(self, mano):
        self.mano = mano
        
    def preparar_foco(self):
        """Prepara el foco estocástico para el próximo disparo."""
        self.mano.ganar_foco_estocastico()