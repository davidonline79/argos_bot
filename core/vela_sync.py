"""Sincronización de velas (candles) con el reloj del sistema."""

import time
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo


class VelaSync:
    """Detecta apertura/cierre de velas basándose en el reloj del sistema.

    Soporta timeframes: M1 (1min), M5 (5min), M15 (15min), M30 (30min), H1 (1h).

    Ejemplo:
        >>> sync = VelaSync(timeframe="M5", zona_horaria="UTC")
        >>> sync.esperar_apertura()  # Bloquea hasta que se abra la siguiente vela
        >>> print(f"Vela abierta: {sync.ahora_vela()}")
        >>> sync.esperar_cierre()    # Bloquea hasta que cierre esta vela
    """

    _TIMEFRAMES = {
        "M1": 60,
        "M5": 300,
        "M15": 900,
        "M30": 1800,
        "H1": 3600,
    }

    def __init__(self, timeframe: str = "M1", zona_horaria: str = "UTC"):
        if timeframe not in self._TIMEFRAMES:
            raise ValueError(
                f"Timeframe desconocido '{timeframe}'. Disponibles: {list(self._TIMEFRAMES)}"
            )
        self.timeframe = timeframe
        self.duracion_segundos = self._TIMEFRAMES[timeframe]
        self.zona_horaria = ZoneInfo(zona_horaria)

    def ahora(self) -> datetime:
        """Hora actual en la zona horaria configurada."""
        return datetime.now(tz=self.zona_horaria)

    def ahora_vela(self) -> datetime:
        """Hora de apertura de la vela actual (redondeada al inicio del período)."""
        ahora = self.ahora().replace(microsecond=0)
        segundos_desde_inicio = int(ahora.timestamp()) % self.duracion_segundos
        return ahora - timedelta(seconds=segundos_desde_inicio)

    def proximo_cierre(self) -> datetime:
        """Hora de cierre de la vela actual (apertura + duración)."""
        return self.ahora_vela() + timedelta(seconds=self.duracion_segundos)

    def proximo_apertura(self) -> datetime:
        """Hora de apertura de la próxima vela (= cierre de la actual)."""
        return self.proximo_cierre()

    def segundos_hasta_cierre(self) -> float:
        """Segundos restantes hasta que cierre la vela actual."""
        cierre = self.proximo_cierre()
        ahora = self.ahora()
        delta = (cierre - ahora).total_seconds()
        return max(0, delta)

    def segundos_hasta_apertura(self) -> float:
        """Segundos restantes hasta que se abra la próxima vela."""
        return self.segundos_hasta_cierre()

    def esperar_cierre(self, verbose: bool = True) -> None:
        """Bloquea hasta que cierre la vela actual."""
        cierre = self.proximo_cierre()
        ahora = self.ahora()

        if verbose:
            minutos, segundos = divmod(self.duracion_segundos, 60)
            print(f"\n⏳ Esperando cierre de vela {self.timeframe}...")
            print(f"   Vela: {self.ahora_vela().strftime('%H:%M:%S')} → {cierre.strftime('%H:%M:%S')}")

        while self.ahora() < cierre:
            segundos_faltan = self.segundos_hasta_cierre()
            if verbose and int(segundos_faltan) % 10 == 0 and int(segundos_faltan) > 0:
                print(f"   {int(segundos_faltan)}s restantes...")
            time.sleep(0.1)

        if verbose:
            print(f"✅ Vela cerrada a {self.ahora().strftime('%H:%M:%S')}")

    def esperar_apertura(self, verbose: bool = True) -> None:
        """Bloquea hasta que se abra la próxima vela."""
        apertura = self.proximo_apertura()
        ahora = self.ahora()

        if verbose:
            segundos_espera = (apertura - ahora).total_seconds()
            print(f"\n⏳ Esperando apertura de vela {self.timeframe}...")
            print(f"   Apertura: {apertura.strftime('%H:%M:%S')}")

        while self.ahora() < apertura:
            segundos_faltan = self.segundos_hasta_apertura()
            if verbose and int(segundos_faltan) % 10 == 0 and int(segundos_faltan) > 0:
                print(f"   {int(segundos_faltan)}s restantes...")
            time.sleep(0.1)

        if verbose:
            print(f"✅ Vela abierta a {self.ahora().strftime('%H:%M:%S')}")

    def __repr__(self) -> str:
        apertura = self.ahora_vela().strftime("%H:%M:%S")
        cierre = self.proximo_cierre().strftime("%H:%M:%S")
        return f"<VelaSync {self.timeframe} [{apertura}→{cierre}]>"
