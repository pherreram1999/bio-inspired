"""
Funcion Objetivo
"""
import numpy as np

from planta import Planta


class FuncionObjetivo():

    def __init__(self,plantas:list,B):
        """
        Funcion Objetivo
        :param plantas: lista de plantas
        :param B: matriz de perdidas
        """
        self.__B = B
        self.__plantas: list[Planta] = plantas
        pass

    def evaluar(self, potencias: np.ndarray) -> float:
        # costo total
        F = 0
        for i,P in enumerate(potencias):
            planta: Planta = self.__plantas[i]
            F = F + ( planta.a ** (P**2) + (planta.b * P) + planta.c )

        n = len(potencias)

        # perdida de potencia
        P_loss = 0
        for i in range(n):
            for j in range(n):
                P_loss = P_loss + (potencias[i] * self.__B[i,j] * potencias[j])

        P_loss = P_loss / 10_000






    def __call__(self,posiciones: np.ndarray) -> float:
        return self.evaluar(posiciones)