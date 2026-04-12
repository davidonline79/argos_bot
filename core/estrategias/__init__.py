"""Registro de estrategias disponibles y factory de instanciación."""

from core.estrategias.inercia import EstrategiaInercia
from core.estrategias.inercia_rsi import EstrategiaInerciRSI
from core.estrategias.reversion_alcista import EstrategiaReversionAlcista
from core.estrategias.reversion_bajista import EstrategiaReversionBajista
from core.estrategias.volumetrica_alcista import EstrategiaVolumetricaAlcista
from core.estrategias.volumetrica_bajista import EstrategiaVolumetricaBajista
from core.estrategias.ia_pedro import EstrategiaIAPedro
from core.estrategias.vortex import VortexStrategy
from core.estrategia_base import EstrategiaBase  # noqa: F401 (re-exportar para conveniencia)

# Estrategias numeradas: añade nuevas aquí en orden
_ESTRATEGIAS_NUMERADAS: list[tuple[str, type]] = [
    ("Inercia",    EstrategiaInercia),      # 1
    ("InerciRSI",  EstrategiaInerciRSI),    # 2
    ("IAPedro",    EstrategiaIAPedro),      # 3
    ("Vortex",     VortexStrategy),         # 4
]

# Lookup por nombre (case-insensitive) para compatibilidad con config.json
_ESTRATEGIAS: dict[str, type] = {nombre.lower(): cls for nombre, cls in _ESTRATEGIAS_NUMERADAS}

# Agregar estrategias no-menú (disponibles solo para cargar_estrategia, no en seleccionar_estrategia)
_ESTRATEGIAS.update({
    "reversion_alcista": EstrategiaReversionAlcista,
    "reversion_bajista": EstrategiaReversionBajista,
    "volumetrica_alcista": EstrategiaVolumetricaAlcista,
    "volumetrica_bajista": EstrategiaVolumetricaBajista,
    "vortexstrategy": VortexStrategy,
})


def seleccionar_estrategia() -> str:
    """Muestra un menú numerado y devuelve el nombre de la estrategia elegida."""
    print("\nSELECCIONA ESTRATEGIA")
    print("  [0] Cerrar aplicación")
    for i, (nombre, cls) in enumerate(_ESTRATEGIAS_NUMERADAS, start=1):
        desc = getattr(cls, '__doc__', '').split('\n')[0].strip() or ''
        print(f"  [{i}] {nombre}  —  {desc[:60]}")

    while True:
        try:
            entrada = input("Número de estrategia: ").strip()
            if entrada == "0":
                print("\n👋 Cerrando aplicación por solicitud del usuario.")
                raise SystemExit(0)
            idx = int(entrada) - 1
            if 0 <= idx < len(_ESTRATEGIAS_NUMERADAS):
                nombre_elegido = _ESTRATEGIAS_NUMERADAS[idx][0]
                print(f"\n✅ Estrategia seleccionada: [{idx + 1}] {nombre_elegido}\n")
                return nombre_elegido.lower()
        except (ValueError, KeyboardInterrupt):
            pass
        print(f"  ⚠️ Elige un número entre 1 y {len(_ESTRATEGIAS_NUMERADAS)}")


def cargar_estrategia(nombre: str = "inercia", **kwargs) -> EstrategiaBase:
    """Instancia la estrategia por nombre (menú o dinámico).
    
    Puede cargar:
    - Estrategias del menú principal: inercia, inercirsi, iapedro, vortex
    - Estrategias dinámicas para IAPedro: reversion_alcista, reversion_bajista, volumetrica_alcista, volumetrica_bajista
    """
    cls = _ESTRATEGIAS.get(nombre.lower())
    if not cls:
        disponibles = list(_ESTRATEGIAS.keys())
        raise ValueError(
            f"Estrategia desconocida: '{nombre}'. Disponibles: {disponibles}"
        )
    return cls(**kwargs)


def estrategias_disponibles() -> list[str]:
    """Devuelve los nombres de las estrategias registradas."""
    return [nombre for nombre, _ in _ESTRATEGIAS_NUMERADAS]
