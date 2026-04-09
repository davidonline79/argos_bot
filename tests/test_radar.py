import time
import sys
import os

# Añadimos la raíz al path para que encuentre la carpeta config
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from config import config as cfg
from perception.browser_eye import BrowserEye

def ejecutar_test_deteccion():
    print("🕵️ --- TEST DE RADAR Y PRECIOS --- 🕵️")
    print(f"📂 Archivo de configuración cargado desde: {cfg.__file__}")
    print(f"🎯 Activo a rastrear: {cfg.ACTIVO_ID}")
    print(f"📍 Zona visual del par: {cfg.ZONA_PAR_TL} a {cfg.ZONA_PAR_BR}")
    print("-" * 40)

    # Inicializamos el ojo (se conectará al Chromium por el puerto 9222)
    try:
        ojo = BrowserEye()
    except Exception as e:
        print(f"❌ ERROR: No se pudo conectar con el navegador. {e}")
        return

    print("\n🚀 ESCUCHANDO WEBSOCKET... (Presiona Ctrl+C para salir)")
    
    ultima_lectura = None
    
    try:
        while True:
            # Intentamos obtener el precio filtrado por el ACTIVO_ID
            precio_actual = ojo.get_price()
            
            if precio_actual:
                if precio_actual != ultima_lectura:
                    print(f"📈 [ALERTA DE TICK] -> {cfg.ACTIVO_ID} | Precio: {precio_actual:.5f}")
                    ultima_lectura = precio_actual
            else:
                # Si no hay precio, puede que el WebSocket esté enviando otros pares
                print("⏳ Buscando señal correcta en el flujo de datos...", end="\r")
            
            time.sleep(0.1) # Alta frecuencia para no perder ni un tick

    except KeyboardInterrupt:
        print("\n\n🛑 Test finalizado por el usuario.")

if __name__ == "__main__":
    ejecutar_test_deteccion()