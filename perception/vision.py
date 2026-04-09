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

    def obtener_saldo_pantalla(self):
        """Lee el saldo actual de la plataforma usando OCR.
        
        Requiere que ZONA_SALDO esté calibrada en config.json.
        Usa: python tools/calibrar_zona_saldo.py
        """
        import re
        try:
            if not hasattr(cfg, 'ZONA_SALDO') or not cfg.ZONA_SALDO:
                print("⚠️ ZONA_SALDO no calibrada. Ejecuta: python tools/calibrar_zona_saldo.py")
                return None

            zona = cfg.ZONA_SALDO
            img = np.array(self.sct.grab(zona))
            gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)

            # CLAHE para mejorar contraste en texto claro/oscuro
            clahe = cv2.createCLAHE(clipLimit=2.0, tileGridSize=(8, 8))
            enhanced = clahe.apply(gray)

            # Escalar x3 para mejor precisión OCR
            resized = cv2.resize(enhanced, None, fx=3, fy=3, interpolation=cv2.INTER_CUBIC)

            # Probar ambas polaridades (texto oscuro y texto claro/blanco)
            for modo in [cv2.THRESH_BINARY + cv2.THRESH_OTSU,
                         cv2.THRESH_BINARY_INV + cv2.THRESH_OTSU]:
                _, thresh = cv2.threshold(resized, 0, 255, modo)
                lectura = pytesseract.image_to_string(thresh, config='--oem 3 --psm 7')
                lectura_norm = lectura.replace(',', '.')
                numeros = re.findall(r'\d+\.\d+|\d+', lectura_norm)
                if numeros:
                    saldo = float(max(numeros, key=lambda x: float(x)))
                    return saldo

            return None
        except Exception as e:
            print(f"⚠️ No se pudo leer saldo: {e}")
            return None