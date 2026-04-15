"""Encapsula el estado de la sesión de trading."""

import time
from typing import Optional, Set
from dataclasses import dataclass, field


@dataclass
class SessionState:
    """Encapsula todo el estado mutable de una sesión de trading."""
    
    # Información básica de la sesión
    saldo_inicial: float = 0.0
    inicio_sesion: float = 0.0
    operaciones_cerradas: int = 0
    historial_vueltas: list = field(default_factory=list)
    primer_disparo: bool = True
    
    # Estado operativo
    estado_operativo: str = "Inicializando sesión"
    motivo_pausa: Optional[str] = None
    pausa_activa: bool = False
    salir_solicitado: bool = False
    
    # Control de teclado (para lectura no bloqueante)
    stdin_fd: Optional[int] = None
    stdin_original: Optional[tuple] = None
    
    # Señales y timing
    ultimo_log_sin_senal_ts: float = field(default_factory=time.time)
    sin_senal_desde_ts: float = field(default_factory=time.time)
    tiempo_verificado_par_id: Optional[str] = None
    tiempo_verificado_objetivo: Optional[str] = None
    vela_inicio_actual: Optional[float] = None
    vela_cierre_actual: Optional[float] = None
    
    # Rotación automática de par
    perdidas_rot: int = 0
    pares_usados: Set[str] = field(default_factory=set)
    par_actual_id: str = ""
    par_inicio_ts: float = field(default_factory=time.time)
    par_tiempo_max_seg: int = 0
    par_perdidas_consecutivas: int = 0
    par_perdidas_total: int = 0
    
    # Gestión de riesgo
    stop_loss_sesion_pct: float = 0.0
    take_profit_sesion_pct: float = 0.0
    ultimo_evento_control: str = "Bot inicializado"
    
    # Integración Telegram para cambios dinámicos
    estrategia_pendiente: Optional[str] = None
    par_pendiente: Optional[str] = None
    
    def __post_init__(self):
        """Inicializa valores que dependen de otros atributos."""
        if self.sin_senal_desde_ts == 0.0:
            self.sin_senal_desde_ts = time.time()
        if self.inicio_sesion == 0.0:
            self.inicio_sesion = time.time()
            
    def reset_control_par(self, par_id: Optional[str] = None, cfg=None):
        """Resetea contadores del par actual tras una rotación/sincronización."""
        from .pair_rotator import PairRotator
        # Delegamos a PairRotator para mantener consistencia
        rotator = PairRotator(cfg)
        rotator.reset_control_par(self, par_id)
        
    def actualizar_control_par_por_resultado(self, res: str) -> Optional[str]:
        """Actualiza pérdidas del par y devuelve motivo de rotación si aplica."""
        from .pair_rotator import PairRotator
        rotator = PairRotator(None)  # cfg no necesario para esta operación
        return rotator.actualizar_control_par_por_resultado(self, res)
        
    def debe_rotar_por_tiempo(self) -> bool:
        """Indica si ya se excedió el tiempo máximo aleatorio en el par actual."""
        transcurrido = time.time() - self._get_par_inicio_ts()
        return transcurrido >= self._get_par_tiempo_max_seg()
        
    def _get_par_inicio_ts(self) -> float:
        """Obtiene el timestamp de inicio del par actual."""
        return getattr(self, 'par_inicio_ts', time.time())
        
    def _get_par_tiempo_max_seg(self) -> int:
        """Obtiene el tiempo máximo para el par actual."""
        return getattr(self, 'par_tiempo_max_seg', 0)