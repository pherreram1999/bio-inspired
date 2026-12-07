# Variante experimental: recortar al limite en lugar de volver a sortear
# Si una planta se sale de su rango se deja en el limite que cruzo y su velocidad queda en 0
# No esta en las diapositivas del profe, por eso va en un archivo aparte y no se usa en main.py
#   uv run experimental_recorte.py 160000
# usa los mismos parametros y semillas que experimentos.py, guarda en resources/resultados/ con la etiqueta recorte
import argparse
from multiprocessing import cpu_count

import experimentos
from particula import Particula


def validar_posicion_recorte(self):
    plantas = self._Particula__ejambre.plantas
    posicion = self.posicion
    velocidad = self.velocidad
    for i, p in enumerate(plantas):
        if not p.li <= posicion[i] <= p.ls:
            posicion[i] = min(max(posicion[i], p.li), p.ls)
            velocidad[i] = 0
    self.posicion = posicion
    self.velocidad = velocidad


def iniciar():
    # cada proceso cambia el metodo antes de correr
    Particula.validar_posicion = validar_posicion_recorte
    experimentos._iniciar()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("presupuesto", type=int, nargs="?", default=160_000, help="evaluaciones por corrida")
    ap.add_argument("--graficas", action="store_true", help="rehace tablas y graficas con los datos guardados")
    ap.add_argument("--procesos", type=int, default=max(1, cpu_count()))
    a = ap.parse_args()

    etiqueta = f"recorte_{a.presupuesto // 1000}k"
    cfg = experimentos.configuracion(False, a.presupuesto)
    semillas = list(experimentos.SEMILLAS)
    if a.graficas:
        res = experimentos.cargar(etiqueta)
    else:
        res = experimentos.correr_todo(cfg, semillas, a.presupuesto, a.procesos, iniciar=iniciar)
    experimentos.guardar(res, cfg, etiqueta, semillas)


if __name__ == "__main__":
    main()
