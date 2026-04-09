# Configuración del Teclado Numérico Virtual
# 
# Instrucciones: Proporciona las coordenadas (top-left corner) de cada botón
# y el ancho/alto del área de cada botón.
#
# Ejemplo de estructura esperada:
# {
#   "TECLADO_NUMERICO": {
#     "detectar_zona": {
#       "top": 400,
#       "left": 600,
#       "width": 400,
#       "height": 400
#     },
#     "botones": {
#       "0": {"top": 520, "left": 720, "width": 60, "height": 60},
#       "1": {"top": 280, "left": 640, "width": 60, "height": 60},
#       "2": {"top": 280, "left": 720, "width": 60, "height": 60},
#       ...
#       "borrar": {"top": 520, "left": 880, "width": 60, "height": 60},
#       "aceptar": {"top": 520, "left": 950, "width": 60, "height": 60}
#     },
#     "texto_pantalla": "Ingrese nuevo saldo"  # Texto para verificar que está abierto
#   }
# }

# TODO: El usuario debe proporcionar las coordenadas reales

TECLADO_NUMERICO = {
    "detectar_zona": {
        "top": 0,
        "left": 0,
        "width": 0,
        "height": 0
    },
    "botones": {
        "0": {"top": 0, "left": 0, "width": 0, "height": 0},
        "1": {"top": 0, "left": 0, "width": 0, "height": 0},
        "2": {"top": 0, "left": 0, "width": 0, "height": 0},
        "3": {"top": 0, "left": 0, "width": 0, "height": 0},
        "4": {"top": 0, "left": 0, "width": 0, "height": 0},
        "5": {"top": 0, "left": 0, "width": 0, "height": 0},
        "6": {"top": 0, "left": 0, "width": 0, "height": 0},
        "7": {"top": 0, "left": 0, "width": 0, "height": 0},
        "8": {"top": 0, "left": 0, "width": 0, "height": 0},
        "9": {"top": 0, "left": 0, "width": 0, "height": 0},
        "punto": {"top": 0, "left": 0, "width": 0, "height": 0},      # Botón . (decimal)
        "borrar": {"top": 0, "left": 0, "width": 0, "height": 0},      # Botón backspace/delete
        "aceptar": {"top": 0, "left": 0, "width": 0, "height": 0}      # Botón OK/Accept
    },
    "verificacion_ocr": {
        "zona_deteccion": {
            "top": 0,
            "left": 0,
            "width": 0,
            "height": 0
        },
        "texto_esperar": ["Ingrese", "numerico", "saldo"]  # Palabras clave que indican teclado abierto
    }
}
