import random

import numpy as np

from FO import FuncionObjetivo
from particula import Particula
from planta import Planta


class Ejambre:


    def __init__(self, fo: FuncionObjetivo, plantas: list[Planta], num_particulas: int, iteraciones: int,w: float,c1: float,c2:float):
        self.__fo: FuncionObjetivo = fo
        self.__plantas = plantas
        self.__iteraciones = iteraciones
        self.__x_gbest = np.zeros(len(plantas))
        self.__f_gbest = 0

        self.__w = w
        self.__c1 = c1
        self.__c2 = c2


        self.__particulas = [
            Particula(self) for _ in range(num_particulas)
        ]
        pass


    @property
    def plantas(self):
        return self.__plantas.copy()


    @property
    def fo(self) -> FuncionObjetivo:
        return self.__fo

    @property
    def w(self) -> float:
        return self.__w

    @property
    def c1(self) -> float:
        return self.__c1

    @property
    def c2(self) -> float:
        return self.__c2

    @property
    def x_gbest(self) -> np.ndarray:
        return self.__x_gbest.copy()


    def __evaluacion(self):
        """
        Evalua la funcion objetivo en las particulas
        :return:
        """
        for p in self.__particulas:
            p.aptitud = self.__fo(p.posicion)

    def __determinar_particula_lider(self):
        """
        Dentro de las particulas, determina quien tiene la mejor para actualizar al lider
        :return:
        """
        valores = [p.f_xpbest for p in self.__particulas]
        i = np.argmin(valores)
        particula_lider = self.__particulas[i]

        self.__x_gbest = particula_lider.xp_best
        self.__f_gbest = particula_lider.f_xpbest



    def __actualizar_posiciones(self):
        """
        Actualiza las posiciones de las particulas
        :return:
        """
        for p in self.__particulas:
            p.actualizar_posicion()

    def __actualizar_xpbest_particulas(self):
        for p in self.__particulas:
            p.determinar_xpbest()





    def run(self):
        """
        Corre las iteraciones las particulas
        :return:
        """
        self.__evaluacion()
        for _ in range(self.__iteraciones):
            self.__determinar_particula_lider()
            self.__actualizar_posiciones()
            self.__evaluacion()
            self.__actualizar_xpbest_particulas()

        # solo para al final se consiga el mejor resultado
        self.__determinar_particula_lider()

    def __call__(self, *args, **kwargs):
        """
        Alias del metodo run
        :param args:
        :param kwargs:
        :return:
        """
        self.run()



        pass
