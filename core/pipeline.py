"""Pipeline de ejecución de operaciones: estrategia → vetos → disparo → resultado → registro."""

import time
from brain.features import extract_features
from config import config as cfg


class OperacionPipeline:
    """Orquesta el ciclo completo de una operación individual.

    Responsabilidades:
        1. Filtros propios de la estrategia (vetos estratégicos)
        2. Vetos genéricos de plataforma (S/R, IA)
        3. Extracción de features para el recolector
        4. Disparo + detección automática de resultado (W/L/E)
        5. Guardado de datos de entrenamiento (recolector)
        6. Actualización del gestor Masaniello
        7. Registro en log
        8. Actualización del histórico de zonas S/R
    """

    def __init__(self, estrategia, vetos, validador_ia, resultado_validator,
                 recolector, escriba, sr_detector, historico_sr):
        self.estrategia = estrategia
        self.vetos = vetos
        self.validador_ia = validador_ia
        self.resultado_validator = resultado_validator
        self.recolector = recolector
        self.escriba = escriba
        self.sr_detector = sr_detector
        self.historico_sr = historico_sr

    def ejecutar(self, senal, stake, ticks, gestor, registro_vuelta):
        """Ejecuta el ciclo completo de una operación.

        Args:
            senal: 'CALL' o 'PUT'
            stake: importe a operar
            ticks: lista de precios recientes
            gestor: instancia de MasanielloNormal (se actualiza in-place)
            registro_vuelta: RegistroVuelta activo

        Returns:
            str ('W', 'L', 'E') si la operación se ejecutó,
            None si fue vetada.
        """
        ts = time.strftime("%H:%M:%S")

        # 1. Filtros propios de la estrategia
        aprobada, motivo = self.estrategia.validar_senal(senal, ticks)
        if not aprobada:
            print(f"\n🚫 VETO [{self.estrategia.nombre}] {motivo}")
            return None

        # 2. Vetos genéricos de plataforma (S/R, IA)
        aprobada, motivo, prob = self.vetos.validar_cascada(senal, ticks)
        if not aprobada:
            print(f"\n🚫 VETO {motivo}")
            return None

        if self.validador_ia.activo:
            print(f"\n✅ IA OK — P(Win)={prob:.1%}")

        # 3. Features para recolector
        feats = extract_features(ticks)

        # 4. Disparo + resultado automático
        registro_vuelta.agregar_operacion(senal, stake, "?")
        res = self.resultado_validator.validar(
            senal,
            stake,
            max_intentos=cfg.RESULTADO_TIMEOUT_SEG,
            espera_minima_seg=cfg.RESULTADO_ESPERA_MINIMA_SEG,
        )
        
        # Reconciliación final con saldo real de Pocket para corregir W/L/E falsos.
        saldo_real = self.resultado_validator.leer_saldo_actual(
            intentos=8,
            pausa=0.2,
            saldo_referencia=gestor.caja_actual,
            stake=stake,
        )

        # 5. Guardar datos de entrenamiento
        res_efectivo = gestor.registrar_resultado(res, float(f"{stake:.2f}"), saldo_real=saldo_real)
        registro_vuelta.operaciones[-1].resultado = res_efectivo

        if res_efectivo in ['W', 'L']:
            self.recolector.guardar_ejemplo(ticks, senal, res_efectivo)
            self.recolector.guardar_features_ejemplo(feats, senal, res_efectivo)

        # 7. Log
        self.escriba.registrar_operativa(
            ts, gestor.num_vuelta, senal, stake, res_efectivo, gestor.caja_actual)

        # 8. Actualizar zonas S/R
        soportes, resistencias = self.sr_detector.detectar_niveles(ticks)
        for s in soportes:
            self.historico_sr.agregar_zona("SOPORTE", s)
        for r in resistencias:
            self.historico_sr.agregar_zona("RESISTENCIA", r)

        return res_efectivo

