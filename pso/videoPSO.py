import numpy as np
import matplotlib.pyplot as plt
from matplotlib.animation import FuncAnimation


''' Video de convergencia de PSO para el despacho económico (15 variables).
Adaptado de videoGA.py (Tarea 4). Con 15 variables ya no se puede dibujar la función
en 2D, así que el video tiene tres paneles:
 - Izquierda : enjambre proyectado en dos plantas (vars), con sus límites y el reparto de referencia
 - Arriba der: reparto del mejor individuo en las 15 plantas (0 = Pmin, 1 = Pmax) contra la referencia
 - Abajo der : convergencia del costo del mejor y su faltante de demanda g (g <= 0 cumple la demanda)

- histPob   : lista de poblaciones (Np x 15), una por iteración (incluye la inicial)
- histMejor : lista con el mejor individuo del enjambre en cada iteración (mismo largo que histPob)
              (en GBest es el líder global; en LBest, la mejor xpbest de todo el cúmulo)
- li, ls    : límites inferior y superior (listas de 15)
- fObj      : función objetivo original, fObj(ind) -> costo
- restr     : restr(ind) -> lista de restricciones g <= 0 (aquí [g])
- Pref,fRef : reparto y costo de referencia (SLSQP) para marcarlos
- paso      : cada cuántas iteraciones reales se tomó un cuadro (si se submuestreó el historial)
- vars      : índices de las dos plantas a proyectar (por defecto las unidades 1 y 2, que quedan intermedias) '''

def hacerVideo(histPob, histMejor, li, ls, fObj, restr, Pref, fRef, nombre, titulo,
               vars=(0, 1),
               pie='Marcos Axel Santiago Sisniega  |  Algoritmos Bioinspirados  |  6CV4',
               ymax=None, pausa=20, fps=10, paso=1):
	li = np.array(li, dtype=float)
	ls = np.array(ls, dtype=float)
	Pref = np.array(Pref, dtype=float)
	nVar = len(li)
	v1, v2 = vars
	nIter = len(histPob)

	# Costo y faltante de demanda del mejor, por iteración
	costos = np.array([fObj(m) for m in histMejor])
	faltante = np.array([restr(m)[0] for m in histMejor])

	fig = plt.figure(figsize=(12.5, 6.6))
	gs = fig.add_gridspec(2, 2, width_ratios=[1, 1.25], height_ratios=[1, 1])
	ax = fig.add_subplot(gs[:, 0])
	ax2 = fig.add_subplot(gs[0, 1])
	ax3 = fig.add_subplot(gs[1, 1])

	# Panel izquierdo: proyección del enjambre en dos plantas
	ax.add_patch(plt.Rectangle((li[v1], li[v2]), ls[v1] - li[v1], ls[v2] - li[v2],
	                           fill=False, ec='black', lw=1.2, ls='--'))
	ax.scatter([Pref[v1]], [Pref[v2]], marker='*', s=160, c='red', edgecolors='black',
	           label='Referencia (SLSQP)', zorder=3)
	puntos = ax.scatter([], [], c='white', edgecolors='black', s=28, label='Partículas', zorder=4)
	mejorPt = ax.scatter([], [], c='gold', edgecolors='black', s=60, marker='D', label='Mejor individuo', zorder=5)
	ax.scatter([], [], c='orange', edgecolors='black', s=28, label='No cubre la demanda')
	mx = 0.05 * (ls[v1] - li[v1]); my = 0.05 * (ls[v2] - li[v2])
	ax.set_xlim(li[v1] - mx, ls[v1] + mx); ax.set_ylim(li[v2] - my, ls[v2] + my)
	ax.set_box_aspect(1)
	ax.set_xlabel(f'P{v1+1} (MW)'); ax.set_ylabel(f'P{v2+1} (MW)')
	ax.grid(alpha=0.3); ax.legend(loc='upper right', fontsize=7)

	# Panel superior derecho: reparto del mejor en las 15 plantas, normalizado
	xs = np.arange(1, nVar + 1)
	refN = (Pref - li) / (ls - li)
	barras = ax2.bar(xs, np.zeros(nVar), color='tab:purple', alpha=0.8, label='Mejor individuo')
	ax2.scatter(xs, refN, marker='_', s=260, c='red', linewidths=2.5, label='Referencia', zorder=4)
	ax2.set_xticks(xs); ax2.set_ylim(-0.05, 1.3); ax2.set_xlim(0.4, nVar + 0.6)
	ax2.set_xlabel('Planta'); ax2.set_ylabel('(P - Pmin) / (Pmax - Pmin)')
	ax2.set_title('Reparto por planta (0 = mínimo, 1 = máximo)', fontsize=9)
	ax2.grid(alpha=0.3, axis='y'); ax2.legend(fontsize=7, loc='upper center', ncol=2)

	# Panel inferior derecho: convergencia (costo) y faltante de demanda
	ax3.axhline(fRef, color='red', ls='--', lw=1, label='Costo de referencia')
	linea, = ax3.plot([], [], color='tab:purple', lw=2, label='Costo del mejor')
	bajo = min(list(costos) + [fRef])
	alto = max(costos) if ymax is None else ymax
	margen = 0.05 * (alto - bajo) + 1e-9
	ax3.set_xlim(0, (nIter - 1) * paso)
	ax3.set_ylim(bajo - margen, alto + margen)
	ax3.set_xlabel('Iteración'); ax3.set_ylabel('Costo')
	ax3.grid(alpha=0.3)
	ax3b = ax3.twinx()
	ax3b.axhline(0, color='gray', ls=':', lw=1)
	lineaG, = ax3b.plot([], [], color='tab:orange', lw=1.5, label='g (faltante, MW)')
	gBajo = min(faltante.min(), 0); gAlto = max(faltante.max(), 0)
	gMarg = 0.08 * (gAlto - gBajo) + 1e-9
	ax3b.set_ylim(gBajo - gMarg, gAlto + gMarg)
	ax3b.set_ylabel('g (MW)  [g <= 0 cumple]')
	h1, l1 = ax3.get_legend_handles_labels(); h2, l2 = ax3b.get_legend_handles_labels()
	ax3.legend(h1 + h2, l1 + l2, fontsize=7, loc='upper right')

	# Título y pie de página
	fig.suptitle(titulo, fontsize=14, fontweight='bold')
	fig.text(0.5, 0.012, pie, ha='center', fontsize=9, color='dimgray')
	fig.tight_layout(rect=[0, 0.035, 1, 0.95])

	frames = list(range(nIter)) + [nIter - 1] * pausa

	def actualizar(it):
		pob = np.array(histPob[it])
		mejor = np.array(histMejor[it])
		cumple = np.array([restr(ind)[0] <= 0 for ind in pob])
		puntos.set_offsets(pob[:, [v1, v2]])
		puntos.set_facecolors(['white' if c else 'orange' for c in cumple])
		mejorPt.set_offsets([mejor[[v1, v2]]])
		mejorN = np.clip((mejor - li) / (ls - li), 0, 1)
		for barra, h in zip(barras, mejorN):
			barra.set_height(h)
		linea.set_data(np.arange(it + 1) * paso, costos[:it + 1])
		lineaG.set_data(np.arange(it + 1) * paso, faltante[:it + 1])
		texto = f'Iteración {it * paso}   |   costo = {costos[it]:.2f}   |   g = {faltante[it]:+.3f} MW   |   '
		texto += 'cubre la demanda' if faltante[it] <= 0 else 'NO cubre la demanda'
		ax.set_title(texto, fontsize=8)
		return puntos, mejorPt, linea, lineaG, *barras

	anim = FuncAnimation(fig, actualizar, frames=frames, interval=1000 // fps)
	try:
		anim.save(nombre + '.mp4', fps=fps, dpi=110)
		print('Guardado:', nombre + '.mp4')
	finally:
		plt.close(fig)
