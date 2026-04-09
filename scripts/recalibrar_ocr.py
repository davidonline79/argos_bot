#!/usr/bin/env python3
"""Script para recalibrar solo la zona de verificación OCR de la calculadora."""

import sys
import time
import pyautogui
from action.teclado_numerico import TecladoNumerico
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
    print("🔧 RECALIBRACIÓN: Zona de Verificación OCR")
    print("=" * 60)
    
    print("\n⚠️ Este script va a recalibrar SOLO la zona donde buscar")
    print("   la palabra 'Calculadora' para verificar que está abierta")
    print("\n🚀 Pasos:")
    print("   1. Abre la calculadora en la plataforma")
    print("   2. Posiciona el ratón en la ESQUINA SUPERIOR IZQUIERDA")
    print("      donde aparece 'Calculadora'")
    print("   3. Presiona ENTER")
    print("   4. Posiciona en la ESQUINA INFERIOR DERECHA")
    print("      del área con ese texto")
    print("   5. Presiona ENTER")
    
    input("\n👉 Presiona ENTER cuando esté listo para empezar...")
    
    # Paso 1: Esquina superior izquierda
    x1, y1 = capturar_con_enter(
        "Esquina SUPERIOR IZQUIERDA de donde dice 'Calculadora'"
    )
    
    # Paso 2: Esquina inferior derecha  
    x2, y2 = capturar_con_enter(
        "Esquina INFERIOR DERECHA de donde dice 'Calculadora'"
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
    nueva_config['verificacion_ocr']['zona_deteccion'] = {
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
    
    # Verificar que funciona
    print("\n🧪 Verificando que OCR puede detectar 'Calculadora'...")
    print("   (La calculadora debe estar abierta)")
    
    teclado = TecladoNumerico(config_teclado=nueva_config)
    time.sleep(0.5)
    
    if teclado.teclado_esta_abierto():
        print("✅ ¡OCR detectó correctamente 'Calculadora'!")
    else:
        print("⚠️ OCR no detectó 'Calculadora' - posiblemente la zona necesita ajuste")
    
    print("\n" + "=" * 60)
    print("✅ Recalibración completada")
    print("=" * 60)
    
    return 0

if __name__ == '__main__':
    sys.exit(main())
