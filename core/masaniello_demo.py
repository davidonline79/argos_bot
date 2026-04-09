import math

class MasanielloNormal:
    def __init__(self, caja_inicial, payout=92):
        self.caja_inicial = float(caja_inicial)
        self.caja_actual = self.caja_inicial

        if self.caja_inicial <= 0:
            raise ValueError("caja_inicial debe ser mayor que 0")
        if payout <= 0 or payout >= 100:
            raise ValueError("payout debe estar entre 0 y 100")
        
        self.payout_rate = payout / 100.0
        self.Q = 1.0 + self.payout_rate 
        self.p = 1.0 / self.Q            
        
        self.totales = 11
        self.objetivo = 3
        
        self.historial = []
        self.num_vuelta = 1
        self._stake_actual = None
        self._recalcular_stake = True
        
        # Pilar de Seguridad: Stop Loss 20%
        self.limite_perdida_vuelta = self.caja_inicial * 0.20
        self.perdida_acumulada = 0.0

    def _probabilidad_binomial(self, E, W):
        if W <= 0: return 1.0
        if E < W: return 0.0
        prob = 0.0
        for k in range(W, E + 1):
            prob += math.comb(E, k) * (self.p ** k) * ((1 - self.p) ** (E - k))
        return prob

    @staticmethod
    def _fmt_money(valor):
        return f"{float(valor):.2f}".rstrip('0').rstrip('.')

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

        # Recalcular solo cuando venga marcado desde el resultado previo (W o L).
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
        
        self._stake_actual = max(1.0, stake_exacto)
        self._recalcular_stake = False
        return self._stake_actual

    def registrar_resultado(self, resultado, importe):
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

    def reset_vuelta(self, estado):
        print(f"\n🔄 --- FIN DE VUELTA {self.num_vuelta} [{estado}] ---")
        self.num_vuelta += 1
        self.historial = []
        self.perdida_acumulada = 0.0
        self._stake_actual = None
        self._recalcular_stake = True
        print(f"🏦 INICIANDO VUELTA {self.num_vuelta} | Saldo Actual: ${self.caja_actual:.4f}\n")