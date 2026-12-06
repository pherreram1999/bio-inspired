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

Los datos de las plantas están en `plantas.csv` y la matriz $B$ en `matriz_B.csv`.

## 2. Solución con PSO

El algoritmo de enjambre de partículas (PSO, variante global) mueve un conjunto de soluciones candidatas que comparten información.

| PSO | En este problema |
|---|---|
| Partícula | Un reparto de potencia: 15 valores en MW |
| Posición | Las potencias $P_1, \dots, P_{15}$ |
| Velocidad | Cuánto cambia cada potencia en una iteración |
| Aptitud | Costo más penalización (menor es mejor) |
| `xp_best` | El mejor reparto que ha visitado la partícula |
| `x_gbest` | El mejor reparto de todo el enjambre |

### Manejo de restricciones

**Balance de potencia (penalización externa).** Solo se castiga cuando falta potencia, con $R = 1000$:

$$\text{aptitud} = F(\mathbf{P}) + R \cdot \max(0,\; P_D + P_{loss} - \textstyle\sum_i P_i)^2$$

**Límites de cada planta.** Si una potencia sale de su rango, se genera una nueva posición y velocidad al azar para esa variable.

### Actualización

$$v = w\,v + c_1 r_1 (x_{pbest} - x) + c_2 r_2 (x_{gbest} - x)$$

$$x = x + v$$

- $w\,v$: **inercia**, conserva la dirección que llevaba.
- $c_1$: **componente cognitiva**, atrae hacia su mejor posición.
- $c_2$: **componente social**, atrae hacia el líder.
- $r_1, r_2$: números al azar entre 0 y 1.

### Algoritmo

1. Crear las partículas con posiciones al azar dentro de los límites y velocidades entre $-d$ y $d$, donde $d = P^{max} - P^{min}$.
2. Evaluar la aptitud.
3. En cada iteración: elegir al líder, actualizar velocidades y posiciones, corregir límites, evaluar y actualizar `xp_best`.
4. Devolver el mejor reparto encontrado.

### Parámetros

| Parámetro | Valor |
|---|---|
| Partículas | 1200 |
| Iteraciones | 800 |
| Inercia $w$ | 0.7 |
| $c_1$, $c_2$ | 1.5, 1.5 |
| Penalización $R$ | 1000 |

## 3. Diagrama de clases

```mermaid
classDiagram
    direction LR

    class Ejambre {
        -fo: FuncionObjetivo
        -plantas: list~Planta~
        -particulas: list~Particula~
        -x_gbest: ndarray
        -f_gbest: float
        -iteraciones: int
        -w: float
        -c1: float
        -c2: float
        +run()
        -evaluacion()
        -determinar_particula_lider()
        -actualizar_posiciones()
        -actualizar_xpbest_particulas()
        -registrar_posiciones()
    }

    class Particula {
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
    Particula --> Ejambre : consulta lider y parametros
    Ejambre --> FuncionObjetivo : evalua con
    Ejambre o-- "15" Planta
    FuncionObjetivo o-- "15" Planta
```

| Clase | Archivo | Responsabilidad |
|---|---|---|
| `Planta` | `planta.py` | Guarda límites y costos; genera posiciones y velocidades al azar |
| `FuncionObjetivo` | `FO.py` | Calcula costo, pérdidas y penalización |
| `Particula` | `particula.py` | Se mueve, respeta límites y recuerda su mejor posición |
| `Ejambre` | `ejambre.py` | Controla las iteraciones, elige al líder y guarda el historial |

`main.py` carga los datos y ejecuta el algoritmo. `graficador.py` genera la gráfica de convergencia y la animación.

## 4. Resultados

### Convergencia ($P_D$ = 1980 MW, semilla 0)

![Convergencia del PSO con demanda de 1980 MW](convergencia_pd1980.png)

La aptitud baja rápido en las primeras 200 iteraciones y después se estanca, con pocas mejoras. Termina en **30,184.41**.

### Viabilidad (10 ejecuciones, semillas 0 a 9)

La referencia es **29,850.59**, calculada con SLSQP (ver `problem.pdf`). No es un valor publicado.

| Medida | Resultado |
|---|---|
| Mejor costo | 30,184.41 (1.12 % sobre la referencia) |
| Costo promedio | 30,280.52 (1.44 %) |
| Peor costo | 30,404.26 (1.85 %) |
| Desviación estándar | 78.10 |
| Ejecuciones que cubren la demanda | 10 de 10 |

**La propuesta es viable:** en las 10 ejecuciones se cubre la demanda y se respetan los límites. **No alcanza el óptimo:** produce más de lo necesario (hasta 4.1 MW de excedente) y el costo queda entre 1.1 % y 1.9 % arriba.

Mejor reparto obtenido (semilla 0, MW):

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

Comparación con los mismos parámetros y semillas (esta variante **no está aplicada** en el código):

| Corrección de límites | Mejor | Promedio | Peor |
|---|---|---|---|
| Reinicio aleatorio (actual) | 30,184.41 | 30,280.52 | 30,404.26 |
| Recorte al límite | 29,850.54 | 29,850.54 | 29,850.54 |

Con el recorte, las 10 ejecuciones llegan a la referencia. Queda un faltante de unos 0.0074 MW, propio de la penalización externa, y por eso el costo aparece ligeramente por debajo de 29,850.59.

## 6. Ejecución

```bash
uv run main.py
```

El programa imprime la mejor aptitud. Para generar la gráfica, descomenta en `main.py`:

```python
graficar_convergencia(ejambre.g_gbest_historico)
```

La gráfica se guarda como `convergencia.png`. `main.py` no fija semilla, así que cada ejecución da un resultado un poco distinto.
