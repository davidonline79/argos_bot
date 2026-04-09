import json, base64, time, sys, os
from selenium import webdriver
from selenium.webdriver.chrome.options import Options

def debug_señal():
    print("🕵️ MODO DIAGNÓSTICO ACTIVO")
    chrome_options = Options()
    chrome_options.add_experimental_option("debuggerAddress", "127.0.0.1:9222")
    chrome_options.set_capability('goog:loggingPrefs', {'performance': 'ALL'})
    
    try:
        driver = webdriver.Chrome(options=chrome_options)
        driver.execute_cdp_cmd('Network.enable', {})
        print("✅ Conectado. Esperando paquetes...")
    except Exception as e:
        print(f"❌ Error: {e}"); return

    for _ in range(50): # Solo miramos los próximos 50 mensajes
        logs = driver.get_log('performance')
        for entry in logs:
            msg = json.loads(entry['message'])['message']
            if msg['method'] == 'Network.webSocketFrameReceived':
                payload = msg['params']['response']['payloadData']
                try:
                    # Intentamos ver qué hay dentro
                    raw = base64.b64decode(payload).decode('utf-8', errors='ignore')
                    print(f"📦 DATOS: {raw[:100]}") # Imprime los primeros 100 caracteres
                except:
                    print(f"📦 BINARIO: {payload[:50]}")
        time.sleep(0.2)

if __name__ == "__main__":
    debug_señal()