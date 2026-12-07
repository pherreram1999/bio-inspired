from __future__ import annotations

from typing import TYPE_CHECKING

import numpy as np
if TYPE_CHECKING:
    from ejambre import Ejambre


class Particula:


    def __init__(self, ejambre: Ejambre, index: int):
        self.__ejambre: Ejambre = ejambre
        self.__index: int = index

        # recordar para nuestro problema son potencias
        self.__posicion = self.__posiciones_rand()
        self.__velocidad = self.__velocidades_rand()

        self.__xp_best: np.ndarray = self.__posicion.copy() # al ser creado, la mejor posicion visitada es ella misma
        self.__f_xpbest: float = self.__ejambre.fo(self.__xp_best)

        self.__aptitud: float = self.__f_xpbest # es nuestra funcion evaludada, ya se evaluo arriba

    def __velocidades_rand(self) -> np.ndarray:
        plantas = self.__ejambre.plantas
        velocidades = np.zeros(len(plantas))
        for i,p in enumerate(plantas):
            velocidades[i] = p.vel_rand()
        return velocidades

    def __posiciones_rand(self):
        return np.array([p.pos_rand() for p in self.__ejambre.plantas])

    def actualizar_posicion(self):
        """
        Actualiza la velocidad y la posicion de la particula
        usando los parametros y el lider del enjambre
        valida que la nueva posicion se encuentre dentro del rango
        :return:
        """
        ejambre = self.__ejambre
        n = len(self.__posicion)
        r1 = np.random.uniform(0, 1, n)
        r2 = np.random.uniform(0, 1, n)

        # depende si es local con vencidarios o global para la toma del lider
        if not self.__ejambre.localmode:
            x_gbest = ejambre.x_gbest
        else:
            x_gbest, _ = ejambre.get_vecinos_kbest(self.__index)

        self.__velocidad = (ejambre.w * self.__velocidad
                            + (ejambre.c1 * r1 * (self.__xp_best - self.__posicion))
                            + (ejambre.c2 * r2 * (x_gbest - self.__posicion)))
        self.__posicion = self.__posicion + self.__velocidad

        self.validar_posicion()

    def validar_posicion(self):
        """
        Valida si las posición de la particula se encuentran  dentro de los rangos
        de lo contrario genera un random dentro del rango
        :return:
        """
        for i,p in enumerate(self.__ejambre.plantas):
            if not p.li <= self.__posicion[i] <= p.ls:
                self.__posicion[i] = p.pos_rand()
                self.__velocidad[i] = p.vel_rand()

    def determinar_xpbest(self):
        """
        Determina si el valor actual de la particula es mejor (aptitud)
        para actualizar su xpbest
        :return:
        """
        if self.__aptitud < self.__f_xpbest:
            self.__f_xpbest = self.__aptitud
            self.__xp_best = self.posicion



    @property
    def xp_best(self):
        return self.__xp_best.copy()

    @property
    def f_xpbest(self) -> float:
        return self.__f_xpbest

    @property
    def posicion(self):
        return self.__posicion.copy()

    @posicion.setter
    def posicion(self,value):
        self.__posicion = value

    @property
    def velocidad(self):
        return self.__velocidad.copy()

    @velocidad.setter
    def velocidad(self,value):
        self.__velocidad = value

    @property
    def aptitud(self):
        return self.__aptitud

    @aptitud.setter
    def aptitud(self,value):
        self.__aptitud = value


    def __str__(self) -> str:
        return str([str(p) for p in self.__posicion])


