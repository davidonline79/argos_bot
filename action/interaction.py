import time
import random
import pyautogui

class CyborgHand:
    def __init__(self, coords):
        self.coords = coords

    def _latencia_cognitiva(self):
        """Retraso basado en una campana de Gauss (media 0.22s)."""
        retraso = random.gauss(0.22, 0.03)
        time.sleep(max(0.15, min(retraso, 0.35)))

    def _aplicar_micro_jitter(self):
        """Simula el pulso humano con movimientos de +/- 1 píxel."""
        if random.random() < 0.05:
            px_x, px_y = pyautogui.position()
            pyautogui.moveTo(px_x + random.choice([-1, 0, 1]), px_y + random.choice([-1, 0, 1]))

    def _disparo_humanizado_combo(self, modificador, tecla):
        """Pulsación de teclas con tiempos de presión variables."""
        self._latencia_cognitiva()
        
        pyautogui.keyDown(modificador)
        time.sleep(random.uniform(0.03, 0.07)) 
        
        pyautogui.keyDown(tecla)
        time.sleep(random.uniform(0.05, 0.15)) # Tiempo que el 'dedo' aprieta la tecla
        
        pyautogui.keyUp(tecla)
        time.sleep(random.uniform(0.02, 0.05))
        pyautogui.keyUp(modificador)

    def ejecutar_disparo(self, senal):
        self._aplicar_micro_jitter()
        if senal == "CALL":
            self._disparo_humanizado_combo('shift', 'w')
        elif senal == "PUT":
            self._disparo_humanizado_combo('shift', 's')

    def ganar_foco_estocastico(self):
        """Clic aleatorio en zona segura para evitar patrones."""
        z_segura = self.coords['zona_segura_grafico']
        target_x = random.randint(z_segura['top_left'][0], z_segura['bottom_right'][0])
        target_y = random.randint(z_segura['top_left'][1], z_segura['bottom_right'][1])
        pyautogui.click(target_x, target_y)