"""Validación automática del resultado de una operación (W/L/E) leyendo el saldo."""

import time

from config import config as cfg


class ResultadoValidator:
    """Lee el saldo antes/después del disparo para determinar W/L automáticamente."""

    def __init__(self, ojo_visual, mano, teclado=None):
        self.ojo_visual = ojo_visual
        self.mano = mano
        self.teclado = teclado

    @staticmethod
    def _margen_plausibilidad(stake, payout_rate):
        stake = max(0.0, float(stake or 0.0))
        base = max(stake, stake * max(0.0, float(payout_rate or 0.0)), 1.0)
        return max(0.35, base * 0.45)

    def _delta_es_plausible(self, delta, stake):
        if stake is None:
            return True

        payout_rate = float(getattr(cfg, 'PAYOUT', 92.0)) / 100.0
        margen = self._margen_plausibilidad(stake, payout_rate)
        stake = float(stake)
        cambios_esperados = (-stake, stake * payout_rate)
        return any(abs(float(delta) - cambio) <= margen for cambio in cambios_esperados)

    def _saldo_es_plausible(self, saldo_referencia, saldo_leido, stake):
        if saldo_referencia is None or saldo_leido is None or stake is None:
            return True

        delta = float(saldo_leido) - float(saldo_referencia)
        if abs(delta) <= 0.01:
            return True

        return self._delta_es_plausible(delta, stake)

    def _leer_saldo_con_reintentos(self, intentos=10, pausa=0.25,
                                   saldo_referencia=None, stake=None):
        """Lee saldo varias veces para amortiguar fallos intermitentes de OCR."""
        ultimo = None
        lecturas_validas = []
        for _ in range(intentos):
            s = self.ojo_visual.obtener_saldo_pantalla()
            if s is not None:
                valor = float(s)
                if not self._saldo_es_plausible(saldo_referencia, valor, stake):
                    time.sleep(pausa)
                    continue
                lecturas_validas.append(valor)
                # Devuelve rápido si obtiene 2 lecturas iguales (confirmado)
                if len(lecturas_validas) >= 2 and abs(lecturas_validas[-1] - lecturas_validas[-2]) < 0.01:
                    return valor
                ultimo = valor
            time.sleep(pausa)
        return ultimo

    def _validar_manual_desde_panel_operaciones(self, intentos: int = 2) -> str | None:
        """Fallback manual: abre panel de operaciones y estima W/L/E por OCR.

        Returns:
            'W' | 'L' | 'E' si pudo estimar, o None si no hubo lectura confiable.
        """
        if not self.mano or not self.ojo_visual:
            return None
        if not hasattr(self.mano, 'toggle_panel_operaciones'):
            return None
        if not hasattr(self.ojo_visual, 'leer_ultima_operacion_historial'):
            return None

        for _ in range(max(1, int(intentos))):
            abierto = False
            try:
                abierto = bool(self.mano.toggle_panel_operaciones())
                if not abierto:
                    continue

                time.sleep(0.45)
                info = self.ojo_visual.leer_ultima_operacion_historial()
                if not info:
                    time.sleep(0.25)
                    info = self.ojo_visual.leer_ultima_operacion_historial()

                estado = (info or {}).get('estado_estimado')
                if estado in ('W', 'L', 'E'):
                    texto = ((info or {}).get('texto') or '').replace('\n', ' | ')
                    print(f"🧾 Fallback manual panel: resultado={estado} | {texto}")
                    return estado
            except Exception as exc:
                print(f"⚠️ Fallback panel falló: {exc}")
            finally:
                if abierto:
                    try:
                        self.mano.toggle_panel_operaciones()
                    except Exception:
                        pass

            time.sleep(0.2)

        return None

    def leer_saldo_actual(self, intentos=8, pausa=0.2, saldo_referencia=None, stake=None):
        """Lectura pública de saldo para reconciliación externa."""
        return self._leer_saldo_con_reintentos(
            intentos=intentos,
            pausa=pausa,
            saldo_referencia=saldo_referencia,
            stake=stake,
        )

    def validar(self, senal, stake, max_intentos=35, espera_minima_seg=20,
                on_disparo=None):
        """Ejecuta el disparo y detecta W/L comparando saldo antes/después.

        Args:
            senal: 'CALL' o 'PUT'
            stake: importe apostado
            max_intentos: segundos máximos TOTALES para confirmar resultado tras disparo
            espera_minima_seg: espera mínima antes de evaluar resultado final
            on_disparo: callback opcional ejecutado justo después del disparo

        Returns:
            str: 'W', 'L' o 'E'
        """
        # 1. Leer saldo ANTES (muy confiable, con muchos intentos)
        saldo_antes = self._leer_saldo_con_reintentos(intentos=10, pausa=0.25)
        if saldo_antes is None:
            print("⚠️ No se pudo leer saldo inicial. Intentando verificación manual en panel...")
            manual = self._validar_manual_desde_panel_operaciones(intentos=2)
            if manual in ('W', 'L', 'E'):
                return manual
            print("⚠️ Sin saldo inicial y sin lectura manual confiable - marcando EMPATE técnico (E)")
            return 'E'

        print(f"💰 Saldo ANTES: ${saldo_antes:.2f}")

        # 2. Posicionamiento previo al disparo
        # Si las zonas de botón están calibradas: mover el ratón al botón CALL/PUT
        # con titubeo de mano. Si no: ganar foco estocástico clásico.
        zona_boton_calibrada = False
        if hasattr(self.mano, 'posicionar_en_boton_disparo'):
            try:
                zona_boton_calibrada = bool(self.mano.posicionar_en_boton_disparo(senal))
            except Exception:
                zona_boton_calibrada = False

        if not zona_boton_calibrada:
            self.mano._ir_a_zona_descanso()
        if on_disparo is not None:
            try:
                on_disparo()
            except Exception as exc:
                print(f"⚠️ Callback post-disparo falló: {exc}")
        if hasattr(self.mano, 'invalidar_foco_preparado'):
            try:
                self.mano.invalidar_foco_preparado()
            except Exception:
                pass

        # 3. Esperar cierre mínimo dentro del presupuesto total de confirmación.
        inicio_confirmacion = time.time()
        presupuesto_total = max(1.0, float(max_intentos))
        espera_minima = min(float(espera_minima_seg), presupuesto_total)
        if espera_minima > 0:
            if hasattr(self.mano, '_ir_a_zona_descanso'):
                print("🛌 Moviendo mouse a zona de descanso...")
                try:
                    self.mano._ir_a_zona_descanso()
                except Exception as exc:
                    print(f"⚠️ No se pudo mover a zona de descanso: {exc}")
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
        confirmaciones_necesarias = 2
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
            saldo_lectura = self._leer_saldo_con_reintentos(
                intentos=3,
                pausa=0.2,
                saldo_referencia=saldo_antes,
                stake=stake,
            )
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
            saldo_final = self._leer_saldo_con_reintentos(
                intentos=8,
                pausa=0.2,
                saldo_referencia=saldo_antes,
                stake=stake,
            )
            if saldo_final is not None:
                diferencia_final = saldo_final - saldo_antes
                if abs(diferencia_final) > tolerancia_cambio:
                    saldo_confirmado = saldo_final

        if saldo_confirmado is None:
            # Reconciliación extendida: algunos brokers actualizan saldo con retraso.
            ventana_extra = min(20.0, max(8.0, presupuesto_total * 0.6))
            print(f"\n🧭 Reconciliación extendida de saldo ({ventana_extra:.1f}s)...")
            t_extra = time.time()
            candidatos = []

            while (time.time() - t_extra) < ventana_extra:
                # 1) Intento normal (con plausibilidad por stake)
                lectura = self._leer_saldo_con_reintentos(
                    intentos=4,
                    pausa=0.15,
                    saldo_referencia=saldo_antes,
                    stake=stake,
                )

                # 2) Fallback tolerante si OCR insiste en valores no plausibles
                if lectura is None:
                    lectura = self._leer_saldo_con_reintentos(
                        intentos=3,
                        pausa=0.12,
                        saldo_referencia=saldo_antes,
                        stake=None,
                    )

                if lectura is None:
                    time.sleep(0.12)
                    continue

                delta = float(lectura) - float(saldo_antes)
                if abs(delta) <= tolerancia_cambio:
                    time.sleep(0.12)
                    continue

                candidatos.append(float(lectura))

                # Confirmación por estabilidad de dos lecturas cercanas
                if len(candidatos) >= 2 and abs(candidatos[-1] - candidatos[-2]) <= 0.03:
                    saldo_confirmado = candidatos[-1]
                    break

                time.sleep(0.12)

            # Si no hubo confirmación estricta, usar mediana robusta de candidatos
            if saldo_confirmado is None and candidatos:
                candidatos.sort()
                saldo_confirmado = candidatos[len(candidatos) // 2]

        if saldo_confirmado is None:
            print("\n⚠️ No se confirmó cambio de saldo final. Intentando verificación manual en panel...")
            manual = self._validar_manual_desde_panel_operaciones(intentos=2)
            if manual in ('W', 'L', 'E'):
                return manual
            print("⚠️ Sin lectura manual confiable - marcando EMPATE técnico (E)")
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
