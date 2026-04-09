"""Validación automática del resultado de una operación (W/L/E) leyendo el saldo."""

import time


class ResultadoValidator:
    """Lee el saldo antes/después del disparo para determinar W/L automáticamente."""

    def __init__(self, ojo_visual, mano):
        self.ojo_visual = ojo_visual
        self.mano = mano

    def validar(self, senal, stake, max_intentos=60):
        """Ejecuta el disparo y detecta W/L comparando saldo antes/después.

        Args:
            senal: 'CALL' o 'PUT'
            stake: importe apostado
            max_intentos: segundos máximos esperando cambio de saldo

        Returns:
            str: 'W', 'L' o 'E'
        """
        # 1. Leer saldo ANTES
        saldo_antes = self.ojo_visual.obtener_saldo_pantalla()
        if saldo_antes is None:
            print("⚠️ No se pudo leer saldo inicial - validación manual")
            return self._validar_manual(senal)

        print(f"💰 Saldo ANTES: ${saldo_antes:.2f}")

        # 2. Ejecutar disparo
        self.mano.ganar_foco_estocastico()
        self.mano.ejecutar_disparo(senal)

        # 3. Esperar cambio de saldo (máx max_intentos segundos)
        print(f"⏳ Esperando resultado (máx {max_intentos}s)...")
        saldo_despues = None

        for intento in range(max_intentos):
            time.sleep(1)
            saldo_despues = self.ojo_visual.obtener_saldo_pantalla()

            if saldo_despues is not None and abs(saldo_despues - saldo_antes) > 0.01:
                break

            if (intento + 1) % 5 == 0:
                print(f"  {intento + 1}s... ", end='', flush=True)

        if saldo_despues is None or abs(saldo_despues - saldo_antes) <= 0.01:
            print("\n⚠️ No se detectó cambio de saldo - validación manual")
            return self._validar_manual(senal)

        print(f"\n💰 Saldo DESPUÉS: ${saldo_despues:.2f}")
        diferencia = saldo_despues - saldo_antes
        print(f"📊 Cambio: ${diferencia:+.2f}")

        if diferencia > 0:
            print(f"✅ GANADA (${diferencia:+.2f})")
            return 'W'
        elif diferencia < 0:
            print(f"❌ PÉRDIDA (${diferencia:+.2f})")
            return 'L'
        else:
            print("➖ EMPATE")
            return 'E'

    def _validar_manual(self, senal):
        """Fallback: pide el resultado manualmente al usuario."""
        res = ""
        while res not in ['W', 'L', 'E']:
            res = input(f"\n📊 {senal} (W/L/E): ").upper()
        return res
