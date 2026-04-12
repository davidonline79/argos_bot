#!/usr/bin/env python3
"""Test rápido de grabación: graba 5 segundos para verificar que funciona."""

import sys
import os
from pathlib import Path

# Agregar directorio padre al path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import time
from core.grabador_operacion import GrabadorOperacion

if __name__ == "__main__":
    print("🎬 TEST DE GRABACIÓN")
    print("=" * 60)
    
    grabador = GrabadorOperacion()
    
    print("\n1️⃣  Iniciando grabación de 5 segundos...")
    grabador.iniciar(par="TEST", senal="CALL", stake=10.0, adelanto_seg=0)
    
    print("2️⃣  Grabando...")
    for i in range(5, 0, -1):
        print(f"   {i}s restantes...", end="\r")
        time.sleep(1)
    
    print("\n3️⃣  Deteniendo grabación...")
    archivo = grabador.detener(resultado="TEST", retraso_post_seg=0)
    
    print(f"\n✅ Test completado")
    print(f"📁 Video guardado en: {archivo}")
