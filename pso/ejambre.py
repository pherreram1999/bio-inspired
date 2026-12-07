import random

import numpy as np

from FO import FuncionObjetivo
from particula import Particula
from planta import Planta


class Ejambre:


    def __init__(
            self,
            fo: FuncionObjetivo,
            plantas: list[Planta],
            num_particulas: int,
            iteraciones: int,
            w: float,
            c1: float,
            c2:float,
            localmode: bool = False):
        """

        :param fo: Función Objetivo
        :param plantas: La lista de plantas con sus restricciones
        :param num_particulas:
        :param iteraciones: numero maximo de iteraciones
        :param w:
        :param c1:
        :param c2:
        :param localmode: si es verdadero usa vecindarios en anillo (anterior, ella, siguiente) en vez del lider global
        """
        self.__fo: FuncionObjetivo = fo
        self.__numero_particulas = num_particulas
        self.__plantas = plantas
        self.__iteraciones = iteraciones
        self.__x_gbest = np.zeros(len(plantas))
        self.__f_gbest = 0

        self.__f_gbest_historico = np.zeros(self.__iteraciones)
        self.__x_gbest_historico = np.zeros((self.__iteraciones, len(plantas)))
        self.__posiciones_historico = []

        self.__w = w
        self.__c1 = c1
        self.__c2 = c2

        self.__localmode = localmode


        self.__particulas = [
            Particula(self,i) for i in range(num_particulas)
        ]

        if self.__localmode:
            self.__generar_matriz_vecindarios()

    def __generar_matriz_vecindarios(self):
        self.__vecindarios = np.zeros((self.__numero_particulas, 3), dtype=int)
        self.__vecindarios[:,0] = np.arange(0, self.__numero_particulas)
        self.__vecindarios[:,1] = np.arange(-1, self.__numero_particulas - 1)
        self.__vecindarios[:,2] = np.arange(1, self.__numero_particulas + 1)
        self.__vecindarios[0,1] = self.__numero_particulas - 1
        self.__vecindarios[-1,-1] = 0

        # para almacenar el mejor valor por vencindario en forma de tupla (x_pbest,f_kbest)
        self.__vecindarios_k_best: list[tuple] = [None] * self.__numero_particulas


    @property
    def evaluaciones(self) -> int:
        return self.__fo.evaluaciones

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

    @property
    def g_gbest_historico(self) -> np.ndarray:
        return self.__f_gbest_historico.copy()

    @property
    def x_gbest_historico(self) -> np.ndarray:
        return self.__x_gbest_historico.copy()

    @property
    def f_gbest(self) -> float:
        return self.__f_gbest

    @property
    def posiciones_historico(self) -> np.ndarray:
        """
        :return: arreglo (iteraciones + 1, particulas, plantas)
        """
        return np.array(self.__posiciones_historico)

    @property
    def localmode(self) -> bool:
        return self.__localmode

    def get_vecinos_kbest(self,i: int) -> tuple:
        return self.__vecindarios_k_best[i]

    def __registrar_posiciones(self):
        self.__posiciones_historico.append([p.posicion for p in self.__particulas])

    def __evaluacion(self):
        """
        Evalua la funcion objetivo en las particulas
        :return:
        """
        for p in self.__particulas:
            p.aptitud = self.__fo(p.posicion)

    def __determinar_particula_lider_global(self):
        """
        Dentro de las particulas, determina quien tiene la mejor para actualizar al lider
        :return:
        """
        valores = [p.f_xpbest for p in self.__particulas]
        i = np.argmin(valores)
        particula_lider = self.__particulas[i]

        self.__x_gbest = particula_lider.xp_best
        self.__f_gbest = particula_lider.f_xpbest

    def __determinar_particula_lider_vecindarios(self):
        for i in range(self.__numero_particulas):
            vecinos = self.__vecindarios[i]
            best_i = np.argmin([self.__particulas[v].f_xpbest for v in vecinos])
            p_best = self.__particulas[vecinos[best_i]]
            self.__vecindarios_k_best[i] = (p_best.xp_best, p_best.f_xpbest)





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
        # la evaluacion inicial ya se hizo al crear las particulas
        self.__posiciones_historico = []
        self.__registrar_posiciones() # posiciones iniciales

        for i in range(self.__iteraciones):

            if self.__localmode:
                self.__determinar_particula_lider_vecindarios()

            self.__determinar_particula_lider_global()
            self.__actualizar_posiciones()
            self.__evaluacion()
            self.__actualizar_xpbest_particulas()

            self.__f_gbest_historico[i] = self.__f_gbest
            self.__x_gbest_historico[i] = self.__x_gbest
            self.__registrar_posiciones()

        # solo para al final se consiga el mejor resultado
        self.__determinar_particula_lider_global()
        # ajuste menor para las graficas, aunque creo se podria mejorar si invocasmo buscar al lider despues de actualizar posiciones
        self.__f_gbest_historico[-1] = self.__f_gbest
        self.__x_gbest_historico[-1] = self.__x_gbest

    def __call__(self, *args, **kwargs):
        """
        Alias del metodo run
        :param args:
        :param kwargs:
        :return:
        """
        self.run()



