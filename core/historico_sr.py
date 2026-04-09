"""Almacenamiento eficiente de zonas críticas de Soporte/Resistencia."""

from collections import deque
from dataclasses import dataclass
from typing import List, Dict, Tuple
import time


@dataclass
class ZonaSR:
    """Zona de Soporte o Resistencia detectada."""
    tipo: str  # "SOPORTE" o "RESISTENCIA"
    precio: float
    timestamp: float
    frecuencia: int = 1  # Cuántas veces detectada
    
    def edad_segundos(self) -> int:
        """Retorna cuántos segundos hace fue detectada."""
        return int(time.time() - self.timestamp)
    
    def __str__(self) -> str:
        edad_min = self.edad_segundos() // 60
        freq_str = f" (x{self.frecuencia})" if self.frecuencia > 1 else ""
        return f"{self.tipo:12} ${self.precio:.5f} hace {edad_min}m{freq_str}"


class HistoricoZonasSR:
    """Almacena zonas S/R importantes con límite de memoria."""
    
    def __init__(self, max_zonas: int = 150, max_edad_seg: int = 3600):
        """
        Args:
            max_zonas: Máximo de zonas guardadas en memoria (150 ≈ 10KB)
            max_edad_seg: Borrar zonas más viejas que esto (3600 = 1 hora)
        """
        self.max_zonas = max_zonas
        self.max_edad_seg = max_edad_seg
        self.zonas: Dict[str, deque] = {
            "SOPORTE": deque(maxlen=max_zonas // 2),
            "RESISTENCIA": deque(maxlen=max_zonas // 2)
        }
    
    def agregar_zona(self, tipo: str, precio: float) -> None:
        """Agrega o actualiza una zona S/R."""
        if tipo not in self.zonas:
            return
        
        # Buscar si ya existe una zona cercana (umbral 5 pips)
        UMBRAL_AGRUPACION = 0.00005
        zona_existente = None
        
        for zona in self.zonas[tipo]:
            if abs(zona.precio - precio) <= UMBRAL_AGRUPACION:
                zona_existente = zona
                break
        
        if zona_existente:
            # Actualizar frecuencia y timestamp
            zona_existente.frecuencia += 1
            zona_existente.timestamp = time.time()
        else:
            # Crear nueva zona
            nueva_zona = ZonaSR(tipo, precio, time.time())
            self.zonas[tipo].append(nueva_zona)
        
        # Limpiar zonas muy viejas
        self._limpiar_antiguas()
    
    def _limpiar_antiguas(self) -> None:
        """Elimina zonas más viejas que max_edad_seg."""
        ahora = time.time()
        for tipo in self.zonas:
            # Dar vuelta a la deque y eliminar antiguas
            zonas_nuevas = [z for z in self.zonas[tipo] 
                          if (ahora - z.timestamp) <= self.max_edad_seg]
            self.zonas[tipo] = deque(zonas_nuevas, maxlen=self.zonas[tipo].maxlen)
    
    def obtener_cercanas(self, precio_actual: float, umbral: float = 0.0001) -> List[ZonaSR]:
        """Retorna zonas S/R cercanas al precio actual."""
        cercanas = []
        for tipo in self.zonas:
            for zona in self.zonas[tipo]:
                if abs(zona.precio - precio_actual) <= umbral:
                    cercanas.append(zona)
        return cercanas
    
    def obtener_todas(self) -> List[ZonaSR]:
        """Retorna todas las zonas ordenadas por timestamp (más recientes primero)."""
        todas = []
        for tipo in self.zonas:
            todas.extend(list(self.zonas[tipo]))
        return sorted(todas, key=lambda z: z.timestamp, reverse=True)
    
    def obtener_niveles_por_tipo(self, tipo: str) -> List[float]:
        """Retorna lista de precios para un tipo específico."""
        if tipo not in self.zonas:
            return []
        return [z.precio for z in self.zonas[tipo]]
    
    def resumen(self) -> str:
        """Retorna resumen visual de zonas almacenadas."""
        soportes = list(self.zonas["SOPORTE"])
        resistencias = list(self.zonas["RESISTENCIA"])
        
        lineas = [
            f"\n📊 HISTÓRICO DE ZONAS S/R",
            f"   ════════════════════════════════════════════",
            f"   Soportes: {len(soportes)} | Resistencias: {len(resistencias)}",
            f"   ════════════════════════════════════════════"
        ]
        
        if soportes:
            lineas.append(f"\n   🔴 SOPORTES (últimos 5):")
            for zona in sorted(soportes, key=lambda z: z.timestamp, reverse=True)[:5]:
                lineas.append(f"   {zona}")
        
        if resistencias:
            lineas.append(f"\n   🟢 RESISTENCIAS (últimas 5):")
            for zona in sorted(resistencias, key=lambda z: z.timestamp, reverse=True)[:5]:
                lineas.append(f"   {zona}")
        
        memoria_kb = (len(soportes) + len(resistencias)) * 100 / 1024  # Approx
        lineas.append(f"\n   Memoria: ~{memoria_kb:.1f}KB")
        
        return "\n".join(lineas)
    
    def tamaño_memoria_bytes(self) -> int:
        """Estimación del tamaño en memoria."""
        total_zonas = len(self.zonas["SOPORTE"]) + len(self.zonas["RESISTENCIA"])
        return total_zonas * 150  # ~150 bytes por ZonaSR
