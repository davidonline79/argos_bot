"""Estrategia IAPedro: Escucha Telegram y alterna dinámicamente entre estrategias."""

import time
from typing import Optional
from core.estrategia_base import EstrategiaBase
from action.telegram_listener import TelegramStrategyListener


class EstrategiaIAPedro(EstrategiaBase):
    """Estrategia metadinámica que escucha Telegram del usuario.

    Funciona como proxy entre Telegram y 4 estrategias base:
    - ESTRATEGIA 1: REVERSIÓN ALCISTA (CALL en vela GREEN)
    - ESTRATEGIA 2: REVERSIÓN BAJISTA (PUT en vela RED)
    - ESTRATEGIA 3: VOLUMÉTRICA ALCISTA (CALL en vela GREEN)
    - ESTRATEGIA 4: VOLUMÉTRICA BAJISTA (PUT en vela RED)

    Flujo:
    1. Escucha mensaje Telegram: "ESTRATEGIA 1-4"
    2. Carga la estrategia correspondiente
    3. Genera señales usando esa estrategia
    4. Al terminar operación, descarta mensajes viejos
    5. Espera el siguiente mensaje válido

    Descarta automáticamente:
    - Mensajes de más de 5 minutos
    - Mensajes anteriores cuando llega uno nuevo
    """

    def __init__(self, telegram_listener: TelegramStrategyListener = None):
        """
        Args:
            telegram_listener: Instancia de TelegramStrategyListener
                             Si None, se crea en modo "escucha todos"
        """
        super().__init__()
        self.telegram_listener = telegram_listener
        self._estrategia_activa = None
        self._estrategia_nombre = None
        self._timestamp_estrategia = 0
        self._ultimo_par = None
        self._timeout_estrategia_min = 5  # 5 minutos timeout
        self._mensajes_procesados = set()  # Evitar reprocesar

    @property
    def nombre(self) -> str:
        return "IAPedro"

    def generar_senal(self, ticks: list) -> str | None:
        """Genera señal consultando Telegram y delegando a estrategia activa.

        Proceso:
        1. Consulta listener por nuevo mensaje
        2. Valida si es reciente (< 5 min)
        3. Carga estrategia si cambió
        4. Delega generar_senal a esa estrategia
        5. Retorna la señal o None
        """
        # Importar aquí para evitar circular import
        from core.estrategias import cargar_estrategia
        
        # Consultar listener por nuevo mensaje
        if self.telegram_listener and hasattr(self.telegram_listener, 'obtener_ultimo_mensaje'):
            msg_info = self.telegram_listener.obtener_ultimo_mensaje()
            if msg_info:
                estrategia_nombre = msg_info.get('estrategia')
                par = msg_info.get('par')
                timestamp = msg_info.get('timestamp', time.time())

                # Validar que no sea muy viejo (> 5 minutos)
                edad_seg = time.time() - timestamp
                if edad_seg > self._timeout_estrategia_min * 60:
                    print(f"⚠️ IAPedro: Mensaje de Telegram demasiado viejo ({edad_seg:.0f}s). Descartando.")
                    self.telegram_listener.limpiar_ultimo_mensaje()
                    return None

                # Si cambió la estrategia, cargar la nueva
                if estrategia_nombre != self._estrategia_nombre:
                    try:
                        print(f"🔄 IAPedro: Cambiando a estrategia {estrategia_nombre} (par: {par})")
                        self._estrategia_activa = cargar_estrategia(estrategia_nombre)
                        self._estrategia_nombre = estrategia_nombre
                        self._timestamp_estrategia = time.time()
                        self._ultimo_par = par
                    except Exception as e:
                        print(f"❌ IAPedro: Error cargando estrategia {estrategia_nombre}: {e}")
                        self._estrategia_activa = None
                        self._estrategia_nombre = None
                        return None

        # Si no hay estrategia activa, no generar señal
        if self._estrategia_activa is None:
            return None

        # Delegar generar_senal a la estrategia activa
        try:
            senal = self._estrategia_activa.generar_senal(ticks)
            return senal
        except Exception as e:
            print(f"❌ IAPedro: Error en generar_senal: {e}")
            return None

    def validar_senal(self, senal: str, ticks: list) -> tuple[bool, str]:
        """Delega validación a la estrategia activa."""
        if self._estrategia_activa is None:
            return False, "Sin estrategia activa (esperando Telegram)"

        try:
            return self._estrategia_activa.validar_senal(senal, ticks)
        except Exception as e:
            return False, f"Error en validación: {e}"

    def registrar_tick(self, precio: float) -> None:
        """Delega registro de tick a estrategia activa."""
        if self._estrategia_activa and hasattr(self._estrategia_activa, 'registrar_tick'):
            self._estrategia_activa.registrar_tick(precio)

    def registrar_cierre_vela(self, open_: float, high: float, low: float,
                              close: float, color: str) -> None:
        """Delega registro de cierre a estrategia activa."""
        if self._estrategia_activa and hasattr(self._estrategia_activa, 'registrar_cierre_vela'):
            self._estrategia_activa.registrar_cierre_vela(open_, high, low, close, color)

    def limpiar_estado_operacion(self):
        """Limpia el estado tras terminar una operación.

        Descarta:
        - Mensajes viejos de Telegram
        - Estrategia anterior (espera nuevo mensaje)
        """
        if self.telegram_listener and hasattr(self.telegram_listener, 'limpiar_ultimo_mensaje'):
            self.telegram_listener.limpiar_ultimo_mensaje()

        # Resetear estrategia activa para esperar nuevo mensaje
        # Pero mantener la estrategia cargada en memoria para rapidez
        print("🧹 IAPedro: Limpiando estado de operación. Esperando siguiente señal de Telegram...")
