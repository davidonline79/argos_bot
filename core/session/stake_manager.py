"""Gestiona la lógica de preparación de importe y cálculo de stake."""

import time
from typing import Optional


class StakeManager:
    """Encapsula toda la lógica relacionada con la preparación de importe y cálculo de stake."""
    
    def __init__(self, teclado, gestor):
        self.teclado = teclado
        self.gestor = gestor
        self._stake_preparado: Optional[float] = None
        
    def preparar_importe(self, stake: float) -> bool:
        """Prepara el importe en pantalla antes de una operación.
        
        Args:
            stake: El importe que se necesita preparar
            
        Returns:
            bool: True si el importe se preparó correctamente, False en caso contrario
        """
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
        
    def confirmar_disparo(self, stake: float, fase: str, ticks) -> bool:
        """Muestra información de confirmación antes del disparo.
        
        Args:
            stake: El importe de la operación
            fase: Fase actual de la operación
            ticks: Los ticks recopilados
            
        Returns:
            bool: Siempre True (para mantener compatibilidad)
        """
        s = self._fmt_stake(stake)
        if getattr(self, '_primer_disparo', True):
            print(f"✅ MASANIELLO LISTO: ${s} | {fase}")
            print("⏭️ PRIMER DISPARO AUTOMÁTICO...")
        else:
            print(f"\n💰 MASANIELLO AUTO: ${s} | {fase} | Ticks: {len(ticks)}")
        return True
        
    @staticmethod
    def _fmt_stake(stake: float) -> str:
        """Formatea un stake para su visualización."""
        return f"{stake:.0f}" if stake == int(stake) else f"{stake:.2f}"
        
    @property
    def stake_preparado(self) -> Optional[float]:
        """Obtiene el último stake que se preparó."""
        return self._stake_preparado
        
    @stake_preparado.setter
    def stake_preparado(self, valor: Optional[float]):
        """Establece el último stake que se preparó."""
        self._stake_preparado = valor