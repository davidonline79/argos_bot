"""Test para el módulo TecladoNumerico."""

import pytest
from action.teclado_numerico import TecladoNumerico


def test_teclado_numerico_inicializacion():
    """Verifica que TecladoNumerico se inicializa correctamente."""
    teclado = TecladoNumerico()
    assert teclado is not None
    assert teclado.config is not None


def test_teclado_mostrar_status(capsys):
    """Verifica que puede mostrar status sin errores."""
    teclado = TecladoNumerico()
    teclado.mostrar_status()
    
    captured = capsys.readouterr()
    assert "ESTADO DE CONFIGURACIÓN" in captured.out


def test_teclado_validar_saldo_formato():
    """Verifica que los formatos de saldo se convierten correctamente."""
    teclado = TecladoNumerico()
    
    # Simular conversion de saldo a string
    saldos = [1000.5, "2000.99", 3000, 50.1]
    
    for saldo in saldos:
        saldo_str = str(float(saldo))
        assert saldo_str is not None
        assert len(saldo_str) > 0


def test_teclado_config_structure():
    """Verifica que la configuración tiene la estructura esperada."""
    teclado = TecladoNumerico()
    
    assert 'botones' in teclado.config
    assert 'verificacion_ocr' in teclado.config
    
    # Verificar que tiene los botones necesarios
    botones_requeridos = ['0', '1', '2', '3', '4', '5', '6', '7', '8', '9', 
                         'punto', 'borrar', 'aceptar']
    for boton in botones_requeridos:
        assert boton in teclado.config['botones']


def test_teclado_coords_validas():
    """Verifica que las coordenadas tienen la estructura correcta."""
    teclado = TecladoNumerico()
    
    for nombre, coords in teclado.config['botones'].items():
        if coords and any(coords.values()):  # Si está configurado
            assert 'top' in coords
            assert 'left' in coords
            assert 'width' in coords
            assert 'height' in coords


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
