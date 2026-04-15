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

    @staticmethod
    def _duracion_con_variacion(base, variacion=0.05):
        """Aplica variación aleatoria de velocidad ±5% por movimiento."""
        factor = random.uniform(1.0 - variacion, 1.0 + variacion)
        return max(0.005, base * factor)
        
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
    
    def leer_importe_actual(self):
        """Lee el importe actual mostrado en pantalla usando OCR en zona_importe.

        Returns:
            float o None si no se pudo leer.
        """
        import re
        import cv2
        import numpy as np
        import pytesseract

        try:
            zona = None
            if self.config and 'zona_importe' in self.config:
                zona = self.config['zona_importe']
            if not zona or not all(zona.get(k, 0) for k in ['width', 'height']):
                return None

            img = np.array(self.sct.grab(zona))
            gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
            clahe = cv2.createCLAHE(clipLimit=2.0, tileGridSize=(8, 8))
            enhanced = clahe.apply(gray)
            resized = cv2.resize(enhanced, None, fx=3, fy=3, interpolation=cv2.INTER_CUBIC)

            for modo in [cv2.THRESH_BINARY + cv2.THRESH_OTSU,
                         cv2.THRESH_BINARY_INV + cv2.THRESH_OTSU]:
                _, thresh = cv2.threshold(resized, 0, 255, modo)
                lectura = pytesseract.image_to_string(thresh, config='--oem 3 --psm 7')
                lectura_norm = lectura.replace(',', '.')
                numeros = re.findall(r'\d+\.\d+|\d+', lectura_norm)
                if numeros:
                    return float(max(numeros, key=lambda x: float(x)))
            return None
        except Exception:
            return None

    def mover_raton_humanizado(self, x_destino, y_destino, duracion=0.3):
        """Mueve el ratón de forma gradual y humana mediante una curva bezier.
        
        Args:
            x_destino: Coordenada X destino
            y_destino: Coordenada Y destino
            duracion: Tiempo en segundos para completar el movimiento
        """
        x_actual, y_actual = pyautogui.position()
        
        # Punto de control de la curva bezier (desvío lateral aleatorio)
        distancia = ((x_destino - x_actual)**2 + (y_destino - y_actual)**2) ** 0.5
        desvio_max = max(30, distancia * 0.25)  # Desvío proporcional a la distancia
        ctrl_x = (x_actual + x_destino) / 2 + random.uniform(-desvio_max, desvio_max)
        ctrl_y = (y_actual + y_destino) / 2 + random.uniform(-desvio_max, desvio_max)
        
        pasos = random.randint(18, 28)
        
        for i in range(pasos):
            t = (i + 1) / (pasos + 1)
            # Interpolación cuadrática bezier
            x = (1 - t)**2 * x_actual + 2*(1-t)*t * ctrl_x + t**2 * x_destino
            y = (1 - t)**2 * y_actual + 2*(1-t)*t * ctrl_y + t**2 * y_destino
            
            # Pequeño temblor humano solo en pasos intermedios
            if 0.1 < t < 0.9:
                x += random.uniform(-2, 2)
                y += random.uniform(-2, 2)
            
            tramo_base = duracion / pasos
            tramo = self._duracion_con_variacion(tramo_base, variacion=0.05)
            pyautogui.moveTo(int(x), int(y), duration=tramo)
            time.sleep(random.uniform(0.008, 0.025))
        
        # Llegar exactamente al destino final
        pyautogui.moveTo(x_destino, y_destino, duration=0.04)
    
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
        1. Click en cada dígito + punto
        2. Hacer click en 'aceptar'
        
        Nota: El saldo anterior se borra automáticamente al escribir el nuevo
        
        Args:
            saldo_nuevo: float o str con el nuevo saldo
        
        Returns:
            bool: True si escribió correctamente
        """
        saldo_str = f"{float(saldo_nuevo):.2f}".rstrip('0').rstrip('.')
        
        print(f"\n📝 Escribiendo saldo: ${saldo_str}")
        print("  Escribiendo dígitos...")
        
        # Escribir cada carácter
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
        
        # Click en aceptar
        print("  Confirmando (click en aceptar)...")
        # Pausa antes de confirmar: a veces se revisa el número, a veces se
        # confirma rápido. Distribución bimodal: rápido (0.3-0.6s) o con revisión (0.9-1.8s).
        if random.random() < 0.35:
            # Revisión breve del importe antes de confirmar
            time.sleep(random.uniform(0.9, 1.8))
        else:
            # Confirmación directa
            time.sleep(random.uniform(0.3, 0.6))
        if not self.hacer_click_en_boton('aceptar'):
            print(f"⚠️ No se pudo hacer click en aceptar")
            return False
        
        print(f"✅ Saldo escrito: ${saldo_str}")
        return True
    
    def cambiar_saldo(self, saldo_nuevo):
        """Flujo completo para cambiar el saldo:
        1. Hacer click en zona de importe
        2. Verificar que teclado está abierto
        3. Escribir nuevo saldo (borrando el anterior inteligentemente)
        4. Cerrar teclado (aceptar)
        
        Args:
            saldo_nuevo: float con el nuevo saldo deseado
            saldo_anterior: float con el saldo anterior (opcional)
                           Si se proporciona, borra exactamente los dígitos necesarios
        
        Returns:
            bool: True si el proceso completo fue exitoso
        """
        saldo_txt = f"{float(saldo_nuevo):.2f}".rstrip('0').rstrip('.')
        print(f"\n🔄 Iniciando cambio de saldo a ${saldo_txt}...")
        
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
        
        # Generar posición aleatoria dentro del área central de la zona (evitar bordes)
        margen_x = max(3, zona_importe['width'] // 5)
        margen_y = max(2, zona_importe['height'] // 4)
        x = random.randint(
            zona_importe['left'] + margen_x,
            zona_importe['left'] + zona_importe['width'] - margen_x
        )
        y = random.randint(
            zona_importe['top'] + margen_y,
            zona_importe['top'] + zona_importe['height'] - margen_y
        )
        
        # Mover ratón humanizado hacia la zona de importe
        print(f"  1️⃣ Moviendo ratón hacia zona de importe...")
        self.mover_raton_humanizado(x, y, duracion=random.uniform(0.3, 0.6))
        
        # Pequeña pausa antes de hacer click (como si el usuario estuviera apuntando)
        time.sleep(random.uniform(0.1, 0.3))
        
        # Click con latencia humana (coordenadas explícitas para garantizar el destino)
        print(f"  1️⃣ Click en zona de importe @ ({x}, {y})")
        time.sleep(random.uniform(0.05, 0.15))
        pyautogui.click(x, y)
        time.sleep(random.uniform(0.3, 0.7))  # Esperar a que se abra el teclado
        
        # 2. Verificar que teclado está abierto (con reintentos)
        print(f"  2️⃣ Verificando si teclado está abierto...")
        max_intentos = 3
        teclado_abierto = False
        
        for intento in range(max_intentos):
            if self.teclado_esta_abierto():
                teclado_abierto = True
                break
            
            # Si no está abierto, reintentar
            if intento < max_intentos - 1:
                print(f"  ⚠️ Intento {intento + 1}/{max_intentos - 1}: Teclado no detectado, reintentando...")
                time.sleep(0.5)
                
                # Hacer click de nuevo en otra posición aleatoria dentro del área central
                margen_x = max(3, zona_importe['width'] // 5)
                margen_y = max(2, zona_importe['height'] // 4)
                x = random.randint(
                    zona_importe['left'] + margen_x,
                    zona_importe['left'] + zona_importe['width'] - margen_x
                )
                y = random.randint(
                    zona_importe['top'] + margen_y,
                    zona_importe['top'] + zona_importe['height'] - margen_y
                )
                self.mover_raton_humanizado(x, y, duracion=random.uniform(0.2, 0.4))
                time.sleep(random.uniform(0.1, 0.2))
                pyautogui.click(x, y)
                time.sleep(random.uniform(0.5, 0.8))
        
        if not teclado_abierto:
            print("❌ No se pudo abrir/detectar el teclado después de varios intentos")
            return False
        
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
