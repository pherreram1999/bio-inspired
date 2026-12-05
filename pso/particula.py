from typing import TYPE_CHECKING

import numpy as np

if TYPE_CHECKING:
    from ejambre import Ejambre


class Particula:

    def __velocidades_rand(self):
        plantas = self.__ejambre.plantas
        velocidades = np.zeros(len(plantas))
        for i,p in enumerate(plantas):
            amplitud = p.ls - p.li
            velocidades[i] = np.random.uniform(-amplitud, amplitud)
        return velocidades

    def __posiciones_rand(self):
        return [p.rand() for p in self.__ejambre.plantas]


    def __init__(self, ejambre: Ejambre):
        self.__ejambre = ejambre
        self.__posiciones = self.__posiciones_rand()
        self.__velocidades = self.__velocidades_rand()


    @property
    def posiciones(self):
        return self.__posiciones.copy()


    def __str__(self) -> str:
        return str([str(p) for p in self.__posiciones])


        pass
