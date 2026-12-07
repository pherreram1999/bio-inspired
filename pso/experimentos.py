# 30 corridas por variante (GBest y LBest) con el mismo presupuesto de evaluaciones
# usa los parametros de la afinacion (o los iniciales con --inicial para comparar)
#   uv run experimentos.py 160000
#   uv run experimentos.py 160000 --inicial
#   uv run experimentos.py 160000 --graficas   (solo rehace tablas y graficas con los datos guardados)
# guarda tablas y graficas en resources/resultados/
import argparse
import csv
import json
import time
from multiprocessing import Pool, cpu_count

import numpy as np

from rutas import RESOURCES

PD = 1980
REFERENCIA = 29_850.59  # SLSQP, no es un valor publicado
TOLERANCIA = 1e-3  # MW, para contar tambien las que cubren la demanda con tolerancia
SEMILLAS = range(100, 130)
INICIAL = dict(N=50, w=0.7, c1=1.5, c2=1.5, R=1_000)
NOMBRES = {"global": "GBest", "local": "LBest"}

_datos = None


def _iniciar():
    global _datos
    from main import cargar_datos
    _datos = cargar_datos()


def _correr(tarea):
    variante, cfg, semilla, presupuesto = tarea
    from main import ejecutar_pso
    plantas, B = _datos
    N = cfg["N"]
    e = ejecutar_pso(plantas, B, PD, N, presupuesto // N - 1, cfg["w"], cfg["c1"], cfg["c2"], cfg["R"],
                     localmode=(variante == "local"), semilla=semilla)
    x = e.x_gbest
    return variante, semilla, e.fo.costo(x), e.fo.faltante(x), e.evaluaciones, x, e.g_gbest_historico


def configuracion(inicial, presupuesto):
    if inicial:
        return {v: dict(INICIAL) for v in NOMBRES}
    ruta = RESOURCES / f"afinacion_{presupuesto // 1000}k" / "mejores.json"
    if not ruta.exists():
        raise SystemExit(f"No existe {ruta}, corre primero afinacion.py o usa --inicial")
    with open(ruta) as f:
        return json.load(f)


def correr_todo(cfg, semillas, presupuesto, procesos, iniciar=_iniciar):
    tareas = [(v, cfg[v], s, presupuesto) for v in NOMBRES for s in semillas]
    print(f"{len(tareas)} corridas, {procesos} procesos", flush=True)
    inicio = time.time()
    with Pool(procesos, initializer=iniciar) as pool:
        res = pool.map(_correr, tareas)
    print(f"Listo en {time.time() - inicio:.0f} s")
    return res


def mejor_factible(res, v):
    # la corrida con menor costo entre las que cubren la demanda (faltante <= 0)
    r = [x for x in res if x[0] == v and x[3] <= 0]
    return min(r, key=lambda x: x[2]) if r else None


def cargar(etiqueta):
    # lee las corridas guardadas, para rehacer tablas y graficas sin correr de nuevo
    carpeta = RESOURCES / "resultados"
    hist = np.load(carpeta / f"historicos_{etiqueta}.npz")
    visto = {v: 0 for v in NOMBRES}
    res = []
    with open(carpeta / f"corridas_{etiqueta}.csv") as f:
        for fila in csv.DictReader(f):
            v = fila["variante"]
            x = np.array([float(fila[f"P{i}"]) for i in range(1, 16)])
            res.append((v, int(fila["semilla"]), float(fila["costo"]), float(fila["faltante"]),
                        int(fila["evaluaciones"]), x, hist[v][visto[v]]))
            visto[v] += 1
    return res


def tabla_markdown(res, cfg, etiqueta, semillas):
    filas = ["| Variante | Mejor que cubre la demanda | Mejor (cualquiera) | Mediana | Media | Peor | Desv. est. | "
             f"Brecha media | Cubren la demanda | Cubren con tol. {TOLERANCIA:g} MW | Evaluaciones |",
             "|---|---|---|---|---|---|---|---|---|---|---|"]
    for v in NOMBRES:
        r = [x for x in res if x[0] == v]
        costo = np.array([x[2] for x in r])
        falta = np.array([x[3] for x in r])
        evals = sorted({x[4] for x in r})
        mf = mejor_factible(res, v)
        mejor = f"{mf[2]:,.2f} (semilla {mf[1]})" if mf else "ninguna"
        filas.append(f"| {NOMBRES[v]} | {mejor} | {costo.min():,.2f} | {np.median(costo):,.2f} | {costo.mean():,.2f} | {costo.max():,.2f} | "
                     f"{costo.std():,.2f} | {100 * (costo.mean() / REFERENCIA - 1):.2f} % | {int((falta <= 0).sum())}/{len(r)} | "
                     f"{int((falta <= TOLERANCIA).sum())}/{len(r)} | {', '.join(f'{e:,}' for e in evals)} |")
    params = "\n".join(f"- {NOMBRES[v]}: N = {cfg[v]['N']}, w = {cfg[v]['w']}, c1 = {cfg[v]['c1']}, c2 = {cfg[v]['c2']}, "
                       f"R = {cfg[v]['R']:g}" for v in NOMBRES)
    return (f"Configuracion: {etiqueta}. {len(semillas)} corridas por variante (semillas {semillas[0]} a "
            f"{semillas[-1]}). Referencia SLSQP: {REFERENCIA:,.2f}.\n\n{params}\n\n" + "\n".join(filas) + "\n")


def graficas(res, carpeta, etiqueta, cfg):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    colores = {"global": "#2a78d6", "local": "#eb6834"}
    mejores = {v: mejor_factible(res, v) for v in NOMBRES}

    def formato(ax):
        ax.yaxis.set_major_formatter("{x:,.0f}")
        ax.xaxis.set_major_formatter("{x:,.0f}")
        ax.grid(alpha=0.3)

    todo = np.concatenate([np.array([x[6] for x in res if x[0] == v]).ravel() for v in NOMBRES])
    tope = min(np.percentile(todo, 99), REFERENCIA * 1.12)

    # convergencia promedio, con el mejor valor que cubre la demanda al final de la curva
    fig, ax = plt.subplots(figsize=(9, 5))
    for v in NOMBRES:
        h = np.array([x[6] for x in res if x[0] == v])
        m, d = h.mean(axis=0), h.std(axis=0)
        # en el eje x van las evaluaciones, asi las dos variantes terminan en el mismo punto (mismo presupuesto)
        evals = cfg[v]["N"] * np.arange(1, h.shape[1] + 1)
        mf = mejores[v]
        extra = f" (mejor que cubre la demanda: {mf[2]:,.2f})" if mf else ""
        ax.plot(evals, m, color=colores[v], linewidth=2, label=f"{NOMBRES[v]}, media de {len(h)} corridas{extra}")
        ax.fill_between(evals, m - d, m + d, color=colores[v], alpha=0.15)
    ax.axhline(REFERENCIA, color="gray", linestyle="--", linewidth=1, label=f"Referencia SLSQP {REFERENCIA:,.2f}")
    ax.set_ylim(REFERENCIA - 100, tope)
    ax.set_xlabel("Evaluaciones de la función objetivo")
    ax.set_ylabel("f(x_Gbest)  (costo + penalización)")
    ax.set_title(f"Convergencia promedio ± desviación ({etiqueta})")
    formato(ax)
    ax.legend()
    fig.tight_layout()
    fig.savefig(carpeta / f"convergencia_{etiqueta}.png", dpi=150)
    plt.close(fig)

    # convergencia de la mejor corrida de cada variante (la que cubre la demanda y tiene menor costo)
    fig, ax = plt.subplots(figsize=(9, 5))
    for v in NOMBRES:
        r = mejores[v]
        if r is None:
            continue
        evals = cfg[v]["N"] * np.arange(1, len(r[6]) + 1)
        ax.plot(evals, r[6], color=colores[v], linewidth=2,
                label=f"{NOMBRES[v]}, semilla {r[1]} ({r[2]:,.2f}, {100 * (r[2] / REFERENCIA - 1):+.2f} %)")
    ax.axhline(REFERENCIA, color="gray", linestyle="--", linewidth=1, label=f"Referencia SLSQP {REFERENCIA:,.2f}")
    ax.set_ylim(REFERENCIA - 100, tope)
    ax.set_xlabel("Evaluaciones de la función objetivo")
    ax.set_ylabel("f(x_Gbest)  (costo + penalización)")
    ax.set_title(f"Mejor corrida que cubre la demanda ({etiqueta})")
    formato(ax)
    ax.legend()
    fig.tight_layout()
    fig.savefig(carpeta / f"convergencia_mejor_{etiqueta}.png", dpi=150)
    plt.close(fig)

    # diagrama de cajas, con el mejor valor que cubre la demanda entre paréntesis
    fig, ax = plt.subplots(figsize=(6.5, 5))
    datos = [[x[2] for x in res if x[0] == v] for v in NOMBRES]
    caja = ax.boxplot(datos, tick_labels=[NOMBRES[v] for v in NOMBRES], patch_artist=True)
    for parche, v in zip(caja["boxes"], NOMBRES):
        parche.set_facecolor(colores[v])
        parche.set_alpha(0.5)
    for k, v in enumerate(NOMBRES, start=1):
        if mejores[v]:
            # solo el valor entre parentesis, a la altura del mejor que cubre la demanda
            ax.annotate(f"({mejores[v][2]:,.2f})", (k, mejores[v][2]), textcoords="offset points", xytext=(0, -4),
                        ha="center", va="top", fontsize=9, color="black",
                        bbox=dict(fc="white", ec="none", pad=1.5))
    ax.axhline(REFERENCIA, color="gray", linestyle="--", linewidth=1, label="Referencia SLSQP")
    ax.set_xlabel("Entre paréntesis: mejor valor que cubre la demanda")
    ax.set_ylabel("Costo final")
    ax.set_title(f"Costo final de las {len(datos[0])} corridas ({etiqueta})")
    ax.yaxis.set_major_formatter("{x:,.0f}")
    ax.grid(alpha=0.3)
    ax.legend()
    fig.tight_layout()
    fig.savefig(carpeta / f"cajas_{etiqueta}.png", dpi=150)
    plt.close(fig)


def guardar(res, cfg, etiqueta, semillas):
    carpeta = RESOURCES / "resultados"
    carpeta.mkdir(parents=True, exist_ok=True)
    with open(carpeta / f"corridas_{etiqueta}.csv", "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["variante", "semilla", "costo", "faltante", "evaluaciones"] + [f"P{i}" for i in range(1, 16)])
        for v, s, costo, falta, ev, x, _ in res:
            w.writerow([v, s, costo, falta, ev] + [float(p) for p in x])
    np.savez_compressed(carpeta / f"historicos_{etiqueta}.npz",
                        **{v: np.array([x[6] for x in res if x[0] == v]) for v in NOMBRES})
    texto = tabla_markdown(res, cfg, etiqueta, list(semillas))
    (carpeta / f"tabla_{etiqueta}.md").write_text(texto, encoding="utf-8")
    print("\n" + texto)
    graficas(res, carpeta, etiqueta, cfg)
    print(f"Guardado en {carpeta}")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("presupuesto", type=int, nargs="?", default=160_000, help="evaluaciones por corrida")
    ap.add_argument("--inicial", action="store_true", help="usa los parametros iniciales del equipo")
    ap.add_argument("--graficas", action="store_true", help="rehace tablas y graficas con los datos guardados")
    ap.add_argument("--procesos", type=int, default=max(1, cpu_count()))
    a = ap.parse_args()

    etiqueta = ("inicial" if a.inicial else "afinada") + f"_{a.presupuesto // 1000}k"
    cfg = configuracion(a.inicial, a.presupuesto)
    res = cargar(etiqueta) if a.graficas else correr_todo(cfg, list(SEMILLAS), a.presupuesto, a.procesos)
    guardar(res, cfg, etiqueta, SEMILLAS)


if __name__ == "__main__":
    main()
