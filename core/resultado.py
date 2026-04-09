"""Validación automática del resultado de una operación (W/L/E) leyendo el saldo."""

import time


class ResultadoValidator:
    """Lee el saldo antes/después del disparo para determinar W/L automáticamente."""

    def __init__(self, ojo_visual, mano, teclado=None):
        self.ojo_visual = ojo_visual
        self.mano = mano

    def _leer_saldo_con_reintentos(self, intentos=10, pausa=0.25):
        """Lee saldo varias veces para amortiguar fallos intermitentes de OCR."""
        ultimo = None
        lecturas_validas = []
        for _ in range(intentos):
            s = self.ojo_visual.obtener_saldo_pantalla()
            if s is not None:
                valor = float(s)
                lecturas_validas.append(valor)
                # Devuelve rápido si obtiene 2 lecturas iguales (confirmado)
                if len(lecturas_validas) >= 2 and abs(lecturas_validas[-1] - lecturas_validas[-2]) < 0.01:
                    return valor
                ultimo = valor
            time.sleep(pausa)
        return ultimo

    def leer_saldo_actual(self, intentos=8, pausa=0.2):
        """Lectura pública de saldo para reconciliación externa."""
        return self._leer_saldo_con_reintentos(intentos=intentos, pausa=pausa)

    def validar(self, senal, stake, max_intentos=35, espera_minima_seg=20):
        """Ejecuta el disparo y detecta W/L comparando saldo antes/después.

        Args:
            senal: 'CALL' o 'PUT'
            stake: importe apostado
            max_intentos: segundos máximos TOTALES para confirmar resultado tras disparo
            espera_minima_seg: espera mínima antes de evaluar resultado final

        Returns:
            str: 'W', 'L' o 'E'
        """
        # 1. Leer saldo ANTES (muy confiable, con muchos intentos)
        saldo_antes = self._leer_saldo_con_reintentos(intentos=10, pausa=0.25)
        if saldo_antes is None:
            print("⚠️ No se pudo leer saldo inicial - marcando EMPATE técnico (E)")
            return 'E'

        print(f"💰 Saldo ANTES: ${saldo_antes:.2f}")

        # 2. Ejecutar disparo
        self.mano.ganar_foco_estocastico()
        self.mano.ejecutar_disparo(senal)

        # 3. Esperar cierre mínimo dentro del presupuesto total de confirmación.
        inicio_confirmacion = time.time()
        presupuesto_total = max(1.0, float(max_intentos))
        espera_minima = min(float(espera_minima_seg), presupuesto_total)
        if espera_minima > 0:
            total_int = int(espera_minima)
            for seg in range(total_int, 0, -1):
                print(f"\r⏳ Cerrando operación... {seg:>3}s ", end='', flush=True)
                time.sleep(1.0)
            time.sleep(espera_minima - total_int)  # fracción restante
            print()  # salto de línea al terminar

        # 4. Buscar cambio final con confirmación estable, sin exceder el límite total.
        restante = presupuesto_total - (time.time() - inicio_confirmacion)
        if restante <= 0:
            print("⚠️ Tiempo máximo de confirmación agotado - marcando EMPATE técnico (E)")
            return 'E'

        print(f"⏳ Confirmando resultado (máx {restante:.1f}s restantes)...")
        tolerancia_cambio = 0.01
        confirmaciones_necesarias = 1
        ventana_poll = 0.15  # Leer más frecuente (cada 150ms)

        consecutivos = 0
        ultimo_signo = 0
        saldo_confirmado = None
        saldo_lectura = None
        t0 = time.time()

        while (time.time() - t0) < restante:
            tiempo_transcurrido = time.time() - t0
            tiempo_restante = restante - tiempo_transcurrido
            print(f"\r🔍 Verificando saldo... {tiempo_restante:>5.1f}s restantes ", end='', flush=True)

            time.sleep(ventana_poll)
            saldo_lectura = self._leer_saldo_con_reintentos(intentos=3, pausa=0.2)
            if saldo_lectura is None:
                continue

            diferencia = saldo_lectura - saldo_antes

            # Solo ignorar si el saldo no ha cambiado nada (igual que antes)
            if abs(diferencia) <= tolerancia_cambio:
                consecutivos = 0
                ultimo_signo = 0
                continue

            signo = 1 if diferencia > 0 else -1
            if signo == ultimo_signo:
                consecutivos += 1
            else:
                ultimo_signo = signo
                consecutivos = 1

            if consecutivos >= confirmaciones_necesarias:
                saldo_confirmado = saldo_lectura
                break

        if saldo_confirmado is None:
            # Último intento de conciliación antes de declarar empate técnico.
            saldo_final = self._leer_saldo_con_reintentos(intentos=8, pausa=0.2)
            if saldo_final is not None:
                diferencia_final = saldo_final - saldo_antes
                if abs(diferencia_final) > tolerancia_cambio:
                    saldo_confirmado = saldo_final

        if saldo_confirmado is None:
            print("\n⚠️ No se confirmó cambio de saldo final - marcando EMPATE técnico (E)")
            return 'E'

        print(f"\n💰 Saldo DESPUÉS: ${saldo_confirmado:.2f}")
        diferencia = saldo_confirmado - saldo_antes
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
        """Compatibilidad retro: en modo automático no se usa input manual."""
        return 'E'
