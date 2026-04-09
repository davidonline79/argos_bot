"""Registro de estrategias disponibles y factory de instanciación."""

from core.estrategias.inercia import EstrategiaInercia
from core.estrategia_base import EstrategiaBase  # noqa: F401 (re-exportar para conveniencia)
from core.estrategias.speed import EstrategiaSpeed

# Estrategias numeradas: añade nuevas aquí en orden
_ESTRATEGIAS_NUMERADAS: list[tuple[str, type]] = [
    ("Speed",   EstrategiaSpeed),    # 1
    ("Inercia", EstrategiaInercia),  # 2
]

# Lookup por nombre (case-insensitive) para compatibilidad con config.json
_ESTRATEGIAS: dict[str, type] = {nombre.lower(): cls for nombre, cls in _ESTRATEGIAS_NUMERADAS}


def seleccionar_estrategia() -> str:
    """Muestra un menú numerado y devuelve el nombre de la estrategia elegida."""
    print("\n═" * 40)
    print("   SELECCIONA ESTRATEGIA")
    print("═" * 40)
    for i, (nombre, cls) in enumerate(_ESTRATEGIAS_NUMERADAS, start=1):
        desc = getattr(cls, '__doc__', '').split('\n')[0].strip() or ''
        print(f"  [{i}] {nombre}  —  {desc[:60]}")
    print("═" * 40)

    while True:
        try:
            entrada = input("Número de estrategia: ").strip()
            idx = int(entrada) - 1
            if 0 <= idx < len(_ESTRATEGIAS_NUMERADAS):
                nombre_elegido = _ESTRATEGIAS_NUMERADAS[idx][0]
                print(f"\n✅ Estrategia seleccionada: [{idx + 1}] {nombre_elegido}\n")
                return nombre_elegido.lower()
        except (ValueError, KeyboardInterrupt):
            pass
        print(f"  ⚠️ Elige un número entre 1 y {len(_ESTRATEGIAS_NUMERADAS)}")


def cargar_estrategia(nombre: str = "speed", **kwargs) -> EstrategiaBase:
    """Instancia la estrategia por nombre."""
    cls = _ESTRATEGIAS.get(nombre.lower())
    if not cls:
        disponibles = [n for n, _ in _ESTRATEGIAS_NUMERADAS]
        raise ValueError(
            f"Estrategia desconocida: '{nombre}'. Disponibles: {disponibles}"
        )
    return cls(**kwargs)


def estrategias_disponibles() -> list[str]:
    """Devuelve los nombres de las estrategias registradas."""
    return [nombre for nombre, _ in _ESTRATEGIAS_NUMERADAS]
