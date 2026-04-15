#!/usr/bin/env python3
"""Calibración de zonas de botones CALL y PUT para hover previo al disparo.

Uso:
    python tools/calibrar_botones_disparo.py

Proceso:
    1. Abre la plataforma del broker en pantalla con la operativa visible.
    2. Apunta con el ratón a las dos esquinas de cada botón.
    3. El script captura una imagen del área y la muestra para confirmar.
    4. Si confirmas, guarda las zonas en config.json como ZONA_BOTON_CALL
       y ZONA_BOTON_PUT.

Una vez calibrado, el bot moverá el cursor al botón CALL/PUT antes de
cada disparo con un titubeo natural de mano antes de usar el atajo de teclado.
"""

import json
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

try:
    import mss
    import numpy as np
    import cv2
    import pyautogui
except ImportError as e:
    print(f"❌ Dependencia no disponible: {e}")
    sys.exit(1)

CONFIG_PATH = os.path.join(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
    "config", "config.json"
)
PREVIEW_PATH = os.path.join(
    os.path.dirname(os.path.abspath(__file__)),
    "_preview_boton_disparo.png"
)


# ─────────────────────────────────────────── helpers

def cargar_config():
    if os.path.exists(CONFIG_PATH):
        with open(CONFIG_PATH, "r") as f:
            return json.load(f)
    return {}


def guardar_config(cfg_data):
    os.makedirs(os.path.dirname(CONFIG_PATH), exist_ok=True)
    with open(CONFIG_PATH, "w") as f:
        json.dump(cfg_data, f, indent=4, ensure_ascii=False)


def pedir_esquina(etiqueta: str, descripcion: str) -> tuple[int, int]:
    """Espera a que el usuario posicione el ratón y pulse Enter."""
    print(f"\n  {etiqueta}  {descripcion}")
    print("  Mueve el ratón a esa posición y pulsa ENTER ↵")
    input("  > ")
    x, y = pyautogui.position()
    print(f"  ✓ Capturado: ({x}, {y})")
    return x, y


def capturar_zona(zona: dict) -> np.ndarray:
    with mss.mss() as sct:
        img = np.array(sct.grab(zona))
    return img


def mostrar_preview(img: np.ndarray, titulo: str):
    """Guarda preview en disco y lo abre con el visor del sistema."""
    # Recortar canal alpha si existe
    if img.shape[2] == 4:
        img_bgr = cv2.cvtColor(img, cv2.COLOR_BGRA2BGR)
    else:
        img_bgr = img

    # Escalar si es muy pequeño para verlo bien
    h, w = img_bgr.shape[:2]
    if h < 60 or w < 80:
        scale = max(3, 120 // min(h, w))
        img_bgr = cv2.resize(img_bgr, (w * scale, h * scale),
                              interpolation=cv2.INTER_NEAREST)

    # Dibujar recuadro verde al rededor
    cv2.rectangle(img_bgr, (0, 0), (img_bgr.shape[1]-1, img_bgr.shape[0]-1),
                  (0, 220, 60), 2)

    fname = PREVIEW_PATH.replace(".png", f"_{titulo.lower()}.png")
    cv2.imwrite(fname, img_bgr)
    print(f"  📷 Preview guardado: {fname}")

    # Intentar abrir con visor de imágenes del sistema
    os.system(f"xdg-open '{fname}' 2>/dev/null &")
    time.sleep(0.8)  # dar tiempo al visor


def calcular_zona(tl: tuple, br: tuple) -> dict:
    x_tl, y_tl = tl
    x_br, y_br = br
    return {
        "top":    min(y_tl, y_br),
        "left":   min(x_tl, x_br),
        "width":  abs(x_br - x_tl),
        "height": abs(y_br - y_tl),
    }


def calibrar_boton(nombre: str, color_emoji: str) -> dict | None:
    """Flujo completo de calibración para un botón (CALL o PUT)."""
    linea = "─" * 55
    print(f"\n{linea}")
    print(f"  {color_emoji}  CALIBRANDO BOTÓN {nombre}")
    print(linea)
    print(f"\n  Asegúrate de ver el botón {nombre} en la plataforma.")
    print("  Vas a marcar sus dos esquinas opuestas.\n")

    tl = pedir_esquina("1️⃣ ", f"ESQUINA SUPERIOR IZQUIERDA del botón {nombre}:")
    br = pedir_esquina("2️⃣ ", f"ESQUINA INFERIOR DERECHA del botón {nombre}:")

    zona = calcular_zona(tl, br)

    if zona["width"] <= 0 or zona["height"] <= 0:
        print("  ❌ Zona inválida (ancho/alto = 0). ¿Las esquinas son iguales?")
        return None

    print(f"\n  📐 Zona calculada:")
    print(f"      top={zona['top']}, left={zona['left']}, "
          f"width={zona['width']}, height={zona['height']}")

    # Capturar y mostrar preview
    print("\n  🔍 Capturando previsualización...")
    time.sleep(0.3)
    img = capturar_zona(zona)
    mostrar_preview(img, nombre)

    print(f"\n  Revisa la imagen del botón {nombre} en el visor.")
    confirmar = input("  ¿La zona es correcta? [S/N]: ").strip().upper()
    if confirmar != "S":
        print("  ↩ Zona descartada. Repite el proceso.")
        return None

    return zona


# ─────────────────────────────────────────── main

def main():
    print()
    print("=" * 60)
    print("   CALIBRACIÓN DE BOTONES CALL y PUT — Argos Bot")
    print("=" * 60)
    print("""
Qué hace este calibrador:
  • Captura las zonas exactas de los botones CALL (▲) y PUT (▼)
    en la pantalla del broker.
  • Las guarda en config.json como ZONA_BOTON_CALL y ZONA_BOTON_PUT.
  • A partir de ahí, antes de cada disparo el bot mueve el cursor
    al botón correcto con un titubeo natural de mano.

Instrucciones previas:
  1. Abre la plataforma del broker (Pocket Option u otro).
  2. Navega a la pantalla de operativa con los botones CALL/PUT visibles.
  3. NO muevas la ventana del broker durante la calibración.
""")
    input("Pulsa ENTER cuando estés listo...")

    cfg = cargar_config()

    zonas_guardadas = {}

    # ── CALL (verde / ▲)
    while True:
        zona_call = calibrar_boton("CALL", "🟢")
        if zona_call is not None:
            zonas_guardadas["ZONA_BOTON_CALL"] = zona_call
            print("  ✅ CALL listo.")
            break
        reintentar = input("  ¿Reintentar? [S/N]: ").strip().upper()
        if reintentar != "S":
            print("  ⚠️  Botón CALL no calibrado. Se omitirá el hover para CALL.")
            break

    print()

    # ── PUT (rojo / ▼)
    while True:
        zona_put = calibrar_boton("PUT", "🔴")
        if zona_put is not None:
            zonas_guardadas["ZONA_BOTON_PUT"] = zona_put
            print("  ✅ PUT listo.")
            break
        reintentar = input("  ¿Reintentar? [S/N]: ").strip().upper()
        if reintentar != "S":
            print("  ⚠️  Botón PUT no calibrado. Se omitirá el hover para PUT.")
            break

    # ── Resumen antes de guardar
    print("\n" + "=" * 60)
    print("  RESUMEN DE CALIBRACIÓN")
    print("=" * 60)
    for clave, zona in zonas_guardadas.items():
        print(f"\n  {clave}:")
        print(f"    top={zona['top']}, left={zona['left']}, "
              f"width={zona['width']}, height={zona['height']}")

    if not zonas_guardadas:
        print("\n  ❌ No se calibró ningún botón. Saliendo sin guardar.")
        sys.exit(0)

    print()
    guardar = input("💾 ¿Guardar en config.json? [S/N]: ").strip().upper()
    if guardar != "S":
        print("❌ Cancelado. No se guardó nada.")
        sys.exit(0)

    cfg.update(zonas_guardadas)
    guardar_config(cfg)

    print()
    print("✅ Zonas guardadas correctamente en config/config.json")
    for clave in zonas_guardadas:
        print(f"   {clave} ✓")
    print()
    print("El bot activará el hover con titubeo en el próximo arranque.")
    print("Para volver al modo anterior (foco en zona segura), pon")
    print('width/height a 0 en config.json para la zona que quieras desactivar.')
    print()

    # Limpiar previews
    for nombre in ("CALL", "PUT"):
        fname = PREVIEW_PATH.replace(".png", f"_{nombre.lower()}.png")
        if os.path.exists(fname):
            os.remove(fname)


if __name__ == "__main__":
    main()
