from FO import FuncionObjetivo
from particula import Particula
from planta import Planta


class Ejambre:


    def __init__(self, fo: FuncionObjetivo, plantas: list[Planta], num_particulas: int):
        self.__fo: FuncionObjetivo = fo
        self.__plantas = plantas


        self.__particulas = [
            Particula(self) for _ in range(num_particulas)
        ]
        fo(self.__particulas[0].posiciones)

        pass


    @property
    def plantas(self):
        return self.__plantas.copy()


    @property
    def fo(self) -> FuncionObjetivo:
        return self.__fo




        pass
