import base64
import json
import os
import re
import time
from config import config as cfg
from selenium import webdriver
from selenium.common.exceptions import SessionNotCreatedException
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.chrome.service import Service


class BrowserEye:
    def __init__(self):
        # Configuración para conectar al navegador abierto con remote debugging.
        debugger_address = os.getenv(
            "ARGOS_DEBUGGER_ADDRESS",
            getattr(cfg, "ARGOS_DEBUGGER_ADDRESS", "127.0.0.1:9222"),
        )
        chrome_options = Options()
        chrome_options.add_experimental_option("debuggerAddress", debugger_address)
        chrome_options.set_capability('goog:loggingPrefs', {'performance': 'ALL'})

        chromedriver_path = os.getenv("CHROMEDRIVER_PATH", "").strip()
        service = Service(executable_path=chromedriver_path) if chromedriver_path else None

        try:
            self.driver = webdriver.Chrome(options=chrome_options, service=service)
            self.driver.execute_cdp_cmd('Network.enable', {})
            self.activo_esperado = cfg.ACTIVO_ID
            self.ultimo_precio = None
            self.activos_ws_vistos = set()
        except SessionNotCreatedException as e:
            msg = str(e)
            driver_ver = re.search(r"only supports Chrome version\s+(\d+)", msg)
            browser_ver = re.search(r"Current browser version is\s+([0-9.]+)", msg)
            driver_major = driver_ver.group(1) if driver_ver else "?"
            browser_full = browser_ver.group(1) if browser_ver else "?"

            print("❌ Error de versión entre ChromeDriver y navegador remoto")
            print(f"   - Driver soporta: {driver_major}")
            print(f"   - Navegador en {debugger_address}: {browser_full}")
            print("\nSolución rápida:")
            print(f"1) Cierra el navegador que abrió el puerto {debugger_address}")
            print("2) Abre Chromium del sistema (misma versión que chromedriver):")
            print(f"   /usr/bin/chromium --remote-debugging-port={debugger_address.split(':')[-1]} --user-data-dir=/tmp/argos-profile")
            print("3) Vuelve a lanzar: python3 main.py")
            print("\nAlternativa: export CHROMEDRIVER_PATH=/ruta/chromedriver_compatible")
            raise
        except Exception as e:
            print(f"❌ Error de conexión: ¿Está el navegador en {debugger_address}? {e}")
            raise

    def _normalizar_activo(self, texto):
        if not texto:
            return None
        limpio = str(texto).upper().replace('/', '').strip()
        if re.fullmatch(r"[A-Z]{6}", limpio):
            return f"{limpio}_OTC"
        if re.fullmatch(r"[A-Z]{6}_OTC", limpio):
            return limpio
        return None

    def _extraer_activos(self, obj, salida):
        if isinstance(obj, str):
            # Captura activos tipo AUDCAD_otc o AUD/CAD en texto libre.
            for m in re.findall(r"[A-Za-z]{3}/?[A-Za-z]{3}(?:_otc)?", obj):
                activo = self._normalizar_activo(m)
                if activo:
                    salida.add(activo)
            return

        if isinstance(obj, dict):
            for v in obj.values():
                self._extraer_activos(v, salida)
            return

        if isinstance(obj, (list, tuple)):
            for item in obj:
                self._extraer_activos(item, salida)

    def _registrar_activos_desde_payload(self, decoded):
        vistos = set()
        try:
            parsed = json.loads(decoded)
            self._extraer_activos(parsed, vistos)
        except (ValueError, TypeError, json.JSONDecodeError):
            self._extraer_activos(decoded, vistos)

        self.activos_ws_vistos.update(vistos)

    def confirmar_activo_en_websocket(self, activo, ventana_seg=1.0):
        """Confirma si el activo aparece en frames del WebSocket."""
        activo_norm = self._normalizar_activo(activo)
        if not activo_norm:
            return False

        if activo_norm in self.activos_ws_vistos:
            return True

        limite = time.time() + max(0.05, ventana_seg)
        while time.time() < limite:
            logs = self.driver.get_log('performance')
            for entry in logs:
                try:
                    msg_data = json.loads(entry['message'])['message']
                    if msg_data.get('method') != 'Network.webSocketFrameReceived':
                        continue

                    payload = msg_data.get('params', {}).get('response', {}).get('payloadData')
                    if not payload:
                        continue

                    try:
                        decoded = base64.b64decode(payload).decode('utf-8', errors='ignore')
                    except (ValueError, TypeError):
                        decoded = payload

                    self._registrar_activos_desde_payload(decoded)
                    if activo_norm in self.activos_ws_vistos:
                        return True
                except (ValueError, TypeError, KeyError, IndexError, json.JSONDecodeError):
                    continue

            time.sleep(0.02)

        return False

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
                            self._registrar_activos_desde_payload(decoded)
                            # Filtramos por el ID del activo configurado
                            activo_norm = self._normalizar_activo(self.activo_esperado)
                            if activo_norm and activo_norm in decoded.upper():
                                data = json.loads(decoded)
                                # Extraemos el precio (tercer elemento de la lista según el debug)
                                if isinstance(data, list) and data and isinstance(data[0], (list, tuple)) and len(data[0]) >= 3:
                                    data_activo = self._normalizar_activo(data[0][0])
                                    if data_activo == activo_norm:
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