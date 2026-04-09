import csv, os

class RecolectorIA:
    def __init__(self):
        # El archivo se guardará en la raíz del proyecto para fácil acceso
        self.archivo = "dataset_argos.csv"
        self._preparar_csv()

    def _preparar_csv(self):
        """Crea el archivo con cabeceras si no existe."""
        if not os.path.exists(self.archivo):
            with open(self.archivo, 'w', newline='') as f:
                writer = csv.writer(f)
                # 120 ticks de contexto + la dirección de la señal + resultado final
                cabecera = [f"tick_{i}" for i in range(120)] + ["direccion", "resultado"]
                writer.writerow(cabecera)

    def guardar_ejemplo(self, ticks, direccion, resultado):
        """Guarda la secuencia de 120 ticks y lo que ocurrió."""
        if len(ticks) < 120: return
        with open(self.archivo, 'a', newline='') as f:
            writer = csv.writer(f)
            # Tomamos exactamente los últimos 120 ticks de la sesión
            fila = ticks[-120:] + [direccion, resultado]
            writer.writerow(fila)