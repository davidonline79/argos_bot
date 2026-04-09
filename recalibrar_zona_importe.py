#!/usr/bin/env python3
"""Script para recalibrar la zona de importe donde se abre la calculadora."""

import sys
import time
import pyautogui
from config.teclado_config import TECLADO_NUMERICO

def capturar_con_enter(instruccion=""):
    """Captura posición del ratón cuando presiona ENTER."""
    print(f"\n📍 {instruccion}")
    print("   Posiciona el ratón exactamente...")
    print("   Presiona ENTER cuando esté listo...")
    input()
    x, y = pyautogui.position()
    print(f"   ✅ Capturado: ({x}, {y})")
    return (x, y)

def main():
    print("=" * 60)
    print("🔧 RECALIBRACIÓN: Zona de Importe (donde abrir calculadora)")
    print("=" * 60)
    
    print("\n⚠️ Este script va a recalibrar la zona de importe")
    print("   donde se hace click para abrir la calculadora")
    print("\n🚀 Pasos:")
    print("   1. En la plataforma, ubica el campo del saldo/importe")
    print("   2. Posiciona el ratón en la ESQUINA SUPERIOR IZQUIERDA")
    print("      de ese campo")
    print("   3. Presiona ENTER")
    print("   4. Posiciona en la ESQUINA INFERIOR DERECHA")
    print("      del campo de importe")
    print("   5. Presiona ENTER")
    
    input("\n👉 Presiona ENTER cuando esté listo para empezar...")
    
    # Paso 1: Esquina superior izquierda
    x1, y1 = capturar_con_enter(
        "Esquina SUPERIOR IZQUIERDA del campo de importe"
    )
    
    # Paso 2: Esquina inferior derecha  
    x2, y2 = capturar_con_enter(
        "Esquina INFERIOR DERECHA del campo de importe"
    )
    
    # Calcular coordenadas y dimensiones
    left = min(x1, x2)
    top = min(y1, y2)
    width = abs(x2 - x1)
    height = abs(y2 - y1)
    
    print("\n" + "=" * 60)
    print("📐 Coordenadas calculadas:")
    print(f"   left:   {left}")
    print(f"   top:    {top}")
    print(f"   width:  {width}")
    print(f"   height: {height}")
    print("=" * 60)
    
    # Actualizar la configuración
    nueva_config = TECLADO_NUMERICO.copy()
    nueva_config['zona_importe'] = {
        'top': top,
        'left': left,
        'width': width,
        'height': height
    }
    
    # Guardar en el archivo
    print("\n💾 Guardando nueva configuración...")
    config_content = f"""# Configuración del teclado numérico (generada automáticamente)

TECLADO_NUMERICO = {repr(nueva_config)}
"""
    
    with open('config/teclado_config.py', 'w') as f:
        f.write(config_content)
    
    print("✅ Configuración guardada en config/teclado_config.py")
    
    print("\n" + "=" * 60)
    print("✅ Recalibración completada")
    print("   Nueva zona de importe:")
    print(f"   - Posición: ({left}, {top})")
    print(f"   - Tamaño: {width} × {height}")
    print("=" * 60)
    
    return 0

if __name__ == '__main__':
    sys.exit(main())
