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

    def evaluar(self, potencias: np.ndarray) -> float:
        # costo total
        F = 0
        for i,P in enumerate(potencias):
            planta: Planta = self.__plantas[i]
            F = F + ( planta.a * (P**2) + (planta.b * P) + planta.c )

        # Lo sigue es parte de restriccion del problema
        # se debe cubir la demada de los usuarios que esta dada pd (potencia demandada)
        n = len(potencias)

        # perdida de potencia por los medios de transporte, se utiliza la matriz propuesta
        p_loss = 0
        for i in range(n):
            for j in range(n):
                p_loss = p_loss + (potencias[i] * self.__B[i,j] * potencias[j])

        p_loss = p_loss / 10_000

        # aplicamos las restriccione por penalizacion externa


        # recordar que se mmultiplico por -1 para invertir la igualdad
        # es la restriccion del problema
        # en este caso es lo que falta, si falta lo penalizamos
        # que es lo demandado, mas lo lo que pierde, menos que lo que generemos
        f = self.__pd + p_loss - float(np.sum(potencias))


        return F + (self.__penalizacion * (np.max([0, f]) ** 2)  )


    def __call__(self,posiciones: np.ndarray) -> float:
        return self.evaluar(posiciones)