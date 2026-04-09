#!/usr/bin/env python3
"""Script interactivo para capturar las coordenadas del teclado numérico.

Flujo simplificado:
  1. Zona de importe (para hacer click y abrir calculadora)
  2. Palabra "Calculadora" (para verificación OCR)
  3. Todos los botones (0-9, punto, borrar, aceptar)

Uso:
  python tools/configurar_teclado.py
"""

import sys
import json
import pyautogui
from pynput import mouse

class ConfiguradorTeclado:
    def __init__(self):
        self.zona_importe = None
        self.zona_calculadora = None
        self.coordenadas = {
            "0": None, "1": None, "2": None, "3": None, "4": None,
            "5": None, "6": None, "7": None, "8": None, "9": None,
            "punto": None, "borrar": None, "aceptar": None
        }
        self.esperando_click = False
        self.ultima_coordenada = None
    
    def capturar_click(self, instruccion=""):
        """Captura el siguiente click del usuario."""
        if instruccion:
            print(f"\n📍 {instruccion}")
        print("   (Haz clic en la pantalla - el script capturará automáticamente)")
        
        self.esperando_click = True
        
        def on_click(x, y, button, pressed):
            if pressed and self.esperando_click:
                self.ultima_coordenada = (x, y)
                self.esperando_click = False
                print(f"   ✅ Capturado: ({x}, {y})")
                return False  # Deja de escuchar
        
        # Escuchar clicks (máx 15 segundos)
        with mouse.Listener(on_click=on_click) as listener:
            listener.join(timeout=15)
        
        if self.esperando_click:
            print(f"   ⏰ Timeout - no se capturó click")
            return None
        
        return self.ultima_coordenada
    
    def calibrar_zona_importe(self):
        """Captura la zona donde está el importe/saldo."""
        print(f"\n{'='*60}")
        print("PASO 1: ZONA DE IMPORTE")
        print(f"{'='*60}")
        print("Esta es la zona donde haremos click para abrir la calculadora")
        print("(donde está mostrado el saldo, ej: '$4.67')\n")
        
        tl = self.capturar_click("Haz clic en la ESQUINA SUPERIOR IZQUIERDA del área")
        if not tl:
            print("❌ No se pudo capturar")
            return False
        
        br = self.capturar_click("Ahora haz clic en la ESQUINA INFERIOR DERECHA")
        if not br:
            print("❌ No se pudo capturar")
            return False
        
        self.zona_importe = {
            "top": tl[1],
            "left": tl[0],
            "width": br[0] - tl[0],
            "height": br[1] - tl[1]
        }
        
        print(f"\n✅ Zona de importe capturada:")
        print(f"   Top: {tl[1]}, Left: {tl[0]}")
        print(f"   Ancho: {br[0] - tl[0]}, Alto: {br[1] - tl[1]}")
        
        return True
    
    def calibrar_zona_calculadora(self):
        """Captura la zona donde aparece la palabra 'Calculadora'."""
        print(f"\n{'='*60}")
        print("PASO 2: PALABRA 'CALCULADORA'")
        print(f"{'='*60}")
        print("Esta es la zona donde aparece el título 'Calculadora'")
        print("(para verificar con OCR que la calculadora se abrió)\n")
        
        tl = self.capturar_click("Haz clic en la ESQUINA SUPERIOR IZQUIERDA de 'Calculadora'")
        if not tl:
            print("❌ No se pudo capturar")
            return False
        
        br = self.capturar_click("Ahora haz clic en la ESQUINA INFERIOR DERECHA de 'Calculadora'")
        if not br:
            print("❌ No se pudo capturar")
            return False
        
        self.zona_calculadora = {
            "top": tl[1],
            "left": tl[0],
            "width": br[0] - tl[0],
            "height": br[1] - tl[1]
        }
        
        print(f"\n✅ Zona de 'Calculadora' capturada:")
        print(f"   Top: {tl[1]}, Left: {tl[0]}")
        print(f"   Ancho: {br[0] - tl[0]}, Alto: {br[1] - tl[1]}")
        
        return True
    
    def calibrar_boton(self, nombre_boton):
        """Captura las coordenadas de un botón."""
        tl = self.capturar_click(f"Haz clic en ESQUINA SUPERIOR IZQUIERDA del botón '{nombre_boton}'")
        if not tl:
            return False
        
        br = self.capturar_click(f"Ahora haz clic en ESQUINA INFERIOR DERECHA del botón '{nombre_boton}'")
        if not br:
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
        
        print(f"   ✅ Botón '{nombre_boton}' OK")
        
        return True
    
    def calibrar_botones(self):
        """Calibra todos los botones."""
        print(f"\n{'='*60}")
        print("PASO 3: BOTONES")
        print(f"{'='*60}")
        print("Ahora calibraremos los botones uno por uno\n")
        
        botones = ["1", "2", "3", "4", "5", "6", "7", "8", "9", "0", "punto", "borrar", "aceptar"]
        
        contador = 0
        for i, boton in enumerate(botones, 1):
            contador += 1
            print(f"\n[{i}/{len(botones)}] Botón: {boton.upper()}")
            if not self.calibrar_boton(boton):
                print(f"⚠️ Error al calibrar '{boton}' - saltando")
        
        return True
    
    def guardar_configuracion(self):
        """Guarda la configuración en teclado_config.py."""
        config = {
            "TECLADO_NUMERICO": {
                "detectar_zona": self.zona_calculadora or {"top": 0, "left": 0, "width": 0, "height": 0},
                "zona_importe": self.zona_importe or {"top": 0, "left": 0, "width": 0, "height": 0},
                "botones": self.coordenadas,
                "verificacion_ocr": {
                    "zona_deteccion": self.zona_calculadora or {"top": 0, "left": 0, "width": 0, "height": 0},
                    "texto_esperar": ["Calculadora"]
                }
            }
        }
        
        # Generar código Python
        codigo = "# Configuración del teclado numérico (generada automáticamente)\n\n"
        codigo += "TECLADO_NUMERICO = " + json.dumps(config["TECLADO_NUMERICO"], indent=4) + "\n"
        
        try:
            with open('config/teclado_config.py', 'w') as f:
                f.write(codigo)
            print("\n✅ Configuración guardada en config/teclado_config.py")
            return True
        except Exception as e:
            print(f"\n❌ Error al guardar: {e}")
            return False
    
    def mostrar_resumen(self):
        """Muestra un resumen de la calibración."""
        print(f"\n{'='*60}")
        print("RESUMEN DE CONFIGURACIÓN")
        print(f"{'='*60}\n")
        
        print("✅ ZONA DE IMPORTE:")
        if self.zona_importe:
            print(f"   {self.zona_importe}")
        else:
            print("   ❌ NO configurada")
        
        print("\n✅ ZONA DE CALCULADORA:")
        if self.zona_calculadora:
            print(f"   {self.zona_calculadora}")
        else:
            print("   ❌ NO configurada")
        
        botones_ok = sum(1 for v in self.coordenadas.values() if v is not None)
        print(f"\n✅ BOTONES: {botones_ok}/13 configurados")
        if botones_ok > 0:
            for nombre, coords in self.coordenadas.items():
                if coords:
                    print(f"   ✓ {nombre}")
        
        return botones_ok == 13 and self.zona_importe and self.zona_calculadora
    
    def ejecutar(self):
        """Ejecuta el flujo completo de calibración."""
        print("\n" + "="*60)
        print("🎯 CALIBRADOR DE TECLADO NUMÉRICO")
        print("="*60)
        print("\nSe te pedirá que hagas clicks en 3 zonas:")
        print("  1. Zona de importe (para abrir calculadora)")
        print("  2. Palabra 'Calculadora' (para verificación OCR)")
        print("  3. Botones (1-9, 0, punto, borrar, aceptar)")
        
        input("\n👉 Presiona ENTER para comenzar la calibración...")
        
        # Paso 1: Zona de importe
        if not self.calibrar_zona_importe():
            print("\n❌ Abortado por error en zona de importe")
            return False
        
        # Paso 2: Zona de calculadora
        if not self.calibrar_zona_calculadora():
            print("\n❌ Abortado por error en zona de calculadora")
            return False
        
        # Paso 3: Botones
        if not self.calibrar_botones():
            print("\n❌ Abortado por error en botones")
            return False
        
        # Resumen
        self.mostrar_resumen()
        
        # Guardar
        print(f"\n{'='*60}")
        confirmar = input("¿Guardar configuración? (S/N): ").upper().strip()
        
        if confirmar == 'S':
            return self.guardar_configuracion()
        else:
            print("\n❌ Configuración NO guardada")
            return False


if __name__ == "__main__":
    try:
        calibrador = ConfiguradorTeclado()
        success = calibrador.ejecutar()
        
        if success:
            print("\n✅ ¡Calibración completada y guardada!")
            print("Próximo paso: python main.py")
            sys.exit(0)
        else:
            print("\n❌ Calibración cancelada")
            sys.exit(1)
    except KeyboardInterrupt:
        print("\n\n⚠️ Cancelado por el usuario")
        sys.exit(1)
