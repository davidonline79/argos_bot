#!/usr/bin/env python3
"""Test: pone stake 2, lanza CALL (compra) y verifica W/L a los 7s."""

import sys
import time

sys.path.insert(0, '.')

from action.teclado_numerico import TecladoNumerico
from action.interaction import CyborgHand
from perception.vision import AssetVerifier
from core.resultado import ResultadoValidator

STAKE = 2
DURACION_OPERACION = 7   # segundos que dura la vela/operación

def main():
    print("=" * 55)
    print("🧪 TEST OPERACIÓN REAL: stake=$2, señal=CALL (compra)")
    print("=" * 55)

    ojo     = AssetVerifier()
    mano    = CyborgHand()
    teclado = TecladoNumerico()

    # --- 1. Cambiar stake a 2 ---
    print(f"\n📝 Estableciendo stake a ${STAKE}...")
    ok = teclado.cambiar_saldo(STAKE)
    if not ok:
        print("❌ No se pudo establecer el stake. Abortando.")
        return 1
    print(f"✅ Stake = ${STAKE}")
    time.sleep(0.5)

    # --- 2. Leer saldo antes y lanzar CALL ---
    # ResultadoValidator lee saldo antes, dispara y pollea hasta cambio.
    # max_intentos = duracion + margen (5s extra por si tarda en refrescarse)
    validator = ResultadoValidator(ojo, mano)

    print(f"\n🚀 Lanzando CALL... (operación de {DURACION_OPERACION}s)")
    resultado = validator.validar('CALL', STAKE, max_intentos=DURACION_OPERACION + 5)

    # --- 3. Resultado ---
    print("\n" + "=" * 55)
    iconos = {'W': '✅ GANADA', 'L': '❌ PERDIDA', 'E': '➖ EMPATE'}
    print(f"🏁 RESULTADO: {iconos.get(resultado, resultado)}")
    print("=" * 55)
    return 0


if __name__ == '__main__':
    sys.exit(main())
