"""Grabador de operaciones usando ffmpeg (pantalla en background)."""

import subprocess
import threading
import time
from pathlib import Path
from datetime import datetime


class GrabadorOperacion:
    """Captura video de cada operación sin bloquear el flujo principal."""

    def __init__(self, carpeta_salida: str = "logs/videos_operaciones"):
        self.carpeta_salida = Path(carpeta_salida)
        self.carpeta_salida.mkdir(parents=True, exist_ok=True)
        self._session_id = datetime.now().strftime("sesion_%Y%m%d_%H%M%S")
        self.carpeta_sesion = self.carpeta_salida / self._session_id
        self.carpeta_sesion.mkdir(parents=True, exist_ok=True)
        self._proceso = None
        self._archivo_actual = None
        self._inicio_grabacion_ts = None
        self._lock = threading.Lock()
        print(f"📁 Carpeta de sesión de videos: {self.carpeta_sesion}")

    def iniciar(self, par: str, senal: str, stake: float, adelanto_seg: float = 2.0) -> None:
        """Inicia grabación con nombre descriptivo.

        Args:
            par: Nombre del par (ej: AUDCAD_otc)
            senal: CALL o PUT
            stake: Importe de la operación
            adelanto_seg: Segundos a grabar ANTES de la operación (default 2s)
        """
        with self._lock:
            if self._proceso is not None:
                print("⚠️ Ya hay una grabación activa. Cancélala primero.")
                return

            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            s_fmt = f"{stake:.0f}" if stake == int(stake) else f"{stake:.2f}"
            nombre_archivo = f"{timestamp}_{par}_{senal}_{s_fmt}_GRAB.mp4"
            archivo_path = self.carpeta_sesion / nombre_archivo

            self._archivo_actual = archivo_path
            self._inicio_grabacion_ts = time.time()

            # Importar config para obtener zona de grabación
            from config import config as cfg
            zona_tl = getattr(cfg, 'ZONA_GRABAR_TL', [0, 0])
            zona_br = getattr(cfg, 'ZONA_GRABAR_BR', [1920, 1080])

            # Inicia ffmpeg en thread para no bloquear
            threading.Thread(
                target=self._grabar_pantalla,
                args=(str(archivo_path), adelanto_seg, zona_tl, zona_br),
                daemon=True,
                name="GRABADOR-FFMPEG",
            ).start()

            print(f"🎬 Grabación iniciada: {nombre_archivo}")

    def _grabar_pantalla(self, ruta_archivo: str, adelanto_seg: float, zona_tl: list = None, zona_br: list = None) -> None:
        """Thread que ejecuta ffmpeg para grabar.
        
        Args:
            ruta_archivo: Ruta donde guardar el video
            adelanto_seg: Segundos de adelanto (unused en este método)
            zona_tl: [x, y] esquina superior izquierda
            zona_br: [x, y] esquina inferior derecha
        """
        try:
            # Valores por defecto si no se pasan
            tl = zona_tl or [0, 0]
            br = zona_br or [1920, 1080]
            
            # Calcular dimensiones de la zona
            x = int(tl[0])
            y = int(tl[1])
            width = int(br[0]) - x
            height = int(br[1]) - y
            
            # Validar que las dimensiones sean positivas
            if width <= 0 or height <= 0:
                print(f"⚠️ Zona de grabación inválida: {width}x{height}. Usando pantalla completa.")
                width, height = 1920, 1080
                x, y = 0, 0
            
            cmd = [
                "ffmpeg",
                "-f", "x11grab",
                "-video_size", f"{width}x{height}",
                "-framerate", "30",
                "-i", f":0+{x},{y}",
                "-c:v", "libx264",
                "-preset", "ultrafast",
                "-crf", "28",
                "-y",
                ruta_archivo,
            ]

            self._proceso = subprocess.Popen(
                cmd,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
            )
        except FileNotFoundError:
            print("❌ ffmpeg no encontrado. Instala: sudo apt install ffmpeg")
        except Exception as exc:
            print(f"❌ Error iniciando ffmpeg: {exc}")

    def detener(self, resultado: str = "?", retraso_post_seg: float = 3.0,
                duracion_total_objetivo_seg: float | None = None) -> str:
        """Detiene grabación después de esperar retraso_post_seg.

        Args:
            resultado: W/L/E (se usa para renombrar el archivo)
            retraso_post_seg: Segundos extra post-operación si no se define objetivo total
            duracion_total_objetivo_seg: Duración TOTAL objetivo del video desde iniciar()

        Returns:
            Ruta completa del archivo grabado
        """
        with self._lock:
            if self._proceso is None:
                return ""

            # Espera exacta para cumplir duración total objetivo cuando se especifica.
            if duracion_total_objetivo_seg is not None and self._inicio_grabacion_ts is not None:
                transcurrido = time.time() - self._inicio_grabacion_ts
                restante = float(duracion_total_objetivo_seg) - float(transcurrido)
                if restante > 0:
                    time.sleep(restante)
            else:
                time.sleep(retraso_post_seg)

            # Detener ffmpeg
            try:
                self._proceso.terminate()
                self._proceso.wait(timeout=5.0)
            except subprocess.TimeoutExpired:
                self._proceso.kill()
            except Exception:
                pass

            archivo_actual = self._archivo_actual
            self._proceso = None
            self._archivo_actual = None
            self._inicio_grabacion_ts = None

            # Renombrar para incluir resultado
            if archivo_actual and archivo_actual.exists():
                nombre_original = archivo_actual.name
                nombre_final = nombre_original.replace("_GRAB.mp4", f"_{resultado}.mp4")
                archivo_final = archivo_actual.parent / nombre_final

                try:
                    archivo_actual.rename(archivo_final)
                    print(f"✅ Video guardado: {nombre_final}")
                    return str(archivo_final)
                except Exception as exc:
                    print(f"⚠️ Error renombrando video: {exc}")
                    return str(archivo_actual)

        return ""

    def esta_grabando(self) -> bool:
        """Devuelve True si hay una grabación activa."""
        with self._lock:
            return self._proceso is not None and self._proceso.poll() is None
