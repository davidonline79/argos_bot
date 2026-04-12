"""Sincronización de velas (candles) con el reloj del sistema."""

import time
import re
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo


class VelaSync:
    """Detecta apertura/cierre de velas basándose en el reloj del sistema.

    Soporta formatos: S3, S15, S30, M1, M5, M15, M30, H1, H4,
    y variantes como '3s', '1m', '2h'.

    Ejemplo:
        >>> sync = VelaSync(timeframe="M5", zona_horaria="UTC")
        >>> sync.esperar_apertura()  # Bloquea hasta que se abra la siguiente vela
        >>> print(f"Vela abierta: {sync.ahora_vela()}")
        >>> sync.esperar_cierre()    # Bloquea hasta que cierre esta vela
    """

    _TIMEFRAMES = {
        "S1": 1,
        "S3": 3,
        "S5": 5,
        "S10": 10,
        "S15": 15,
        "S30": 30,
        "M1": 60,
        "M5": 300,
        "M15": 900,
        "M30": 1800,
        "H1": 3600,
        "H4": 14400,
    }

    @classmethod
    def timeframe_to_seconds(cls, timeframe: str | int | float) -> int:
        """Convierte timeframe flexible a segundos.

        Acepta:
            - int/float positivos (ya en segundos)
            - Etiquetas: S3, M1, H1, etc.
            - Formatos: 3s, 1m, 2h (case-insensitive)
        """
        if isinstance(timeframe, (int, float)):
            segundos = int(timeframe)
            if segundos <= 0:
                raise ValueError("Timeframe en segundos debe ser > 0")
            return segundos

        tf = str(timeframe or "").strip().upper()
        if not tf:
            raise ValueError("Timeframe vacío")

        if tf in cls._TIMEFRAMES:
            return cls._TIMEFRAMES[tf]

        m = re.fullmatch(r"(\d+)\s*([SMH])", tf)
        if not m:
            raise ValueError(
                f"Timeframe desconocido '{timeframe}'. Ejemplos: S15, M1, H1, 3s, 1m"
            )

        valor = int(m.group(1))
        unidad = m.group(2)
        if valor <= 0:
            raise ValueError("Timeframe debe ser > 0")
        if unidad == "S":
            return valor
        if unidad == "M":
            return valor * 60
        return valor * 3600

    def __init__(self, timeframe: str = "M1", zona_horaria: str = "UTC"):
        self.timeframe = str(timeframe).upper()
        self.duracion_segundos = self.timeframe_to_seconds(timeframe)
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
