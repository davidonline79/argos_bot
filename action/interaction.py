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

    def _disparo_humanizado_combo(self, modificador, tecla):
        """Pulsación de teclas con tiempos de presión variables."""
        self._latencia_cognitiva()
        
        pyautogui.keyDown(modificador)
        time.sleep(random.uniform(0.03, 0.07)) 
        
        pyautogui.keyDown(tecla)
        time.sleep(random.uniform(0.05, 0.15)) 
        
        pyautogui.keyUp(tecla)
        time.sleep(random.uniform(0.02, 0.05))
        pyautogui.keyUp(modificador)

    def ejecutar_disparo(self, senal):
        # El ratón ya estará sobre la zona segura por el paso previo de ganar foco
        if senal == "CALL":
            self._disparo_humanizado_combo('shift', 'w')
        elif senal == "PUT":
            self._disparo_humanizado_combo('shift', 's')

    def ganar_foco_estocastico(self):
        """Mueve el ratón de forma fluida a la zona segura y hace clic."""
        z_segura = self.coords['zona_segura_grafico']
        
        # 1. Calculamos el destino aleatorio dentro del área
        target_x = random.randint(min(z_segura['top_left'][0], z_segura['bottom_right'][0]), 
                                  max(z_segura['top_left'][0], z_segura['bottom_right'][0]))
        target_y = random.randint(min(z_segura['top_left'][1], z_segura['bottom_right'][1]), 
                                  max(z_segura['top_left'][1], z_segura['bottom_right'][1]))

        # 2. Duración del "viaje" del ratón (entre 0.4 y 0.8 segundos)
        duracion_viaje = random.uniform(0.4, 0.8)

        # 3. MOVIMIENTO FLUIDO:
        # easeOutQuad hace que empiece rápido y frene suavemente al llegar, como un humano
        pyautogui.moveTo(target_x, target_y, duration=duracion_viaje, tween=pyautogui.easeOutQuad)
        
        # 4. Breve pausa antes del clic para simular la intención
        time.sleep(random.uniform(0.1, 0.2))
        pyautogui.click()