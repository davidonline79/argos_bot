import cv2
import numpy as np
import mss
import pytesseract
import pytest
import os
from config import config as cfg # Esto ahora sí funcionará desde la raíz

pytestmark = pytest.mark.skipif(
    os.getenv("RUN_INTEGRATION_TESTS") != "1",
    reason="Test de integración visual. Ejecutar con RUN_INTEGRATION_TESTS=1",
)

def test_de_lectura():
    print("👀 INICIANDO TEST DE VISIÓN...")
    sct = mss.mss()
    
    # Usamos las coordenadas de tu config.py
    region = {
        "top": cfg.ZONA_PAR_TL[1],
        "left": cfg.ZONA_PAR_TL[0],
        "width": cfg.ZONA_PAR_BR[0] - cfg.ZONA_PAR_TL[0],
        "height": cfg.ZONA_PAR_BR[1] - cfg.ZONA_PAR_TL[1]
    }

    try:
        # Captura y procesamiento idéntico al del búnker
        img = np.array(sct.grab(region))
        img_bgr = cv2.cvtColor(img, cv2.COLOR_BGRA2BGR)
        gray = cv2.cvtColor(img_bgr, cv2.COLOR_BGR2GRAY)
        resized = cv2.resize(gray, None, fx=3, fy=3, interpolation=cv2.INTER_CUBIC)
        _, thresh = cv2.threshold(resized, 0, 255, cv2.THRESH_BINARY_INV + cv2.THRESH_OTSU)
        
        # Lectura OCR
        lectura = pytesseract.image_to_string(thresh, config='--oem 3 --psm 7').upper()
        limpio = "".join(filter(str.isalpha, lectura)) # Solo letras

        print("-" * 30)
        print(f"📍 Coordenadas: {cfg.ZONA_PAR_TL} -> {cfg.ZONA_PAR_BR}")
        print(f"📸 Lectura OCR: '{lectura.strip()}'")
        print(f"✨ Texto Limpio: '{limpio}'")
        print(f"🎯 Objetivo: '{cfg.ACTIVO_ID}'")
        print("-" * 30)

        # Guardar imagen para que tú la veas
        cv2.imwrite("test_vision_resultado.png", thresh)
        print("📁 Se ha guardado 'test_vision_resultado.png'.")
        print("💡 Ábrela: si las letras se ven borrosas o cortadas, el OCR fallará.")

    except Exception as e:
        pytest.fail(f"Error en test de lectura OCR: {e}")

if __name__ == "__main__":
    test_de_lectura()