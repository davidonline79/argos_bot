import importlib.util
from pathlib import Path


def _cargar_vortex_strategy():
    raiz = Path(__file__).resolve().parents[1]
    path_modulo = raiz / "core" / "estrategias" / "vortex.py"
    spec = importlib.util.spec_from_file_location("vortex_module", path_modulo)
    modulo = importlib.util.module_from_spec(spec)
    assert spec is not None and spec.loader is not None
    spec.loader.exec_module(modulo)
    return modulo.VortexStrategy


VortexStrategy = _cargar_vortex_strategy()


def test_wait_en_mercado_plano_por_umbral_minimo_5s():
    v = VortexStrategy(min_move_5s=0.00020, enable_humanization=False)
    salida = None
    for p in [1.00000 + i * 0.00001 for i in range(12)]:
        salida = v.update(p)
    assert salida is not None
    assert salida["action"] == "WAIT"


def test_call_requiere_ruptura_confirmada_dos_ticks():
    v = VortexStrategy(min_move_5s=0.00001, enable_humanization=False)

    precios = [
        1.00000,
        1.00002,
        1.00004,
        1.00006,
        1.00008,
        1.00010,
        1.00011,
        1.00012,
    ]

    acciones = [v.update(p)["action"] for p in precios]
    assert "CALL" in acciones


def test_put_requiere_ruptura_confirmada_dos_ticks():
    v = VortexStrategy(min_move_5s=0.00001, enable_humanization=False)

    precios = [
        1.00020,
        1.00018,
        1.00016,
        1.00014,
        1.00012,
        1.00010,
        1.00009,
        1.00008,
    ]

    acciones = [v.update(p)["action"] for p in precios]
    assert "PUT" in acciones


def test_bloquea_entrada_por_fatiga_impulso():
    v = VortexStrategy(min_move_5s=0.00001, enable_humanization=False)

    salida = None
    precios = [1.00000 + i * 0.00003 for i in range(20)]
    for p in precios:
        salida = v.update(p)

    assert salida is not None
    assert v._impulse_run_ticks > v.FATIGA_MAX_TICKS
    assert salida["action"] == "WAIT"


def test_spike_otc_descarta_tick():
    v = VortexStrategy(min_move_5s=0.00001, enable_humanization=False)

    base = [1.00000, 1.00001, 1.00002, 1.00003, 1.00004, 1.00005, 1.00006]
    for p in base:
        v.update(p)

    salida = v.update(1.00500)
    assert salida["action"] == "WAIT"
