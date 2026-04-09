#!/usr/bin/env python3
"""
Test: Lanzar operación con stake=2, CALL (compra), verificar W/L a los 7 segundos.
"""
import sys
import time

sys.path.insert(0, '/media/argos/chemita/argos_bot')

from action.teclado_numerico import TecladoNumerico
from action.interaction import CyborgHand
from perception.vision import AssetVerifier

STAKE = 2
DURACION_SEGUNDOS = 7

def main():
    teclado = TecladoNumerico()
    mano    = CyborgHand()
    vision  = AssetVerifier()

    print("=" * 55)
    print("🧪 TEST OPERACIÓN: stake=$2, CALL, verificar a 7s")
    print("=" * 55)

    # 1. Leer saldo antes
    saldo_antes = None
    for _ in range(5):
        s = vision.obtener_saldo_pantalla()
        if s is not None:
            saldo_antes = s
            break
        time.sleep(0.3)

    if saldo_antes is None:
        print("❌ No se pudo leer el saldo inicial. Abortando.")
        return 1

    print(f"\n💰 Saldo antes: ${saldo_antes:.2f}")

    # 2. Cambiar stake a 2
    print(f"\n⌨️  Poniendo stake=${STAKE}...")
    ok = teclado.cambiar_saldo(STAKE)
    if not ok:
        print("❌ No se pudo cambiar el stake. Abortando.")
        return 1
    print("✅ Stake cambiado")

    # 3. Pequeña pausa humana antes de disparar
    time.sleep(0.8)

    # 4. Disparar CALL (compra)
    print(f"\n🚀 Disparando CALL (compra)...")
    mano.ejecutar_disparo("CALL")
    print(f"✅ Operación lanzada. Esperando {DURACION_SEGUNDOS}s...")

    # 5. Contar los segundos
    for i in range(DURACION_SEGUNDOS, 0, -1):
        print(f"   ⏳ {i}s restantes...", end='\r')
        time.sleep(1)
    print()

    # 6. Leer saldo después
    saldo_despues = None
    for _ in range(10):
        s = vision.obtener_saldo_pantalla()
        if s is not None:
            saldo_despues = s
            break
        time.sleep(0.3)

    if saldo_despues is None:
        print("❌ No se pudo leer el saldo final.")
        return 1

    print(f"\n💰 Saldo después: ${saldo_despues:.2f}")

    # 7. Determinar resultado
    diferencia = round(saldo_despues - saldo_antes, 2)

    if abs(diferencia) < 0.01:
        resultado = "EMPATE ⚖️"
    elif diferencia > 0:
        resultado = f"GANADA ✅  (+${diferencia:.2f})"
    else:
        resultado = f"PERDIDA ❌  (-${abs(diferencia):.2f})"

    print("\n" + "=" * 55)
    print(f"🏆 RESULTADO: {resultado}")
    print("=" * 55)
    return 0


if __name__ == '__main__':
    sys.exit(main())
