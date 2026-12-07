# Afinacion de parametros del PSO, por etapas. GBest y LBest se afinan por separado.
#   uv run afinacion.py 40000              ronda completa (5 etapas)
#   uv run afinacion.py 160000 --reducida  ronda corta, parte de lo que salio con 40000
# cada corrida se guarda en el csv al terminar, si se interrumpe se vuelve a lanzar y sigue donde se quedo
import argparse
import csv
import json
import time
from multiprocessing import Pool, cpu_count

import numpy as np

from rutas import RESOURCES, IMAGENES

PD = 1980
REFERENCIA = 29_850.59  # SLSQP, no es un valor publicado
PENAL_REF = 1e5  # para ordenar las configuraciones: costo + 1e5 * faltante^2
BASE = dict(N=50, w=0.7, c1=1.5, c2=1.5, R=1_000)  # parametros iniciales del equipo
VARIANTES = ("global", "local")
COLUMNAS = ["etapa", "variante", "N", "iteraciones", "w", "c1", "c2", "R", "semilla",
            "costo", "faltante", "evaluaciones", "segundos"]

CARPETA = RESOURCES / "afinacion_40k"
_datos = None


def _iniciar():
    global _datos
    from main import cargar_datos
    _datos = cargar_datos()


def _correr(tarea):
    etapa, (variante, N, w, c1, c2, R), semilla, presupuesto = tarea
    from main import ejecutar_pso
    plantas, B = _datos
    iteraciones = presupuesto // N - 1
    t = time.time()
    e = ejecutar_pso(plantas, B, PD, N, iteraciones, w, c1, c2, R,
                     localmode=(variante == "local"), semilla=semilla)
    x = e.x_gbest
    return [etapa, variante, N, iteraciones, w, c1, c2, R, semilla,
            e.fo.costo(x), e.fo.faltante(x), e.evaluaciones, round(time.time() - t, 3)]


def _cfg(variante, N, w, c1, c2, R):
    return (variante, int(N), round(float(w), 4), round(float(c1), 4), round(float(c2), 4), float(R))


def cargar_corridas():
    ruta = CARPETA / "corridas.csv"
    if not ruta.exists():
        return []
    with open(ruta) as f:
        return [dict(etapa=int(r["etapa"]), variante=r["variante"], N=int(r["N"]), w=float(r["w"]),
                     c1=float(r["c1"]), c2=float(r["c2"]), R=float(r["R"]), semilla=int(r["semilla"]),
                     costo=float(r["costo"]), faltante=float(r["faltante"])) for r in csv.DictReader(f)]


def ejecutar(etapa, configs, semillas, procesos, presupuesto):
    # corre las combinaciones (config, semilla) que todavia no estan en el csv
    CARPETA.mkdir(parents=True, exist_ok=True)
    hechas = {(r["variante"], r["N"], r["w"], r["c1"], r["c2"], r["R"], r["semilla"]) for r in cargar_corridas()}
    tareas = []
    for cfg in dict.fromkeys(configs):
        for s in semillas:
            if (*cfg, s) not in hechas:
                tareas.append((etapa, cfg, s, presupuesto))
    print(f"Etapa {etapa}: {len(set(configs))} configuraciones, {len(tareas)} corridas por hacer", flush=True)
    if not tareas:
        return
    ruta = CARPETA / "corridas.csv"
    nuevo = not ruta.exists()
    inicio = time.time()
    with open(ruta, "a", newline="") as f, Pool(procesos, initializer=_iniciar) as pool:
        w = csv.writer(f)
        if nuevo:
            w.writerow(COLUMNAS)
        for i, fila in enumerate(pool.imap_unordered(_correr, tareas), 1):
            w.writerow(fila)
            f.flush()
            if i % 50 == 0 or i == len(tareas):
                print(f"  {i}/{len(tareas)}  ({time.time() - inicio:.0f} s)", flush=True)


def resumir(filas):
    grupos = {}
    for f in filas:
        grupos.setdefault((f["variante"], f["N"], f["w"], f["c1"], f["c2"], f["R"]), []).append(f)
    res = []
    for k, g in grupos.items():
        costo = np.array([f["costo"] for f in g])
        falta = np.array([f["faltante"] for f in g])
        res.append(dict(variante=k[0], N=k[1], w=k[2], c1=k[3], c2=k[4], R=k[5], n=len(g),
                        mejor=costo.min(), media=costo.mean(), peor=costo.max(), desv=costo.std(),
                        brecha=100 * (costo.mean() / REFERENCIA - 1), cubre=int((falta <= 0).sum()),
                        efectivo=(costo + PENAL_REF * np.maximum(falta, 0) ** 2).mean()))
    return res


def mejores(filas, variante, k=1, etapas=None, min_n=1):
    sel = [f for f in filas if f["variante"] == variante and (etapas is None or f["etapa"] in etapas)]
    res = [r for r in resumir(sel) if r["n"] >= min_n]
    return sorted(res, key=lambda r: r["efectivo"])[:k]


def imprimir(res, titulo, k=8):
    print(f"\n{titulo}")
    print(f"{'N':>4} {'w':>5} {'c1':>5} {'c2':>5} {'R':>8} {'n':>3} {'mejor':>10} {'media':>10} {'peor':>10} {'desv':>8} {'brecha':>7} {'cubre':>7}")
    for r in sorted(res, key=lambda r: r["efectivo"])[:k]:
        print(f"{r['N']:>4} {r['w']:>5.2f} {r['c1']:>5.2f} {r['c2']:>5.2f} {r['R']:>8g} {r['n']:>3} {r['mejor']:>10.2f} "
              f"{r['media']:>10.2f} {r['peor']:>10.2f} {r['desv']:>8.2f} {r['brecha']:>6.2f}% {r['cubre']:>3}/{r['n']:<3}")


def etapa_y_tabla(numero, titulo, configs, semillas, procesos, p):
    ejecutar(numero, configs, semillas, procesos, p)
    filas = [f for f in cargar_corridas() if f["etapa"] == numero]
    for v in VARIANTES:
        imprimir(resumir([f for f in filas if f["variante"] == v]), f"{titulo} ({v})")


def guardar_mejores(p, titulo, etapa):
    # valida los mejores con semillas nuevas y guarda el ganador de cada variante en mejores.json
    filas = [f for f in cargar_corridas() if f["etapa"] == etapa]
    elegidas = {}
    for v in VARIANTES:
        res = resumir([f for f in filas if f["variante"] == v])
        imprimir(res, f"{titulo} ({v}): validacion con semillas nuevas", k=10)
        b = min(res, key=lambda r: r["efectivo"])
        elegidas[v] = dict(N=b["N"], iteraciones=p // b["N"] - 1, w=b["w"], c1=b["c1"], c2=b["c2"], R=b["R"],
                           media=b["media"], desv=b["desv"], brecha=b["brecha"], cubre=f"{b['cubre']}/{b['n']}")
    with open(CARPETA / "mejores.json", "w") as f:
        json.dump(elegidas, f, indent=2)
    print(f"\nGuardado {CARPETA / 'mejores.json'}")
    print(json.dumps(elegidas, indent=2))


def ronda_completa(procesos, p):
    # etapa 1: w x c (c1 = c2), 20 semillas
    configs = [_cfg(v, BASE["N"], w, c, c, BASE["R"]) for v in VARIANTES
               for w in (0.3, 0.4, 0.5, 0.6, 0.7, 0.8, 0.9) for c in (0.5, 1.0, 1.5, 2.0, 2.5)]
    etapa_y_tabla(1, "Etapa 1: w x c", configs, range(1000, 1020), procesos, p)

    # etapa 2: w, c1 y c2 por separado alrededor de la mejor, 30 semillas nuevas
    filas = cargar_corridas()
    configs = []
    for v in VARIANTES:
        b = mejores(filas, v, 1, etapas={1})[0]
        for a in (-0.1, 0, 0.1):
            for x in (-0.5, 0, 0.5):
                for y in (-0.5, 0, 0.5):
                    configs.append(_cfg(v, b["N"], min(max(b["w"] + a, 0.1), 0.99), max(b["c1"] + x, 0.25),
                                        max(b["c2"] + y, 0.25), b["R"]))
    etapa_y_tabla(2, "Etapa 2: w, c1, c2", configs, range(2000, 2030), procesos, p)

    # etapa 3: numero de particulas (el presupuesto es fijo, asi que cambian las iteraciones)
    filas = cargar_corridas()
    configs = []
    for v in VARIANTES:
        b = mejores(filas, v, 1, etapas={2})[0]
        configs += [_cfg(v, N, b["w"], b["c1"], b["c2"], b["R"]) for N in (20, 25, 40, 50, 80, 100)]
    etapa_y_tabla(3, "Etapa 3: numero de particulas", configs, range(3000, 3030), procesos, p)

    # etapa 4: penalizacion R
    filas = cargar_corridas()
    configs = []
    for v in VARIANTES:
        b = mejores(filas, v, 1, etapas={3})[0]
        configs += [_cfg(v, b["N"], b["w"], b["c1"], b["c2"], R) for R in (1e2, 1e3, 1e4, 1e5, 1e6)]
    etapa_y_tabla(4, "Etapa 4: penalizacion R", configs, range(4000, 4030), procesos, p)

    # etapa 5: las 3 mejores de cada variante y la inicial, 50 semillas nuevas
    filas = cargar_corridas()
    configs = []
    for v in VARIANTES:
        for r in mejores(filas, v, 3, etapas={2, 3, 4}, min_n=30):
            configs.append(_cfg(v, r["N"], r["w"], r["c1"], r["c2"], r["R"]))
        configs.append(_cfg(v, BASE["N"], BASE["w"], BASE["c1"], BASE["c2"], BASE["R"]))
    ejecutar(5, configs, range(5000, 5050), procesos, p)
    guardar_mejores(p, "Etapa 5", 5)


def ronda_reducida(procesos, p):
    # parte de los mejores parametros de la ronda de 40,000
    with open(RESOURCES / "afinacion_40k" / "mejores.json") as f:
        previa = json.load(f)

    # etapa 1: N x w, 20 semillas
    configs = [_cfg(v, N, w, previa[v]["c1"], previa[v]["c2"], previa[v]["R"]) for v in VARIANTES
               for N in (20, 50, 100, 200) for w in (0.05, 0.1, 0.2, 0.3)]
    etapa_y_tabla(1, "Etapa 1: N x w", configs, range(1000, 1020), procesos, p)

    # etapa 2: c1 x c2 alrededor de la mejor, 20 semillas nuevas
    filas = cargar_corridas()
    configs = []
    for v in VARIANTES:
        b = mejores(filas, v, 1, etapas={1})[0]
        configs += [_cfg(v, b["N"], b["w"], c1, c2, b["R"]) for c1 in (1.0, 1.5, 2.0) for c2 in (1.5, 2.0, 2.5)]
    etapa_y_tabla(2, "Etapa 2: c1 x c2", configs, range(2000, 2020), procesos, p)

    # etapa 3: penalizacion R
    filas = cargar_corridas()
    configs = []
    for v in VARIANTES:
        b = mejores(filas, v, 1, etapas={2})[0]
        configs += [_cfg(v, b["N"], b["w"], b["c1"], b["c2"], R) for R in (1e3, 1e4, 1e5)]
    etapa_y_tabla(3, "Etapa 3: penalizacion R", configs, range(3000, 3020), procesos, p)

    # etapa 4: las 3 mejores, la de 40,000 y la inicial, 30 semillas nuevas
    filas = cargar_corridas()
    configs = []
    for v in VARIANTES:
        for r in mejores(filas, v, 3, etapas={1, 2, 3}, min_n=20):
            configs.append(_cfg(v, r["N"], r["w"], r["c1"], r["c2"], r["R"]))
        q = previa[v]
        configs.append(_cfg(v, q["N"], q["w"], q["c1"], q["c2"], q["R"]))
        configs.append(_cfg(v, BASE["N"], BASE["w"], BASE["c1"], BASE["c2"], BASE["R"]))
    ejecutar(4, configs, range(4000, 4030), procesos, p)
    guardar_mejores(p, "Etapa 4", 4)


def graficas():
    # graficas de la ronda de 40,000 (w x c, numero de particulas y penalizacion)
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    filas = cargar_corridas()
    IMAGENES.mkdir(parents=True, exist_ok=True)
    nombres = {"global": "GBest", "local": "LBest"}

    # etapa 1: mapa de calor w x c
    r1 = resumir([f for f in filas if f["etapa"] == 1])
    if r1:
        fig, ejes = plt.subplots(1, 2, figsize=(11, 4.5))
        for ax, v in zip(ejes, VARIANTES):
            rr = [r for r in r1 if r["variante"] == v]
            W = sorted({r["w"] for r in rr})
            C = sorted({r["c1"] for r in rr})
            Z = np.full((len(W), len(C)), np.nan)
            for r in rr:
                Z[W.index(r["w"]), C.index(r["c1"])] = r["media"]
            im = ax.imshow(Z, cmap="viridis_r", aspect="auto")
            ax.set_xticks(range(len(C)), [f"{c:g}" for c in C])
            ax.set_yticks(range(len(W)), [f"{w:g}" for w in W])
            for i in range(len(W)):
                for j in range(len(C)):
                    ax.text(j, i, f"{Z[i, j]:,.0f}", ha="center", va="center", color="white", fontsize=8)
            ax.set_xlabel("c1 = c2")
            ax.set_ylabel("w")
            ax.set_title(f"{nombres[v]}: costo medio")
            fig.colorbar(im, ax=ax)
        fig.suptitle("Etapa 1: barrido de w x c (N = 50, R = 1000, 20 semillas)")
        fig.tight_layout()
        fig.savefig(IMAGENES / "afinacion_w_c.png", dpi=150)
        plt.close(fig)

    # etapas 3 y 4: N y R
    for etapa, campo, nombre, escala in ((3, "N", "Numero de particulas", "linear"), (4, "R", "Penalizacion R", "log")):
        rr = resumir([f for f in filas if f["etapa"] == etapa])
        if not rr:
            continue
        fig, ejes = plt.subplots(1, 2, figsize=(11, 4.2))
        for v, color in zip(VARIANTES, ("#2a78d6", "#eb6834")):
            sel = sorted([r for r in rr if r["variante"] == v], key=lambda r: r[campo])
            x = [r[campo] for r in sel]
            m = np.array([r["media"] for r in sel])
            d = np.array([r["desv"] for r in sel])
            ejes[0].errorbar(x, m, yerr=d, marker="o", capsize=3, color=color, label=nombres[v])
            ejes[1].plot(x, [100 * r["cubre"] / r["n"] for r in sel], marker="o", color=color, label=nombres[v])
        ejes[0].axhline(REFERENCIA, color="gray", linestyle="--", linewidth=1, label="Referencia SLSQP")
        ejes[0].set_ylabel("Costo (media y desviacion)")
        ejes[1].set_ylabel("% de corridas que cubren la demanda (g <= 0)")
        for ax in ejes:
            ax.set_xscale(escala)
            ax.set_xlabel(nombre)
            ax.grid(alpha=0.3)
            ax.legend(fontsize=8)
        fig.suptitle(f"Etapa {etapa}: efecto de {nombre.lower()}")
        fig.tight_layout()
        fig.savefig(IMAGENES / f"afinacion_{campo}.png", dpi=150)
        plt.close(fig)
    print("Graficas guardadas en resources/imagenes/afinacion_*.png")


def main():
    global CARPETA
    ap = argparse.ArgumentParser()
    ap.add_argument("presupuesto", type=int, nargs="?", default=40_000, help="evaluaciones por corrida")
    ap.add_argument("--reducida", action="store_true", help="ronda corta, necesita la de 40000 terminada")
    ap.add_argument("--procesos", type=int, default=max(1, cpu_count()))
    a = ap.parse_args()

    CARPETA = RESOURCES / f"afinacion_{a.presupuesto // 1000}k"
    if a.reducida:
        ronda_reducida(a.procesos, a.presupuesto)
    else:
        ronda_completa(a.procesos, a.presupuesto)
        graficas()


if __name__ == "__main__":
    main()
