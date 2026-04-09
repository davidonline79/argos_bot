#!/usr/bin/env python3
"""Script interactivo para capturar las coordenadas del teclado numérico.

Uso:
  python tools/configurar_teclado.py
  
Instrucciones:
  1. Se abrirá un menú para seleccionar qué botón configurar
  2. Haz clic en la pantalla y el script capturará las coordenadas
  3. Guarda en config/teclado_config.py
"""

import sys
import json
import pyautogui
from pynput import mouse

class ConfiguradorTeclado:
    def __init__(self):
        self.coordenadas = {
            "0": None, "1": None, "2": None, "3": None, "4": None,
            "5": None, "6": None, "7": None, "8": None, "9": None,
            "punto": None, "borrar": None, "aceptar": None
        }
        self.zona_deteccion = None
        self.zona_saldo = None
        self.esperando_click = False
        self.ultima_coordenada = None
    
    def capturar_click(self):
        """Captura el siguiente click del usuario."""
        print("\n📍 Haz clic en la esquina SUPERIOR IZQUIERDA del botón...")
        print("   (El script capturará automáticamente)")
        
        self.esperando_click = True
        
        def on_click(x, y, button, pressed):
            if pressed and self.esperando_click:
                self.ultima_coordenada = (x, y)
                self.esperando_click = False
                print(f"✅ Capturado: ({x}, {y})")
                return False  # Deja de escuchar
        
        # Escuchar clicks (máx 10 segundos)
        with mouse.Listener(on_click=on_click) as listener:
            listener.join(timeout=10)
        
        if self.esperando_click:
            print("⏰ Timeout - no se capturó click")
            return None
        
        return self.ultima_coordenada
    
    def capturar_boton(self, nombre_boton):
        """Captura las coordenadas de un botón."""
        print(f"\n{'='*60}")
        print(f"CONFIGURANDO BOTÓN: {nombre_boton.upper()}")
        print(f"{'='*60}")
        
        # Capturar esquina superior izquierda
        tl = self.capturar_click()
        if not tl:
            print("❌ No se pudo capturar esquina superior")
            return False
        
        # Capturar esquina inferior derecha
        print("\n📍 Ahora haz clic en la esquina INFERIOR DERECHA del botón...")
        br = self.capturar_click()
        if not br:
            print("❌ No se pudo capturar esquina inferior")
            return False
        
        # Calcular ancho y alto
        width = br[0] - tl[0]
        height = br[1] - tl[1]
        
        self.coordenadas[nombre_boton] = {
            "top": tl[1],
            "left": tl[0],
            "width": width,
            "height": height
        }
        
        print(f"\n✅ Botón '{nombre_boton}' configurado:")
        print(f"   Top: {tl[1]}, Left: {tl[0]}")
        print(f"   Width: {width}, Height: {height}")
        
        return True
    
    def capturar_zona_deteccion(self):
        """Captura la zona donde aparece el texto del teclado para verificación."""
        print(f"\n{'='*60}")
        print(f"ZONA DE DETECCIÓN (para verificar teclado abierto)")
        print(f"{'='*60}")
        print("Haz clic en la esquina superior izquierda de la zona donde")
        print("aparece el texto del teclado (ej: 'Ingrese nuevo saldo')...")
        
        tl = self.capturar_click()
        if not tl:
            return False
        
        print("Ahora haz clic en la esquina inferior derecha...")
        br = self.capturar_click()
        if not br:
            return False
        
        self.zona_deteccion = {
            "top": tl[1],
            "left": tl[0],
            "width": br[0] - tl[0],
            "height": br[1] - tl[1]
        }
        
        print(f"\n✅ Zona de detección configurada:")
        print(f"   Top: {tl[1]}, Left: {tl[0]}")
        print(f"   Width: {br[0] - tl[0]}, Height: {br[1] - tl[1]}")
        
        return True
    
    def capturar_zona_saldo(self):
        """Captura la zona donde está el displayed saldo actual."""
        print(f"\n{'='*60}")
        print(f"ZONA DE SALDO (para detectar saldo actual)")
        print(f"{'='*60}")
        print("Haz clic en la esquina superior izquierda donde está el saldo...")
        
        tl = self.capturar_click()
        if not tl:
            return False
        
        print("Ahora haz clic en la esquina inferior derecha...")
        br = self.capturar_click()
        if not br:
            return False
        
        self.zona_saldo = {
            "top": tl[1],
            "left": tl[0],
            "width": br[0] - tl[0],
            "height": br[1] - tl[1]
        }
        
        print(f"\n✅ Zona de saldo configurada:")
        print(f"   Top: {tl[1]}, Left: {tl[0]}")
        print(f"   Width: {br[0] - tl[0]}, Height: {br[1] - tl[1]}")
        
        return True
    
    def guardar_configuracion(self):
        """Guarda la configuración en teclado_config.py."""
        config = {
            "TECLADO_NUMERICO": {
                "detectar_zona": self.zona_deteccion or {"top": 0, "left": 0, "width": 0, "height": 0},
                "botones": self.coordenadas,
                "verificacion_ocr": {
                    "zona_deteccion": self.zona_deteccion or {"top": 0, "left": 0, "width": 0, "height": 0},
                    "texto_esperar": ["Ingrese", "numerico", "saldo", "nuevo"]
                }
            }
        }
        
        # Generar código Python
        codigo = "# Configuración del teclado numérico (generado automáticamente)\n\n"
        codigo += "TECLADO_NUMERICO = " + json.dumps(config["TECLADO_NUMERICO"], indent=4) + "\n"
        
        try:
            with open('config/teclado_config.py', 'w') as f:
                f.write(codigo)
            print("\n✅ Configuración guardada en config/teclado_config.py")
            return True
        except Exception as e:
            print(f"\n❌ Error al guardar: {e}")
            return False
    
    def menu_principal(self):
        """Menú principal del configurador."""
        while True:
            print(f"\n{'='*60}")
            print("CONFIGURADOR DE TECLADO NUMÉRICO")
            print(f"{'='*60}")
            print("\n¿Qué deseas hacer?")
            print("1. Configurar botones del teclado (0-9, punto, borrar, aceptar)")
            print("2. Configurar zona de detección (para verificar OCR)")
            print("3. Configurar zona de saldo (para detectar saldo actual)")
            print("4. Mostrar configuración actual")
            print("5. Guardar y salir")
            print("0. Salir sin guardar")
            
            opcion = input("\n👉 Opción: ").strip()
            
            if opcion == "1":
                self.configurar_botones()
            elif opcion == "2":
                self.capturar_zona_deteccion()
            elif opcion == "3":
                self.capturar_zona_saldo()
            elif opcion == "4":
                self.mostrar_configuracion()
            elif opcion == "5":
                if self.guardar_configuracion():
                    print("\n👋 ¡Configuración guardada! Adiós.")
                    break
            elif opcion == "0":
                print("\n👋 Saliendo sin guardar...")
                break
            else:
                print("❌ Opción inválida")
    
    def configurar_botones(self):
        """Menú para configurar botones."""
        botones = ["1", "2", "3", "4", "5", "6", "7", "8", "9", "0", "punto", "borrar", "aceptar"]
        
        for i, boton in enumerate(botones, 1):
            print(f"\n{i}. {boton.upper()}")
            if not self.capturar_boton(boton):
                print("⚠️ Saltando...")
    
    def mostrar_configuracion(self):
        """Muestra la configuración actual."""
        print("\n" + "="*60)
        print("CONFIGURACIÓN ACTUAL")
        print("="*60)
        
        configurados = sum(1 for v in self.coordenadas.values() if v is not None)
        print(f"\n📊 Botones configurados: {configurados}/13")
        
        for nombre, coords in self.coordenadas.items():
            if coords:
                print(f"  ✅ {nombre}: {coords}")
            else:
                print(f"  ❌ {nombre}: NO CONFIGURADO")
        
        print(f"\n📊 Zona de detección: {'✅' if self.zona_deteccion else '❌'}")
        print(f"📊 Zona de saldo: {'✅' if self.zona_saldo else '❌'}")


if __name__ == "__main__":
    print("\n🎯 Bienvenido al Configurador de Teclado Numérico")
    print("Este script te ayudará a proporcionar las coordenadas")
    print("de los botones del teclado numérico virtual.\n")
    
    input("Presiona ENTER para continuar...")
    
    configurador = ConfiguradorTeclado()
    try:
        configurador.menu_principal()
    except KeyboardInterrupt:
        print("\n\n⚠️ Cancelado por el usuario")
        sys.exit(1)
