"""Registro detallado de operaciones por sesión."""

from dataclasses import dataclass, field
from typing import List
from datetime import datetime


@dataclass
class Operacion:
    """Registro atómico de una operación (orden + resultado)."""
    num_orden: int
    direccion: str  # "CALL" o "PUT"
    stake: float
    resultado: str  # "W", "L", "E", "V"
    timestamp: str = field(default_factory=lambda: datetime.now().strftime("%H:%M:%S"))
    
    @property
    def icono(self) -> str:
        """Icono visual del resultado."""
        return {"W": "✅", "L": "❌", "E": "⏸️", "V": "↩️"}.get(self.resultado, "?")
    
    def __str__(self) -> str:
        return f"{self.icono} #{self.num_orden} {self.direccion:4s} ${self.stake:6.2f} → {self.resultado} @ {self.timestamp}"


class RegistroVuelta:
    """Registro de una vuelta (ronda de operaciones)."""
    
    def __init__(self, num_vuelta: int):
        self.num_vuelta = num_vuelta
        self.operaciones: List[Operacion] = []
        self.inicio = datetime.now()
    
    def agregar_operacion(self, direccion: str, stake: float, resultado: str) -> Operacion:
        """Registra una operación nueva."""
        op = Operacion(
            num_orden=len(self.operaciones) + 1,
            direccion=direccion,
            stake=stake,
            resultado=resultado
        )
        self.operaciones.append(op)
        return op
    
    def contar_resultados(self) -> dict:
        """Retorna conteo de W, L, E, V."""
        return {
            "W": sum(1 for op in self.operaciones if op.resultado == "W"),
            "L": sum(1 for op in self.operaciones if op.resultado == "L"),
            "E": sum(1 for op in self.operaciones if op.resultado == "E"),
            "V": sum(1 for op in self.operaciones if op.resultado == "V"),
        }
    
    def ganancia_neta(self, payout: float) -> float:
        """Calcula ganancia neta de la vuelta basada en operaciones."""
        total = 0.0
        for op in self.operaciones:
            if op.resultado == "W":
                total += op.stake * payout
            elif op.resultado == "L":
                total -= op.stake
        return total
    
    def tiempo_vuelta(self) -> str:
        """Duración de la vuelta en formato legible."""
        delta = datetime.now() - self.inicio
        minutos, segundos = divmod(int(delta.total_seconds()), 60)
        return f"{minutos}m {segundos}s"
    
    def resumen(self) -> str:
        """Retorna resumen en formato tabla."""
        conteos = self.contar_resultados()
        w, l, e, v = conteos["W"], conteos["L"], conteos["E"], conteos["V"]
        total_ops = len(self.operaciones)
        
        if total_ops == 0:
            return "(Sin operaciones)"
        
        lineas = [
            f"     VUELTA {self.num_vuelta} — {self.tiempo_vuelta()}",
            f"     ─────────────────────────────────────",
        ]
        
        for op in self.operaciones:
            lineas.append(f"     {op}")
        
        lineas.append(f"     ─────────────────────────────────────")
        lineas.append(f"     Totales: {total_ops} ops | ✅ W:{w} | ❌ L:{l} | ⏸️ E:{e} | ↩️ V:{v}")
        
        return "\n".join(lineas)
