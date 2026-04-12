"""VortexStrategy: trigger por ventanas de desplazamiento (robusto para OTC)."""

import logging
import random
import statistics
import threading
import time
from collections import deque

from core.estrategia_base import EstrategiaBase

_log = logging.getLogger(__name__)


class VortexStrategy(EstrategiaBase):
    """Estrategia Vortex simplificada para OTC.

    Reglas:
    - Trigger por ventanas:
      Window1 = media de últimos 2 ticks (1s)
      Window2 = media de ticks 3..5 hacia atrás (1.5s atrás)
    - CALL si Window1 - Window2 > umbral (min_move_5s)
    - PUT  si Window2 - Window1 > umbral (min_move_5s)
    - Confirmación de escalón (suelo de seguridad):
      CALL -> min(ultimos 3) > max(3 anteriores)
      PUT  -> max(ultimos 3) < min(3 anteriores)
    - Tendencia madura: si |precio - precio_hace_4s| > 6 pips, no entrar.
    - Mercado no loco: desvío estándar reciente debe ser bajo.
    - Anti-spike OTC: tick anómalo > spike_ratio_max * promedio de deltas.
    """

    BUFFER_SIZE = 20
    TICKS_4S = 8
    STD_WINDOW = 10
    MAX_TREND_MOVE_4S = 0.00060  # 6 pips
    MAX_STD = 0.00035

    def __init__(
        self,
        min_move_5s: float = 0.00020,
        spike_ratio_max: float = 3.0,
        enable_humanization: bool = True,
    ):
        super().__init__()
        self.buffer: deque[float] = deque(maxlen=self.BUFFER_SIZE)
        self.deltas: deque[float] = deque(maxlen=self.BUFFER_SIZE)
        self.min_move_5s = abs(float(min_move_5s))
        self.spike_ratio_max = max(1.0, float(spike_ratio_max))
        self.enable_humanization = bool(enable_humanization)
        self._lock = threading.Lock()
        now = time.time()
        self._ultimo_output: dict = {
            "action": "WAIT",
            "value": 0.0,
            "price": 0.0,
            "timestamp": now,
        }

    @property
    def nombre(self) -> str:
        return "VortexStrategy"

    def _es_spike_delta(self, delta_abs: float) -> bool:
        if len(self.deltas) < 5:
            return False
        media_abs = statistics.fmean(abs(d) for d in self.deltas)
        if media_abs <= 0:
            return False
        return delta_abs > (self.spike_ratio_max * media_abs)

    @staticmethod
    def _media(vals: list[float]) -> float:
        return statistics.fmean(vals)

    def update(self, new_price: float) -> dict:
        action = "WAIT"

        with self._lock:
            precio = float(new_price)
            ts = time.time()
            razones: list[str] = []

            if self.buffer:
                delta = precio - self.buffer[-1]
                if self._es_spike_delta(abs(delta)):
                    razones.append("Spike OTC (>ratio * promedio delta)")
                    _log.debug("P=%.5f | WAIT -> %s", precio, "; ".join(razones))
                    return {
                        "action": "WAIT",
                        "value": precio,
                        "price": precio,
                        "timestamp": ts,
                    }
                self.deltas.append(delta)

            self.buffer.append(precio)
            ticks = list(self.buffer)

            if len(ticks) < 6:
                razones.append("Buffer insuficiente (min 6 ticks)")
                _log.debug("P=%.5f | WAIT -> %s", precio, "; ".join(razones))
                self._ultimo_output = {
                    "action": "WAIT",
                    "value": precio,
                    "price": precio,
                    "timestamp": ts,
                }
                return dict(self._ultimo_output)

            # Window 1 (actual): media últimos 2 ticks
            w1 = self._media(ticks[-2:])
            # Window 2 (pasada): media ticks del 3 al 5 atrás
            w2 = self._media(ticks[-5:-2])

            delta_w = w1 - w2
            umbral = self.min_move_5s

            candidato_call = delta_w > umbral
            candidato_put = -delta_w > umbral

            # Trigger alternativo de empuje neto en 1.5s (3 ticks)
            neto_15s = ticks[-1] - ticks[-4]
            if candidato_call and neto_15s < umbral:
                candidato_call = False
                razones.append("Empuje 1.5s insuficiente para CALL")
            if candidato_put and (-neto_15s) < umbral:
                candidato_put = False
                razones.append("Empuje 1.5s insuficiente para PUT")

            # Suelo de seguridad (escalón)
            ult3 = ticks[-3:]
            prev3 = ticks[-6:-3]
            call_escalon = min(ult3) > max(prev3)
            put_escalon = max(ult3) < min(prev3)

            # Vida de tendencia: evitar entradas tardías
            if len(ticks) >= self.TICKS_4S:
                move_4s = abs(ticks[-1] - ticks[-self.TICKS_4S])
            else:
                move_4s = 0.0
            tendencia_madura = move_4s > self.MAX_TREND_MOVE_4S

            # Mercado no loco: std baja
            std_window = ticks[-self.STD_WINDOW:] if len(ticks) >= self.STD_WINDOW else ticks
            std_val = statistics.pstdev(std_window) if len(std_window) >= 2 else 0.0
            std_baja = std_val <= self.MAX_STD

            if not std_baja:
                razones.append(f"STD alta ({std_val:.6f} > {self.MAX_STD:.6f})")
            if tendencia_madura:
                razones.append(
                    f"Tendencia madura ({move_4s:.6f} > {self.MAX_TREND_MOVE_4S:.6f})"
                )

            if candidato_call and not call_escalon:
                razones.append("CALL sin escalón de seguridad")
            if candidato_put and not put_escalon:
                razones.append("PUT sin escalón de seguridad")
            if not candidato_call and not candidato_put:
                razones.append(
                    f"Sin trigger de salto (|W1-W2|={abs(delta_w):.6f}, umbral={umbral:.6f})"
                )

            if std_baja and not tendencia_madura:
                if candidato_call and call_escalon:
                    action = "CALL"
                elif candidato_put and put_escalon:
                    action = "PUT"

            if action == "WAIT":
                _log.debug(
                    "P=%.5f | W1=%.5f W2=%.5f dW=%+.6f | neto1.5s=%+.6f | "
                    "std=%.6f | move4s=%.6f | WAIT -> %s",
                    precio,
                    w1,
                    w2,
                    delta_w,
                    neto_15s,
                    std_val,
                    move_4s,
                    "; ".join(razones),
                )
            else:
                _log.debug(
                    "P=%.5f | W1=%.5f W2=%.5f dW=%+.6f | neto1.5s=%+.6f | "
                    "std=%.6f | move4s=%.6f | *** %s ***",
                    precio,
                    w1,
                    w2,
                    delta_w,
                    neto_15s,
                    std_val,
                    move_4s,
                    action,
                )

            self._ultimo_output = {
                "action": action,
                "value": precio,
                "price": precio,
                "timestamp": ts,
            }

        if self.enable_humanization and action in ("CALL", "PUT"):
            time.sleep(random.uniform(0.12, 0.28))

        return dict(self._ultimo_output)

    def process_tick(self, price: float, timestamp: float | None = None) -> dict:
        salida = self.update(float(price))
        if timestamp is not None:
            salida = dict(salida)
            salida["timestamp"] = float(timestamp)
        return salida

    def generar_senal(self, ticks: list) -> str | None:
        if not ticks:
            return None
        salida = self.update(float(ticks[-1]))
        accion = salida.get("action", "WAIT")
        return None if accion == "WAIT" else accion

    def salida_actual(self) -> dict:
        with self._lock:
            return dict(self._ultimo_output)
