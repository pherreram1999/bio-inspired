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

| Parámetro | Valor |
|---|---|
| Partículas | 50 (también se probó 1200) |
| Iteraciones | 800 |
| Inercia $w$ | 0.7 |
| $c_1$, $c_2$ | 1.5, 1.5 |
| Penalización $R$ | 1000 |
| Modo | `localmode=True` (anillo) o `False` (global) |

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

### Convergencia, modo global ($P_D$ = 1980 MW, 1200 partículas, semilla 0)

![Convergencia del PSO con demanda de 1980 MW](resources/imagenes/convergencia_pd1980.png)

La aptitud baja rápido en las primeras 200 iteraciones y después se estanca, con pocas mejoras. Termina en **30,184.41**.

### Global contra local (50 partículas, 800 iteraciones, semilla 0)

![Convergencia global contra local](resources/imagenes/comparacion_global_local.png)

El modo local baja más despacio porque la información del mejor valor tarda en recorrer el anillo.

### Viabilidad (10 ejecuciones por configuración, semillas 0 a 9)

La referencia es **29,850.59**, calculada con SLSQP (ver [`problem.pdf`](resources/referencias/problem.pdf)). No es un valor publicado.

| Configuración | Mejor | Promedio | Peor | Desv. est. |
|---|---|---|---|---|
| Global, 50 partículas | 30,328.39 | 30,627.56 | 30,924.70 | 180.51 |
| Local, 50 partículas | 30,378.59 | 30,668.30 | 30,858.20 | 120.25 |
| Global, 1200 partículas | 30,184.41 | 30,280.52 | 30,404.26 | 78.10 |
| Local, 1200 partículas | 30,336.56 | 30,447.44 | 30,518.84 | 50.28 |

- **Todas las configuraciones son viables:** respetan los límites y cubren la demanda. En algunas corridas queda un faltante de hasta 0.014 MW, propio de la penalización externa.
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

Comparación en modo global, 1200 partículas y 800 iteraciones (esta variante **no está aplicada** en el código):

| Corrección de límites | Mejor | Promedio | Peor |
|---|---|---|---|
| Reinicio aleatorio (actual) | 30,184.41 | 30,280.52 | 30,404.26 |
| Recorte al límite | 29,850.54 | 29,850.54 | 29,850.54 |

Con el recorte, las 10 ejecuciones llegan a la referencia. Queda un faltante de unos 0.0074 MW, propio de la penalización externa, y por eso el costo aparece ligeramente por debajo de 29,850.59.

## 6. Estructura del proyecto

```
pso/
├── main.py            # punto de entrada
├── ejambre.py         # enjambre (global y local)
├── particula.py
├── planta.py
├── FO.py              # función objetivo
├── graficador.py
├── rutas.py           # rutas de resources/
├── diagramas/         # diagrama de clases interactivo
└── resources/
    ├── datos/         # plantas.csv, matriz_B.csv
    ├── imagenes/      # gráficas y animación
    └── referencias/   # PDFs del problema y de la teoría
```

Las rutas se calculan desde `rutas.py`, así que el programa funciona sin importar desde qué carpeta se ejecute.

## 7. Ejecución

```bash
uv run main.py
```

`main.py` usa dos funciones que puedes llamar desde otro script:

```python
from main import cargar_datos, ejecutar_pso, mostrar_resultado

plantas, B = cargar_datos()
ejambre = ejecutar_pso(
    plantas, B, 1980,
    num_particulas=50, iteraciones=800,
    w=0.7, c1=1.5, c2=1.5,
    localmode=True,     # False = líder global, True = vecindario en anillo
    semilla=0,          # opcional: hace la ejecución reproducible
)
mostrar_resultado(ejambre, B, 1980)
```

- **Modo local:** requiere al menos 3 partículas.
- **Semilla:** si no se indica, cada ejecución da un resultado un poco distinto.
- **Gráficas:** descomenta en `main.py` las llamadas a `graficar_convergencia` y `animar_desplazamiento`. Se guardan en `resources/imagenes/`.
