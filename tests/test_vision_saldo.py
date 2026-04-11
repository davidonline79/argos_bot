from perception.vision import AssetVerifier


def test_normalizar_candidato_saldo_con_decimal():
    assert AssetVerifier._normalizar_candidato_saldo("272.02") == 272.02


def test_normalizar_candidato_saldo_sin_decimal_infiere_centavos():
    assert AssetVerifier._normalizar_candidato_saldo("27202") == 272.02


def test_seleccionar_mejor_candidato_prioriza_importe_completo():
    lecturas = [
        "7",
        "272.02",
        "Saldo 27202",
        "$272.02",
    ]

    valor = AssetVerifier._seleccionar_mejor_candidato_saldo(lecturas)

    assert valor == 272.02


def test_extraer_candidatos_saldo_descarta_texto_vacio():
    assert AssetVerifier._extraer_candidatos_saldo_desde_texto("") == []