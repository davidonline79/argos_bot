import time
import random
import pyautogui
from config import config as cfg # Importación centralizada

class CyborgHand:
    def __init__(self):
        # Ahora usa directamente las coordenadas de la zona segura del config
        self.tl = cfg.ZONA_SEGURA_TL
        self.br = cfg.ZONA_SEGURA_BR

    def _latencia_cognitiva(self):
        retraso = random.gauss(0.32, 0.06)
        time.sleep(max(0.20, min(retraso, 0.45)))

    def _disparo_humanizado_combo(self, modificador, tecla):
        self._latencia_cognitiva()
        pyautogui.keyDown(modificador)
        time.sleep(random.uniform(0.20, 0.30))
        pyautogui.keyDown(tecla)
        time.sleep(random.uniform(0.25, 0.40))
        pyautogui.keyUp(tecla)
        time.sleep(random.uniform(0.20, 0.30))
        pyautogui.keyUp(modificador)

    def ejecutar_disparo(self, senal):
        if senal == "CALL":
            self._disparo_humanizado_combo('shift', 'w')
        elif senal == "PUT":
            self._disparo_humanizado_combo('shift', 's')

    def ganar_foco_estocastico(self):
        """Mueve el ratón de forma fluida a la zona segura configurada."""
        # Calculamos destino usando los puntos TL y BR del config
        target_x = random.randint(min(self.tl[0], self.br[0]), max(self.tl[0], self.br[0]))
        target_y = random.randint(min(self.tl[1], self.br[1]), max(self.tl[1], self.br[1]))

        # Clamp al tamaño de pantalla actual para evitar coordenadas fuera de rango.
        screen_w, screen_h = pyautogui.size()
        target_x = max(0, min(target_x, screen_w - 1))
        target_y = max(0, min(target_y, screen_h - 1))

        duracion_viaje = random.uniform(0.4, 0.8)
        pyautogui.moveTo(target_x, target_y, duration=duracion_viaje, tween=pyautogui.easeOutQuad)
        
        time.sleep(random.uniform(0.20, 0.35))
        pyautogui.click()