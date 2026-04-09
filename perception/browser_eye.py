import base64
import json
import time
from config import config as cfg
from selenium import webdriver
from selenium.webdriver.chrome.options import Options

class BrowserEye:
    def __init__(self):
        # Configuración para conectar al Chromium abierto en el puerto 9222
        chrome_options = Options()
        chrome_options.add_experimental_option("debuggerAddress", "127.0.0.1:9222")
        chrome_options.set_capability('goog:loggingPrefs', {'performance': 'ALL'})
        
        try:
            self.driver = webdriver.Chrome(options=chrome_options)
            self.driver.execute_cdp_cmd('Network.enable', {})
            self.activo_esperado = cfg.ACTIVO_ID
            self.ultimo_precio = None
        except Exception as e:
            print(f"❌ Error de conexión: ¿Está el navegador abierto en el puerto 9222? {e}")
            raise e

    def verificar_activo_real(self):
        """Verifica si el par en la pestaña coincide con el configurado."""
        try:
            titulo_navegador = self.driver.title.lower()
            # Limpiamos nombres para comparar (ej: 'audusd_otc' -> 'audusd')
            id_limpio = self.activo_esperado.lower().replace('_otc', '').replace('/', '')
            
            if id_limpio in titulo_navegador.replace('/', ''):
                return True
            else:
                print(f"⚠️ Par incorrecto. Visto: '{titulo_navegador}' | Esperado: '{self.activo_esperado}'")
                return False
        except Exception as e:
            print(f"❌ Error al leer título: {e}")
            return False

    def get_price(self):
        """Extrae el precio del WebSocket filtrando por el activo de config.py."""
        try:
            for _ in range(3):
                logs = self.driver.get_log('performance')
                for entry in logs:
                    msg_data = json.loads(entry['message'])['message']
                    if msg_data['method'] == 'Network.webSocketFrameReceived':
                        payload = msg_data['params']['response']['payloadData']

                        try:
                            decoded = base64.b64decode(payload).decode('utf-8', errors='ignore')
                            # Filtramos por el ID del activo configurado
                            if self.activo_esperado in decoded:
                                data = json.loads(decoded)
                                # Extraemos el precio (tercer elemento de la lista según el debug)
                                if isinstance(data, list) and data and isinstance(data[0], (list, tuple)) and len(data[0]) >= 3:
                                    if data[0][0] == self.activo_esperado:
                                        self.ultimo_precio = float(data[0][2])
                                        return self.ultimo_precio
                        except (ValueError, TypeError, KeyError, IndexError, json.JSONDecodeError):
                            continue

                time.sleep(0.01)
            return self.ultimo_precio
        except (ValueError, TypeError, KeyError, IndexError, json.JSONDecodeError):
            return self.ultimo_precio
        except Exception as e:
            print(f"⚠️ Error leyendo WebSocket: {e}")
            return self.ultimo_precio