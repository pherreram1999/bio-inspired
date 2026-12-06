import random


class Planta:

    def __init__(self, id: int,li: int, ls: int, costos: tuple[float,float,float]):
        """
        :param id: identificador de planta
        :param li: limite inferior
        :param ls: limite superior
        :param costos: Costos de produccion de la planta
        """
        self.__id = id
        self.__li = li
        self.__ls = ls
        self.__costos = costos
        self.__a = costos[0]
        self.__b = costos[1]
        self.__c = costos[2]

    def pos_rand(self):
        """
        Generar un valor aleatorio dentro de los limites de la planta
        :return:
        """
        return random.uniform(self.__li, self.__ls)

    def vel_rand(self):
        """
        Genera un valor aleatorio dentro de la amplitud
        :return:
        """
        d = self.__ls - self.__li
        return random.uniform(-d, d)


    @property
    def id(self):
        return self.__id

    @property
    def li(self):
        """
        :return: limite inferior
        """
        return self.__li

    @property
    def ls(self):
        """
        :return: limite superior
        """
        return self.__ls

    @property
    def a(self):
        return self.__a

    @property
    def b(self):
        return self.__b

    @property
    def c(self):
        return self.__c
