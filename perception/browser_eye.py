import base64
import json
import os
import re
import threading
import time
import requests
import websocket
from config import config as cfg


class BrowserEye:
    def __init__(self):
        # Configuración para conectar al navegador abierto con remote debugging evitando Selenium
        debugger_address = os.getenv(
            "ARGOS_DEBUGGER_ADDRESS",
            getattr(cfg, "ARGOS_DEBUGGER_ADDRESS", "127.0.0.1:9222"),
        )
        self.debugger_address = debugger_address
        self.ws_url = None
        self.ws = None
        self.activo_esperado = cfg.ACTIVO_ID
        self.ultimo_precio = None
        self.activos_ws_vistos = set()
        self._ws_lock = threading.Lock()  # protege acceso concurrente al WebSocket

        self.conectar(max_intentos=3)

    def conectar(self, max_intentos: int = 1):
        """Conecta al navegador usando Chrome DevTools Protocol.

        Args:
            max_intentos: Número máximo de intentos si la conexión falla.
                          Un valor > 1 añade espera exponencial entre reintentos.
        """
        if self.ws:
            return
        ultimo_error = None
        for intento in range(1, max_intentos + 1):
            try:
                r = requests.get(f"http://{self.debugger_address}/json")
                r.raise_for_status()
                tabs = r.json()

                for tab in tabs:
                    if tab.get("type") == "page" and "webSocketDebuggerUrl" in tab:
                        self.ws_url = tab["webSocketDebuggerUrl"]
                        break

                if not self.ws_url:
                    raise Exception("No se encontró una pestaña válida para debuggearla automáticamente")

                self.ws = websocket.create_connection(self.ws_url)
                self.ws.settimeout(0.05)

                self.ws.send(json.dumps({"id": 1, "method": "Network.enable"}))
                return  # éxito
            except Exception as e:
                ultimo_error = e
                if intento < max_intentos:
                    espera = 0.5 * (2 ** (intento - 1))  # 0.5s, 1s, 2s...
                    print(
                        f"⚠️ Intento {intento}/{max_intentos} de conexión al navegador falló: {e}. "
                        f"Reintentando en {espera:.1f}s..."
                    )
                    time.sleep(espera)
        raise Exception(
            f"❌ No se pudo conectar al navegador en {self.debugger_address} "
            f"tras {max_intentos} intentos: {ultimo_error}"
        )

    def desconectar(self):
        if self.ws:
            try:
                self.ws.close()
            except:
                pass
            self.ws = None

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

    def _recibir_logs_network(self):
        """Descarga mensajes network acumulados del buffer WS usando websocket-client."""
        logs = []
        if not self.ws:
            return logs
        try:
            while True:
                msg = self.ws.recv()
                data = json.loads(msg)
                if data.get("method") == "Network.webSocketFrameReceived":
                    logs.append(data)
        except websocket.WebSocketTimeoutException:
            pass  # timeout esperado
        except websocket.WebSocketConnectionClosedException:
            self.ws = None # desconexion remota inesperada
            pass
        except OSError:
            self.ws = None # error de red
            pass
        
        return logs

    def confirmar_activo_en_websocket(self, activo, ventana_seg=1.0):
        activo_norm = self._normalizar_activo(activo)
        if not activo_norm:
            return False

        if activo_norm in self.activos_ws_vistos:
            return True

        limite = time.time() + max(0.05, ventana_seg)
        while time.time() < limite:
            logs = self._recibir_logs_network()
            for msg_data in logs:
                try:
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
        try:
            r = requests.get(f"http://{self.debugger_address}/json")
            tabs = r.json()
            titulo_navegador = ""
            for tab in tabs:
                if tab.get("url", "").startswith("http"):
                    # Asumimos que la pestaña con url http(s) es la de pocket option
                    titulo_navegador = tab.get("title", "").lower()
                    break

            id_limpio = self.activo_esperado.lower().replace('_otc', '').replace('/', '')
            
            if id_limpio in titulo_navegador.replace('/', ''):
                return True
            else:
                print(f"⚠️ Par incorrecto. Visto: '{titulo_navegador}' | Esperado: '{self.activo_esperado}'")
                return False
        except Exception as e:
            print(f"❌ Error al leer título vía HTTP: {e}")
            return False

    def get_price(self):
        with self._ws_lock:
            try:
                for _ in range(3):
                    logs = self._recibir_logs_network()
                    for msg_data in logs:
                        if msg_data.get('method') == 'Network.webSocketFrameReceived':
                            payload = msg_data.get('params', {}).get('response', {}).get('payloadData')
                            if not payload:
                                continue

                            try:
                                decoded = base64.b64decode(payload).decode('utf-8', errors='ignore')
                                self._registrar_activos_desde_payload(decoded)
                                activo_norm = self._normalizar_activo(self.activo_esperado)
                                if activo_norm and activo_norm in decoded.upper():
                                    data = json.loads(decoded)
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