# Despacho económico de 15 plantas con PSO

## 1. El problema

Hay 15 plantas generadoras y una demanda de **1980 MW**. Cada planta tiene una potencia mínima y máxima, y su costo crece con lo que produce. Además, parte de la energía se pierde en las líneas de transmisión.

**Pregunta:** ¿cuántos MW debe producir cada planta para cubrir la demanda con el menor costo?

| Elemento | Expresión |
|---|---|
| Variables | $P_i$: potencia de la planta $i$, con $i = 1, \dots, 15$ |
| Objetivo | $\min F(\mathbf{P}) = \sum_{i=1}^{15} (a_i P_i^2 + b_i P_i + c_i)$ |
| Pérdidas | $P_{loss} = \frac{1}{10000} \sum_i \sum_j P_i B_{ij} P_j$ |
| Balance | $\sum_i P_i - P_{loss} - P_D \ge 0$, con $P_D = 1980$ |
| Límites | $P_i^{min} \le P_i \le P_i^{max}$ |

Los datos están en [`resources/datos/plantas.csv`](resources/datos/plantas.csv) y [`resources/datos/matriz_B.csv`](resources/datos/matriz_B.csv).

## 2. Solución con PSO

El algoritmo de enjambre de partículas (PSO) mueve un conjunto de soluciones candidatas que comparten información. Esta implementación soporta dos formas de compartirla:

- **Global:** todas las partículas siguen al mejor del enjambre completo.
- **Local:** cada partícula sigue al mejor de su vecindario, formado por ella y sus dos vecinas en un anillo doblemente enlazado.

| PSO | En este problema |
|---|---|
| Partícula | Un reparto de potencia: 15 valores en MW |
| Posición | Las potencias $P_1, \dots, P_{15}$ |
| Velocidad | Cuánto cambia cada potencia en una iteración |
| Aptitud | Costo más penalización (menor es mejor) |
| `xp_best` | El mejor reparto que ha visitado la partícula |
| Líder | `x_gbest` (global) o el mejor `xp_best` del vecindario (local) |

### Manejo de restricciones

**Balance de potencia (penalización externa).** Solo se castiga cuando falta potencia, con $R = 1000$:

$$\text{aptitud} = F(\mathbf{P}) + R \cdot \max(0,\; P_D + P_{loss} - \textstyle\sum_i P_i)^2$$

La restricción original es $h(\mathbf{P}) = \sum_i P_i - P_{loss} - P_D \ge 0$. Para usar penalización externa se invierte el signo (se multiplica por −1) y queda $f(\mathbf{P}) = P_D + P_{loss} - \sum_i P_i \le 0$, donde lo positivo es la violación. Por eso se usa $\max(0, f)$.

| | Original $h$ | Invertida $f$ (la del código) | Penalización |
|---|---|---|---|
| Falta potencia | $h < 0$ | $f > 0$ (es el faltante) | $R \cdot f^2$ |
| Cubre justo | $h = 0$ | $f = 0$ | 0 |
| Sobra potencia | $h > 0$ | $f < 0$ (es el excedente) | 0 |

En `FO.py`, la variable `f` es el **faltante**: demanda más pérdidas menos producción. Un valor negativo no es un error, significa que se produce más de lo necesario. Por ejemplo, $f = -4$ indica 4 MW de sobra y no se castiga, mientras que $f = +4$ indica 4 MW de falta y cuesta $1000 \cdot 4^2 = 16{,}000$.

Como solo se castiga cuando falta, la restricción actúa como una **desigualdad ($\ge$)** y no como una igualdad. Por eso algunas soluciones tienen unos MW de excedente y otras un faltante de milésimas, porque la penalización no es infinita. `problem.pdf` la escribe con $\ge 0$ pero la llama "de igualdad", y el modelo original de GAMS usa $= 0$. Si se pidiera igualdad, bastaría penalizar también el excedente usando $f^2$ en lugar de $\max(0, f)^2$.

**Límites de cada planta.** Si una potencia sale de su rango, se genera una nueva posición y velocidad al azar para esa variable.

### Actualización

$$v = w\,v + c_1 r_1 (x_{pbest} - x) + c_2 r_2 (x_{lider} - x)$$

$$x = x + v$$

- $w\,v$: **inercia**, conserva la dirección que llevaba.
- $c_1$: **componente cognitiva**, atrae hacia su mejor posición.
- $c_2$: **componente social**, atrae hacia el líder.
- $r_1, r_2$: números al azar entre 0 y 1.

### Algoritmo

1. Crear las partículas con posiciones al azar dentro de los límites y velocidades entre $-d$ y $d$, donde $d = P^{max} - P^{min}$.
2. Evaluar la aptitud y asignar `xp_best` inicial.
3. En cada iteración:
   1. Determinar el líder: el global y, en modo local, el de cada vecindario.
   2. Actualizar velocidades y posiciones, y corregir límites.
   3. Evaluar y actualizar `xp_best`.
4. Devolver el mejor reparto encontrado.

### Vecindario local (anillo doblemente enlazado)

Las partículas forman un anillo: cada una está enlazada con su **anterior** y su **siguiente**, y la primera se une con la última.

```
      ... ⇄ (i-1) ⇄ (i) ⇄ (i+1) ⇄ ...
                      └─ vecindario de i = { i-1, i, i+1 }
```

- La matriz `vecindarios` (n × 3) guarda los índices `[i, i-1, i+1]` de cada partícula.
- En cada iteración, antes de mover a nadie, se calcula el mejor `xp_best` de cada vecindario. Ese es el líder de la partícula `i`.
- El mejor global se sigue calculando, pero solo para reportar el resultado y el historial de convergencia.
- La información viaja una partícula por iteración, así que un enjambre muy grande tarda mucho en coordinarse. Con 1200 partículas, el mejor valor tarda unas 600 iteraciones en dar media vuelta al anillo.

### Parámetros usados

Se afinaron con `afinacion.py` (160,000 evaluaciones por corrida, igual en las dos variantes):

| Parámetro | Global | Local |
|---|---|---|
| Partículas | 20 | 100 |
| Iteraciones | 7999 | 1599 |
| Inercia $w$ | 0.05 | 0.05 |
| $c_1$ | 1.5 | 1.0 |
| $c_2$ | 2.5 | 2.0 |
| Penalización $R$ | 10,000 | 100,000 |

Las pruebas iniciales (secciones 4.2 en adelante) se hicieron con 50 partículas, 800 iteraciones, $w$ = 0.7, $c_1$ = $c_2$ = 1.5 y $R$ = 1000.

## 3. Diagrama de clases

```mermaid
classDiagram
    direction LR

    class Ejambre {
        -fo: FuncionObjetivo
        -plantas: list~Planta~
        -particulas: list~Particula~
        -localmode: bool
        -vecindarios: ndarray n x 3
        -vecindarios_k_best: list
        -x_gbest: ndarray
        -f_gbest: float
        -iteraciones: int
        -w: float
        -c1: float
        -c2: float
        +run()
        +get_vecinos_kbest(i) tuple
        -evaluacion()
        -determinar_particula_lider_global()
        -determinar_particula_lider_vecindarios()
        -generar_matriz_vecindarios()
        -actualizar_posiciones()
        -actualizar_xpbest_particulas()
        -registrar_posiciones()
    }

    class Particula {
        -index: int
        -posicion: ndarray
        -velocidad: ndarray
        -aptitud: float
        -xp_best: ndarray
        -f_xpbest: float
        +actualizar_posicion()
        +validar_posicion()
        +determinar_xpbest()
    }

    class FuncionObjetivo {
        -plantas: list~Planta~
        -B: ndarray
        -pd: int
        -penalizacion: float
        +evaluar(potencias) float
    }

    class Planta {
        -id: int
        -li: int
        -ls: int
        -a: float
        -b: float
        -c: float
        +pos_rand() float
        +vel_rand() float
    }

    Ejambre "1" *-- "many" Particula : crea
    Particula --> Ejambre : pide lider y parametros
    Ejambre --> FuncionObjetivo : evalua con
    Ejambre o-- "15" Planta
    FuncionObjetivo o-- "15" Planta
```

| Clase / módulo | Archivo | Responsabilidad |
|---|---|---|
| `Planta` | `planta.py` | Guarda límites y costos; genera posiciones y velocidades al azar |
| `FuncionObjetivo` | `FO.py` | Calcula costo, pérdidas y penalización |
| `Particula` | `particula.py` | Se mueve hacia su líder, respeta límites y recuerda su mejor posición |
| `Ejambre` | `ejambre.py` | Controla las iteraciones, arma el vecindario, elige líderes y guarda el historial |
| `rutas` | `rutas.py` | Rutas de `resources/`, calculadas desde el propio archivo |
| `main` | `main.py` | Carga datos, ejecuta el PSO y muestra el resultado |
| `graficador` | `graficador.py` | Gráfica de convergencia y animación |

## 4. Resultados

### 4.1 Resultados finales (30 corridas por variante, semillas 100 a 129)

Con `experimentos.py`, 160,000 evaluaciones por corrida. La referencia es 29,850.59.

| Configuración | Variante | Mejor que cubre la demanda | Media | Desv. est. | Brecha media | Cubren la demanda (g ≤ 0) |
|---|---|---|---|---|---|---|
| Parámetros iniciales | Global | 30,239.79 | 30,384.00 | 150.54 | 1.79 % | 21/30 |
| Parámetros iniciales | Local | 30,263.01 | 30,432.07 | 69.89 | 1.95 % | 20/30 |
| Parámetros afinados | Global | 30,021.12 | 30,109.46 | 81.62 | 0.87 % | 23/30 |
| Parámetros afinados | Local | 29,966.43 | 30,025.23 | 32.66 | 0.59 % | 17/30 |

"Mejor que cubre la demanda" es el menor costo entre las corridas con g ≤ 0. Hubo valores un poco menores pero que se quedan cortos de la demanda (por ejemplo GBest afinado 29,979.31, faltan 0.004 MW), y esos no se cuentan como mejor resultado. La tabla de cada experimento trae las dos columnas.

Las tablas completas, las corridas y las gráficas están en `resources/resultados/`:

- `convergencia_*.png`: curva promedio ± desviación de las 30 corridas, con el mejor valor que cubre la demanda en la leyenda.
- `convergencia_mejor_*.png`: la mejor corrida de cada variante (la que cubre la demanda y cuesta menos), con su valor y su brecha.
- `cajas_*.png`: diagrama de cajas del costo final, con el mejor valor que cubre la demanda entre paréntesis.

Para rehacer tablas y gráficas con las corridas ya guardadas (sin volver a correr): `uv run experimentos.py 160000 --graficas`.

### 4.2 Pruebas iniciales: convergencia, modo global ($P_D$ = 1980 MW, 1200 partículas, semilla 0)

![Convergencia del PSO con demanda de 1980 MW](resources/imagenes/convergencia_pd1980.png)

La aptitud baja rápido en las primeras 200 iteraciones y después se estanca, con pocas mejoras. Termina en **30,184.41**.

### 4.3 Global contra local (50 partículas, 800 iteraciones, semilla 0)

![Convergencia global contra local](resources/imagenes/comparacion_global_local.png)

El modo local baja más despacio porque la información del mejor valor tarda en recorrer el anillo.

### 4.4 Viabilidad (10 ejecuciones por configuración, semillas 0 a 9)

La referencia es **29,850.59**, calculada con SLSQP (ver [`problem.pdf`](resources/referencias/problem.pdf)). No es un valor publicado.

| Configuración | Mejor | Promedio | Peor | Desv. est. |
|---|---|---|---|---|
| Global, 50 partículas | 30,328.39 | 30,627.56 | 30,924.70 | 180.51 |
| Local, 50 partículas | 30,378.59 | 30,668.30 | 30,858.20 | 120.25 |
| Global, 1200 partículas | 30,184.41 | 30,280.52 | 30,404.26 | 78.10 |
| Local, 1200 partículas | 30,336.56 | 30,447.44 | 30,518.84 | 50.28 |

- **Respetan los límites y casi siempre cubren la demanda.** En algunas corridas queda un faltante de hasta 0.014 MW, propio de la penalización externa, así que con g ≤ 0 estricto esas no cuentan como viables.
- **Ninguna alcanza el óptimo:** el mejor resultado de cada configuración queda entre 1.1 % y 1.8 % sobre la referencia, y el peor de todos, 3.6 %.
- **El modo local no mejoró el costo en estas pruebas.** Sí redujo la dispersión entre corridas con 50 y con 1200 partículas, pero converge más lento con las mismas 800 iteraciones.
- **Más partículas ayudan** a los dos modos.

Mejor reparto obtenido con el modo global y 1200 partículas (semilla 0, MW):

| Planta | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 | 9 | 10 | 11 | 12 | 13 | 14 | 15 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| PSO | 590.43 | 349.73 | 58.09 | 66.01 | 152.59 | 392.87 | 455.94 | 102.39 | 28.75 | 32.02 | 40.98 | 54.30 | 45.61 | 17.34 | 15.38 |
| Referencia | 539.36 | 363.83 | 20 | 95.87 | 150 | 460 | 465 | 100 | 25 | 25 | 20 | 57.29 | 25 | 15 | 15 |

Producción total: 2402.43 MW. Pérdidas: 421.54 MW. Entregado: 1980.89 MW.

## 5. Mejora propuesta: recortar al límite

En la solución de referencia, 11 de las 15 plantas están en su mínimo o máximo. Reiniciar al azar aleja a las partículas de esa frontera. La alternativa es dejar la potencia en el límite que cruzó y poner su velocidad en cero:

```python
def validar_posicion(self):
    for i, p in enumerate(self.__ejambre.plantas):
        if not p.li <= self.__posicion[i] <= p.ls:
            self.__posicion[i] = np.clip(self.__posicion[i], p.li, p.ls)
            self.__velocidad[i] = 0
```

Comparación en modo global, 1200 partículas y 800 iteraciones (esta variante **no está aplicada** en el código principal, está aparte en `experimental_recorte.py`):

| Corrección de límites | Mejor | Promedio | Peor |
|---|---|---|---|
| Reinicio aleatorio (actual) | 30,184.41 | 30,280.52 | 30,404.26 |
| Recorte al límite | 29,850.54 | 29,850.54 | 29,850.54 |

Con el recorte, las 10 ejecuciones llegan a la referencia. Queda un faltante de unos 0.0074 MW, propio de la penalización externa, y por eso el costo aparece ligeramente por debajo de 29,850.59.

## 6. Estructura del proyecto

```
pso/
├── main.py                  # punto de entrada
├── ejambre.py               # enjambre (global y local)
├── particula.py
├── planta.py
├── FO.py                    # función objetivo
├── graficador.py
├── rutas.py                 # rutas de resources/
├── afinacion.py             # barrido de parámetros por etapas
├── experimentos.py          # 30 corridas por variante, tablas y gráficas
├── video.py                 # video de una corrida
├── videoPSO.py              # paneles del video
├── experimental_recorte.py  # variante con recorte al límite (aparte)
├── diagramas/               # diagrama de clases interactivo
└── resources/
    ├── datos/               # plantas.csv, matriz_B.csv
    ├── afinacion_40k/       # primera ronda de afinación (40,000 evaluaciones); afinacion.py --reducida usa su mejores.json
    ├── afinacion_160k/      # corridas y mejores parámetros (160,000 evaluaciones)
    ├── resultados/          # tablas, corridas y gráficas de los experimentos finales (160,000 evaluaciones)
    ├── imagenes/            # gráficas y videos
    └── referencias/         # PDFs del problema y de la teoría
```

Las rutas se calculan desde `rutas.py`, así que el programa funciona sin importar desde qué carpeta se ejecute.

## 7. Ejecución

```bash
uv run main.py
```

Afinación, experimentos y video:

```bash
uv run afinacion.py 40000                  # barrido completo (5 etapas)
uv run afinacion.py 160000 --reducida      # barrido corto con más evaluaciones
uv run experimentos.py 160000              # 30 corridas por variante con los mejores parámetros
uv run experimentos.py 160000 --inicial    # lo mismo con los parámetros iniciales
uv run experimentos.py 160000 --graficas   # solo rehace tablas y gráficas con lo guardado
uv run video.py local --semilla 120        # video de una corrida
uv run experimental_recorte.py 160000      # variante con recorte al límite
```

Con `--procesos N` se indica cuántos núcleos usar.

`main.py` usa dos funciones que puedes llamar desde otro script:

```python
from main import cargar_datos, ejecutar_pso, mostrar_resultado

plantas, B = cargar_datos()
ejambre = ejecutar_pso(
    plantas, B, 1980,
    num_particulas=100, iteraciones=1599,
    w=0.05, c1=1.0, c2=2.0, penalizacion=100_000,
    localmode=True,     # False = líder global, True = vecindario en anillo
    semilla=0,          # opcional: hace la ejecución reproducible
)
mostrar_resultado(ejambre, B, 1980)
```

- **Modo local:** requiere al menos 3 partículas.
- **Semilla:** si no se indica, cada ejecución da un resultado un poco distinto.
- **Gráficas:** descomenta en `main.py` las llamadas a `graficar_convergencia` y `animar_desplazamiento`. Se guardan en `resources/imagenes/`.
