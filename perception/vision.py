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

    def leer_payout_activo(self, zona_payout: dict | None = None) -> float | None:
        """Lee el porcentaje de pago actual en pantalla sin abrir la lista."""
        zona = zona_payout or getattr(cfg, 'ZONA_PAYOUT_ACTIVO', None)
        if not zona: return None
        try:
            img = np.array(self.sct.grab(zona))
            gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
            resized = cv2.resize(gray, None, fx=3, fy=3, interpolation=cv2.INTER_CUBIC)
            _, thresh = cv2.threshold(resized, 0, 255, cv2.THRESH_BINARY_INV + cv2.THRESH_OTSU)
            texto = pytesseract.image_to_string(thresh, config='--oem 3 --psm 7')
            numeros = re.findall(r'\d+', texto)
            if numeros:
                valor = float(numeros[0])
                return valor if 50.0 <= valor <= 100.0 else None
            return None
        except Exception as e:
            print(f"⚠️ OCR payout activo: {e}")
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

    def leer_rsi_pantalla(self, zona_rsi: dict | None = None) -> float | None:
        """Lee el valor RSI visible en pantalla mediante OCR.

        Espera un número entre 0 y 100 (ej. 28.4, 71, 69.8).
        """
        zona = zona_rsi or getattr(cfg, 'ZONA_RSI', None)
        if not zona:
            return None
        try:
            img = np.array(self.sct.grab(zona))
            gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
            resized = cv2.resize(gray, None, fx=4, fy=4, interpolation=cv2.INTER_CUBIC)

            variantes = [resized, cv2.bitwise_not(resized)]
            for base in (resized, cv2.bitwise_not(resized)):
                for modo in (cv2.THRESH_BINARY + cv2.THRESH_OTSU,
                             cv2.THRESH_BINARY_INV + cv2.THRESH_OTSU):
                    _, thresh = cv2.threshold(base, 0, 255, modo)
                    variantes.append(thresh)

            for variante in variantes:
                texto = pytesseract.image_to_string(
                    variante,
                    config='--oem 3 --psm 7 -c tessedit_char_whitelist=0123456789.,'
                ).strip()
                if not texto:
                    continue
                texto = texto.replace(',', '.')
                m = re.search(r'\d+(?:\.\d+)?', texto)
                if not m:
                    continue
                valor = float(m.group(0))
                if 0.0 <= valor <= 100.0:
                    return valor
            return None
        except Exception as e:
            print(f"⚠️ OCR RSI: {e}")
            return None

    @staticmethod
    def _fila_dominante(mask: np.ndarray, min_pixels: int) -> int | None:
        """Devuelve la fila con más píxeles activos si supera un mínimo."""
        if mask is None or mask.size == 0:
            return None
        conteo = np.sum(mask > 0, axis=1)
        y = int(np.argmax(conteo))
        if int(conteo[y]) < int(min_pixels):
            return None
        return y

    def leer_estado_rsi_lineas(self, zona_rsi: dict | None = None) -> str | None:
        """Detecta estado RSI por geometría visual de líneas (sin número).

        Returns:
            'OVERBOUGHT' si línea blanca está por encima de la roja (70)
            'OVERSOLD'   si línea blanca está por debajo de la verde (30)
            'NEUTRAL'    si está entre ambas
            None         si no se pudo detectar con confianza
        """
        zona = zona_rsi or getattr(cfg, 'ZONA_RSI', None)
        if not zona:
            return None

        try:
            img = np.array(self.sct.grab(zona))
            bgr = cv2.cvtColor(img, cv2.COLOR_BGRA2BGR)
            hsv = cv2.cvtColor(bgr, cv2.COLOR_BGR2HSV)

            h, w = bgr.shape[:2]
            if h <= 0 or w <= 0:
                return None

            # Máscaras de color para líneas umbral RSI
            red1 = cv2.inRange(hsv, np.array([0, 90, 90]), np.array([12, 255, 255]))
            red2 = cv2.inRange(hsv, np.array([165, 90, 90]), np.array([180, 255, 255]))
            red = cv2.bitwise_or(red1, red2)
            green = cv2.inRange(hsv, np.array([35, 70, 70]), np.array([95, 255, 255]))

            # Blanco de la curva RSI (baja saturación + alta luminosidad)
            white = cv2.inRange(hsv, np.array([0, 0, 150]), np.array([180, 70, 255]))

            # Limpiar ruido fino
            kernel = np.ones((2, 2), np.uint8)
            red = cv2.morphologyEx(red, cv2.MORPH_OPEN, kernel)
            green = cv2.morphologyEx(green, cv2.MORPH_OPEN, kernel)
            white = cv2.morphologyEx(white, cv2.MORPH_OPEN, kernel)

            y_red = self._fila_dominante(red, min_pixels=max(8, int(w * 0.15)))
            y_green = self._fila_dominante(green, min_pixels=max(8, int(w * 0.15)))
            if y_red is None or y_green is None or y_red >= y_green:
                return None

            # Para la curva blanca, mirar solo el último tercio (valor más reciente)
            x0 = int(w * 0.66)
            white_right = white[:, x0:]
            ys, _xs = np.where(white_right > 0)
            if ys.size < 4:
                return None
            y_white = int(np.median(ys))

            # Si la línea blanca toca o supera roja/verde, se considera extremo válido.
            # Mantenemos una tolerancia pequeña para absorber aliasing/render del broker.
            tol = max(2, int(h * 0.02))
            if y_white <= (y_red + tol):
                return 'OVERBOUGHT'
            if y_white >= (y_green - tol):
                return 'OVERSOLD'
            return 'NEUTRAL'
        except Exception as e:
            print(f"⚠️ RSI por líneas: {e}")
            return None

    def leer_color_vela_actual(self, zona_vela: dict | None = None) -> str | None:
        """Detecta color de la vela visible en la zona configurada.

        Returns:
            'GREEN', 'RED', 'NEUTRAL' o None si no hay confianza.
        """
        return self._leer_color_vela_por_componentes(zona_vela=zona_vela, vela_objetivo='actual')

    def leer_color_ultima_vela_cerrada(self, zona_vela: dict | None = None) -> str | None:
        """Detecta color de la última vela cerrada (penúltima visible)."""
        return self._leer_color_vela_por_componentes(zona_vela=zona_vela, vela_objetivo='cerrada')

    def leer_texto_en_zona(self, zona: dict | None, psm: int = 6) -> str | None:
        """OCR genérico para una zona arbitraria de pantalla."""
        if not zona:
            return None
        try:
            img = np.array(self.sct.grab(zona))
            gray = cv2.cvtColor(img, cv2.COLOR_BGRA2GRAY)
            resized = cv2.resize(gray, None, fx=2.5, fy=2.5, interpolation=cv2.INTER_CUBIC)

            lecturas = []
            variantes = [resized, cv2.bitwise_not(resized)]
            for base in (resized, cv2.bitwise_not(resized)):
                for modo in (cv2.THRESH_BINARY + cv2.THRESH_OTSU,
                             cv2.THRESH_BINARY_INV + cv2.THRESH_OTSU):
                    _, th = cv2.threshold(base, 0, 255, modo)
                    variantes.append(th)

            for var in variantes:
                txt = pytesseract.image_to_string(var, config=f'--oem 3 --psm {psm}')
                if txt and txt.strip():
                    lecturas.append(txt.strip())

            if not lecturas:
                return None

            # Elegir lectura más "rica" (longitud útil)
            lecturas.sort(key=lambda t: len(re.sub(r'\s+', '', t)), reverse=True)
            return lecturas[0]
        except Exception as e:
            print(f"⚠️ OCR zona genérica: {e}")
            return None

    def leer_ultima_operacion_historial(self, zona_operacion: dict | None = None) -> dict | None:
        """Lee texto de la última operación en panel y estima estado W/L/E."""
        zona = zona_operacion or getattr(cfg, 'ZONA_ULTIMA_OPERACION', None)
        texto = self.leer_texto_en_zona(zona, psm=6)
        if not texto:
            return None

        limpio = texto.replace('\n', ' ').upper()
        # Heurística simple: '+' implica ganada; '-$' implica pérdida; '$0' sugiere empate/no premio.
        estado = None
        if '+' in limpio:
            estado = 'W'
        elif re.search(r'-\s*\$?\d', limpio):
            estado = 'L'
        elif re.search(r'\$?0(?:[\.,]0+)?\b', limpio):
            estado = 'E'

        return {
            'texto': texto,
            'estado_estimado': estado,
        }

    def _leer_color_vela_por_componentes(self, zona_vela: dict | None = None,
                                         vela_objetivo: str = 'actual') -> str | None:
        """Detecta color de vela por componentes conectados rojo/verde.

        vela_objetivo:
            - 'actual': toma la vela más a la derecha
            - 'cerrada': toma la penúltima vela visible (si existe)
        """
        zona = zona_vela or getattr(cfg, 'ZONA_VELA_COLOR', None)
        if not zona:
            return None
        try:
            img = np.array(self.sct.grab(zona))
            bgr = cv2.cvtColor(img, cv2.COLOR_BGRA2BGR)
            hsv = cv2.cvtColor(bgr, cv2.COLOR_BGR2HSV)

            h, w = bgr.shape[:2]
            total = max(1, h * w)

            red1 = cv2.inRange(hsv, np.array([0, 70, 60]), np.array([12, 255, 255]))
            red2 = cv2.inRange(hsv, np.array([165, 70, 60]), np.array([180, 255, 255]))
            red = cv2.bitwise_or(red1, red2)
            green = cv2.inRange(hsv, np.array([35, 60, 60]), np.array([95, 255, 255]))

            kernel = np.ones((2, 2), np.uint8)
            red = cv2.morphologyEx(red, cv2.MORPH_OPEN, kernel)
            green = cv2.morphologyEx(green, cv2.MORPH_OPEN, kernel)

            combined = cv2.bitwise_or(red, green)
            combined = cv2.morphologyEx(combined, cv2.MORPH_CLOSE, kernel)

            contours, _ = cv2.findContours(combined, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
            if not contours:
                return None

            # Umbrales absolutos para soportar zonas muy altas (columna completa).
            min_area = 12
            min_height = 4
            min_width = 2
            velas = []
            for cnt in contours:
                x, y, ww, hh = cv2.boundingRect(cnt)
                if ww * hh < min_area or hh < min_height or ww < min_width:
                    continue

                roi_red = red[y:y + hh, x:x + ww]
                roi_green = green[y:y + hh, x:x + ww]
                color_pix = int(np.count_nonzero(roi_red)) + int(np.count_nonzero(roi_green))
                area = max(1, ww * hh)
                fill_ratio = color_pix / area

                # Filtrar líneas finas/ruido (rejilla/indicadores) y quedarse con cuerpos de vela.
                if color_pix < 8 or fill_ratio < 0.18:
                    continue

                velas.append((x, y, ww, hh))

            if not velas:
                return None

            velas.sort(key=lambda r: (r[0] + r[2] / 2.0))
            if vela_objetivo == 'cerrada' and len(velas) >= 2:
                x, y, ww, hh = velas[-2]
            else:
                x, y, ww, hh = velas[-1]

            roi_red = red[y:y + hh, x:x + ww]
            roi_green = green[y:y + hh, x:x + ww]
            red_count = int(np.count_nonzero(roi_red))
            green_count = int(np.count_nonzero(roi_green))

            if red_count == 0 and green_count == 0:
                return None

            ratio = (green_count + 1) / (red_count + 1)
            if ratio >= 1.15:
                return 'GREEN'
            if ratio <= (1 / 1.15):
                return 'RED'
            return 'NEUTRAL'
        except Exception as e:
            print(f"⚠️ OCR color vela: {e}")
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