import math
import random

class MasanielloNormal:
    def __init__(
        self,
        caja_inicial,
        payout=92,
        totales: int = 10,
        objetivo: int = 3,
        objetivo_ganancia_pct_total: float | None = None,
        umbral_casi_ganada_pct: float = 0.15,
    ):
        self.caja_inicial = float(caja_inicial)
        self.caja_actual = self.caja_inicial

        if self.caja_inicial <= 0:
            raise ValueError("caja_inicial debe ser mayor que 0")
        if payout <= 0 or payout >= 100:
            raise ValueError("payout debe estar entre 0 y 100")

        totales = int(totales)
        objetivo = int(objetivo)
        if totales <= 0:
            raise ValueError("totales debe ser mayor que 0")
        if objetivo <= 0:
            raise ValueError("objetivo debe ser mayor que 0")
        if objetivo > totales:
            raise ValueError("objetivo no puede ser mayor que totales")

        if objetivo_ganancia_pct_total is not None:
            objetivo_ganancia_pct_total = float(objetivo_ganancia_pct_total)
            if objetivo_ganancia_pct_total <= 0:
                raise ValueError("objetivo_ganancia_pct_total debe ser mayor que 0")

        self.umbral_casi_ganada_pct = float(umbral_casi_ganada_pct)
        if self.umbral_casi_ganada_pct < 0:
            self.umbral_casi_ganada_pct = 0.0

        self.payout_rate = payout / 100.0
        self.Q = 1.0 + self.payout_rate 
        self.p = 1.0 / self.Q            
        
        self.totales = totales
        self.objetivo = objetivo
        self.objetivo_ganancia_pct_total = objetivo_ganancia_pct_total
        self._objetivo_ganancia_pct_cierre_actual = None
        
        self.historial = []
        self.num_vuelta = 1
        self._stake_actual = None
        self._recalcular_stake = True
        
        self.umbral_casi_perdida_pct = float(umbral_casi_ganada_pct)
        if self.umbral_casi_perdida_pct < 0:
            self.umbral_casi_perdida_pct = 0.0

        # Pilar de Seguridad: Stop Loss 20%
        self.limite_perdida_vuelta = self.caja_inicial * 0.20
        self.perdida_acumulada = 0.0

    def actualizar_payout(self, payout: float):
        """Actualiza el payout en caliente (ej. al cambiar de par).

        Args:
            payout: valor entre 1 y 99 (ej. 92).
        """
        if payout <= 0 or payout >= 100:
            return
        self.payout_rate = payout / 100.0
        self.Q = 1.0 + self.payout_rate
        self.p = 1.0 / self.Q
        self._recalcular_stake = True  # fuerza recálculo del stake

    def _probabilidad_binomial(self, E, W):
        if W <= 0:
            return 1.0
        if E < W: return 0.0
        prob = 0.0
        for k in range(W, E + 1):
            prob += math.comb(E, k) * (self.p ** k) * ((1 - self.p) ** (E - k))
        return prob

    @staticmethod
    def _fmt_money(valor):
        return f"{float(valor):.2f}".rstrip('0').rstrip('.')

    def _delta_real_es_plausible(self, delta_real, importe):
        margen = max(0.35, max(float(importe), float(importe) * self.payout_rate, 1.0) * 0.45)
        cambios_esperados = (-float(importe), float(importe) * self.payout_rate)
        if abs(float(delta_real)) <= 0.01:
            return True
        return any(abs(float(delta_real) - cambio) <= margen for cambio in cambios_esperados)

    def calcular_stake(self):
        # 1. Comprobamos si hemos tocado el límite de pérdida del 20% en esta vuelta
        if self.perdida_acumulada >= self.limite_perdida_vuelta:
            return "VUELTA_ABORTADA_POR_RIESGO"

        wins = self.historial.count('W')
        tiros = len(self.historial)
        E = self.totales - tiros
        W = self.objetivo - wins

        # 2. Verificación de fin de ciclo natural
        if W <= 0: return "VUELTA_EXITOSA"
        if E < W: return "VUELTA_FALLIDA"

        # 3. Verificación de casi-perdida: si faltan ≤ umbral para stop loss, abortar
        if self.umbral_casi_perdida_pct > 0:
            faltante_perdida_pct = (self.limite_perdida_vuelta - self.perdida_acumulada) / self.caja_inicial * 100.0
            if faltante_perdida_pct <= self.umbral_casi_perdida_pct:
                print(
                    f"⚠️ Casi pérdida: falta {faltante_perdida_pct:.3f}% ≤ umbral {self.umbral_casi_perdida_pct:.2f}%"
                    f" → abortando vuelta por riesgo"
                )
                return "VUELTA_ABORTADA_POR_RIESGO"

        # 4. Humanización: si ya estamos lo suficientemente cerca del objetivo de
        #    ganancia (dentro del umbral configurable), dar la vuelta por exitosa
        #    sin necesitar la última operación.
        if (
            self.objetivo_ganancia_pct_total is not None
            and self.umbral_casi_ganada_pct > 0
        ):
            saldo_objetivo = self.caja_inicial * (
                1.0 + (self.objetivo_ganancia_pct_total / 100.0)
            )
            faltante_pct = ((saldo_objetivo - self.caja_actual) / self.caja_inicial) * 100.0
            if faltante_pct <= self.umbral_casi_ganada_pct:
                print(
                    f"🎯 Casi ganada: falta {faltante_pct:.3f}% ≤ umbral {self.umbral_casi_ganada_pct:.2f}%"
                    f" → cerrando vuelta como EXITOSA (humanización)"
                )
                return "VUELTA_EXITOSA"

        # En empate (E) se conserva el mismo stake.
        if self._stake_actual is not None and not self._recalcular_stake:
            return self._stake_actual

        # MATEMÁTICA EXACTA
        P_actual = self._probabilidad_binomial(E, W)
        P_falla = self._probabilidad_binomial(E - 1, W)
        if P_actual <= 0:
            return "VUELTA_FALLIDA"
        
        fraccion = (P_actual - P_falla) / P_actual
        stake_exacto = self.caja_actual * fraccion

        if W != 1:
            self._objetivo_ganancia_pct_cierre_actual = None

        # En la operación de cierre (W == 1), no arriesgar más de lo necesario
        # para alcanzar un objetivo final humanizado dentro de un rango aleatorio.
        if self.objetivo_ganancia_pct_total is not None and W == 1 and self.payout_rate > 0:
            if self._objetivo_ganancia_pct_cierre_actual is None:
                base = float(self.objetivo_ganancia_pct_total)
                self._objetivo_ganancia_pct_cierre_actual = random.uniform(base, base + 1.0)

            saldo_objetivo = self.caja_inicial * (
                1.0 + (self._objetivo_ganancia_pct_cierre_actual / 100.0)
            )
            ganancia_faltante = saldo_objetivo - self.caja_actual
            if ganancia_faltante > 0:
                stake_necesario = ganancia_faltante / self.payout_rate
                stake_exacto = min(stake_exacto, stake_necesario)
        
        self._stake_actual = max(1.0, stake_exacto)
        self._recalcular_stake = False
        return self._stake_actual

    def registrar_resultado(self, resultado, importe, saldo_real=None):
        """Registra resultado y opcionalmente reconcilia con saldo real de Pocket.

        Returns:
            str: resultado efectivo aplicado ('W'|'L'|'E')
        """
        resultado_efectivo = resultado

        if saldo_real is not None:
            saldo_antes = self.caja_actual
            delta_real = float(saldo_real) - saldo_antes

            if not self._delta_real_es_plausible(delta_real, importe):
                saldo_txt = self._fmt_money(float(saldo_real))
                delta_txt = self._fmt_money(abs(delta_real))
                signo = '+' if delta_real >= 0 else '-'
                print(f"⚠️ Saldo OCR implausible descartado: ${saldo_txt} (delta {signo}${delta_txt})")
                saldo_real = None

        if saldo_real is not None:
            saldo_antes = self.caja_actual
            delta_real = float(saldo_real) - saldo_antes

            if delta_real > 0.01:
                resultado_efectivo = 'W'
            elif delta_real < -0.01:
                resultado_efectivo = 'L'
            else:
                resultado_efectivo = 'E'

            if resultado_efectivo != resultado:
                print(f"🔄 Corrección por saldo Pocket: {resultado} -> {resultado_efectivo}")

            self.caja_actual = float(saldo_real)

            if resultado_efectivo == 'W':
                self.historial.append('W')
                self._stake_actual = None
                self._recalcular_stake = True
                ganancia = self._fmt_money(max(0.0, delta_real))
                saldo_txt = self._fmt_money(self.caja_actual)
                print(f"✅ GANADA | +${ganancia} | Saldo Interno: ${saldo_txt}")
            elif resultado_efectivo == 'L':
                self.historial.append('L')
                self.perdida_acumulada += max(0.0, -delta_real)
                self._stake_actual = None
                self._recalcular_stake = True
                perdida = self._fmt_money(max(0.0, -delta_real))
                saldo_txt = self._fmt_money(self.caja_actual)
                print(f"❌ PERDIDA | -${perdida} | Saldo Interno: ${saldo_txt}")
            else:
                self._recalcular_stake = False
                print("➖ EMPATE | Saldo devuelto. Tiro nulo.")

            return resultado_efectivo

        if resultado == 'W':
            self.caja_actual += (importe * self.payout_rate)
            self.historial.append('W')
            self._stake_actual = None
            self._recalcular_stake = True
            ganancia = self._fmt_money(importe * self.payout_rate)
            saldo_txt = self._fmt_money(self.caja_actual)
            print(f"✅ GANADA | +${ganancia} | Saldo Interno: ${saldo_txt}")
        elif resultado == 'L':
            self.caja_actual -= importe
            self.perdida_acumulada += importe
            self.historial.append('L')
            self._stake_actual = None
            self._recalcular_stake = True
            perdida = self._fmt_money(importe)
            saldo_txt = self._fmt_money(self.caja_actual)
            print(f"❌ PERDIDA | -${perdida} | Saldo Interno: ${saldo_txt}")
        elif resultado == 'E':
            self._recalcular_stake = False
            print("➖ EMPATE | Saldo devuelto. Tiro nulo.")

        return resultado

    def reset_vuelta(self, estado):
        print(f"\n🔄 --- FIN DE VUELTA {self.num_vuelta} [{estado}] ---")
        self.num_vuelta += 1
        self.historial = []
        self.perdida_acumulada = 0.0
        self._stake_actual = None
        self._objetivo_ganancia_pct_cierre_actual = None
        self._recalcular_stake = True
        print(f"🏦 INICIANDO VUELTA {self.num_vuelta} | Saldo Actual: ${self.caja_actual:.4f}\n")