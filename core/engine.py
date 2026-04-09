import time
from datetime import datetime
from config import config as cfg

class BunkerEngine:
    def __init__(self, ojo_radar, ojo_visual, estrategia):
        self.ojo_radar = ojo_radar
        self.ojo_visual = ojo_visual
        self.estrategia = estrategia

    def esperar_senal(self):
        """Captura ultra-veloz de señales de red."""
        ticks = []
        ultima_revision_par = 0.0
        while True:
            # Verificación periódica para evitar operar con par desincronizado.
            ahora = time.time()
            if ahora - ultima_revision_par >= 2.0:
                ultima_revision_par = ahora
                if not self.ojo_visual.confirmar_par_actual():
                    self.sincronizar_par()

            p = self.ojo_radar.get_price()
            if p is not None and (not ticks or p != ticks[-1]):
                ticks.append(p); ticks = ticks[-8:]
                senal = self.estrategia.analizar(ticks)
                if senal: return senal, datetime.now().strftime("%H:%M:%S")
            time.sleep(0.01)

    def sincronizar_par(self):
        """Sincroniza el par detectado con el radar."""
        par = self.ojo_visual.obtener_par_pantalla()
        if par:
            id_par = f"{par[:6]}_otc"
            cfg.ACTIVO_ID = id_par
            self.ojo_radar.activo_esperado = id_par
            return True
        return False