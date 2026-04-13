import csv
import os
from datetime import datetime

from brain.features import CABECERA_DATASET_IA


class RecolectorIA:
    def __init__(self):
        hoy = datetime.now().strftime('%Y%m%d')
        repo_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        base_dir = os.path.join(repo_root, "data")
        os.makedirs(base_dir, exist_ok=True)
        # CSV de ticks crudos: auditoría + replay de sesión
        self.archivo = os.path.join(base_dir, f"dataset_argos_{hoy}.csv")
        # CSV de features procesadas: entrenamiento del modelo IA
        self.archivo_features = os.path.join(base_dir, f"dataset_argos_features_{hoy}.csv")
        self._preparar_csv()

    def _preparar_csv(self):
        """Crea ambos archivos con cabeceras si no existen."""
        if not os.path.exists(self.archivo):
            with open(self.archivo, 'w', newline='') as f:
                writer = csv.writer(f)
                cabecera = [f"tick_{i}" for i in range(120)] + ["direccion", "resultado"]
                writer.writerow(cabecera)

        if not os.path.exists(self.archivo_features):
            with open(self.archivo_features, 'w', newline='') as f:
                writer = csv.writer(f)
                writer.writerow(CABECERA_DATASET_IA)

    def guardar_ejemplo(self, ticks: list, direccion: str, resultado: str) -> None:
        """Guarda los últimos 120 ticks crudos (auditoría)."""
        if len(ticks) < 120:
            print(f"⚠️ Muestra descartada: {len(ticks)}/120 ticks")
            return
        with open(self.archivo, 'a', newline='') as f:
            writer = csv.writer(f)
            writer.writerow(ticks[-120:] + [direccion, resultado])

    def guardar_features_ejemplo(self, feats: list, direccion: str, resultado: str) -> None:
        """Guarda las 20 features procesadas + etiqueta para entrenar la IA."""
        if feats is None or len(feats) != 20:
            return
        etiqueta  = 1 if resultado == 'W' else 0
        dir_enc   = 1 if direccion == 'CALL' else 0
        with open(self.archivo_features, 'a', newline='') as f:
            writer = csv.writer(f)
            writer.writerow(feats + [dir_enc, etiqueta])