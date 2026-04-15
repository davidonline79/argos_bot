"""Encapsula la lógica de rotación de pares."""

import random
import time
from typing import Optional, Set, List, Dict
from dataclasses import dataclass


class PairRotator:
    """Maneja toda la lógica relacionada con la rotación y selección de pares."""
    
    def __init__(self, cfg=None):
        self.cfg = cfg
        
    def reset_control_par(self, session_state, par_id: Optional[str] = None):
        """Resetea contadores del par actual tras una rotación/sincronización."""
        # Importamos aquí para evitar dependencias circulares
        from config import config as cfg
        
        session_state._par_actual_id = par_id or cfg.ACTIVO_ID
        session_state._par_inicio_ts = time.time()
        session_state._sin_senal_desde_ts = session_state._par_inicio_ts
        session_state._par_tiempo_max_seg = random.randint(*self._rango_tiempo_rotacion_par())
        session_state._par_perdidas_consecutivas = 0
        session_state._par_perdidas_total = 0
        session_state._perdidas_rot = 0
        
        # Al cambiar de par, invalida cache de verificación de tiempo.
        session_state._tiempo_verificado_par_id = None
        session_state._tiempo_verificado_objetivo = None
        
        self._aplicar_parametros_vortex_por_par(session_state, par_id or cfg.ACTIVO_ID)
        
    def _nombre_estrategia_actual(self, session_state) -> str:
        return str(getattr(getattr(session_state, 'estrategia', None), 'nombre', '')).lower()
        
    def _es_vortex(self, session_state) -> bool:
        nombre = self._nombre_estrategia_actual(session_state)
        return nombre in {"vortex", "vortexstrategy"}
        
    def _kwargs_vortex_para_par(self, par_id: Optional[str]) -> dict:
        """Retorna kwargs Vortex con override opcional por par."""
        if not self.cfg:
            return {}
            
        kwargs = {
            "min_move_5s": float(getattr(self.cfg, "VORTEX_MIN_MOVE_5S", 0.00022)),
            "spike_ratio_max": float(getattr(self.cfg, "VORTEX_SPIKE_RATIO_MAX", 3.0)),
        }

        mapa = getattr(self.cfg, "VORTEX_PARAMS_POR_PAR", {}) or {}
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
        
    def _aplicar_parametros_vortex_por_par(self, session_state, par_id: Optional[str] = None):
        """Actualiza parámetros de Vortex sin reinstanciar estrategia."""
        if not self._es_vortex(session_state):
            return

        params = self._kwargs_vortex_para_par(par_id or (self.cfg.ACTIVO_ID if self.cfg else None))
        if hasattr(session_state.estrategia, "min_move_5s"):
            session_state.estrategia.min_move_5s = float(params["min_move_5s"])
        if hasattr(session_state.estrategia, "spike_ratio_max"):
            session_state.estrategia.spike_ratio_max = float(params["spike_ratio_max"])

        print(
            "⚙️ Vortex calibrado para par actual: "
            f"min_move_5s={session_state.estrategia.min_move_5s:.5f}, "
            f"spike_ratio_max={session_state.estrategia.spike_ratio_max:.2f}"
        )
        
    def _rango_tiempo_rotacion_par(self) -> tuple[int, int]:
        """Retorna rango (segundos) para rotación por permanencia en par."""
        if not self.cfg:
            return (600, 900)  # 10-15 minutos default
            
        if self._es_vortex(type('obj', (), {'estrategia': type('obj', (), {'nombre': 'vortex'})})()):  # Simplificado
            return 10 * 60, 15 * 60

        min_min = int(getattr(self.cfg, 'TIEMPO_CAMBIO_PAR_MIN_MIN', 10))
        max_min = int(getattr(self.cfg, 'TIEMPO_CAMBIO_PAR_MAX_MIN', 13))
        if max_min < min_min:
            max_min = min_min
        return min_min * 60, max_min * 60
        
    def _rango_descanso_operacion(self, session_state) -> tuple[int, int]:
        """Retorna rango de descanso post-operacion en segundos."""
        if not self.cfg:
            return (60, 90)  # default
            
        if self._es_vortex(session_state):
            return 60, 80
        return 60, 90
        
    def _normalizar_nombre_par(self, nombre: Optional[str]) -> Optional[str]:
        if not nombre:
            return None
        limpio = str(nombre).upper().replace('/', '').replace(' ', '')
        if limpio.endswith('OTC') and not limpio.endswith('_OTC'):
            limpio = limpio[:-3] + '_OTC'
        return limpio
        
    def rotar_par(self, session_state, motivo="criterio de rotación", excluir_actual: bool = False):
        """Escanea la lista de pares, filtra por tipo y elige uno no operado aún."""
        if not self.cfg:
            print("⚠️ Configuración no disponible para rotación de par")
            return
            
        es_otc = self.cfg.ACTIVO_ID.endswith('_otc')
        etiqueta = "OTC" if es_otc else "Normal"
        session_state.estado_operativo = f"Escaneando lista de pares ({etiqueta})"
        print(f"\n🔄 Escaneando lista para cambio de par ({etiqueta})... Motivo: {motivo}")

        # Captura OCR de los 13 pares con la lista abierta
        pares = session_state.mano.capturar_pares_lista(session_state.ojo_visual)

        # Candidatos del tipo correcto (OTC o Normal) con pago >= 92%
        candidatos = [
            p for p in pares
            if p['es_otc'] == es_otc and (p.get('pago') is None or p['pago'] >= 92.0)
        ]

        if excluir_actual:
            actual_norm = self._normalizar_nombre_par(self.cfg.ACTIVO_ID)
            candidatos = [
                p for p in candidatos
                if self._normalizar_nombre_par(p.get('nombre')) != actual_norm
            ]

        # Excluir ya usados; si no queda ninguno, reiniciar el histórico
        disponibles = [p for p in candidatos if p['nombre'] not in session_state._pares_usados]
        if not disponibles:
            print("♻️  Todos los pares del tipo ya fueron operados. Reiniciando historial.")
            session_state._pares_usados.clear()
            disponibles = candidatos

        if not disponibles:
            print("⚠️ No se encontraron pares del tipo requerido en la lista. Cerrando desplegable.")
            session_state._perdidas_rot = 0
            return

        # Política por defecto: par OTC aleatorio con payout suficiente.
        # Si una estrategia necesita par específico, lo aplica por su propio flujo.
        elegido = random.choice(disponibles)
        nombre = elegido['nombre'] or f"pos{elegido['indice']+1}"
        pago   = elegido.get('pago')
        pago_str = f"  pago={pago:.0f}%" if pago is not None else ""
        print(f"✅ Par elegido: {nombre} (posición {elegido['indice']+1}/13{pago_str})")
        session_state.estado_operativo = f"Cambiando a par: {nombre}"

        # La lista ya está abierta tras capturar_pares_lista
        session_state.mano.click_en_par(elegido)
        if elegido['nombre']:
            session_state._pares_usados.add(elegido['nombre'])

        # Actualizar payout en Masaniello si se leyó correctamente
        if pago is not None and hasattr(session_state, 'gestor'):
            session_state.gestor.actualizar_payout(pago)
            self.cfg.PAYOUT = pago
            print(f"💰 Payout actualizado a {pago:.0f}%")

        time.sleep(0.5)
        if not session_state.engine.sincronizar_par():
            print("⚠️ No se pudo sincronizar el nuevo par. Continuando de todas formas.")
        session_state._reset_control_par(self.cfg.ACTIVO_ID)
        
    def actualizar_control_par_por_resultado(self, session_state, res: str) -> Optional[str]:
        """Actualiza pérdidas del par y devuelve motivo de rotación si aplica."""
        if res == 'L':
            session_state._par_perdidas_consecutivas += 1
            session_state._par_perdidas_total += 1
        elif res in ('W', 'E'):
            session_state._par_perdidas_consecutivas = 0

        session_state._perdidas_rot = session_state._par_perdidas_consecutivas

        if session_state._par_perdidas_consecutivas >= 2:
            return "2 pérdidas seguidas en el mismo par"
        if session_state._par_perdidas_total >= 3:
            return "3 pérdidas acumuladas en el mismo par"
        return None