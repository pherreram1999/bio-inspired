"""
Rutas de los recursos del proyecto (datos, imagenes y documentos de referencia)
Se calculan a partir de este archivo, asi funcionan sin importar desde donde se ejecute
"""
from pathlib import Path

RESOURCES = Path(__file__).resolve().parent / "resources"
DATOS = RESOURCES / "datos"
IMAGENES = RESOURCES / "imagenes"
REFERENCIAS = RESOURCES / "referencias"

PLANTAS_CSV = DATOS / "plantas.csv"
MATRIZ_B_CSV = DATOS / "matriz_B.csv"
