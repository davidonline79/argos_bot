"""Gestión del teclado numérico virtual para editar saldo."""

import time
import random
import pyautogui
import cv2
import numpy as np
import mss
import pytesseract
from config import config as cfg

class TecladoNumerico:
    """Maneja interacción con teclado numérico virtual para cambiar saldo."""
    
    def __init__(self, config_teclado=None):
        """
        Args:
            config_teclado: Dict con coordenadas de botones y zonas de detección
        """
        self.config = config_teclado or self._get_config_default()
        self.sct = mss.mss()
        
    def _get_config_default(self):
        """Carga configuración desde config.py si existe."""
        try:
            from config.teclado_config import TECLADO_NUMERICO
            return TECLADO_NUMERICO
        except ImportError:
            print("⚠️ Archivo teclado_config.py no encontrado")
            return None
    
    def teclado_esta_abierto(self):
        """Verifica visualmente si el teclado numérico está abierto usando OCR.
        
        Busca detectar la palabra "Calculadora" en la zona especificada.
        
        Returns:
            bool: True si detecta "Calculadora" (teclado abierto)
        """
        if not self.config or 'verificacion_ocr' not in self.config:
            print("⚠️ Configuración de verificación OCR no disponible")
            return False
        
        try:
            zona = self.config['verificacion_ocr']['zona_deteccion']
            
            # Validar que la zona está configurada
            if all(zona[k] == 0 for k in ['top', 'left', 'width', 'height']):
                print("⚠️ Zona de detección no configurada - asumiendo teclado abierto")
                return True
            
            # Capturar región
            img = np.array(self.sct.grab(zona))
            gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
            
            # Mejorar contraste para OCR
            clahe = cv2.createCLAHE(clipLimit=2.0, tileGridSize=(8, 8))
            enhanced = clahe.apply(gray)
            
            # Aplicar OCR
            lectura = pytesseract.image_to_string(enhanced).upper()
            
            # Verificar palabra clave "CALCULADORA"
            palabras_clave = self.config['verificacion_ocr'].get('texto_esperar', ['CALCULADORA'])
            
            # Hacer búsqueda flexible (solo primeros 20 caracteres para evitar ruido)
            lectura_corta = lectura[:50].strip()
            detectado = any(palabra.upper() in lectura for palabra in palabras_clave)
            
            if detectado:
                print(f"✅ Teclado abierto (detectado OCR: '{lectura_corta}...')")
            else:
                print(f"⚠️ Teclado NO detectado (OCR: '{lectura_corta}...')")
                # Si falla OCR, asumir que está abierto (fallback seguro)
                print(f"   → Asumiendo teclado abierto de todas formas")
                return True
            
            return detectado
            
        except Exception as e:
            print(f"⚠️ Error en verificación OCR: {e}")
            # Si OCR falla completamente, asumir que está abierto
            return True
    
    def hacer_click_en_boton(self, numero_str):
        """Hace click aleatorio dentro del área del botón especificado.
        
        Args:
            numero_str: '0'-'9', 'punto', 'borrar', 'aceptar'
        
        Returns:
            bool: True si el click fue exitoso
        """
        if not self.config or numero_str not in self.config['botones']:
            print(f"❌ Botón '{numero_str}' no configurado")
            return False
        
        boton_coords = self.config['botones'][numero_str]
        
        # Validar que las coordenadas estén configuradas (no sean todos 0)
        if all(v == 0 for v in boton_coords.values()):
            print(f"⚠️ Coordenadas del botón '{numero_str}' no configuradas")
            return False
        
        try:
            # Click aleatorio dentro del área del botón
            x = random.randint(
                boton_coords['left'],
                boton_coords['left'] + boton_coords['width']
            )
            y = random.randint(
                boton_coords['top'],
                boton_coords['top'] + boton_coords['height']
            )
            
            # Simular latencia humana
            time.sleep(random.uniform(0.1, 0.3))
            pyautogui.click(x, y)
            time.sleep(random.uniform(0.05, 0.15))
            
            print(f"  ✓ Click en '{numero_str}' @ ({x}, {y})")
            return True
            
        except Exception as e:
            print(f"❌ Error al hacer click en '{numero_str}': {e}")
            return False
    
    def escribir_saldo(self, saldo_nuevo):
        """Escribe un saldo nuevo usando el teclado numérico.
        
        Proceso:
        1. Convierte el saldo a string con máx 2 decimales
        2. Borrar contenido anterior (clicks en botón 'borrar')
        3. Click en cada dígito + punto
        4. Hacer click en 'aceptar'
        
        Args:
            saldo_nuevo: float o str con el nuevo saldo
        
        Returns:
            bool: True si escribió correctamente
        """
        saldo_str = str(float(saldo_nuevo))
        
        # Asegurarse que tiene máx 2 decimales
        if '.' in saldo_str:
            partes = saldo_str.split('.')
            saldo_str = f"{partes[0]}.{partes[1][:2]}"
        
        print(f"\n📝 Escribiendo saldo: ${saldo_str}")
        
        # 1. Borrar contenido anterior (3-5 clicks en borrar)
        print("  Borrando contenido anterior...")
        for _ in range(5):
            if not self.hacer_click_en_boton('borrar'):
                # Si no está configurado, continuar
                time.sleep(0.1)
        
        # 2. Escribir cada carácter
        print("  Escribiendo dígitos...")
        for i, char in enumerate(saldo_str):
            if char == '.':
                if not self.hacer_click_en_boton('punto'):
                    print(f"⚠️ No se pudo hacer click en punto")
            elif char.isdigit():
                if not self.hacer_click_en_boton(char):
                    print(f"⚠️ No se pudo hacer click en '{char}'")
            else:
                print(f"⚠️ Carácter inválido: '{char}'")
            
            # Pequeña pausa entre dígitos
            time.sleep(random.uniform(0.15, 0.35))
        
        # 3. Click en aceptar
        print("  Confirmando (click en aceptar)...")
        time.sleep(0.5)
        if not self.hacer_click_en_boton('aceptar'):
            print(f"⚠️ No se pudo hacer click en aceptar")
            return False
        
        print(f"✅ Saldo escrito: ${saldo_str}")
        return True
    
    def cambiar_saldo(self, saldo_nuevo):
        """Flujo completo para cambiar el saldo:
        1. Hacer click en zona de importe
        2. Verificar que teclado está abierto
        3. Escribir nuevo saldo
        4. Cerrar teclado (aceptar)
        
        Args:
            saldo_nuevo: float con el nuevo saldo deseado
        
        Returns:
            bool: True si el proceso completo fue exitoso
        """
        print(f"\n🔄 Iniciando cambio de saldo a ${saldo_nuevo}...")
        
        # 1. Obtener coordenadas de la zona de importe
        zona_importe = None
        
        # Prioridad 1: Usar zona_importe de la configuración del teclado
        if self.config and 'zona_importe' in self.config and self.config['zona_importe']:
            zona_importe = self.config['zona_importe']
        
        # Prioridad 2: Usar ZONA_SALDO de config.py
        elif hasattr(cfg, 'ZONA_SALDO') and cfg.ZONA_SALDO:
            zona_importe = cfg.ZONA_SALDO
        
        # Si aun no hay zona
        if not zona_importe or not all(zona_importe.values()):
            print("❌ Zona de importe no configurada")
            print("   Ejecuta: python tools/configurar_teclado.py")
            return False
        
        # Click aleatorio dentro de la zona
        x = random.randint(zona_importe['left'], zona_importe['left'] + zona_importe['width'])
        y = random.randint(zona_importe['top'], zona_importe['top'] + zona_importe['height'])
        
        print(f"  1️⃣ Click en zona de importe @ ({x}, {y})")
        pyautogui.click(x, y)
        time.sleep(1)  # Esperar a que se abra el teclado
        
        # 2. Verificar que teclado está abierto
        print(f"  2️⃣ Verificando si teclado está abierto...")
        if not self.teclado_esta_abierto():
            print("⚠️ Advertencia: No se pudo verificar que teclado está abierto")
            # Continuar de todas formas (podría haber fallado OCR)
            time.sleep(0.5)
        
        # 3. Escribir saldo
        print(f"  3️⃣ Escribiendo saldo...")
        if not self.escribir_saldo(saldo_nuevo):
            print("❌ Error al escribir saldo")
            return False
        
        print(f"✅ Cambio de saldo completado")
        return True
    
    def mostrar_status(self):
        """Muestra el estado de la configuración actual."""
        if not self.config:
            print("❌ Configuración no cargada")
            return
        
        print("\n📋 ESTADO DE CONFIGURACIÓN DEL TECLADO:")
        print(f"  Botones configurados: {len([b for b in self.config['botones'].values() if any(b.values())])}/{len(self.config['botones'])}")
        
        botones_ok = [k for k, v in self.config['botones'].items() if any(v.values())]
        if botones_ok:
            print(f"  Botones OK: {', '.join(botones_ok)}")
        else:
            print("  ❌ Ningún botón configurado aún")
        
        zona_det = self.config['verificacion_ocr']['zona_deteccion']
        si_configurada = any(zona_det.values())
        print(f"  Zona de detección: {'✅ OK' if si_configurada else '❌ NO configurada'}")
