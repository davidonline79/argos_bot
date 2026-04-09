import mss
import numpy as np
import cv2
import pytesseract
import json
import os
import pytest

# Silenciar los molestos avisos de QFontDatabase en Linux
os.environ['QT_LOGGING_RULES'] = '*.debug=false;qt.qpa.*=false'

pytestmark = pytest.mark.skipif(
    os.getenv("RUN_INTEGRATION_TESTS") != "1",
    reason="Test de integración visual. Ejecutar con RUN_INTEGRATION_TESTS=1",
)

def test_del_ojo():
    print("🔬 --- INICIANDO TEST DE RAYOS X (OJO ARGOS V2) --- 🔬")
    print("Filtro Activo: Binarización Adaptativa (Otsu)")
    print("Asegúrate de que la ventana del broker está visible de fondo.")
    print("⚠️ Presiona la tecla 'q' en la ventana de la imagen para salir.\n")

    try:
        with open("coords.json", "r") as f:
            coords = json.load(f)
            zp = coords["zona_precio"]
            
            region = {
                "top": zp["top_left"][1],
                "left": zp["top_left"][0],
                "width": zp["bottom_right"][0] - zp["top_left"][0],
                "height": zp["bottom_right"][1] - zp["top_left"][1]
            }
    except Exception as e:
        print(f"❌ Error leyendo coords.json: {e}")
        return

    sct = mss.mss()

    iteraciones = 0
    while iteraciones < 3:
        img = np.array(sct.grab(region))
        gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
        
        # Ampliamos la imagen ANTES de aplicar el filtro para mejor precisión
        resized = cv2.resize(gray, None, fx=4, fy=4, interpolation=cv2.INTER_CUBIC)
        
        # Filtro OTSU: Calcula automáticamente el mejor contraste sin importar el color de fondo
        _, thresh = cv2.threshold(resized, 0, 255, cv2.THRESH_BINARY_INV + cv2.THRESH_OTSU)
        
        config = r'--oem 3 --psm 7 -c tessedit_char_whitelist=0123456789.'
        texto = pytesseract.image_to_string(thresh, config=config).strip()
        
        # Imprimimos normal (sin \r) para que no se borre si hay algún error de sistema
        if texto == "":
            print("👁️ Detectado: [Nada / Fondo]")
        else:
            print(f"✅ Detectado: {texto}")

        cv2.imshow("RAYOS X - Presiona 'q' para salir", thresh)

        if cv2.waitKey(100) & 0xFF == ord('q'):
            break
        iteraciones += 1

    cv2.destroyAllWindows()
    print("\n🛑 Test finalizado.")

if __name__ == "__main__":
    test_del_ojo()