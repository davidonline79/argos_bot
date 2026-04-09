#!/usr/bin/env python3
"""Espia completo de WebSocket usando logs CDP de Chrome via Selenium.

Uso rapido:
    python tools/espia_de_mensajes.py

Opciones utiles:
    python tools/espia_de_mensajes.py --filtro AUDUSD_otc
    python tools/espia_de_mensajes.py --guardar logs/ws_dump.jsonl
"""

import argparse
import base64
import json
import time
from datetime import datetime

from selenium import webdriver
from selenium.webdriver.chrome.options import Options


INTERESANTES = {
    "Network.webSocketCreated",
    "Network.webSocketWillSendHandshakeRequest",
    "Network.webSocketHandshakeResponseReceived",
    "Network.webSocketFrameSent",
    "Network.webSocketFrameReceived",
    "Network.webSocketFrameError",
    "Network.webSocketClosed",
}


def _to_iso(ts=None):
    if ts is None:
        return datetime.now().isoformat(timespec="milliseconds")
    return datetime.fromtimestamp(ts).isoformat(timespec="milliseconds")


def _safe_json_loads(text):
    try:
        return json.loads(text)
    except (TypeError, ValueError):
        return None


def _decode_payload(payload, opcode):
    if payload is None:
        return None

    if opcode == 2:
        try:
            raw = base64.b64decode(payload)
            return {
                "tipo": "binario_base64",
                "bytes": len(raw),
                "base64": payload,
            }
        except (ValueError, TypeError):
            return {
                "tipo": "binario",
                "base64": payload,
            }

    text = payload
    as_json = _safe_json_loads(text)
    return as_json if as_json is not None else text


def _normalizar_evento(msg, request_urls):
    method = msg.get("method")
    params = msg.get("params", {})
    req_id = params.get("requestId")

    if method == "Network.webSocketCreated":
        request_urls[req_id] = params.get("url")
        return {
            "ts": _to_iso(params.get("timestamp")),
            "evento": "ws_created",
            "request_id": req_id,
            "url": params.get("url"),
            "initiator": params.get("initiator"),
        }

    if method == "Network.webSocketWillSendHandshakeRequest":
        return {
            "ts": _to_iso(params.get("timestamp")),
            "evento": "ws_handshake_request",
            "request_id": req_id,
            "url": request_urls.get(req_id),
            "headers": params.get("request", {}).get("headers", {}),
        }

    if method == "Network.webSocketHandshakeResponseReceived":
        response = params.get("response", {})
        return {
            "ts": _to_iso(params.get("timestamp")),
            "evento": "ws_handshake_response",
            "request_id": req_id,
            "url": request_urls.get(req_id),
            "status": response.get("status"),
            "status_text": response.get("statusText"),
            "headers": response.get("headers", {}),
        }

    if method in {"Network.webSocketFrameSent", "Network.webSocketFrameReceived"}:
        frame = params.get("response", {})
        opcode = frame.get("opcode")
        payload = frame.get("payloadData")
        return {
            "ts": _to_iso(params.get("timestamp")),
            "evento": "ws_frame_sent" if method.endswith("Sent") else "ws_frame_received",
            "request_id": req_id,
            "url": request_urls.get(req_id),
            "opcode": opcode,
            "mask": frame.get("mask"),
            "payload": _decode_payload(payload, opcode),
        }

    if method == "Network.webSocketFrameError":
        return {
            "ts": _to_iso(params.get("timestamp")),
            "evento": "ws_frame_error",
            "request_id": req_id,
            "url": request_urls.get(req_id),
            "error_message": params.get("errorMessage"),
        }

    if method == "Network.webSocketClosed":
        return {
            "ts": _to_iso(params.get("timestamp")),
            "evento": "ws_closed",
            "request_id": req_id,
            "url": request_urls.get(req_id),
        }

    return None


def _coincide_filtro(evento, filtro):
    if not filtro:
        return True
    as_text = json.dumps(evento, ensure_ascii=False, default=str).lower()
    return filtro.lower() in as_text


def espiar_websocket_completo(debugger_address, filtro=None, guardar=None, intervalo=0.05):
    chrome_options = Options()
    chrome_options.add_experimental_option("debuggerAddress", debugger_address)
    chrome_options.set_capability("goog:loggingPrefs", {"performance": "ALL"})

    try:
        driver = webdriver.Chrome(options=chrome_options)
        driver.execute_cdp_cmd("Network.enable", {})
    except Exception as exc:
        print(f"Error al conectar con Chrome ({debugger_address}): {exc}")
        print("Asegurate de abrir Chrome con --remote-debugging-port=9222")
        return

    request_urls = {}
    out_file = open(guardar, "a", encoding="utf-8") if guardar else None

    print("Modo espia WebSocket activo")
    print(f"Debugger: {debugger_address}")
    if filtro:
        print(f"Filtro: {filtro}")
    if guardar:
        print(f"Guardando JSONL en: {guardar}")
    print("Ctrl+C para detener")

    try:
        while True:
            logs = driver.get_log("performance")
            for entry in logs:
                raw = _safe_json_loads(entry.get("message"))
                if not raw:
                    continue
                msg = raw.get("message", {})
                method = msg.get("method")
                if method not in INTERESANTES:
                    continue

                evento = _normalizar_evento(msg, request_urls)
                if not evento or not _coincide_filtro(evento, filtro):
                    continue

                line = json.dumps(evento, ensure_ascii=False, default=str)
                print(line)
                if out_file:
                    out_file.write(line + "\n")
                    out_file.flush()

            time.sleep(intervalo)

    except KeyboardInterrupt:
        print("Detenido por usuario")
    finally:
        if out_file:
            out_file.close()


def main():
    parser = argparse.ArgumentParser(description="Lee todo el trafico WebSocket desde Chrome remoto")
    parser.add_argument(
        "--debugger",
        default="127.0.0.1:9222",
        help="Direccion host:puerto de Chrome con remote debugging",
    )
    parser.add_argument("--filtro", default=None, help="Texto para filtrar eventos")
    parser.add_argument("--guardar", default=None, help="Archivo JSONL de salida")
    parser.add_argument("--intervalo", type=float, default=0.05, help="Polling en segundos")
    args = parser.parse_args()

    espiar_websocket_completo(
        debugger_address=args.debugger,
        filtro=args.filtro,
        guardar=args.guardar,
        intervalo=args.intervalo,
    )


if __name__ == "__main__":
    main()