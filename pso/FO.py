"""
Funcion Objetivo
"""
import numpy as np

from planta import Planta


class FuncionObjetivo():

    def __init__(self,plantas:list,B, pd: int, penalizacion: float = 1_000):
        """
        Funcion Objetivo
        :param plantas: lista de plantas
        :param B: matriz de perdidas
        :param pd: potencia demandada
        """
        self.__B = B
        self.__plantas: list[Planta] = plantas
        self.__pd: int = pd
        self.__penalizacion: float = penalizacion

        # los coeficientes en arreglos para no usar ciclos
        self.__a = np.array([p.a for p in plantas])
        self.__b = np.array([p.b for p in plantas])
        self.__c = np.array([p.c for p in plantas])

        # cuenta cuantas veces se evalua la funcion
        self.__evaluaciones: int = 0

    @property
    def evaluaciones(self) -> int:
        return self.__evaluaciones

    def costo(self, potencias: np.ndarray) -> float:
        # costo total, sin penalizacion
        return float(np.sum(self.__a * potencias ** 2 + self.__b * potencias + self.__c))

    def perdidas(self, potencias: np.ndarray) -> float:
        # perdida de potencia por los medios de transporte, se utiliza la matriz propuesta
        # el arroba representa multiplicacion de matrices
        return float(potencias @ self.__B @ potencias) / 10_000

    def faltante(self, potencias: np.ndarray) -> float:
        # recordar que se mmultiplico por -1 para invertir la igualdad
        # es lo que falta: lo demandado, mas lo que pierde, menos lo que generemos
        # si es mayor que 0 no se cubre la demanda
        return self.__pd + self.perdidas(potencias) - float(np.sum(potencias))

    def evaluar(self, potencias: np.ndarray) -> float:
        self.__evaluaciones += 1

        # costo total
        F = self.costo(potencias)

        # Lo sigue es parte de restriccion del problema
        # se debe cubir la demada de los usuarios que esta dada pd (potencia demandada)
        f = self.faltante(potencias)

        # aplicamos las restriccione por penalizacion externa
        # si falta lo penalizamos
        return F + (self.__penalizacion * (max(0.0, f) ** 2))


    def __call__(self,posiciones: np.ndarray) -> float:
        return self.evaluar(posiciones)
