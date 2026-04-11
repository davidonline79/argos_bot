import mss
import numpy as np
import cv2
import pytesseract
import re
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

    def leer_pago_en_posicion_lista(self, zona_ocr_pago: dict) -> float | None:
        """Lee el porcentaje de pago (ej. 92%) de un par en el desplegable.

        Returns:
            float (ej. 92.0) o None si no se pudo leer.
        """
        import re
        try:
            img = np.array(self.sct.grab(zona_ocr_pago))
            gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
            resized = cv2.resize(gray, None, fx=3, fy=3, interpolation=cv2.INTER_CUBIC)
            for modo in [cv2.THRESH_BINARY_INV + cv2.THRESH_OTSU,
                         cv2.THRESH_BINARY + cv2.THRESH_OTSU]:
                _, thresh = cv2.threshold(resized, 0, 255, modo)
                texto = pytesseract.image_to_string(thresh, config='--oem 3 --psm 7').strip()
                numeros = re.findall(r'\d+', texto)
                if numeros:
                    valor = float(numeros[0])
                    if 50.0 <= valor <= 100.0:
                        return valor
            return None
        except Exception as e:
            print(f"⚠️ OCR pago posición lista: {e}")
            return None

    def leer_par_en_posicion_lista(self, zona_ocr: dict) -> str | None:
        """Lee el nombre del par en una posición del desplegable abierto.

        Args:
            zona_ocr: dict con top/left/width/height de la región a capturar.

        Returns:
            Nombre en mayúsculas (ej. "AUDCAD OTC") o None si fallo.
        """
        try:
            img = np.array(self.sct.grab(zona_ocr))
            gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
            resized = cv2.resize(gray, None, fx=3, fy=3, interpolation=cv2.INTER_CUBIC)
            _, thresh = cv2.threshold(resized, 0, 255, cv2.THRESH_BINARY_INV + cv2.THRESH_OTSU)
            lectura = pytesseract.image_to_string(thresh, config='--oem 3 --psm 7').strip().upper()
            return lectura if lectura else None
        except Exception as e:
            print(f"⚠️ OCR posición lista: {e}")
            return None

    def leer_tiempo_actual(self, zona_tiempo: dict | None = None) -> str | None:
        """Lee el tiempo mostrado en pantalla (ej. 00:00:03) usando OCR."""
        zona = zona_tiempo or getattr(cfg, 'ZONA_TIEMPO_ACTUAL', None)
        if not zona:
            return None
        try:
            img = np.array(self.sct.grab(zona))
            gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
            resized = cv2.resize(gray, None, fx=3, fy=3, interpolation=cv2.INTER_CUBIC)
            # Intentar normal e invertida — el display suele ser texto claro sobre fondo oscuro
            for preprocesado in (resized, cv2.bitwise_not(resized)):
                _, thresh = cv2.threshold(preprocesado, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
                lectura = pytesseract.image_to_string(
                    thresh,
                    config='--oem 3 --psm 7 -c tessedit_char_whitelist=0123456789:'
                )
                limpio = lectura.replace(' ', '').strip()
                if limpio and ':' in limpio and len(limpio) >= 4:
                    return limpio
            return None
        except Exception as e:
            print(f"⚠️ OCR tiempo actual: {e}")
            return None

    @staticmethod
    def _expandir_zona(zona, pad_x=8, pad_y=5):
        return {
            "top": max(0, int(zona["top"]) - pad_y),
            "left": max(0, int(zona["left"]) - pad_x),
            "width": int(zona["width"]) + pad_x * 2,
            "height": int(zona["height"]) + pad_y * 2,
        }

    @staticmethod
    def _normalizar_candidato_saldo(token):
        token = (token or "").strip()
        if not token:
            return None

        token = token.replace('$', '').replace('€', '').replace('£', '')
        token = token.replace(' ', '').replace(',', '.')
        token = re.sub(r'[^0-9.]', '', token)
        if not token:
            return None

        if token.count('.') > 1:
            partes = token.split('.')
            token = ''.join(partes[:-1]) + '.' + partes[-1]

        try:
            if '.' in token:
                valor = float(token)
                if valor <= 0:
                    return None
                return round(valor, 2)

            if len(token) >= 3:
                valor = float(f"{token[:-2]}.{token[-2:]}")
                if valor > 0:
                    return round(valor, 2)

            valor = float(token)
            if valor <= 0:
                return None
            return round(valor, 2)
        except ValueError:
            return None

    @classmethod
    def _extraer_candidatos_saldo_desde_texto(cls, texto):
        texto = (texto or "").strip()
        if not texto:
            return []

        tokens = re.findall(r'[$€£]?\s*\d+[\d.,]*', texto)
        candidatos = []
        for token in tokens:
            valor = cls._normalizar_candidato_saldo(token)
            if valor is not None:
                candidatos.append((valor, token.strip()))
        return candidatos

    @staticmethod
    def _puntuar_candidato_saldo(valor, token):
        token = (token or "").strip()
        score = 0
        if '.' in token or ',' in token:
            score += 5
        if len(re.sub(r'\D', '', token)) >= 4:
            score += 3
        if valor >= 10:
            score += 1
        if valor >= 100:
            score += 1
        return score

    @classmethod
    def _seleccionar_mejor_candidato_saldo(cls, lecturas):
        ranking = []
        for texto in lecturas:
            for valor, token in cls._extraer_candidatos_saldo_desde_texto(texto):
                ranking.append((cls._puntuar_candidato_saldo(valor, token), valor, token))

        if not ranking:
            return None

        ranking.sort(key=lambda item: (item[0], item[1]), reverse=True)
        return ranking[0][1]

    @staticmethod
    def _variantes_ocr_saldo(gray):
        clahe = cv2.createCLAHE(clipLimit=2.0, tileGridSize=(8, 8))
        enhanced = clahe.apply(gray)
        resized = cv2.resize(enhanced, None, fx=4, fy=4, interpolation=cv2.INTER_CUBIC)
        blurred = cv2.GaussianBlur(resized, (3, 3), 0)
        sharpened = cv2.addWeighted(resized, 1.5, blurred, -0.5, 0)

        variantes = [resized, cv2.bitwise_not(resized), sharpened]
        for base in (resized, sharpened):
            for modo in (cv2.THRESH_BINARY + cv2.THRESH_OTSU,
                         cv2.THRESH_BINARY_INV + cv2.THRESH_OTSU):
                _, thresh = cv2.threshold(base, 0, 255, modo)
                variantes.append(thresh)

        return variantes

    def obtener_saldo_pantalla(self):
        """Lee el saldo actual de la plataforma usando OCR.
        
        Requiere que ZONA_SALDO esté calibrada en config.json.
        Usa: python tools/calibrar_zona_saldo.py
        """
        try:
            if not hasattr(cfg, 'ZONA_SALDO') or not cfg.ZONA_SALDO:
                print("⚠️ ZONA_SALDO no calibrada. Ejecuta: python tools/calibrar_zona_saldo.py")
                return None

            zona = self._expandir_zona(cfg.ZONA_SALDO)
            img = np.array(self.sct.grab(zona))
            gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)

            lecturas = []
            configs = [
                '--oem 3 --psm 7 -c tessedit_char_whitelist=0123456789.,$',
                '--oem 3 --psm 6 -c tessedit_char_whitelist=0123456789.,$',
                '--oem 3 --psm 13 -c tessedit_char_whitelist=0123456789.,$',
            ]
            for variante in self._variantes_ocr_saldo(gray):
                for config_ocr in configs:
                    lectura = pytesseract.image_to_string(variante, config=config_ocr)
                    if lectura:
                        lecturas.append(lectura)

            return self._seleccionar_mejor_candidato_saldo(lecturas)
        except Exception as e:
            print(f"⚠️ No se pudo leer saldo: {e}")
            return None