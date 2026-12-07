import random

import numpy as np

from FO import FuncionObjetivo
from ejambre import Ejambre
from graficador import graficar_convergencia, animar_desplazamiento
from planta import Planta
from rutas import PLANTAS_CSV, MATRIZ_B_CSV


def cargar_datos(ruta_plantas=PLANTAS_CSV, ruta_matriz_b=MATRIZ_B_CSV) -> tuple[list[Planta], np.ndarray]:
    """
    Carga las plantas y la matriz de perdidas desde los archivos csv
    :param ruta_plantas: csv con id, p_min, p_max, a, b y c de cada planta
    :param ruta_matriz_b: csv con la matriz de perdidas (15x15)
    :return: lista de plantas y matriz B
    """
    data = np.loadtxt(ruta_plantas, delimiter=",", skiprows=1)
    plantas = [Planta(*p[:3], tuple(p[3:])) for p in data]
    B = np.loadtxt(ruta_matriz_b, delimiter=",")
    return plantas, B


def ejecutar_pso(plantas: list[Planta], B: np.ndarray, pd: float, num_particulas: int, iteraciones: int,
                 w: float, c1: float, c2: float, penalizacion: float = 1_000, *,
                 localmode: bool = False, semilla: int | None = None) -> Ejambre:
    """
    Configura y ejecuta el PSO
    :param plantas: lista de plantas
    :param B: matriz de perdidas
    :param pd: potencia demandada
    :param num_particulas: cantidad de particulas del enjambre
    :param iteraciones: cantidad de iteraciones
    :param w: inercia
    :param c1: coeficiente cognitivo
    :param c2: coeficiente social
    :param penalizacion: peso de la penalizacion externa
    :param localmode: False usa un lider global; True usa vecindarios en anillo (cada particula
                      conoce a su anterior y a su siguiente)
    :param semilla: si se indica, la ejecucion es reproducible
    :return: el enjambre ya ejecutado, con el mejor resultado y los historicos
    """
    if num_particulas < 1 or iteraciones < 1:
        raise ValueError("num_particulas e iteraciones deben ser mayores a 0")
    if localmode and num_particulas < 3:
        raise ValueError("el modo local necesita al menos 3 particulas para formar el anillo")

    if semilla is not None:
        random.seed(semilla)
        np.random.seed(semilla)

    fo = FuncionObjetivo(plantas, B, pd, penalizacion)
    ejambre = Ejambre(fo, plantas, num_particulas, iteraciones, w, c1, c2, localmode)
    ejambre.run()
    return ejambre


def mostrar_resultado(ejambre: Ejambre, B: np.ndarray, pd: float):
    """
    Imprime el mejor reparto encontrado y si cubre la demanda
    """
    x = ejambre.x_gbest
    # el arroba representa multiplicacion de matrices
    # recordar que este para calcular perddias
    perdidas = x @ B @ x / 10_000
    faltante = pd + perdidas - x.sum() # lo faltante nos paso

    print(f"Mejor aptitud (costo + penalizacion): {ejambre.f_gbest:,.2f}")
    print(f"Evaluaciones de la funcion objetivo: {ejambre.evaluaciones:,}")
    print(f"Potencia por planta (MW): {np.round(x, 2).tolist()}")
    print(f"Producida: {x.sum():,.2f} MW | Perdidas: {perdidas:,.2f} MW | Demanda: {pd:,.0f} MW")
    print("Cubre la demanda" if faltante <= 0 else f"No cubre la demanda, faltan {faltante:,.4f} MW")


def main():
    plantas, B = cargar_datos()
    pd = 1980  # potencia demandada

    # parametros finales (160,000 evaluaciones)
    # local: num_particulas=100, iteraciones=1599, w=0.05, c1=1.0, c2=2.0, penalizacion=100_000
    # global: num_particulas=20, iteraciones=7999, w=0.05, c1=1.5, c2=2.5, penalizacion=10_000
    ejambre = ejecutar_pso(
        plantas,
        B,
        pd,
        num_particulas=100,
        iteraciones=1599,
        w=0.05,
        c1=1.0,
        c2=2.0,
        penalizacion=100_000,
        localmode=True,
    )

    mostrar_resultado(ejambre, B, pd)

    #graficar_convergencia(ejambre.g_gbest_historico)
    #animar_desplazamiento(ejambre.posiciones_historico, ejambre.x_gbest_historico, plantas, B, pd)


if __name__ == "__main__":
    main()
