import pytest

from core.masaniello_demo import MasanielloNormal


def test_constructor_valida_caja_y_payout():
    with pytest.raises(ValueError):
        MasanielloNormal(caja_inicial=0, payout=92)

    with pytest.raises(ValueError):
        MasanielloNormal(caja_inicial=100, payout=0)


def test_calcular_stake_devuelve_float_positivo():
    m = MasanielloNormal(caja_inicial=100, payout=92)
    stake = m.calcular_stake()
    assert isinstance(stake, float)
    assert stake >= 1.0


def test_vuelta_exitosa_y_fallida_por_estado():
    m = MasanielloNormal(caja_inicial=100, payout=92)
    m.historial = ["W", "W", "W", "W"]
    assert m.calcular_stake() == "VUELTA_EXITOSA"

    m.historial = ["L"] * 9
    assert m.calcular_stake() == "VUELTA_FALLIDA"


def test_stop_loss_vuelta():
    m = MasanielloNormal(caja_inicial=100, payout=92)
    m.perdida_acumulada = m.limite_perdida_vuelta
    assert m.calcular_stake() == "VUELTA_ABORTADA_POR_RIESGO"


def test_registrar_resultado_modifica_saldo():
    m = MasanielloNormal(caja_inicial=100, payout=92)

    m.registrar_resultado("W", 10)
    assert m.caja_actual == pytest.approx(109.2)

    m.registrar_resultado("L", 5)
    assert m.caja_actual == pytest.approx(104.2)
    assert m.perdida_acumulada == pytest.approx(5.0)


def test_stake_se_recalcula_tras_perdida():
    m = MasanielloNormal(caja_inicial=100, payout=92)

    stake_1 = m.calcular_stake()
    m.registrar_resultado("L", stake_1)
    stake_2 = m.calcular_stake()

    assert stake_2 != pytest.approx(stake_1)


def test_stake_se_recalcula_despues_de_ganada():
    m = MasanielloNormal(caja_inicial=100, payout=92)

    stake_1 = m.calcular_stake()
    m.registrar_resultado("W", stake_1)
    stake_2 = m.calcular_stake()

    assert stake_2 != pytest.approx(stake_1)


def test_stake_se_mantiene_tras_empate():
    m = MasanielloNormal(caja_inicial=100, payout=92)

    stake_1 = m.calcular_stake()
    m.registrar_resultado("E", stake_1)
    stake_2 = m.calcular_stake()

    assert stake_2 == pytest.approx(stake_1)


def test_registrar_resultado_descarta_saldo_real_implausible():
    m = MasanielloNormal(caja_inicial=272.02, payout=92)

    resultado = m.registrar_resultado("L", 1, saldo_real=7.0)

    assert resultado == "L"
    assert m.caja_actual == pytest.approx(271.02)
    assert m.historial[-1] == "L"
