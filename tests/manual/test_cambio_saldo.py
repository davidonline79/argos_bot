#!/usr/bin/env python3
"""Script de prueba para validar el cambio de saldo con movimiento humanizado."""

import sys
import time
from action.teclado_numerico import TecladoNumerico
from config.teclado_config import TECLADO_NUMERICO

def main():
    print("=" * 60)
    print("🧪 TEST: Cambio de Saldo con Movimiento Humanizado")
    print("=" * 60)
    
    # Validar que la configuración existe
    print("\n1️⃣ Validando configuración del teclado...")
    if not TECLADO_NUMERICO:
        print("❌ No hay configuración de teclado")
        sys.exit(1)
    
    # Verificar zonas críticas
    requeridas = ['zona_importe', 'botones', 'verificacion_ocr']
    for zona in requeridas:
        if zona not in TECLADO_NUMERICO:
            print(f"❌ Falta zona: {zona}")
            sys.exit(1)
    
    print(f"✅ Configuración cargada correctamente")
    print(f"   - Zona de importe: {TECLADO_NUMERICO['zona_importe']}")
    print(f"   - Botones configurados: {len(TECLADO_NUMERICO['botones'])}")
    print(f"   - Zona OCR: {TECLADO_NUMERICO['verificacion_ocr']['zona_deteccion']}")
    
    # Crear instancia del teclado
    print("\n2️⃣ Inicializando teclado numérico...")
    teclado = TecladoNumerico(config_teclado=TECLADO_NUMERICO)
    print("✅ Teclado inicializado")
    
    # Mostrar instrucciones
    print("\n3️⃣ Instrucciones:")
    print("   ⏭️ El script va a:")
    print("      1. Mover el ratón hacia la zona de importe (¡mira cómo se mueve!)")
    print("      2. Hacer click con tiempos humanizados")
    print("      3. Verificar que la calculadora se abre")
    print("      4. Cambiar el saldo")
    print("      5. Escribir el nuevo saldo (el anterior se borra automáticamente)")
    print("      6. Aceptar el cambio")
    
    # Esperar a que el usuario esté listo
    print("\n4️⃣ Preparación:")
    print("   ⚠️ Asegúrate de que:")
    print("      • La plataforma está visible y enfocada")
    print("      • La zona de saldo es accesible")
    print("      • Puedes ver el movimiento del ratón")
    
    input("\n👉 Presiona ENTER cuando esté listo para empezar...")
    
    # Parámetros de prueba
    saldo_nuevo = 100.522    # El nuevo saldo a probar
    
    print(f"\n5️⃣ Iniciando cambio de saldo:")
    print(f"   Saldo nuevo:    ${saldo_nuevo}")
    
    # Hacer el cambio
    print("\n🔄 Ejecutando cambio de saldo...")
    print("   (Observa el movimiento humanizado del ratón)\n")
    
    succes = teclado.cambiar_saldo(saldo_nuevo=saldo_nuevo)
    
    # Resultado
    print("\n" + "=" * 60)
    if succes:
        print("✅ ÉXITO: Cambio de saldo completado")
        print(f"   Movimiento humanizado: ✅")
        print(f"   Escritura de saldo:    ✅")
        print(f"   Aceptación:            ✅")
    else:
        print("❌ FALLO: Hay algo que falló en el proceso")
        print("   Revisa los mensajes arriba para más detalles")
    print("=" * 60)
    
    return 0 if succes else 1

if __name__ == '__main__':
    sys.exit(main())
