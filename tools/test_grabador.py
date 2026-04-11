#!/usr/bin/env python3
"""Test rápido del grabador de operaciones.

Uso:
  python3 tools/test_grabador.py
  
Graba 5 segundos de video de prueba en logs/videos_operaciones/
"""

import time
from core.grabador_operacion import GrabadorOperacion

def main():
    print("🎬 TEST DE GRABACIÓN - 5 SEGUNDOS")
    print("=" * 50)
    
    grabador = GrabadorOperacion(carpeta_salida="logs/videos_operaciones")
    
    # Iniciar grabación
    grabador.iniciar(
        par="AUDCAD_otc",
        senal="CALL",
        stake=10.0,
        adelanto_seg=0.5
    )
    
    # Esperar el adelanto
    time.sleep(0.5)
    
    # Grabar durante 5 segundos
    print("\n⏳ Grabando 5 segundos...")
    for i in range(5, 0, -1):
        print(f"   {i}s...", end="\r", flush=True)
        time.sleep(1.0)
    
    print("\n✅ Deteniendo grabación...")
    
    # Detener después de 1 segundo más
    archivo = grabador.detener(resultado="TEST", retraso_post_seg=1.0)
    
    print(f"🎥 Video guardado en: {archivo}")
    print("\n✨ Test completado. Verifica el archivo en logs/videos_operaciones/")

if __name__ == "__main__":
    main()
