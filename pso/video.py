# video mp4 de una corrida (GBest o LBest), los paneles estan en videoPSO.py
#   uv run video.py global --semilla 111
#   uv run video.py local --semilla 120
# la semilla debe ser una de las 30 de experimentos.py (100 a 129) para que sea una corrida real del proyecto
# se guarda en resources/imagenes/
import argparse
import json

import numpy as np

from main import cargar_datos, ejecutar_pso
from rutas import RESOURCES, IMAGENES
from videoPSO import hacerVideo

PD = 1980
REFERENCIA = 29_850.59
P_REF = [539.359, 363.829, 20, 95.874, 150, 460, 465, 100, 25, 25, 20, 57.287, 25, 15, 15]
INICIAL = dict(N=50, w=0.7, c1=1.5, c2=1.5, R=1_000)
NOMBRES = {"global": "GBest", "local": "LBest"}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("variante", choices=["global", "local"])
    ap.add_argument("--semilla", type=int, default=100)
    ap.add_argument("--presupuesto", type=int, default=160_000)
    ap.add_argument("--inicial", action="store_true", help="usa los parametros iniciales del equipo")
    ap.add_argument("--cuadros", type=int, default=120, help="cuadros del video (se reparten en toda la corrida)")
    a = ap.parse_args()

    if a.inicial:
        cfg = INICIAL
    else:
        ruta = RESOURCES / f"afinacion_{a.presupuesto // 1000}k" / "mejores.json"
        with open(ruta) as f:
            cfg = json.load(f)[a.variante]

    plantas, B = cargar_datos()
    N = cfg["N"]
    e = ejecutar_pso(plantas, B, PD, N, a.presupuesto // N - 1, cfg["w"], cfg["c1"], cfg["c2"], cfg["R"],
                     localmode=(a.variante == "local"), semilla=a.semilla)
    fo = e.fo
    hist = e.posiciones_historico  # (iteraciones + 1, particulas, plantas)

    # mejor individuo del enjambre hasta cada iteracion (por aptitud)
    mejor_apt, mejor_x, mejores = np.inf, None, []
    for pob in hist:
        for x in pob:
            apt = fo.costo(x) + cfg["R"] * max(0.0, fo.faltante(x)) ** 2
            if apt < mejor_apt:
                mejor_apt, mejor_x = apt, x
        mejores.append(mejor_x.copy())

    # no se dibujan todas las iteraciones, solo unas cuantas repartidas
    paso = max(1, len(hist) // a.cuadros)
    idx = list(range(0, len(hist), paso))
    if idx[-1] != len(hist) - 1:
        idx.append(len(hist) - 1)

    IMAGENES.mkdir(parents=True, exist_ok=True)
    nombre = str(IMAGENES / f"video_{a.variante}_{a.semilla}_{a.presupuesto // 1000}k")
    titulo = (f"PSO {NOMBRES[a.variante]} — despacho económico de 15 plantas "
              f"(N = {N}, w = {cfg['w']}, c1 = {cfg['c1']}, c2 = {cfg['c2']})")
    hacerVideo([hist[i] for i in idx], [mejores[i] for i in idx], [p.li for p in plantas], [p.ls for p in plantas],
               fo.costo, lambda ind: [fo.faltante(ind)], P_REF, REFERENCIA, nombre, titulo, paso=paso)
    print(f"Iteraciones mostradas: cada {paso} (de {len(hist) - 1}). Costo final de la corrida: {fo.costo(e.x_gbest):,.2f}")


if __name__ == "__main__":
    main()
