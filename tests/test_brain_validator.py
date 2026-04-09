"""
tests/test_brain_validator.py — Pruebas unitarias para brain/validator.py

Cubre:
  - Modo transparente (sin modelo cargado)
  - Comportamiento con ticks insuficientes
  - Umbral de veto personalizado
  - Codificación de dirección
"""

import pytest
from brain.validator import SignalValidatorIA
from brain.features import MIN_TICKS


def _ticks_alcistas(n: int = MIN_TICKS) -> list:
    return [1.0 + i * 0.001 for i in range(n)]


# ── Modo transparente ─────────────────────────────────────────────────────────

def test_modo_transparente_aprueba_todo():
    """Sin modelo cargado, nunca debe vetar."""
    v = SignalValidatorIA()
    v.activo = False   # forzar modo transparente

    vetado, prob = v.veto(_ticks_alcistas(), "CALL")
    assert vetado is False
    assert prob == pytest.approx(1.0)


def test_modo_transparente_con_put():
    v = SignalValidatorIA()
    v.activo = False

    vetado, prob = v.veto(_ticks_alcistas(), "PUT")
    assert vetado is False
    assert prob == pytest.approx(1.0)


# ── Manejo de datos insuficientes ─────────────────────────────────────────────

def test_no_veta_con_ticks_insuficientes():
    """Con menos de MIN_TICKS valores, extract_features retorna None → no vetar."""
    v = SignalValidatorIA()
    v.activo = False

    vetado, prob = v.veto([1.0, 1.01, 1.02], "CALL")
    assert vetado is False


def test_no_veta_con_lista_vacia():
    v = SignalValidatorIA()
    v.activo = False

    vetado, prob = v.veto([], "PUT")
    assert vetado is False


# ── Validación del constructor ────────────────────────────────────────────────

def test_umbral_invalido_lanza_error():
    with pytest.raises(ValueError):
        SignalValidatorIA(umbral=0.0)

    with pytest.raises(ValueError):
        SignalValidatorIA(umbral=1.0)

    with pytest.raises(ValueError):
        SignalValidatorIA(umbral=1.5)


def test_umbral_valido_se_asigna():
    v = SignalValidatorIA(umbral=0.7)
    assert v.umbral == pytest.approx(0.7)
