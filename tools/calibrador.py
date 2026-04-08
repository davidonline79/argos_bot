import pyautogui
import json

def capturar_punto(mensaje):
    print(f"\n{mensaje}")
    input("👉 Coloca el ratón ahí y presiona ENTER en esta terminal... ")
    x, y = pyautogui.position()
    print(f"✅ ¡Capturado! Coordenadas: X={x}, Y={y}")
    return [x, y]

def iniciar_calibracion():
    print("🎯 --- CALIBRADOR DEL BÚNKER ARGOS (MODO ÁREA) --- 🎯")
    print("Importante: Mantén la ventana de esta terminal activa.")
    print("Mueve el ratón por encima del broker y presiona ENTER para capturar.")
    print("-" * 65)
    
    input("\n👉 Presiona ENTER cuando tengas el broker abierto y visible para empezar...")

    # 1. Calibrar Zona del Precio (El Ojo)
    print("\n" + "="*40)
    print("PASO 1: LA CAJA DEL PRECIO (EL OJO)")
    print("="*40)
    top_left = capturar_punto("📍 Coloca el ratón en la esquina SUPERIOR IZQUIERDA del precio.")
    bottom_right = capturar_punto("📍 Coloca el ratón en la esquina INFERIOR DERECHA del precio.")

    # 2. Calibrar Zona Segura (El Foco Aleatorio)
    print("\n" + "="*40)
    print("PASO 2: EL ÁREA SEGURA (EL FOCO ALEATORIO)")
    print("="*40)
    print("Vamos a trazar un rectángulo en un área vacía (fondo negro).")
    zona_segura_tl = capturar_punto("📍 Coloca el ratón en la esquina SUPERIOR IZQUIERDA del área segura.")
    zona_segura_br = capturar_punto("📍 Coloca el ratón en la esquina INFERIOR DERECHA del área segura.")

    # 3. Construir y guardar el JSON
    coords_data = {
        "zona_precio": {
            "top_left": top_left,
            "bottom_right": bottom_right
        },
        "zona_segura_grafico": {
            "top_left": zona_segura_tl,
            "bottom_right": zona_segura_br
        }
    }

    with open("coords.json", "w") as f:
        json.dump(coords_data, f, indent=4)

    print("\n" + "🌟" * 20)
    print("🎉 ¡CALIBRACIÓN COMPLETADA CON ÉXITO!")
    print("🌟" * 20)

if __name__ == "__main__":
    try:
        iniciar_calibracion()
    except KeyboardInterrupt:
        print("\n\n🛑 Calibración cancelada por el usuario.")