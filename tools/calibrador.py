import pyautogui
import json
import base64
import time
import re
import os
from selenium import webdriver
from selenium.webdriver.chrome.options import Options

def capturar_punto(mensaje):
    print(f"\n{mensaje}")
    print("⚠️  Mueve el ratón al punto y luego pulsa ENTER aquí en la terminal.")
    input("👉 Esperando ENTER...")
    punto = list(pyautogui.position())
    print(f"✅ Capturado: {punto}")
    return punto

def escanear_id_websocket():
    print("\n" + "="*40 + "\nPASO 3: ESCANEANDO SEÑAL DE RED\n" + "="*40)
    chrome_options = Options()
    chrome_options.add_experimental_option("debuggerAddress", "127.0.0.1:9222")
    chrome_options.set_capability('goog:loggingPrefs', {'performance': 'ALL'})
    
    try:
        driver = webdriver.Chrome(options=chrome_options)
        driver.execute_cdp_cmd('Network.enable', {})
        conteo_ids = {}
        print("⏳ Escuchando 5 segundos... ¡Mueve el gráfico ahora!")
        fin = time.time() + 5
        while time.time() < fin:
            logs = driver.get_log('performance')
            for entry in logs:
                msg = json.loads(entry['message'])['message']
                if msg['method'] == 'Network.webSocketFrameReceived':
                    payload = msg['params']['response']['payloadData']
                    try:
                        data = base64.b64decode(payload).decode('utf-8', errors='ignore')
                        ids = re.findall(r'"([^"]*)"', data)
                        for id_p in ids:
                            if len(id_p) > 3 and "." not in id_p:
                                conteo_ids[id_p] = conteo_ids.get(id_p, 0) + 1
                    except: continue
        return max(conteo_ids, key=conteo_ids.get) if conteo_ids else "desconocido"
    except: return "error"

def actualizar_config(z_segura_tl, z_segura_br, z_par_tl, z_par_br, id_ws):
    ruta_config = "/media/argos/chemita/argos_bot/config/config.py"
    
    with open(ruta_config, "r") as f:
        lineas = f.readlines()

    with open(ruta_config, "w") as f:
        for linea in lineas:
            # Actualización de Zona Segura (Clics)
            if "ZONA_SEGURA_TL =" in linea:
                f.write(f"ZONA_SEGURA_TL = {z_segura_tl}\n")
            elif "ZONA_SEGURA_BR =" in linea:
                f.write(f"ZONA_SEGURA_BR = {z_segura_br}\n")
            # Actualización de Zona del Par (Lectura Visual)
            elif "ZONA_PAR_TL =" in linea:
                f.write(f"ZONA_PAR_TL = {z_par_tl}\n")
            elif "ZONA_PAR_BR =" in linea:
                f.write(f"ZONA_PAR_BR = {z_par_br}\n")
            # Actualización de ID de Red
            elif "ACTIVO_ID =" in linea:
                f.write(f'ACTIVO_ID = "{id_ws}"\n')
            else:
                f.write(linea)
    print(f"\n✨ Configuración guardada con éxito en {ruta_config}")

if __name__ == "__main__":
    print("🚀 INICIANDO CALIBRACIÓN INTEGRAL...")
    
    # 1. Zona Segura
    print("\n--- PASO 1: ÁREA DE CLIC (GRÁFICO) ---")
    tl_s = capturar_punto("📍 Pon el ratón en la esquina SUP. IZQ. del gráfico.")
    br_s = capturar_punto("📍 Pon el ratón en la esquina INF. DER. del gráfico.")
    
    # 2. Zona del Par
    print("\n--- PASO 2: ÁREA DEL NOMBRE DEL PAR (LECTURA) ---")
    tl_p = capturar_punto("📍 Pon el ratón en la esquina SUP. IZQ. del NOMBRE del par.")
    br_p = capturar_punto("📍 Pon el ratón en la esquina INF. DER. del NOMBRE del par.")
    
    # 3. WebSocket
    id_red = escanear_id_websocket()
    
    # Guardar todo
    actualizar_config(tl_s, br_s, tl_p, br_p, id_red)