import mss
import numpy as np
import cv2
import pytesseract
from config import config as cfg

class AssetVerifier:
    def __init__(self):
        self.sct = mss.mss()
        try:
            width = cfg.ZONA_PAR_BR[0] - cfg.ZONA_PAR_TL[0]
            height = cfg.ZONA_PAR_BR[1] - cfg.ZONA_PAR_TL[1]
            if width <= 0 or height <= 0:
                raise ValueError("ZONA_PAR inválida: ancho/alto no positivos")

            self.region = {
                "top": cfg.ZONA_PAR_TL[1],
                "left": cfg.ZONA_PAR_TL[0],
                "width": width,
                "height": height
            }
        except (IndexError, KeyError, TypeError, ValueError) as e:
            print(f"❌ Error en coordenadas ZONA_PAR: {e}")
            self.region = None

    def obtener_par_pantalla(self):
        """Detecta qué par hay en pantalla y devuelve el ID limpio."""
        if not self.region: return None
        try:
            img = np.array(self.sct.grab(self.region))
            gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
            resized = cv2.resize(gray, None, fx=3, fy=3, interpolation=cv2.INTER_CUBIC)
            _, thresh = cv2.threshold(resized, 0, 255, cv2.THRESH_BINARY_INV + cv2.THRESH_OTSU)
            
            lectura = pytesseract.image_to_string(thresh, config='--oem 3 --psm 7').upper()
            # Limpiamos ruido del OCR (como el símbolo ~ o espacios)
            limpio = lectura.replace('/', '').replace(' ', '').replace('~', '').strip()
            
            if len(limpio) >= 6:
                return f"{limpio[:6]}_otc"
            return None
        except Exception as e:
            print(f"⚠️ OCR no disponible: {e}")
            return None

    def confirmar_par_actual(self):
        """Comprueba si el par en pantalla coincide con el configurado."""
        detectado = self.obtener_par_pantalla()
        if not detectado: return False
        return cfg.ACTIVO_ID.upper() in detectado