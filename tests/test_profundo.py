import time
from perception.browser_eye import BrowserEye

def deep_scan_test():
    print("🔍 INICIANDO ESCANEO PROFUNDO...")
    ojo = BrowserEye()
    
    # Verificamos cuántas ventanas y marcos detecta
    handles = ojo.driver.window_handles
    print(f"📂 Ventanas abiertas: {len(handles)}")
    
    for _ in range(10):
        precio = ojo.get_price()
        if precio:
            print(f"🎯 PRECIO DETECTADO: $ {precio}")
        else:
            print("❌ Buscando... (Asegúrate de que el gráfico esté visible)")
        time.sleep(1)

if __name__ == "__main__":
    deep_scan_test()