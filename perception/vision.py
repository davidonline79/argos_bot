import mss
import numpy as np
import cv2
import pytesseract
import json
import os

# Silenciar los avisos de QT en Linux
os.environ['QT_LOGGING_RULES'] = '*.debug=false;qt.qpa.*=false'

class PriceEye:
    def __init__(self, coords_path="coords.json"):
        self.coords_path = coords_path
        self.sct = mss.mss()
        self.region = self._cargar_region()

    def _cargar_region(self):
        try:
            with open(self.coords_path, 'r') as f:
                coords = json.load(f)
                zp = coords["zona_precio"]
                return {
                    "top": zp["top_left"][1],
                    "left": zp["top_left"][0],
                    "width": zp["bottom_right"][0] - zp["top_left"][0],
                    "height": zp["bottom_right"][1] - zp["top_left"][1]
                }
        except Exception as e:
            print(f"❌ Error en el Ojo: No se pudo cargar coords.json. {e}")
            return None

    def get_price(self):
        if not self.region:
            return None

        try:
            # 1. Captura
            img = np.array(self.sct.grab(self.region))
            gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
            
            # 2. Zoom x4 para máxima precisión del OCR
            resized = cv2.resize(gray, None, fx=4, fy=4, interpolation=cv2.INTER_CUBIC)
            
            # 3. Filtro Adaptativo (Otsu) - ¡El que acabamos de comprobar que funciona!
            _, thresh = cv2.threshold(resized, 0, 255, cv2.THRESH_BINARY_INV + cv2.THRESH_OTSU)
            
            # 4. Lectura
            config = r'--oem 3 --psm 7 -c tessedit_char_whitelist=0123456789.'
            texto = pytesseract.image_to_string(thresh, config=config).strip()
            
            if texto:
                return float(texto)
            return None
            
        except ValueError:
            # Si lee basura o caracteres incompletos a mitad de un tick
            return None
        except Exception as e:
            return None