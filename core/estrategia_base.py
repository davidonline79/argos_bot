"""Contrato base para todas las estrategias de trading."""

from abc import ABC, abstractmethod


class EstrategiaBase(ABC):
    """Interfaz que deben implementar todas las estrategias.

    Separación de responsabilidades:
        - generar_senal(): decide CUÁNDO entrar (análisis técnico propio)
        - validar_senal(): filtros propios de la estrategia (vetos estratégicos)

    La operativa de plataforma (stake, disparo, lectura de resultado)
    es completamente independiente y no forma parte de la estrategia.
    """

    @abstractmethod
    def generar_senal(self, ticks: list) -> str | None:
        """Analiza los ticks y devuelve 'CALL', 'PUT' o None."""
        ...

    def validar_senal(self, senal: str, ticks: list) -> tuple[bool, str]:
        """Filtros propios de la estrategia. Devuelve (aprobada, motivo).

        Por defecto aprueba todo. Sobreescribir para añadir vetos estratégicos.
        """
        return True, "OK"

    def registrar_tick(self, precio: float) -> None:
        """Hook llamado por el engine en cada tick nuevo.

        Por defecto no hace nada. Sobreescribir en estrategias que necesiten
        acumular historia propia (e.g., cierres de vela para RSI).
        """

    def registrar_cierre_vela(self, open_: float, high: float, low: float,
                              close: float, color: str) -> None:
        """Hook llamado al cerrar una vela (M1 por defecto).

        color ∈ {'GREEN', 'RED', 'NEUTRAL'}.
        """

    @property
    def nombre(self) -> str:
        return self.__class__.__name__
