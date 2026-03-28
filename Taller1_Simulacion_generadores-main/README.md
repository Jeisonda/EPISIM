# Generadores de Números Pseudoaleatorios

Proyecto en Python para generar números pseudoaleatorios mediante distintos algoritmos. 

---

## Requisitos

- Python 3.10 o superior 
- No se necesitan dependencias externas

Para ejecutar la interfaz gráfica:

```bash
python ui.py
```

Para usar los generadores directamente desde código, importar desde `generators.py`.

---

## Archivos del proyecto

```
├── generators.py       # Algoritmos de generación de números pseudoaleatorios
├── ui.py               # Interfaz gráfica (Tkinter)
├── import_seeds.py     # Lectura de semillas desde archivos CSV
├── mid_square.csv      # Ejemplo de semillas para Cuadrados Medios
└── congruence.csv      # Ejemplo de parámetros para el método Congruencial
```

---

## Generadores (`generators.py`)

### 1. Cuadrados Medios — `mid_square(seed, number_ri)`

Eleva la semilla al cuadrado, extrae los dígitos centrales y usa ese resultado como siguiente semilla.

**Parámetros:**

| Parámetro   | Tipo  | Descripción                                      |
|-------------|-------|--------------------------------------------------|
| `seed`      | `int` | Semilla inicial. Debe tener al menos 3 dígitos.  |
| `number_ri` | `int` | Cantidad de números a generar.                   |

**Retorna:** `list[float]` — lista de valores entre 0 y 1.

**Ejemplo:**
```python
from generators import mid_square

resultados = mid_square(1234, 5)
print(resultados)  # [0.5227, 0.3215, ...]
```

> IMPORTANTE: La semilla debe tener mínimo 3 dígitos. De lo contrario se lanza una excepción.

---

### 2. Congruencial Mixto — `congruence(xo, k, c, g, number_ri)`

Método congruencial general. Aplica la fórmula:

```
Xi = (Xi-1 * a + c) mod m
```

Donde `a = 1 + 2k` y `m = 2^g`.

**Parámetros:**

| Parámetro   | Tipo  | Descripción                                       |
|-------------|-------|---------------------------------------------------|
| `xo`        | `int` | Semilla inicial.                                  |
| `k`         | `int` | Multiplicador (se usa como `a = 1 + 2k`).         |
| `c`         | `int` | Incremento (constante aditiva).                   |
| `g`         | `int` | Módulo en potencia de 2 (`m = 2^g`).              |
| `number_ri` | `int` | Cantidad de números a generar.                    |

**Retorna:** `list[float]` — valores normalizados entre 0 y 1.

**Ejemplo:**
```python
from generators import congruence

resultados = congruence(xo=7, k=100, c=21, g=12, number_ri=10)
```

---

### 3. Congruencial Aditivo — `congruence_additive(xo, c, g, number_ri)`

Variante del método congruencial donde el multiplicador es 0 (`k=0`).

**Parámetros:**

| Parámetro   | Tipo  | Descripción                        |
|-------------|-------|------------------------------------|
| `xo`        | `int` | Semilla inicial.                   |
| `c`         | `int` | Incremento.                        |
| `g`         | `int` | Módulo en potencia de 2 (`m = 2^g`). |
| `number_ri` | `int` | Cantidad de números a generar.     |

**Ejemplo:**
```python
from generators import congruence_additive

resultados = congruence_additive(xo=5, c=15, g=10, number_ri=10)
```

---

### 4. Congruencial Multiplicativo — `congruence_multiplicative(xo, k, g, number_ri)`

Variante del método congruencial donde el incremento es 0 (`c=0`).

**Parámetros:**

| Parámetro   | Tipo  | Descripción                        |
|-------------|-------|------------------------------------|
| `xo`        | `int` | Semilla inicial.                   |
| `k`         | `int` | Multiplicador.                     |
| `g`         | `int` | Módulo en potencia de 2 (`m = 2^g`). |
| `number_ri` | `int` | Cantidad de números a generar.     |

**Ejemplo:**
```python
from generators import congruence_multiplicative

resultados = congruence_multiplicative(xo=3, k=200, g=14, number_ri=10)
```

---

## Estructura de los archivos CSV

Los archivos CSV permiten cargar múltiples conjuntos de parámetros para ejecutar varias simulaciones en una sola ejecucion.

### `mid_square.csv` — Semillas para Cuadrados Medios

Una semilla por línea, sin encabezado:

```
5678
1234
9101
```

Cada valor debe ser un entero con al menos 3 dígitos.

---

### `congruence.csv` — Parámetros para el método Congruencial

Formato CSV con encabezado. Columnas requeridas: `xo`, `k`, `c`, `g`:

```csv
xo,k,c,g
7,100,21,12
5,50,15,10
3,200,31,14
```

Cada fila representa una simulación independiente.

---

## Interfaz gráfica (`ui.py`)

La interfaz permite seleccionar el algoritmo, ingresar los parámetros manualmente o cargar un archivo CSV con múltiples semillas, y visualizar los resultados en una ventana separada con scroll.

- Los métodos **Aditivo** y **Multiplicativo** no admiten carga de CSV (se ingresan manualmente). Esto es intencional: ambos son casos particulares del método Congruencial Mixto — el aditivo fija `k=0` y el multiplicativo fija `c=0`. Si se quisiera ejecutarlos desde un archivo CSV, bastaría con usar el método **Congruencial** con esos valores en cero directamente en el archivo, sin necesidad de duplicar lógica ni agregar pasos extra al código.
- Los métodos **Cuadrados Medios** y **Congruencial** soportan carga de archivos CSV.
- Los resultados se muestran agrupados por simulación, indicando los parámetros usados en cada una.
## EpiSim — Simulación Montecarlo SEIR (`epiSim.py`)

Módulo de simulación estocástica de propagación de enfermedades contagiosas mediante el modelo SEIR modificado y el método Montecarlo. Utiliza el generador congruencial (`congruence`) de `generators.py` para toda la generación de números pseudoaleatorios.

### Modelo SEIR

Cada individuo de la población puede estar en uno de los siguientes estados:

| Estado | Descripción |
|--------|-------------|
| **S** | Susceptible — puede contagiarse |
| **E** | Expuesto — en incubación, no contagioso |
| **I** | Infectado — contagioso activo |
| **R** | Recuperado — inmune o fallecido |

### Parámetros del modelo

Todos los parámetros se generan pseudoaleatoriamente mediante el GCL con distribuciones uniformes U(a, b):

| Parámetro | Distribución | Descripción |
|-----------|-------------|-------------|
| β (tasa de contacto) | U(0.3, 0.5) | Promedio de contactos por día |
| σ⁻¹ (incubación) | U(2, 5) | Días en estado E |
| γ⁻¹ (infeccioso) | U(7, 14) | Días en estado I |
| p (transmisión) | U(0.4, 0.6) | Probabilidad de contagio por contacto |
| Tasa de vacunación | U(0.3, 0.7) | Proporción de población vacunada |
| Efectividad vacuna | U(0.80, 0.95) | Reducción de susceptibilidad |

### Uso

```python
from epiSim import EpiSim

sim = EpiSim(csv_path='congruence.csv', N=10000, dias=365, replicas=100)
sim.analizar()   # Curvas SEIR y de infectados con vacuna
sim.comparar()   # Comparación, histogramas, sensibilidad y SEIR sin vacuna
```

**Parámetros del constructor:**

| Parámetro | Tipo | Default | Descripción |
|-----------|------|---------|-------------|
| `csv_path` | `str` | `'congruence_seeds.csv'` | Ruta al CSV con semillas del GCL |
| `N` | `int` | `10000` | Tamaño de la población |
| `dias` | `int` | `365` | Días de simulación |
| `replicas` | `int` | `100` | Número de simulaciones independientes |

### Gráficas generadas

`sim.analizar()` genera:
1. **Curvas SEIR completas (con vacuna)** — evolución de S, E, I, R con IC 95%
2. **Infectados (I) con IC 95%** — curva de infectados activos con banda de confianza

`sim.comparar()` genera:
3. **Comparación con/sin vacuna** — infectados promedio en ambos escenarios
4. **Histogramas de métricas** — distribución de pico, total infectados, día del pico y día de control
5. **Análisis de sensibilidad** — correlación de Spearman de β, p y vacunación vs total infectados
6. **Curvas SEIR completas (sin vacuna)** — evolución de S, E, I, R sin intervención

### Salida en consola

Además de las gráficas, se imprime una tabla de estadísticas descriptivas por escenario con media, desviación estándar, percentil 5 y percentil 95 para cada métrica clave.

```
──────────────────────────────────────────────────────────
  Estadísticas – Con vacuna
──────────────────────────────────────────────────────────
  Métrica                       Media       SD       P5      P95
  Pico infectados (I)          7240.0   1026.9   5608.1   8816.0
  Día del pico                   33.6      5.4     25.0     42.0
  Total infectados             9990.0      0.0   9990.0   9990.0
  Día de control                 53.3      8.7     40.0     67.1
──────────────────────────────────────────────────────────
```

### Archivo de configuración

El archivo `congruence.csv` define las semillas del GCL para cada réplica. Si hay menos filas que réplicas, las semillas se ciclan automáticamente con desplazamiento para mantener independencia:

```csv
xo,k,c,g
7,100,21,12
5,50,15,10
3,200,31,14
```
