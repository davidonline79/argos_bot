"""Agregador de cierres de vela a partir de ticks crudos."""

import time


class CierresVela:
    """Convierte ticks crudos en precios de cierre por vela.

    Cada vez que cambia el minuto (o el período configurado), registra el
    último precio recibido como cierre de la vela anterior.

    Ejemplo (M1):
        aggregator = CierresVela(timeframe_seg=60, max_cierres=20)
        for precio in stream:
            aggregator.registrar(precio)
        rsi = TechnicalIndicators.rsi(aggregator.cierres)
    """

    def __init__(self, timeframe_seg: int = 60, max_cierres: int = 20):
        self._timeframe = timeframe_seg
        self._max = max_cierres
        self._cierres: list[float] = []
        self._ohlc: list[tuple[float, float, float, float]] = []
        self._periodo_actual: int = -1
        self._open_actual: float | None = None
        self._high_actual: float | None = None
        self._low_actual: float | None = None
        self._ultimo_precio: float | None = None
        self._ultimo_ohlc_cerrada: tuple[float, float, float, float] | None = None
        self._ultimo_cierre_color: str | None = None

    def registrar(self, precio: float) -> tuple[float, float, float, float] | None:
        """Procesa un nuevo tick y cierra vela previa al cambiar período.

        Returns:
            Tupla OHLC de la vela cerrada cuando hay cierre, o None en caso contrario.
        """
        try:
            precio = float(precio)
        except (TypeError, ValueError):
            return None

        periodo = int(time.time()) // self._timeframe
        vela_cerrada = None

        if self._periodo_actual == -1:
            # Primera llamada: solo inicializar el período
            self._periodo_actual = periodo
            self._open_actual = precio
            self._high_actual = precio
            self._low_actual = precio
        elif periodo != self._periodo_actual:
            # Cambió el minuto → el último precio visto era el cierre de la vela anterior
            if (self._open_actual is not None and self._high_actual is not None
                    and self._low_actual is not None and self._ultimo_precio is not None):
                cierre = self._ultimo_precio
                vela_cerrada = (self._open_actual, self._high_actual, self._low_actual, cierre)
                self._ohlc.append(vela_cerrada)
                self._ultimo_ohlc_cerrada = vela_cerrada

                if cierre > self._open_actual:
                    self._ultimo_cierre_color = 'GREEN'
                elif cierre < self._open_actual:
                    self._ultimo_cierre_color = 'RED'
                else:
                    self._ultimo_cierre_color = 'NEUTRAL'

                self._cierres.append(cierre)
                if len(self._cierres) > self._max:
                    self._cierres.pop(0)
                if len(self._ohlc) > self._max:
                    self._ohlc.pop(0)

            self._periodo_actual = periodo
            self._open_actual = precio
            self._high_actual = precio
            self._low_actual = precio
        else:
            # Misma vela en curso: actualizar extremos
            if self._high_actual is None or precio > self._high_actual:
                self._high_actual = precio
            if self._low_actual is None or precio < self._low_actual:
                self._low_actual = precio

        self._ultimo_precio = precio
        return vela_cerrada

    @property
    def cierres(self) -> list[float]:
        """Lista de precios de cierre de velas completas (read-only)."""
        return list(self._cierres)

    @property
    def ohlc(self) -> list[tuple[float, float, float, float]]:
        """Lista de velas OHLC cerradas (read-only)."""
        return list(self._ohlc)

    @property
    def ultimo_ohlc_cerrada(self) -> tuple[float, float, float, float] | None:
        """Última vela cerrada en formato OHLC."""
        return self._ultimo_ohlc_cerrada

    @property
    def ultimo_cierre_color(self) -> str | None:
        """Color de la última vela cerrada: GREEN, RED o NEUTRAL."""
        return self._ultimo_cierre_color

    def __len__(self) -> int:
        return len(self._cierres)
