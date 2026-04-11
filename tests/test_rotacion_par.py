#!/usr/bin/env python3

from types import SimpleNamespace

from app.argos_bunker import ArgosBunker
from config import config as cfg


def test_rotar_par_elige_no_usado_otc_pago_92(monkeypatch):
    """Debe elegir el siguiente par OTC con pago >=92 que no esté usado."""
    pares_capturados = [
        {"indice": 0, "nombre": "AUD/CAD OTC", "es_otc": True, "pago": 92.0},
        {"indice": 1, "nombre": "AUD/CHF OTC", "es_otc": True, "pago": 92.0},
        {"indice": 2, "nombre": "EUR/CAD", "es_otc": False, "pago": 92.0},
        {"indice": 3, "nombre": "EUR/GBP OTC", "es_otc": True, "pago": 90.0},
    ]

    clicked = []
    payout_updates = []
    reset_calls = []

    mano = SimpleNamespace(
        capturar_pares_lista=lambda _ojo_visual: pares_capturados,
        click_en_par=lambda par_info: clicked.append(par_info),
    )
    engine = SimpleNamespace(sincronizar_par=lambda: True)
    gestor = SimpleNamespace(actualizar_payout=lambda payout: payout_updates.append(payout))

    def _reset_control_par(_par_id=None):
        reset_calls.append(_par_id)
        dummy._perdidas_rot = 0

    dummy = SimpleNamespace(
        mano=mano,
        ojo_visual=object(),
        engine=engine,
        gestor=gestor,
        _pares_usados={"AUD/CAD OTC"},
        _perdidas_rot=2,
        estado_operativo="",
        _reset_control_par=_reset_control_par,
    )

    monkeypatch.setattr(cfg, "ACTIVO_ID", "AUDCAD_otc")
    monkeypatch.setattr("app.argos_bunker.time.sleep", lambda _n: None)

    ArgosBunker._rotar_par(dummy)

    assert clicked, "Debe hacer click en un par"
    assert clicked[0]["nombre"] == "AUD/CHF OTC"
    assert "AUD/CHF OTC" in dummy._pares_usados
    assert payout_updates == [92.0]
    assert dummy._perdidas_rot == 0
    assert reset_calls, "Debe resetear control del par tras cambiar"


def test_rotar_par_inercia_elige_aleatorio_filtrado(monkeypatch):
    """En estrategia 2 (Inercia) debe elegir aleatoriamente entre disponibles."""
    pares_capturados = [
        {"indice": 0, "nombre": "AUD/CAD OTC", "es_otc": True, "pago": 92.0},
        {"indice": 1, "nombre": "AUD/CHF OTC", "es_otc": True, "pago": 92.0},
        {"indice": 2, "nombre": "EUR/CAD", "es_otc": False, "pago": 92.0},
        {"indice": 3, "nombre": "EUR/GBP OTC", "es_otc": True, "pago": 90.0},
    ]

    clicked = []

    mano = SimpleNamespace(
        capturar_pares_lista=lambda _ojo_visual: pares_capturados,
        click_en_par=lambda par_info: clicked.append(par_info),
    )
    engine = SimpleNamespace(sincronizar_par=lambda: True)
    gestor = SimpleNamespace(actualizar_payout=lambda _payout: None)

    dummy = SimpleNamespace(
        mano=mano,
        ojo_visual=object(),
        engine=engine,
        gestor=gestor,
        estrategia=SimpleNamespace(nombre='inercia'),
        _pares_usados=set(),
        _perdidas_rot=0,
        estado_operativo="",
        _reset_control_par=lambda _par_id=None: None,
    )

    monkeypatch.setattr(cfg, "ACTIVO_ID", "AUDCAD_otc")
    monkeypatch.setattr("app.argos_bunker.time.sleep", lambda _n: None)
    monkeypatch.setattr("app.argos_bunker.random.choice", lambda seq: seq[-1])

    ArgosBunker._rotar_par(dummy)

    assert clicked, "Debe hacer click en un par"
    # El filtrado deja disponibles [AUD/CAD OTC, AUD/CHF OTC]; random.choice mockeado toma el último.
    assert clicked[0]["nombre"] == "AUD/CHF OTC"
