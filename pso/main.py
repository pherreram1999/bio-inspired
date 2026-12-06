from ejambre import Ejambre
from planta import Planta
from FO import FuncionObjetivo
from graficador import graficar_convergencia, animar_desplazamiento
import numpy as np


def ejecutar_pso(plantas: list[Planta], B: np.ndarray, pd: float, num_particulas: int, iteraciones: int,
                 w: float, c1: float, c2: float, penalizacion: float = 1_000) -> Ejambre:
    """
    Configura y ejecuta el PSO
    :param plantas: lista de plantas
    :param B: matriz de perdidas
    :param pd: potencia demandada
    :param num_particulas: cantidad de particulas del enjambre
    :param iteraciones: cantidad de iteraciones
    :param w: inercia
    :param c1: coeficiente cognitivo
    :param c2: coeficiente social
    :param penalizacion: peso de la penalizacion externa
    :return: el enjambre ya ejecutado, con el mejor resultado y los historicos
    """
    fo = FuncionObjetivo(plantas, B, pd, penalizacion)
    ejambre = Ejambre(fo, plantas, num_particulas, iteraciones, w, c1, c2)
    ejambre.run()
    return ejambre


def main():

    # cargamos las plantas
    data = np.loadtxt("plantas.csv", delimiter=",", skiprows=1)

    plantas: list[Planta] = [
        Planta(*p[:3], tuple(p[3:])) for p in data
    ]

    # cargamos la matriz de perdidas (15x15)
    B = np.loadtxt("matriz_B.csv", delimiter=",")

    pd = 1980  # potencia demandada

    ejambre = ejecutar_pso(
        plantas,
        B,
        pd,
        num_particulas=1200,
        iteraciones=800,
        w=0.7,
        c1=1.5,
        c2=1.5,
    )

    print("El mejor costo conseguido es ", ejambre.f_gbest)

    #graficar_convergencia(ejambre.g_gbest_historico)
    #animar_desplazamiento(ejambre.posiciones_historico, ejambre.x_gbest_historico, plantas, B, pd)


if __name__ == "__main__":
    main()
