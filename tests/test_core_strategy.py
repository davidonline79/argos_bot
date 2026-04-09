from core.strategy import InertiaStrategy


def test_analizar_retorna_none_si_no_hay_ticks_suficientes():
    s = InertiaStrategy(ticks_necesarios=8)
    assert s.generar_senal([1, 2, 3]) is None


def test_analizar_retorna_none_si_entrada_no_es_lista():
    s = InertiaStrategy()
    assert s.generar_senal((1, 2, 3, 4, 5, 6, 7, 8)) is None


def test_analizar_detecta_call():
    s = InertiaStrategy(ticks_necesarios=8)
    ticks = [1.0, 1.1, 1.2, 1.25, 1.3, 1.35, 1.4, 1.45]
    assert s.generar_senal(ticks) == "CALL"


def test_analizar_detecta_put():
    s = InertiaStrategy(ticks_necesarios=8)
    ticks = [2.0, 1.9, 1.8, 1.75, 1.7, 1.65, 1.6, 1.55]
    assert s.generar_senal(ticks) == "PUT"


def test_analizar_retorna_none_sin_confirmacion():
    s = InertiaStrategy(ticks_necesarios=8)
    ticks = [1.0, 1.1, 1.2, 1.3, 1.4, 1.45, 1.4, 1.45]
    assert s.generar_senal(ticks) is None
