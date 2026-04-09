import time
from perception.browser_eye import BrowserEye

def verificar_vision_natural():
    print("🔬 INICIANDO TEST DE CONEXIÓN AL NAVEGADOR...")
    print("-------------------------------------------")
    
    try:
        # Intentamos conectar con la sesión de Chromium abierta
        ojo = BrowserEye()
        print("✅ Enlace con Chromium establecido.")
        print("Capturando 10 lecturas de precio...\n")
        
        lecturas_exitosas = 0
        for i in range(1, 11):
            precio = ojo.get_price()
            
            if precio:
                print(f"  [{i}/10] Precio capturado: $ {precio:.5f}")
                lecturas_exitosas += 1
            else:
                print(f"  [{i}/10] ❌ ERROR: No se detecta el precio en la página.")
                print("      👉 Revisa que la pestaña del broker sea la ACTIVA.")
            
            time.sleep(1) # Un segundo entre lecturas para comparar con la pantalla
            
        print("\n-------------------------------------------")
        if lecturas_exitosas > 0:
            print(f"✅ TEST FINALIZADO: {lecturas_exitosas}/10 lecturas correctas.")
            print("Si los números coinciden con tu broker, puedes iniciar el bot.")
        else:
            print("❌ TEST FALLIDO: El bot no puede leer el dato.")
            print("Posible causa: El 'selector' del precio ha cambiado.")

    except Exception as e:
        print(f"❌ ERROR CRÍTICO: {e}")
        print("\nRecuerda que Chromium debe estar abierto con:")
        print("chromium-browser --remote-debugging-port=9222")

if __name__ == "__main__":
    verificar_vision_natural()