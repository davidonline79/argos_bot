import cv2
import numpy as np
import mss
import pytesseract
from config import config as cfg
import time

def realizar_test():
    print("🧪 INICIANDO TEST DE VISIÓN - ARGOS V2")
    print(f"📍 Zona configurada: {cfg.ZONA_PAR_TL} a {cfg.ZONA_PAR_BR}")
    
    sct = mss.mss()
    region = {
        "top": cfg.ZONA_PAR_TL[1],
        "left": cfg.ZONA_PAR_TL[0],
        "width": cfg.ZONA_PAR_BR[0] - cfg.ZONA_PAR_TL[0],
        "height": cfg.ZONA_PAR_BR[1] - cfg.ZONA_PAR_TL[1]
    }

    try:
        # 1. Captura de imagen
        screenshot = np.array(sct.grab(region))
        img_original = cv2.cvtColor(screenshot, cv2.COLOR_BGRA2BGR)
        
        # 2. Procesamiento (Misma lógica que el búnker)
        gray = cv2.cvtColor(img_original, cv2.COLOR_BGR2GRAY)
        # Escalamos x3 para mejorar la precisión de Tesseract
        resized = cv2.resize(gray, None, fx=3, fy=3, interpolation=cv2.INTER_CUBIC)
        # Aplicamos umbral de blanco y negro
        _, thresh = cv2.threshold(resized, 0, 255, cv2.THRESH_BINARY_INV + cv2.THRESH_OTSU)
        
        # 3. Lectura OCR
        lectura_raw = pytesseract.image_to_string(thresh, config='--oem 3 --psm 7')
        limpio = lectura_raw.replace('/', '').replace(' ', '').replace('~', '').strip().upper()
        
        # 4. Resultados
        print("-" * 40)
        print(f"📝 LECTURA RAW: '{lectura_raw.strip()}'")
        print(f"✨ LECTURA LIMPIA: '{limpio}'")
        print(f"🎯 OBJETIVO ACTUAL: '{cfg.ACTIVO_ID}'")
        print("-" * 40)
        
        # 5. Guardar evidencias
        cv2.imwrite("debug_captura_ocr.png", thresh)
        print("📸 Imagen procesada guardada como: 'debug_captura_ocr.png'")
        print("💡 Ábrela para ver si las letras se leen claramente.")

        if limpio[:6] in cfg.ACTIVO_ID.upper():
            print("\n✅ RESULTADO: El par coincide correctamente.")
        else:
            print("\n❌ RESULTADO: No coincide. Revisa las coordenadas o la nitidez.")

    except Exception as e:
        print(f"❌ Error durante el test: {e}")

if __name__ == "__main__":
    realizar_test()