# Motor de simulación explicado paso a paso

Esta guía explica de forma sencilla cómo funciona el motor implementado en
[`aplicacion/motor_simulacion.py`](aplicacion/motor_simulacion.py).

La idea principal es la siguiente:

> Cada fila representa un evento. La fila actual se construye copiando la fila
> anterior y aplicando un único cambio.

Durante la ejecución existen solamente dos objetos completos:

- `fila_anterior`: resultado del último evento procesado.
- `fila_actual`: copia de la anterior sobre la que se procesa el próximo evento.

Al terminar una iteración se intercambian:

```python
fila_anterior, fila_actual = fila_actual, fila_anterior
```

De esta forma no se crean millones de filas con listas de terminales.

## 1. Parámetros recibidos

El motor recibe un `ParametrosSimulacion`:

| Parámetro | Significado |
|---|---|
| `terminales` | Cantidad de terminales del sistema. |
| `media_llegada` | Media de la distribución exponencial de llegadas. |
| `desplazamiento_llegada` | Tiempo mínimo agregado a cada llegada. |
| `constante_procesamiento` | Constante `C` de la fórmula de procesamiento. |
| `media_procesamiento` | Media de la variable normal `X`. |
| `desviacion_procesamiento` | Desviación estándar de `X`. |
| `semilla` | Semilla del generador aleatorio. |
| `eventos` | Cantidad de eventos, sin contar la fila 0. |

Por lo tanto, si se solicitan `100.000` eventos, el vector contiene `100.001`
filas: la inicialización y los 100.000 eventos.

## 2. Datos que conserva cada fila de trabajo

Una `FilaTrabajo` contiene:

- Número de fila y tipo de evento.
- Terminal involucrada.
- Reloj y diferencia de tiempo `ΔT`.
- Cantidad de procesos anterior y actual.
- Aleatorios y valores usados para calcular el procesamiento.
- Métricas acumuladas.
- Estado y tiempo programado de cada terminal.

Para las terminales se utilizan dos arrays principales:

```python
estados_terminales[terminal]
tiempos_terminales[terminal]
```

`estados_terminales` utiliza estos códigos:

```text
0 = libre
1 = procesando
```

El significado de `tiempos_terminales` depende del estado:

```text
Terminal libre       → tiempo de su próxima llegada
Terminal procesando  → tiempo de finalización del procesamiento
```

Esto permite buscar el próximo evento comparando un solo array.

## 3. Inicialización: fila 0

La primera fila no parte de una fila anterior. Su objetivo es programar la
primera llegada de todas las terminales.

Para cada terminal se realiza lo siguiente:

1. Se genera un aleatorio uniforme `RND` entre 0 y 1.
2. Se calcula el tiempo entre llegadas:

```text
TELL = desplazamiento − media × ln(1 − RND)
```

3. La terminal se marca como libre.
4. `TELL` se guarda como su primera llegada programada.

Pseudocódigo:

```python
for terminal in range(cantidad_terminales):
    rnd = aleatorio.random()
    tell = desplazamiento - media * log(1 - rnd)

    estados_terminales[terminal] = LIBRE
    tiempos_terminales[terminal] = tell
```

Al terminar la fila 0:

- El reloj vale `0`.
- No hay procesos activos.
- Todas las terminales están libres.
- Cada terminal tiene una llegada futura programada.
- Todas las métricas valen `0`.

## 4. Comienzo de una iteración normal

Desde la fila 1 en adelante siempre se comienza copiando la fila anterior:

```python
fila_actual.copiar_desde(fila_anterior, nuevo_indice)
```

La copia conserva:

- Reloj.
- Cantidad de procesos.
- Métricas acumuladas.
- Estados de las terminales.
- Tiempos programados.

Después se limpian los datos que pertenecen exclusivamente al nuevo evento:

- Terminal involucrada.
- `RND A` y `RND B`.
- `X`.
- Tiempo de respuesta `TR`.
- `RND C`.
- Tiempo entre llegadas `TELL`.

## 5. Selección del próximo evento

El próximo evento es el menor valor de `tiempos_terminales`:

```python
terminal = buscar_terminal_del_proximo_evento(tiempos_terminales)
proximo_tiempo = tiempos_terminales[terminal]
```

Luego se actualizan el intervalo y el reloj:

```text
ΔT = próximo tiempo − reloj anterior
reloj actual = próximo tiempo
```

El estado de la terminal indica qué evento debe ejecutarse:

```text
Si está libre       → llegada de petición
Si está procesando  → fin de procesamiento
```

## 6. Métricas correspondientes al intervalo

Antes de modificar la cantidad de procesos se contabiliza el intervalo que
acaba de terminar. Para eso se utiliza `procesos_anteriores`.

### Tiempo ocioso

Si durante el intervalo anterior no había procesos:

```text
si N anterior = 0:
    tiempo ocioso += ΔT
```

### Tiempo con ocho o más procesos

```text
si N anterior ≥ 8:
    acumulado N≥8 += ΔT
```

### Tiempo por cantidad de procesos

También se acumula cuánto tiempo permaneció el sistema con cada valor de `N`:

```python
tiempo_por_cantidad[N_anterior] += delta_tiempo
```

Es importante hacer estos cálculos antes de procesar el evento porque `ΔT`
pertenece al estado anterior, no al estado resultante.

## 7. Llegada de una petición

Si la terminal seleccionada estaba libre, ocurre una llegada.

### 7.1 Aumentar procesos

```text
N actual = N anterior + 1
```

La petición que acaba de llegar ya forma parte de `N` para calcular su tiempo
de procesamiento.

### 7.2 Generar X con Box-Muller

Se generan dos uniformes `RND A` y `RND B`:

```text
R = √(-2 × ln(RND A))
Z₁ = R × cos(2π × RND B)
Z₂ = R × sin(2π × RND B)
```

Los valores normales son:

```text
X₁ = media + desviación × Z₁
X₂ = media + desviación × Z₂
```

`X₁` se utiliza en la llegada actual y `X₂` se guarda para la próxima llegada.
Por eso una llegada puede mostrar `X` pero no mostrar nuevos `RND A` y `RND B`:
está reutilizando el segundo valor del par anterior.

### 7.3 Calcular el tiempo de procesamiento

```text
TR = C + máx(X, 0) × N
```

El `máx(X, 0)` evita tiempos negativos si la normal genera un `X` menor que
cero.

### 7.4 Actualizar la terminal

```text
estado terminal = procesando
fin procesamiento = reloj + TR
```

El tiempo guardado para esa terminal deja de representar una llegada y pasa a
representar un fin de procesamiento.

### 7.5 Actualizar métricas de llegada

```text
peticiones += 1
suma demoras += TR
demora promedio = suma demoras / peticiones
demora máxima = máx(demora máxima anterior, TR)
máximo N = máx(máximo N anterior, N actual)
```

## 8. Fin de procesamiento

Si la terminal seleccionada estaba procesando, termina su petición.

### 8.1 Disminuir procesos

```text
N actual = N anterior − 1
```

### 8.2 Generar la próxima llegada

Se genera `RND C` y se vuelve a utilizar la distribución exponencial:

```text
TELL = desplazamiento − media × ln(1 − RND C)
```

### 8.3 Actualizar la terminal

```text
estado terminal = libre
próxima llegada = reloj + TELL
```

La terminal no genera otra petición mientras está procesando. Recién al
finalizar se programa su siguiente llegada.

También se suma el intervalo procesado al tiempo ocupado de esa terminal.

## 9. Probabilidad de congestión

Después de procesar el evento se calcula:

```text
P(N ≥ 8) = tiempo acumulado con N ≥ 8 / reloj
```

Esta probabilidad se calcula por tiempo de permanencia. No se calcula contando
cuántas filas tienen ocho procesos, porque las filas pueden representar
intervalos de duraciones muy diferentes.

## 10. Guardar la fila e intercambiar objetos

Los valores de la fila se guardan en arrays por columnas:

```text
relojes[i]
eventos[i]
terminales[i]
procesos[i]
demoras_promedio[i]
...
```

No se guarda un objeto `FilaEstado` completo. Después se intercambian las dos
filas de trabajo:

```python
fila_anterior, fila_actual = fila_actual, fila_anterior
```

La siguiente iteración reutiliza el objeto que quedó disponible.

## 11. Checkpoints y consulta de filas

Cada 1.000 eventos se guarda una copia compacta de:

- Estados de las terminales.
- Tiempos programados de las terminales.

Cuando el frontend solicita, por ejemplo:

```text
desde=5.200&cantidad=100
```

el backend:

1. Carga el checkpoint de la fila 5.000.
2. Reproduce los cambios compactos hasta la fila 5.200.
3. Construye objetos Pydantic solamente para las filas 5.200 a 5.299.
4. Devuelve esas filas como JSON.

Así se evita guardar millones de objetos anidados durante la simulación.

## 12. Ejemplo de depuración

Para este ejemplo se utilizan:

```text
terminales = 2
media llegada = 200
desplazamiento = 15
C = 0,1
media X = 10
desviación X = 5
semilla = 42
eventos = 4
```

### Fila 0: inicialización

```text
Terminal 1: RND = 0,6394 → TELL = 219,0121
Terminal 2: RND = 0,0250 → TELL = 20,0658
```

Estado resultante:

```text
Reloj = 0
N = 0
T1 libre, próxima llegada 219,0121
T2 libre, próxima llegada 20,0658
```

### Fila 1: llegada de Terminal 2

El menor tiempo programado es `20,0658`.

```text
ΔT = 20,0658 − 0 = 20,0658
N anterior = 0 → se acumulan 20,0658 de tiempo ocioso
N actual = 1
RND A = 0,2750
RND B = 0,2232
X = 11,3459
TR = 0,1 + 11,3459 × 1 = 11,4459
Fin T2 = 20,0658 + 11,4459 = 31,5117
```

Métricas:

```text
Máximo N = 1
Peticiones = 1
Σ demoras = 11,4459
Demora promedio = 11,4459
Tiempo ocioso = 20,0658
Demora máxima = 11,4459
```

### Fila 2: fin de Terminal 2

El menor tiempo es el fin programado `31,5117`.

```text
ΔT = 31,5117 − 20,0658 = 11,4459
N anterior = 1 → no acumula tiempo ocioso
N actual = 0
RND C = 0,7365
TELL = 281,7185
Próxima llegada T2 = 31,5117 + 281,7185 = 313,2302
```

Las métricas de demora no cambian porque no ingresó una nueva petición.

### Fila 3: llegada de Terminal 1

El menor tiempo ahora es `219,0121`.

```text
ΔT = 219,0121 − 31,5117 = 187,5004
N anterior = 0 → el intervalo se suma al tiempo ocioso
Tiempo ocioso = 20,0658 + 187,5004 = 207,5661
N actual = 1
```

Esta llegada utiliza el segundo `X` del Box-Muller anterior:

```text
X = 17,9204
TR = 0,1 + 17,9204 × 1 = 18,0204
Fin T1 = 219,0121 + 18,0204 = 237,0324
```

Métricas:

```text
Peticiones = 2
Σ demoras = 11,4459 + 18,0204 = 29,4663
Demora promedio = 29,4663 / 2 = 14,7331
Demora máxima = 18,0204
```

### Fila 4: fin de Terminal 1

```text
Reloj = 237,0324
ΔT = 18,0204
N anterior = 1
N actual = 0
RND C = 0,6767
TELL = 240,8346
Próxima llegada T1 = 477,8670
```

El siguiente evento sería la llegada de Terminal 2 en `313,2302`, porque es
menor que la llegada de Terminal 1 en `477,8670`.

## 13. Resumen del algoritmo

```text
INICIALIZAR fila 0
PROGRAMAR llegada para cada terminal

PARA cada evento:
    COPIAR fila anterior en fila actual
    BUSCAR el menor tiempo programado
    CALCULAR ΔT y avanzar el reloj
    ACUMULAR métricas del intervalo anterior

    SI la terminal está libre:
        PROCESAR llegada
        GENERAR X
        CALCULAR TR
        PROGRAMAR fin de procesamiento
    SI NO:
        PROCESAR fin
        GENERAR TELL
        PROGRAMAR próxima llegada

    CALCULAR probabilidad de congestión
    GUARDAR valores primitivos
    INTERCAMBIAR fila anterior y fila actual
```

La regla más importante para explicar el motor es:

> El reloj siempre salta al próximo evento, las métricas del intervalo se
> calculan con el estado anterior y el evento modifica una sola terminal.
