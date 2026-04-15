import time
import random
import math
import pyautogui
from config import config as cfg # Importación centralizada

class CyborgHand:
    def __init__(self):
        # Ahora usa directamente las coordenadas de la zona segura del config
        self.tl = cfg.ZONA_SEGURA_TL
        self.br = cfg.ZONA_SEGURA_BR
        self._ultima_pos_foco = None
        self._ultimo_foco_ts = 0.0
        # Reduce el retardo global entre llamadas de pyautogui.
        pyautogui.PAUSE = 0.01

    def _latencia_cognitiva(self):
        retraso = random.gauss(0.14, 0.03)
        time.sleep(max(0.08, min(retraso, 0.22)))

    @staticmethod
    def _duracion_con_variacion(base, variacion=0.05):
        """Aplica variación aleatoria de velocidad ±5% por movimiento."""
        factor = random.uniform(1.0 - variacion, 1.0 + variacion)
        return max(0.01, base * factor)

    def _disparo_humanizado_combo(self, modificador, tecla):
        self._latencia_cognitiva()
        pyautogui.keyDown(modificador)
        time.sleep(random.uniform(0.06, 0.12))
        pyautogui.keyDown(tecla)
        time.sleep(random.uniform(0.08, 0.15))
        pyautogui.keyUp(tecla)
        time.sleep(random.uniform(0.05, 0.10))
        pyautogui.keyUp(modificador)

    def _mover_y_click_humanizado(self, x: int, y: int):
        """Movimiento + clic humanizado con trayectorias no-lineales y ruido."""
        self._latencia_cognitiva()

        start_x, start_y = pyautogui.position()
        
        # Desviación de overshooting (pasarse un poco)
        target_x, target_y = x, y
        overshoot = False
        if random.random() < 0.25:
            overshoot = True
            target_x += random.randint(-5, 5)
            target_y += random.randint(-5, 5)

        # Punto de control para curva Bezier
        distancia = math.hypot(target_x - start_x, target_y - start_y)
        dev_max = int(min(200, distancia / 2))
        cp_x = (start_x + target_x) / 2 + random.randint(-dev_max, dev_max)
        cp_y = (start_y + target_y) / 2 + random.randint(-dev_max, dev_max)

        steps = max(15, min(100, int(distancia / 15))) 
        
        # Movimiento Bezier a micro-pasitos + jitter
        for i in range(1, steps + 1):
            t = i / steps
            bx = (1 - t)**2 * start_x + 2 * (1 - t) * t * cp_x + t**2 * target_x
            by = (1 - t)**2 * start_y + 2 * (1 - t) * t * cp_y + t**2 * target_y

            jitter_x = random.gauss(0, 1.2)
            jitter_y = random.gauss(0, 1.2)
            
            pyautogui.moveTo(int(bx + jitter_x), int(by + jitter_y))
            
            base_sleep = random.uniform(0.001, 0.003)
            # Frena al salir y al llegar
            if t < 0.2 or t > 0.8:
                base_sleep += random.uniform(0.002, 0.005)
            time.sleep(base_sleep)

        # Corrección de overshoot final
        if overshoot or pyautogui.position() != (x, y):
            time.sleep(random.uniform(0.03, 0.08))
            cx, cy = pyautogui.position()
            pasos_corr = random.randint(3, 8)
            for i in range(1, pasos_corr + 1):
                pt = i / pasos_corr
                pyautogui.moveTo(int(cx + (x - cx) * pt), int(cy + (y - cy) * pt))
                time.sleep(random.uniform(0.002, 0.006))

        time.sleep(random.uniform(0.05, 0.12))
        pyautogui.click()
        time.sleep(random.uniform(0.18, 0.35))

    def ejecutar_disparo(self, senal):
        if senal == "CALL":
            self._disparo_humanizado_combo('shift', 'w')
        elif senal == "PUT":
            self._disparo_humanizado_combo('shift', 's')

    def posicionar_en_boton_disparo(self, senal: str) -> bool:
        """Mueve el ratón a la zona del botón CALL/PUT, hace clic y lo saca de pantalla.

        Returns:
            True si se ejecutó correctamente, False si la zona no está calibrada.
        """
        zona = getattr(cfg, 'ZONA_BOTON_CALL' if senal == 'CALL' else 'ZONA_BOTON_PUT', None)
        if not zona:
            return False

        w = int(zona.get('width', 0))
        h = int(zona.get('height', 0))
        if w <= 0 or h <= 0:
            return False

        left = int(zona.get('left', 0))
        top = int(zona.get('top', 0))

        margen_x = max(4, w // 5)
        margen_y = max(3, h // 4)
        x = random.randint(left + margen_x, left + w - margen_x)
        y = random.randint(top + margen_y, top + h - margen_y)

        self._mover_y_posicionar(x, y)

        duracion_hold = random.uniform(0.2, 0.5)
        t_inicio = time.time()
        cx, cy = x, y
        while (time.time() - t_inicio) < duracion_hold:
            dx = int(random.gauss(0, 1.0))
            dy = int(random.gauss(0, 0.7))
            nx = max(left + 2, min(left + w - 2, cx + dx))
            ny = max(top + 2, min(top + h - 2, cy + dy))
            pyautogui.moveTo(nx, ny)
            time.sleep(random.uniform(0.03, 0.07))

        self._mover_y_click_humanizado(x, y)

        self._ir_a_zona_descanso()
        return True

    def _ir_a_zona_descanso(self):
        """Mueve el ratón a la zona de descanso de forma humanizada."""
        zona = getattr(cfg, 'ZONA_FOCO_DESCANSO', None)
        if not zona:
            return

        w = int(zona.get('width', 0))
        h = int(zona.get('height', 0))
        if w <= 0 or h <= 0:
            return

        left = int(zona.get('left', 0))
        top = int(zona.get('top', 0))

        x = random.randint(left, left + w - 1)
        y = random.randint(top, top + h - 1)

        self._latencia_cognitiva()

        start_x, start_y = pyautogui.position()
        distancia = math.hypot(x - start_x, y - start_y)
        dev_max = int(min(150, distancia / 2))
        cp_x = (start_x + x) / 2 + random.randint(-dev_max, dev_max)
        cp_y = (start_y + y) / 2 + random.randint(-dev_max, dev_max)
        steps = max(20, min(60, int(distancia / 12)))

        for i in range(1, steps + 1):
            t = i / steps
            bx = (1 - t)**2 * start_x + 2 * (1 - t) * t * cp_x + t**2 * x
            by = (1 - t)**2 * start_y + 2 * (1 - t) * t * cp_y + t**2 * y
            jitter_x = random.gauss(0, 0.8)
            jitter_y = random.gauss(0, 0.8)
            pyautogui.moveTo(int(bx + jitter_x), int(by + jitter_y))
            base_sleep = random.uniform(0.003, 0.008)
            if t < 0.2 or t > 0.8:
                base_sleep += random.uniform(0.002, 0.005)
            time.sleep(base_sleep)

    def _mover_y_posicionar(self, x: int, y: int):
        """Igual que _mover_y_click_humanizado pero sin hacer clic al final."""
        self._latencia_cognitiva()

        start_x, start_y = pyautogui.position()
        distancia = math.hypot(x - start_x, y - start_y)
        dev_max = int(min(200, distancia / 2))
        cp_x = (start_x + x) / 2 + random.randint(-dev_max, dev_max)
        cp_y = (start_y + y) / 2 + random.randint(-dev_max, dev_max)
        steps = max(15, min(80, int(distancia / 15)))

        for i in range(1, steps + 1):
            t = i / steps
            bx = (1 - t)**2 * start_x + 2 * (1 - t) * t * cp_x + t**2 * x
            by = (1 - t)**2 * start_y + 2 * (1 - t) * t * cp_y + t**2 * y
            jitter_x = random.gauss(0, 1.2)
            jitter_y = random.gauss(0, 1.2)
            pyautogui.moveTo(int(bx + jitter_x), int(by + jitter_y))
            base_sleep = random.uniform(0.001, 0.003)
            if t < 0.2 or t > 0.8:
                base_sleep += random.uniform(0.002, 0.005)
            time.sleep(base_sleep)

    def ganar_foco_estocastico(self):
        """Mueve el ratón de forma fluida a la zona segura configurada."""
        # Calculamos destino usando los puntos TL y BR del config
        target_x = random.randint(min(self.tl[0], self.br[0]), max(self.tl[0], self.br[0]))
        target_y = random.randint(min(self.tl[1], self.br[1]), max(self.tl[1], self.br[1]))

        # Clamp al tamaño de pantalla actual para evitar coordenadas fuera de rango.
        screen_w, screen_h = pyautogui.size()
        target_x = max(0, min(target_x, screen_w - 1))
        target_y = max(0, min(target_y, screen_h - 1))

        self._mover_y_click_humanizado(target_x, target_y)
        self._ultima_pos_foco = pyautogui.position()
        self._ultimo_foco_ts = time.time()

    def foco_preparado_valido(self, tolerancia_px: int = 4, max_edad_seg: float = 45.0) -> bool:
        """Indica si el último foco sigue siendo válido (ratón sin cambios relevantes)."""
        if self._ultima_pos_foco is None:
            return False
        if (time.time() - float(self._ultimo_foco_ts or 0.0)) > max(0.0, float(max_edad_seg)):
            return False
        try:
            actual = pyautogui.position()
            dx = abs(int(actual.x) - int(self._ultima_pos_foco.x))
            dy = abs(int(actual.y) - int(self._ultima_pos_foco.y))
            return dx <= max(0, int(tolerancia_px)) and dy <= max(0, int(tolerancia_px))
        except Exception:
            return False

    def invalidar_foco_preparado(self):
        self._ultima_pos_foco = None
        self._ultimo_foco_ts = 0.0

    def abrir_lista_pares(self):
        """Hace clic en el botón que despliega el selector de pares."""
        izq = cfg.COORD_ABRIR_LISTA_PARES_IZQ
        dch = cfg.COORD_ABRIR_LISTA_PARES_DCH
        x = random.randint(min(izq[0], dch[0]), max(izq[0], dch[0]))
        y = random.randint(min(izq[1], dch[1]), max(izq[1], dch[1]))
        self._mover_y_click_humanizado(x, y)
        time.sleep(random.uniform(0.35, 0.55))

    def _click_aleatorio_en_zona(self, zona) -> bool:
        """Hace clic aleatorio dentro de una zona rectangular {top,left,width,height}."""
        if not zona:
            return False
        left = int(zona.get('left', 0))
        top = int(zona.get('top', 0))
        width = int(zona.get('width', 0))
        height = int(zona.get('height', 0))
        if width <= 0 or height <= 0:
            return False

        x = random.randint(left, left + width - 1)
        y = random.randint(top, top + height - 1)
        self._mover_y_click_humanizado(x, y)
        time.sleep(random.uniform(0.2, 0.4))
        return True

    def enfocar_busqueda_lista_pares(self) -> bool:
        """Enfoca el campo de búsqueda del desplegable usando ZONA_BUSCAR_PAR_LISTA."""
        return self._click_aleatorio_en_zona(cfg.ZONA_BUSCAR_PAR_LISTA)

    def buscar_par_en_lista(self, texto_par: str) -> bool:
        """Abre la lista, enfoca búsqueda y escribe un par concreto."""
        if not texto_par:
            return False
        self.abrir_lista_pares()
        if not self.enfocar_busqueda_lista_pares():
            return False
        pyautogui.hotkey('ctrl', 'a')
        pyautogui.press('backspace')
        pyautogui.typewrite(texto_par, interval=random.uniform(0.03, 0.08))
        time.sleep(random.uniform(0.25, 0.45))
        return True

    @staticmethod
    def _normalizar_texto_par(texto: str | None) -> str:
        if not texto:
            return ""
        limpio = str(texto).upper().replace('/', '').replace(' ', '').replace('_', '').replace('-', '')
        return limpio

    def _texto_busqueda_par(self, texto_par: str) -> str:
        """Convierte IDs tipo AUDCAD_otc en texto de búsqueda usable en UI."""
        normalizado = self._normalizar_texto_par(texto_par)
        if normalizado.endswith('OTC'):
            return normalizado[:-3]
        return normalizado[:6] if len(normalizado) >= 6 else normalizado

    def _coincide_objetivo_par(self, nombre_ocr: str | None, objetivo: str) -> bool:
        nombre_norm = self._normalizar_texto_par(nombre_ocr)
        objetivo_norm = self._normalizar_texto_par(objetivo)
        if not nombre_norm or not objetivo_norm:
            return False

        base_obj = objetivo_norm[:6]
        base_nom = nombre_norm[:6]
        objetivo_otc = objetivo_norm.endswith('OTC')
        nombre_otc = nombre_norm.endswith('OTC')

        if base_obj != base_nom:
            return False
        if objetivo_otc and not nombre_otc:
            return False
        return True

    def seleccionar_par_por_nombre(self, ojo_visual, texto_par: str,
                                   payout_minimo: float | None = None) -> bool:
        """Busca un par por texto y hace clic en la coincidencia detectada por OCR.

        Args:
            ojo_visual:     Instancia de AssetVerifier para leer OCR.
            texto_par:      Nombre o ID del par (ej. AUDCAD, USDCOP-OTC).
            payout_minimo:  Si se indica, descarta candidatos con pago menor.
        """
        if not texto_par or ojo_visual is None:
            return False

        texto_busqueda = self._texto_busqueda_par(texto_par)
        if not texto_busqueda:
            return False
        if not self.buscar_par_en_lista(texto_busqueda):
            return False

        seleccionado = False
        try:
            candidatos = []
            for i, entrada in enumerate(cfg.PARES_LISTA):
                zona_ocr      = entrada.get('zona_ocr')
                zona_ocr_pago = entrada.get('zona_ocr_pago')
                if not zona_ocr:
                    continue

                nombre = ojo_visual.leer_par_en_posicion_lista(zona_ocr)
                if not self._coincide_objetivo_par(nombre, texto_par):
                    continue

                pago = ojo_visual.leer_pago_en_posicion_lista(zona_ocr_pago) if zona_ocr_pago else None

                if payout_minimo is not None and (pago is None or pago < payout_minimo):
                    continue

                candidatos.append({
                    'indice': i,
                    'coord': entrada.get('coord'),
                    'zona_click': entrada.get('zona_click'),
                    'nombre': nombre,
                    'pago': pago,
                })

            if not candidatos:
                return False

            elegido = candidatos[0]
            seleccionado = self.click_en_par(elegido)

            # Actualizar payout en cfg si se leyó por OCR, para que Masaniello lo use.
            if seleccionado:
                pago_real = elegido.get('pago')
                if pago_real is not None:
                    cfg.PAYOUT = pago_real

            return seleccionado
        finally:
            # Si no se hizo click_en_par exitoso, asegura cerrar desplegable.
            if not seleccionado:
                self.cerrar_lista_pares()

    @staticmethod
    def _normalizar_tiempo_label(label: str) -> str:
        return (label or '').replace(' ', '').upper()

    @staticmethod
    def _lectura_tiempo_valida_para_label(label: str | None, lectura: str | None) -> bool:
        """Valida OCR del botón de tiempo contra el label seleccionado (S3, M5, H1...)."""
        if not label or not lectura:
            return False

        lbl = (label or '').strip().upper()
        txt = (lectura or '').replace(' ', '').strip()
        if ':' not in txt:
            return False

        # Normaliza variantes comunes de OCR (ej: "0O" por "00").
        txt = txt.replace('O', '0')

        esperados = []
        if lbl.startswith('S') and lbl[1:].isdigit():
            s = int(lbl[1:])
            esperados = [f"00:00:{s:02d}", f"00:{s:02d}"]
        elif lbl.startswith('M') and lbl[1:].isdigit():
            m = int(lbl[1:])
            esperados = [f"00:{m:02d}:00", f"{m:02d}:00"]
        elif lbl.startswith('H') and lbl[1:].isdigit():
            h = int(lbl[1:])
            esperados = [f"{h:02d}:00:00"]

        if not esperados:
            return False

        # Acepta coincidencia exacta o con prefijo/sufijo (según cómo recorte OCR).
        for e in esperados:
            if txt == e or txt.endswith(e) or e.endswith(txt):
                return True
        return False

    def abrir_selector_tiempo(self) -> bool:
        """Abre el panel de tiempo con clic aleatorio en su zona."""
        return self._click_aleatorio_en_zona(cfg.ZONA_ABRIR_SELECTOR_TIEMPO)

    def cerrar_selector_tiempo(self) -> bool:
        """Cierra el panel de tiempo con clic aleatorio fuera del recuadro."""
        return self._click_aleatorio_en_zona(cfg.ZONA_CERRAR_SELECTOR_TIEMPO)

    def seleccionar_tiempo(self, ojo_visual, tiempo_objetivo: str | None = None) -> tuple[bool, str | None]:
        """Selecciona un tiempo desde 9 recuadros, verifica OCR y cierra panel.

        Si no se indica tiempo_objetivo, elige aleatoriamente uno de los 9.
        """
        objetivo_norm = self._normalizar_tiempo_label(tiempo_objetivo) if tiempo_objetivo else None

        # Si ya está en el tiempo objetivo, no abrir selector ni hacer clic.
        if objetivo_norm and ojo_visual:
            lectura_actual = ojo_visual.leer_tiempo_actual(cfg.ZONA_TIEMPO_ACTUAL)
            if self._lectura_tiempo_valida_para_label(objetivo_norm, lectura_actual):
                return True, objetivo_norm

        if not self.abrir_selector_tiempo():
            return False, None

        recuadros = list(cfg.TIEMPOS_RECUADROS or [])
        if not recuadros:
            self.cerrar_selector_tiempo()
            return False, None

        if objetivo_norm:
            candidatos = [r for r in recuadros if self._normalizar_tiempo_label(r.get('label')) == objetivo_norm]
        else:
            candidatos = recuadros[:]

        if not candidatos:
            self.cerrar_selector_tiempo()
            return False, None

        elegido = random.choice(candidatos)
        zona_click = elegido.get('zona_click')
        if not self._click_aleatorio_en_zona(zona_click):
            self.cerrar_selector_tiempo()
            return False, None

        label = elegido.get('label')
        self.cerrar_selector_tiempo()

        # Verifica sobre el botón de tiempo una vez cerrado el panel.
        lectura = None
        if ojo_visual:
            for _ in range(4):
                lectura = ojo_visual.leer_tiempo_actual(cfg.ZONA_TIEMPO_ACTUAL)
                if lectura:
                    break
                time.sleep(random.uniform(0.12, 0.22))

        ok = self._lectura_tiempo_valida_para_label(label, lectura)
        return ok, label

    def cerrar_lista_pares(self) -> bool:
        """Cierra el desplegable con un clic fuera de la lista."""
        if self._click_aleatorio_en_zona(cfg.ZONA_CERRAR_LISTA_PARES):
            return True

        coord = cfg.COORD_CERRAR_LISTA_PARES
        if not coord or len(coord) != 2:
            return False
        x, y = coord
        self._mover_y_click_humanizado(x, y)
        time.sleep(random.uniform(0.2, 0.4))
        return True

    def capturar_pares_lista(self, ojo_visual) -> list:
        """Abre la lista y lee los 13 pares por OCR (nombre + pago).

        Devuelve una lista de dicts:
            {
                "indice": int,
                "coord":  [x, y],
                "zona_click": {"top": int, "left": int, "width": int, "height": int} | None,
                "nombre": str | None,
                "es_otc": bool,
                "pago":   float | None,   # ej. 92.0
            }

        Tipo OTC se detecta automáticamente si el nombre contiene "OTC".
        """
        self.abrir_lista_pares()
        resultado = []
        for i, entrada in enumerate(cfg.PARES_LISTA):
            zona_ocr      = entrada.get('zona_ocr')
            zona_ocr_pago = entrada.get('zona_ocr_pago')

            nombre = ojo_visual.leer_par_en_posicion_lista(zona_ocr) if zona_ocr else None
            pago   = ojo_visual.leer_pago_en_posicion_lista(zona_ocr_pago) if zona_ocr_pago else None
            es_otc = bool(nombre and 'OTC' in nombre.upper())

            resultado.append({
                'indice': i,
                'coord':  entrada['coord'],
                'zona_click': entrada.get('zona_click'),
                'nombre': nombre,
                'es_otc': es_otc,
                'pago':   pago,
            })
        return resultado

    def click_en_par(self, par_info: dict) -> bool:
        """Hace clic en un par usando zona completa (aleatorio) o coord legacy."""
        zona_click = par_info.get('zona_click') if par_info else None
        if zona_click and self._click_aleatorio_en_zona(zona_click):
            self.cerrar_lista_pares()
            return True

        coord = par_info.get('coord') if par_info else None
        if coord and len(coord) == 2:
            ok = self.click_en_coord(coord)
            if ok:
                self.cerrar_lista_pares()
            return ok
        return False

    def click_en_coord(self, coord) -> bool:
        """Hace clic humanizado en ``coord`` (lista ya abierta)."""
        x, y = coord
        self._mover_y_click_humanizado(x, y)
        time.sleep(random.uniform(0.35, 0.55))
        return True

    def toggle_panel_operaciones(self) -> bool:
        """Abre/cierra el panel de Operaciones usando su botón toggle."""
        ok = self._click_aleatorio_en_zona(getattr(cfg, 'ZONA_BOTON_OPERACIONES', None))
        if ok:
            time.sleep(random.uniform(0.25, 0.5))
        return ok