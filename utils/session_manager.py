"""Gestión de la sesión: estado, saldo, stop-loss y cambio de importe."""

from config import config as cfg


class SessionManager:
    """Controla el estado de la sesión de trading."""

    def __init__(self, teclado, ojo_visual=None):
        self.teclado = teclado
        self.ojo_visual = ojo_visual

    # ------------------------------------------------------------------ #
    # Saldo inicial                                                        #
    # ------------------------------------------------------------------ #

    def pedir_saldo(self):
        """Obtiene el saldo inicial.

        Prioriza lectura automática por OCR. Si falla, usa entrada manual.

        Returns:
            float o None si inválido
        """
        saldo = self._leer_saldo_inicial_ocr()
        if saldo is not None:
            print(f"✅ Saldo inicial detectado automáticamente: ${saldo:.2f}")
            return saldo

        print("⚠️ No se pudo leer saldo inicial por OCR. Fallback manual.")
        try:
            saldo = float(input("👉 Introduce Saldo Inicial: "))
        except (TypeError, ValueError):
            print("❌ Saldo inválido.")
            return None

        if saldo <= 0:
            print("❌ Saldo debe ser > 0.")
            return None

        return saldo

    def _leer_saldo_inicial_ocr(self, intentos=8):
        """Intenta leer el saldo inicial desde pantalla con OCR.

        Usa varias lecturas y devuelve una estimación robusta para evitar
        falsos positivos puntuales (ej: leer "30" cuando el saldo real es 259.xx).
        """
        if self.ojo_visual is None:
            return None

        import time
        import statistics

        lecturas_validas = []

        for intento in range(1, intentos + 1):
            saldo = self.ojo_visual.obtener_saldo_pantalla()
            if saldo is not None and saldo > 0:
                lecturas_validas.append(float(saldo))
            if intento < intentos:
                time.sleep(0.35)

        if not lecturas_validas:
            return None

        # Mediana robusta contra outliers OCR de una sola lectura.
        saldo_estimado = float(statistics.median(lecturas_validas))
        if len(lecturas_validas) >= 3:
            print(f"🔎 OCR saldo (muestras): {', '.join(f'{x:.2f}' for x in lecturas_validas)}")
            print(f"✅ Saldo OCR estabilizado: ${saldo_estimado:.2f}")
        return saldo_estimado

    # ------------------------------------------------------------------ #
    # Cambio de saldo                                                      #
    # ------------------------------------------------------------------ #

    def ofrecer_cambio_saldo(self, saldo_actual):
        """Pregunta si desea cambiar el saldo en la plataforma.

        Returns:
            tuple: (nuevo_saldo: float, salir: bool)
            - Si no cambia: (saldo_actual, False)
            - Si cambia: (nuevo_saldo, False)
            - Si sale: (saldo_actual, True)
        """
        print(f"\n💰 Saldo Inicial Registrado: ${saldo_actual:.2f}")
        print("\n¿Necesitas cambiar el saldo en la plataforma?")
        print("  [S] Sí, cambiar saldo")
        print("  [N] No, continuar con este saldo")
        print("  [Q] Salir de la sesión")

        opcion = input("\n👉 Opción: ").upper().strip()

        if opcion == 'Q':
            print("👋 Sesión cancelada")
            return saldo_actual, True

        if opcion == 'S':
            nuevo = self._cambiar_saldo_interactivo(saldo_actual)
            return nuevo, False

        print("✅ Continuando...")
        return saldo_actual, False

    def _cambiar_saldo_interactivo(self, saldo_actual):
        """Ejecuta el cambio de saldo en la plataforma.

        Returns:
            float: nuevo saldo si tuvo éxito, saldo_actual si falló
        """
        print(f"\n🔄 CAMBIO DE SALDO")
        print("=" * 50)

        try:
            nuevo_saldo = float(input("👉 Introduce nuevo saldo: "))
        except (TypeError, ValueError):
            print("❌ Saldo inválido")
            return saldo_actual

        if nuevo_saldo <= 0:
            print("❌ Saldo debe ser > 0")
            return saldo_actual

        print(f"\n⚠️ Verifica que:")
        print(f"  1. La plataforma está visible y enfocada")
        print(f"  2. El teclado numérico está configurado (tools/configurar_teclado.py)")
        print(f"\nCambiando de: ${saldo_actual:.2f} → ${nuevo_saldo:.2f}")

        input("\nPresiona ENTER cuando esté listo para empezar...")

        if self.teclado.cambiar_saldo(nuevo_saldo):
            print(f"\n✅ Saldo actualizado a: ${nuevo_saldo:.2f}")
            return nuevo_saldo
        else:
            print(f"\n❌ Error al cambiar saldo")
            print("⚠️ Continuando con el saldo registrado")
            return saldo_actual

    # ------------------------------------------------------------------ #
    # Control de parada de sesión                                          #
    # ------------------------------------------------------------------ #

    def debe_detener(
        self,
        operaciones_cerradas,
        saldo_inicial,
        gestor,
        stop_loss_pct: float | None = None,
        take_profit_pct: float | None = None,
    ):
        """Comprueba si la sesión debe detenerse.

        Returns:
            bool: True si hay que parar
        """
        stop_loss_cfg = float(stop_loss_pct if stop_loss_pct is not None else cfg.STOP_LOSS_SESION_PCT)
        take_profit_cfg = float(
            take_profit_pct if take_profit_pct is not None else cfg.TAKE_PROFIT_SESION_PCT
        )

        if operaciones_cerradas >= cfg.MAX_OPERACIONES_SESION:
            print(f"🛑 Límite de operaciones alcanzado ({cfg.MAX_OPERACIONES_SESION}).")
            return True

        if saldo_inicial > 0:
            perdida_pct = ((saldo_inicial - gestor.caja_actual) / saldo_inicial) * 100
            if perdida_pct >= stop_loss_cfg:
                print(f"🛑 Stop-loss de sesión alcanzado ({perdida_pct:.2f}%).")
                return True

            ganancia_pct = ((gestor.caja_actual - saldo_inicial) / saldo_inicial) * 100
            if ganancia_pct >= take_profit_cfg:
                print(f"🛑 Take-profit de sesión alcanzado ({ganancia_pct:.2f}%).")
                return True

        return False
