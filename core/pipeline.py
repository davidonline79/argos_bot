"""Pipeline de ejecución de operaciones: estrategia → vetos → disparo → resultado → registro."""

import time
from brain.features import extract_features
from config import config as cfg
from core.grabador_operacion import GrabadorOperacion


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
        # Grabador de operaciones (opcional)
        self.grabador = GrabadorOperacion(carpeta_salida=cfg.CARPETA_VIDEOS) if cfg.GRABAR_OPERACIONES else None
        # Último motivo de veto (None si la última operación se ejecutó o no hubo operación)
        self.ultimo_motivo_veto: str | None = None

    def ejecutar(self, senal, stake, ticks, gestor, registro_vuelta,
                 espera_minima_seg_override: float | None = None,
                 max_intentos_seg_override: float | None = None,
                 duracion_operacion_seg_override: float | None = None):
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
            print(f"\n\U0001f6ab VETO [{self.estrategia.nombre}] {motivo}")
            self.ultimo_motivo_veto = motivo
            return None

        # 2. Vetos genéricos de plataforma (S/R, IA)
        aprobada, motivo, prob = self.vetos.validar_cascada(senal, ticks)
        if not aprobada:
            print(f"\n\U0001f6ab VETO {motivo}")
            self.ultimo_motivo_veto = motivo
            return None

        self.ultimo_motivo_veto = None  # operación aprobada

        if self.validador_ia.activo:
            print(f"\n✅ IA OK — P(Win)={prob:.1%}")

        # 3. Features para recolector
        feats = extract_features(ticks)

        # 4. Disparo + resultado automático
        registro_vuelta.agregar_operacion(senal, stake, "?")

        def _iniciar_grabacion_post_disparo():
            if not self.grabador:
                return
            self.grabador.iniciar(
                par=cfg.ACTIVO_ID,
                senal=senal,
                stake=stake,
                adelanto_seg=0.0,
            )

        res = self.resultado_validator.validar(
            senal,
            stake,
            max_intentos=(
                max_intentos_seg_override
                if max_intentos_seg_override is not None
                else cfg.RESULTADO_TIMEOUT_SEG
            ),
            espera_minima_seg=(
                espera_minima_seg_override
                if espera_minima_seg_override is not None
                else cfg.RESULTADO_ESPERA_MINIMA_SEG
            ),
            on_disparo=_iniciar_grabacion_post_disparo,
        )
        
        # Reconciliación final con saldo real de Pocket para corregir W/L/E falsos.
        saldo_real = self.resultado_validator.leer_saldo_actual(
            intentos=8,
            pausa=0.2,
            saldo_referencia=gestor.caja_actual,
            stake=stake,
        )

        # Detener grabación con duración total objetivo = operación + 5s.
        if self.grabador:
            duracion_total_objetivo = None
            if duracion_operacion_seg_override is not None:
                duracion_total_objetivo = max(1.0, float(duracion_operacion_seg_override) + 5.0)

            self.grabador.detener(
                resultado=res,
                retraso_post_seg=cfg.GRABAR_RETRASO_SEG,
                duracion_total_objetivo_seg=duracion_total_objetivo,
            )

        # 6. Guardar datos de entrenamiento
        res_efectivo = gestor.registrar_resultado(res, float(f"{stake:.2f}"), saldo_real=saldo_real)
        registro_vuelta.operaciones[-1].resultado = res_efectivo

        if res_efectivo in ['W', 'L']:
            self.recolector.guardar_ejemplo(ticks, senal, res_efectivo)
            self.recolector.guardar_features_ejemplo(feats, senal, res_efectivo)

        # 8. Log
        self.escriba.registrar_operativa(
            ts, gestor.num_vuelta, senal, stake, res_efectivo, gestor.caja_actual)

        # 9. Actualizar zonas S/R
        soportes, resistencias = self.sr_detector.detectar_niveles(ticks)
        for s in soportes:
            self.historico_sr.agregar_zona("SOPORTE", s)
        for r in resistencias:
            self.historico_sr.agregar_zona("RESISTENCIA", r)

        return res_efectivo

