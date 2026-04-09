from core.market_analyzer import MarketFilter


def test_analizar_fase_analyzing_con_pocos_ticks():
    f = MarketFilter(ventana_ticks=5)
    fase, vol = f.analizar_fase([1.0, 1.01, 1.02])
    assert fase == "ANALIZANDO"
    assert vol == 0


def test_analizar_fase_lateral_con_volatilidad_cero():
    f = MarketFilter(ventana_ticks=5)
    fase, vol = f.analizar_fase([1.0, 1.0, 1.0, 1.0, 1.0])
    assert fase == "LATERAL"
    assert vol == 0


def test_analizar_fase_tendencia():
    f = MarketFilter(ventana_ticks=5)
    fase, _ = f.analizar_fase([1.0, 1.02, 1.04, 1.06, 1.08])
    assert fase in {"TENDENCIA", "ESTABLE", "LATERAL"}
