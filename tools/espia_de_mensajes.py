import json
import base64
import time
from selenium import webdriver
from selenium.webdriver.chrome.options import Options

def escanear_tripas_broker():
    chrome_options = Options()
    chrome_options.add_experimental_option("debuggerAddress", "127.0.0.1:9222")
    chrome_options.set_capability('goog:loggingPrefs', {'performance': 'ALL'})
    
    try:
        driver = webdriver.Chrome(options=chrome_options)
        driver.execute_cdp_cmd('Network.enable', {})
        print("🕵️ MODO ESPÍA ACTIVADO. Capturando flujo de datos...")
        print("--------------------------------------------------")
    except Exception as e:
        print(f"❌ Error al conectar: {e}")
        return

    while True:
        try:
            logs = driver.get_log('performance')
            for entry in logs:
                msg = json.loads(entry['message'])['message']
                
                if msg['method'] == 'Network.webSocketFrameReceived':
                    payload = msg['params']['response']['payloadData']
                    
                    # Decodificamos el mensaje que viene del servidor
                    try:
                        raw_data = base64.b64decode(payload).decode('utf-8', errors='ignore')
                    except:
                        raw_data = payload

                    # Si el mensaje parece tener un precio (puntos y números)
                    if "." in raw_data and len(raw_data) > 5:
                        print(f"📦 RECIBIDO: {raw_data}")

            time.sleep(0.1) # Pausa mínima para no saturar la CPU
        except KeyboardInterrupt:
            print("\n🛑 Escaneo finalizado por el usuario.")
            break

if __name__ == "__main__":
    escanear_tripas_broker()