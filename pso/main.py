from ejambre import Ejambre
from planta import Planta
from FO import FuncionObjetivo
import numpy as np


def main():

    # cargamos las plantas
    data = np.loadtxt("plantas.csv", delimiter=",",skiprows=1)


    plantas: list[Planta] = [
        Planta(*p[:3],tuple(p[3:])) for p in data
    ]

    # cargamos la matriz de perdidas (15x15)
    B = np.loadtxt("matriz_B.csv", delimiter=",")

    fo = FuncionObjetivo(plantas,B)


    Ejambre(fo,plantas,10)



    pass


if __name__ == "__main__":
    main()