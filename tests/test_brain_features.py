"""
tests/test_brain_features.py — Pruebas unitarias para brain/features.py

Cubre:
  - Validación de inputs (None para datos inválidos)
  - Longitud y tipos del vector de salida
  - Coherencia matemática de features individuales
"""

import pytest
from brain.features import extract_features, NOMBRES_FEATURES, MIN_TICKS


# ── Validación de entradas ─────────────────────────────────────────────────────

def test_retorna_none_con_pocos_ticks():
    assert extract_features([1.0] * (MIN_TICKS - 1)) is None


def test_retorna_none_con_lista_vacia():
    assert extract_features([]) is None


def test_retorna_none_si_no_es_lista():
    assert extract_features(tuple(range(MIN_TICKS))) is None
    assert extract_features(None) is None


# ── Validación del vector de salida ───────────────────────────────────────────

def test_retorna_exactamente_20_features():
    ticks = [1.0 + i * 0.001 for i in range(MIN_TICKS)]
    feats = extract_features(ticks)
    assert feats is not None
    assert len(feats) == 20


def test_todos_los_valores_son_float():
    ticks = [1.0 + i * 0.001 for i in range(MIN_TICKS)]
    feats = extract_features(ticks)
    assert all(isinstance(v, float) for v in feats)


def test_nombres_features_tiene_20_entradas():
    assert len(NOMBRES_FEATURES) == 20


def test_nombres_features_todos_string_no_vacios():
    assert all(isinstance(n, str) and n for n in NOMBRES_FEATURES)


# ── Coherencia matemática ─────────────────────────────────────────────────────

def test_volatilidad_es_cero_con_ticks_constantes():
    ticks = [1.5000] * MIN_TICKS
    feats = extract_features(ticks)
    assert feats is not None

    # vola_5 → índice 5, vola_10 → 6, vola_20 → 7
    assert feats[5] == pytest.approx(0.0)
    assert feats[6] == pytest.approx(0.0)
    assert feats[7] == pytest.approx(0.0)


def test_momentum_positivo_en_tendencia_alcista():
    """Tendencia alcista sostenida debe producir mom_3 > 0."""
    ticks = [1.0 + i * 0.01 for i in range(MIN_TICKS)]
    feats = extract_features(ticks)
    assert feats is not None
    # mom_3 → índice 14: acel(5)+vola(4)+tendencia(5) = 14
    mom_3_idx = 14
    assert feats[mom_3_idx] > 0.0


def test_momentum_negativo_en_tendencia_bajista():
    """Tendencia bajista sostenida debe producir mom_3 < 0."""
    ticks = [2.0 - i * 0.01 for i in range(MIN_TICKS)]
    feats = extract_features(ticks)
    assert feats is not None
    mom_3_idx = 14
    assert feats[mom_3_idx] < 0.0


def test_pct_alcistas_es_uno_en_tendencia_alcista_pura():
    """Todos los ticks suben → pct_alcistas debe ser 1.0."""
    ticks = [1.0 + i * 0.001 for i in range(MIN_TICKS)]
    feats = extract_features(ticks)
    # pct_alcistas → índice 19
    assert feats[19] == pytest.approx(1.0)


def test_ratio_vola_mayor_uno_cuando_volatilidad_crece():
    """Si la micro-volatilidad reciente supera la macro, ratio > 1."""
    # Primeros 20 ticks estables, últimos 10 con alta volatilidad
    estables   = [1.0] * 20
    volatiles  = [1.0 + (i % 2) * 0.05 for i in range(10)]
    ticks = estables + volatiles
    feats = extract_features(ticks)
    assert feats is not None
    # ratio_vola → índice 8
    assert feats[8] > 1.0


def test_acepta_ticks_mas_largos_que_min():
    """Con más de MIN_TICKS elementos, debe calcular features correctamente."""
    ticks = [1.0 + i * 0.001 for i in range(120)]
    feats = extract_features(ticks)
    assert feats is not None
    assert len(feats) == 20
