import os
import time
from datetime import datetime

class ArgosLogger:
    def __init__(self):
        self.tiempo_inicio = time.time()
        self._inicializar_archivos()

    def _inicializar_archivos(self):
        if not os.path.exists("logs"): os.makedirs("logs")
        if not os.path.exists("logs/registro_precios.csv"):
            with open("logs/registro_precios.csv", "w") as f:
                f.write("Timestamp,Precio_Detectado\n")
        if not os.path.exists("logs/registro_operativa.csv"):
            with open("logs/registro_operativa.csv", "w") as f:
                f.write("Timestamp,Vuelta,Señal,Stake,Resultado,Saldo_Actual,Tiempo_Operando\n")

    def registrar_precio(self, precio):
        now_str = datetime.now().strftime("%H:%M:%S.%f")[:-3]
        with open("logs/registro_precios.csv", "a") as f:
            f.write(f"{now_str},{precio}\n")

    def registrar_operativa(self, timestamp, vuelta, senal, stake, veredicto, saldo_actual):
        seg = int(time.time() - self.tiempo_inicio)
        m, s = divmod(seg, 60); h, m = divmod(m, 60)
        t_op = f"{h:02d}:{m:02d}:{s:02d}"
        with open("logs/registro_operativa.csv", "a") as f:
            f.write(f"{timestamp},{vuelta},{senal},{stake:.2f},{veredicto},{saldo_actual:.2f},{t_op}\n")