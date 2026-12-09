"""
Graficas de resultados del PSO
"""
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np

from rutas import IMAGENES


def graficar_convergencia(historico: np.ndarray, guardar_como: str = IMAGENES / "convergencia.png", mostrar: bool = True):
    """
    Grafica el historico de f_gbest para ver la convergencia
    :param historico: valor de f_gbest en cada iteracion
    :param guardar_como: nombre de la imagen a generar
    :param mostrar: si es verdadero abre la ventana de la grafica
    :return:
    """
    iteraciones = np.arange(1, len(historico) + 1)

    fig, ax = plt.subplots(figsize=(9, 5))
    ax.plot(iteraciones, historico, color="#2a78d6", linewidth=2)

    # valor final
    ax.plot(iteraciones[-1], historico[-1], "o", color="#2a78d6", markersize=8)
    ax.annotate(f"{historico[-1]:,.2f}", (iteraciones[-1], historico[-1]),
                textcoords="offset points", xytext=(0, 10), ha="right")

    # con penalizaciones grandes los primeros valores aplastan la curva
    if historico.max() / historico.min() > 10:
        ax.set_yscale("log")

    ax.set_title("Convergencia del PSO")
    ax.set_xlabel("Iteración")
    ax.set_ylabel("f(x_Gbest)  (costo + penalización)")
    ax.yaxis.set_major_formatter("{x:,.0f}")
    ax.grid(color="#e5e5e5", linewidth=0.8)
    ax.spines[["top", "right"]].set_visible(False)
    fig.tight_layout()
    Path(guardar_como).parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(guardar_como, dpi=150)

    if mostrar:
        plt.show()
    plt.close(fig)

