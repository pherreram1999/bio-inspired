"""
Graficas de resultados del PSO
"""
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
from matplotlib.animation import FuncAnimation, PillowWriter

from planta import Planta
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


def animar_desplazamiento(posiciones: np.ndarray, lideres: np.ndarray, plantas: list[Planta], B: np.ndarray,
                          pd: float, guardar_como: str = IMAGENES / "desplazamiento.gif", mostrar: bool = True, fps: int = 8):
    """
    Anima el movimiento de las particulas junto con las restricciones
    :param posiciones: arreglo (iteraciones + 1, particulas, plantas)
    :param lideres: x_gbest usado en cada iteracion (iteraciones, plantas)
    :param plantas: lista de plantas
    :param B: matriz de perdidas
    :param pd: potencia demandada
    :param guardar_como: nombre del gif a generar
    :param mostrar: si es verdadero abre la ventana de la animacion
    :param fps: cuadros por segundo
    :return:
    """
    li = np.array([p.li for p in plantas])
    ls = np.array([p.ls for p in plantas])
    a = np.array([p.a for p in plantas])
    b = np.array([p.b for p in plantas])
    c = np.array([p.c for p in plantas])

    # la posicion inicial y la primera iteracion comparten lider
    lideres = np.vstack([lideres[:1], lideres])

    def entregada(x):
        # potencia producida menos las perdidas
        return x.sum(axis=-1) - np.einsum("...i,ij,...j->...", x, B, x) / 10_000

    def costo(x):
        return (a * x ** 2 + b * x + c).sum(axis=-1)

    def porcentaje(x):
        return 100 * (x - li) / (ls - li)

    px, py = entregada(posiciones), costo(posiciones)
    gx, gy = entregada(lideres), costo(lideres)
    unidades = np.arange(1, len(plantas) + 1)
    desfase = np.linspace(-0.25, 0.25, posiciones.shape[1])

    azul, naranja = "#2a78d6", "#eb6834"
    fig, (ax_bal, ax_lim) = plt.subplots(1, 2, figsize=(13, 5.5), gridspec_kw={"width_ratios": [1, 1.3]})

    # restriccion de balance
    margen = 0.05 * (max(px.max(), pd) - min(px.min(), pd))
    x_min, x_max = min(px.min(), pd) - margen, max(px.max(), pd) + margen
    ax_bal.set_xlim(x_min, x_max)
    ax_bal.set_ylim(py.min() * 0.97, py.max() * 1.03)
    ax_bal.axvspan(x_min, pd, color="#d03b3b", alpha=0.10, label="No factible (falta potencia)")
    ax_bal.axvline(pd, color="#d03b3b", linestyle="--", linewidth=1.5, label=f"Demanda {pd:,.0f} MW")
    ax_bal.set_title("Restricción de balance")
    ax_bal.set_xlabel("ΣP − Ploss  (MW entregados)")
    ax_bal.set_ylabel("Costo F")
    ax_bal.yaxis.set_major_formatter("{x:,.0f}")
    nube = ax_bal.scatter([], [], s=40, color=azul, edgecolor="white", label="Partículas")
    estrella = ax_bal.scatter([], [], s=220, marker="*", color=naranja, edgecolor="black", label="Líder (Gbest)", zorder=3)
    ax_bal.legend(loc="upper left", fontsize=8)

    # restricciones de limites
    ax_lim.axhline(0, color="#d03b3b", linestyle="--", linewidth=1.5)
    ax_lim.axhline(100, color="#d03b3b", linestyle="--", linewidth=1.5)
    ax_lim.set_xlim(0.4, len(plantas) + 0.6)
    ax_lim.set_ylim(-8, 108)
    ax_lim.set_xticks(unidades)
    ax_lim.set_title("Límites de cada planta")
    ax_lim.set_xlabel("Planta")
    ax_lim.set_ylabel("Posición en su rango  (0 % = Pmin, 100 % = Pmax)")
    puntos = ax_lim.scatter([], [], s=18, color=azul, alpha=0.7)
    estrellas = ax_lim.scatter([], [], s=120, marker="*", color=naranja, edgecolor="black", zorder=3)

    titulo = fig.suptitle("")
    fig.tight_layout(rect=(0, 0, 1, 0.95))

    def actualizar(k):
        nube.set_offsets(np.column_stack([px[k], py[k]]))
        estrella.set_offsets([[gx[k], gy[k]]])
        x = (unidades[None, :] + desfase[:, None]).ravel()
        puntos.set_offsets(np.column_stack([x, porcentaje(posiciones[k]).ravel()]))
        estrellas.set_offsets(np.column_stack([unidades, porcentaje(lideres[k])]))
        factibles = int((px[k] >= pd).sum())
        titulo.set_text(f"Iteración {k} de {len(posiciones) - 1}   |   partículas que cubren la demanda: "
                        f"{factibles} de {posiciones.shape[1]}")
        return nube, estrella, puntos, estrellas, titulo

    animacion = FuncAnimation(fig, actualizar, frames=len(posiciones), interval=1000 / fps)
    Path(guardar_como).parent.mkdir(parents=True, exist_ok=True)
    animacion.save(guardar_como, writer=PillowWriter(fps=fps), dpi=90)

    if mostrar:
        plt.show()
    plt.close(fig)
