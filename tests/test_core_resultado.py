import pytest

from core.resultado import ResultadoValidator


class FakeOjo:
    def __init__(self, lecturas):
        self._lecturas = iter(lecturas)

    def obtener_saldo_pantalla(self):
        return next(self._lecturas, None)


class FakeMano:
    def ganar_foco_estocastico(self):
        return None

    def ejecutar_disparo(self, senal):
        self.senal = senal


def test_leer_saldo_actual_filtra_lectura_implausible(monkeypatch):
    import core.resultado as resultado_mod

    monkeypatch.setattr(resultado_mod.time, "sleep", lambda _: None)

    validator = ResultadoValidator(
        FakeOjo([7.0, 7.0, 271.02, 271.02]),
        FakeMano(),
    )

    saldo = validator.leer_saldo_actual(
        intentos=4,
        pausa=0,
        saldo_referencia=272.02,
        stake=1,
    )

    assert saldo == pytest.approx(271.02)


def test_validar_ignora_saldo_implausible_y_confirma_perdida(monkeypatch):
    import core.resultado as resultado_mod

    monkeypatch.setattr(resultado_mod.time, "sleep", lambda _: None)

    validator = ResultadoValidator(
        FakeOjo([
            272.02, 272.02,
            7.0, 7.0, 271.02, 271.02,
            271.02, 271.02,
        ]),
        FakeMano(),
    )

    resultado = validator.validar("CALL", 1, max_intentos=2, espera_minima_seg=0)

    assert resultado == "L"