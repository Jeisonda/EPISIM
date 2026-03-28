"""
EpiSim - Simulación Montecarlo SEIR
====================================
Usa el módulo `generators.py` (congruence) del equipo para toda la
generación de números pseudoaleatorios.

Parámetros externos: congruence_seeds.csv
  Columnas: xo, k, c, g
  Cada fila = semilla distinta para una réplica independiente.
"""

import csv
import time
import numpy as np
import matplotlib.pyplot as plt


# ─────────────────────────────────────────────────────────────────────────────
# Importación del generador del compañero
# ─────────────────────────────────────────────────────────────────────────────
from generators import congruence


# ─────────────────────────────────────────────────────────────────────────────
# Clase generadora – envuelve congruence() con estado persistente
# ─────────────────────────────────────────────────────────────────────────────
class GCL:
    """
    Generador Congruencial Lineal con estado.
    Usa la función congruence() del compañero internamente.
    """
    def __init__(self, xo: int, k: int, c: int, g: int):
        self.xo = xo
        self.k  = k
        self.c  = c
        self.g  = g

    def generar(self, n: int) -> np.ndarray:
        """Genera n números U(0,1) y actualiza la semilla para continuidad."""
        if n <= 0:
            return np.empty(0)
        nums = congruence(self.xo, self.k, self.c, self.g, n)
        m = 2 ** self.g
        self.xo = int(nums[-1] * (m - 1))
        return np.array(nums, dtype=np.float64)

    def uniforme(self, n: int, a: float = 0.0, b: float = 1.0) -> np.ndarray:
        return a + self.generar(n) * (b - a)


# ─────────────────────────────────────────────────────────────────────────────
# Lectura de parámetros desde CSV
# ─────────────────────────────────────────────────────────────────────────────
def cargar_semillas(path: str) -> list:
    semillas = []
    with open(path, newline='', encoding='utf-8') as f:
        reader = csv.DictReader(f)
        for row in reader:
            semillas.append({
                'xo': int(row['xo']),
                'k':  int(row['k']),
                'c':  int(row['c']),
                'g':  int(row['g']),
            })
    return semillas


# ─────────────────────────────────────────────────────────────────────────────
# Simulación SEIR
# ─────────────────────────────────────────────────────────────────────────────
def simular_seir(gcl: GCL, N: int = 10_000, dias: int = 365,
                 con_vacuna: bool = True) -> dict:
    """
    Una réplica del modelo SEIR estocástico.

    Parámetros generados con GCL (U(a,b)):
      β        ~ U(0.3, 0.5)   tasa de contacto básico
      σ⁻¹      ~ U(2, 5)       período de incubación (días)
      γ⁻¹      ~ U(7, 14)      período infeccioso (días)
      p_base   ~ U(0.4, 0.6)   prob. de transmisión base
      v_rate   ~ U(0.3, 0.7)   tasa de vacunación
      e_vacuna ~ U(0.80, 0.95) efectividad de la vacuna

    Mecánica (enunciado):
      Paso 1 – contactos: piso(r × β_max) por infectado
      Paso 2 & 3 – transmisión: r < p_efectiva → nuevo expuesto
      Progresión determinista por colas de tiempo.
    """
    p = gcl.generar(6)
    beta      = 0.3 + p[0] * 0.2
    beta_max  = 5
    sigma_inv = max(2, int(2 + p[1] * 3))
    gamma_inv = max(7, int(7 + p[2] * 7))
    p_base    = 0.4 + p[3] * 0.2
    v_rate    = (0.3 + p[4] * 0.4) if con_vacuna else 0.0
    e_vacuna  = 0.80 + p[5] * 0.15

    p_efectiva = p_base * (1.0 - v_rate * e_vacuna)

    S = np.zeros(dias + 1)
    E = np.zeros(dias + 1)
    I = np.zeros(dias + 1)
    R = np.zeros(dias + 1)
    S[0], I[0] = N - 10, 10

    cola_E = np.zeros(dias + sigma_inv + 2)
    cola_I = np.zeros(dias + gamma_inv + 2)

    for dia in range(dias):
        inf = int(I[dia])
        sus = int(S[dia])

        # Paso 1: contactos según enunciado → piso(r × β_max)
        total_contactos = 0
        if inf > 0:
            r_c = gcl.generar(inf)
            total_contactos = int(np.sum(np.floor(r_c * beta_max)))

        # Paso 2 & 3: transmisión vectorizada
        posibles = min(total_contactos, sus)
        nuevos_contagios = 0
        if posibles > 0:
            r_t = gcl.generar(posibles)
            nuevos_contagios = int(np.sum(r_t < p_efectiva))

        # Progresión
        cola_E[dia + sigma_inv] += nuevos_contagios
        nuevos_inf = int(cola_E[dia])
        cola_I[dia + gamma_inv] += nuevos_inf
        nuevos_rec = int(cola_I[dia])

        S[dia+1] = max(S[dia] - nuevos_contagios, 0)
        E[dia+1] = max(E[dia] + nuevos_contagios - nuevos_inf, 0)
        I[dia+1] = max(I[dia] + nuevos_inf - nuevos_rec, 0)
        R[dia+1] = R[dia] + nuevos_rec

    pico_mag  = float(np.max(I))
    pico_dia  = int(np.argmax(I))
    total_inf = float(R[-1])
    umbral    = max(1.0, pico_mag * 0.01)
    post      = np.where((np.arange(dias+1) > pico_dia) & (I < umbral))[0]
    dia_ctrl  = int(post[0]) if len(post) > 0 else dias

    return {
        'S': S, 'E': E, 'I': I, 'R': R,
        'pico_mag': pico_mag, 'pico_dia': pico_dia,
        'total_inf': total_inf, 'dia_control': dia_ctrl,
        'beta': beta, 'p_base': p_base, 'v_rate': v_rate,
    }


# ─────────────────────────────────────────────────────────────────────────────
# Estadísticas descriptivas
# ─────────────────────────────────────────────────────────────────────────────
def estadisticas(resultados: list, label: str) -> None:
    metricas = [
        ('pico_mag',    'Pico infectados (I)'),
        ('pico_dia',    'Día del pico'),
        ('total_inf',   'Total infectados'),
        ('dia_control', 'Día de control'),
    ]
    print(f"\n{'─'*58}")
    print(f"  Estadísticas – {label}")
    print(f"{'─'*58}")
    print(f"  {'Métrica':<26} {'Media':>8} {'SD':>8} {'P5':>8} {'P95':>8}")
    print(f"  {'─'*54}")
    for key, nombre in metricas:
        arr = np.array([r[key] for r in resultados])
        print(f"  {nombre:<26} {np.mean(arr):>8.1f} {np.std(arr):>8.1f} "
              f"{np.percentile(arr,5):>8.1f} {np.percentile(arr,95):>8.1f}")
    print(f"{'─'*58}\n")


# ─────────────────────────────────────────────────────────────────────────────
# Análisis de sensibilidad (correlación de Spearman)
# ─────────────────────────────────────────────────────────────────────────────
def analisis_sensibilidad(resultados: list) -> dict:
    total = np.array([r['total_inf'] for r in resultados])
    params = {
        'β (tasa contacto)':  np.array([r['beta']   for r in resultados]),
        'p (transmisión)':    np.array([r['p_base'] for r in resultados]),
        'Vacunación (v_rate)':np.array([r['v_rate'] for r in resultados]),
    }
    corrs = {}
    n = len(total)
    rk_y = np.argsort(np.argsort(total)).astype(float)
    for nombre, vals in params.items():
        rk_x = np.argsort(np.argsort(vals)).astype(float)
        d2 = np.sum((rk_x - rk_y) ** 2)
        corrs[nombre] = float(1 - 6 * d2 / (n * (n**2 - 1)))
    return corrs


# ─────────────────────────────────────────────────────────────────────────────
# Gráficas
# ─────────────────────────────────────────────────────────────────────────────
def _banda(ax, datos, color, label):
    x     = np.arange(datos.shape[1])
    media = np.mean(datos, axis=0)
    inf95 = np.percentile(datos, 2.5,  axis=0)
    sup95 = np.percentile(datos, 97.5, axis=0)
    ax.plot(x, media, color=color, label=label, linewidth=1.8)
    ax.fill_between(x, inf95, sup95, color=color, alpha=0.15)


# Gráfico 1 – SEIR completo
def grafico_seir_completo(resultados: list, titulo: str) -> None:
    arrays = {k: np.array([r[k] for r in resultados]) for k in ('S','E','I','R')}
    colores = {'S':'#2196F3','E':'#FF9800','I':'#F44336','R':'#4CAF50'}
    labels  = {'S':'S – Susceptibles','E':'E – Expuestos','I':'I – Infectados','R':'R – Recuperados'}

    fig, ax = plt.subplots(figsize=(11, 5))
    for k in ('S','E','I','R'):
        _banda(ax, arrays[k], colores[k], labels[k])
    ax.set_title(titulo, fontsize=13, fontweight='bold')
    ax.set_xlabel('Días'); ax.set_ylabel('Individuos')
    ax.legend(); ax.grid(True, alpha=0.3)
    plt.tight_layout(); plt.show()


# Gráfico 2 – Solo I con IC
def grafico_solo_I(resultados: list, titulo: str, color: str) -> None:
    I = np.array([r['I'] for r in resultados])
    x = np.arange(I.shape[1])
    fig, ax = plt.subplots(figsize=(10, 5))
    ax.plot(x, np.mean(I, axis=0), color=color, linewidth=2, label='Promedio')
    ax.fill_between(x, np.percentile(I,2.5,axis=0), np.percentile(I,97.5,axis=0),
                    color=color, alpha=0.2, label='IC 95%')
    ax.set_title(titulo, fontsize=13, fontweight='bold')
    ax.set_xlabel('Días'); ax.set_ylabel('Infectados (I)')
    ax.legend(); ax.grid(True, alpha=0.3)
    plt.tight_layout(); plt.show()


# Gráfico 3 – Comparación con/sin vacuna
def grafico_comparacion(res_con: list, res_sin: list) -> None:
    I_con = np.array([r['I'] for r in res_con])
    I_sin = np.array([r['I'] for r in res_sin])
    fig, ax = plt.subplots(figsize=(11, 5))
    _banda(ax, I_con, '#4CAF50', 'Con vacuna')
    _banda(ax, I_sin, '#F44336', 'Sin vacuna')
    ax.set_title('Impacto de la Vacunación – Infectados (I)', fontsize=13, fontweight='bold')
    ax.set_xlabel('Días'); ax.set_ylabel('Infectados')
    ax.legend(); ax.grid(True, alpha=0.3)
    plt.tight_layout(); plt.show()


# Gráfico 4 – Histogramas (4 métricas en 1 figura)
def histogramas(res_con: list, res_sin: list) -> None:
    metricas = [
        ('pico_mag',    'Pico de infectados (I)'),
        ('total_inf',   'Total de infectados'),
        ('pico_dia',    'Día del pico epidémico'),
        ('dia_control', 'Día de control'),
    ]
    fig, axes = plt.subplots(2, 2, figsize=(12, 8))
    fig.suptitle('Distribución de métricas – Con vacuna vs Sin vacuna',
                 fontsize=12, fontweight='bold')
    for ax, (key, label) in zip(axes.flat, metricas):
        ax.hist([r[key] for r in res_sin], bins=20, color='#F44336', alpha=0.5, label='Sin vacuna')
        ax.hist([r[key] for r in res_con], bins=20, color='#4CAF50', alpha=0.6, label='Con vacuna')
        ax.set_title(label, fontsize=10)
        ax.set_xlabel('Valor'); ax.set_ylabel('Frecuencia')
        ax.legend(fontsize=8); ax.grid(True, alpha=0.3)
    plt.tight_layout(); plt.show()


# Gráfico 5 – Sensibilidad (barras tornado)
def grafico_sensibilidad(resultados: list) -> None:
    corr = analisis_sensibilidad(resultados)
    nombres = list(corr.keys())
    valores = list(corr.values())
    colores = ['#4CAF50' if v >= 0 else '#F44336' for v in valores]

    fig, ax = plt.subplots(figsize=(8, 4))
    bars = ax.barh(nombres, valores, color=colores, edgecolor='white', height=0.5)
    ax.axvline(0, color='black', linewidth=0.8)
    ax.set_xlabel('Correlación de Spearman con Total de Infectados')
    ax.set_title('Análisis de Sensibilidad – Parámetros vs Total Infectados',
                 fontsize=12, fontweight='bold')
    for bar, val in zip(bars, valores):
        offset = 0.01 if val >= 0 else -0.01
        ax.text(val + offset, bar.get_y() + bar.get_height()/2,
                f'{val:.3f}', va='center',
                ha='left' if val >= 0 else 'right', fontsize=9)
    ax.grid(True, alpha=0.3, axis='x')
    plt.tight_layout(); plt.show()


# ─────────────────────────────────────────────────────────────────────────────
# Clase principal EpiSim
# ─────────────────────────────────────────────────────────────────────────────
class EpiSim:
    def __init__(self, csv_path: str = 'congruence_seeds.csv',
                 N: int = 10_000, dias: int = 365, replicas: int = 100):
        self.N        = N
        self.dias     = dias
        self.replicas = replicas

        semillas_base = cargar_semillas(csv_path)
        self.semillas = []
        for i in range(replicas):
            s = semillas_base[i % len(semillas_base)].copy()
            if i >= len(semillas_base):
                s['xo'] = s['xo'] + i * 9973  # desplazar para independencia
            self.semillas.append(s)

    def _gcl(self, idx: int) -> GCL:
        s = self.semillas[idx]
        return GCL(s['xo'], s['k'], s['c'], s['g'])

    def _correr(self, con_vacuna: bool) -> list:
        label = "con vacuna" if con_vacuna else "sin vacuna"
        print(f"  Corriendo {self.replicas} réplicas ({label})...")
        t0 = time.time()
        resultados = []
        for i in range(self.replicas):
            print(f"\r    Réplica {i+1:>3}/{self.replicas}", end='', flush=True)
            resultados.append(simular_seir(self._gcl(i), self.N, self.dias, con_vacuna))
        print(f"\r    ✓ {self.replicas} réplicas en {time.time()-t0:.1f} s          ")
        return resultados

    def analizar(self) -> None:
        """Gráficas 1 y 2: SEIR completo + solo I (con vacuna)."""
        print("\n── Análisis con vacuna ──")
        res = self._correr(True)
        estadisticas(res, "Con vacuna")
        grafico_seir_completo(res, "Curvas SEIR – Con Vacuna (promedio ± IC 95%)")
        grafico_solo_I(res, "Infectados (I) – Con Vacuna", "#F44336")

    def comparar(self) -> None:
        """Gráficas 3-6: comparación, histogramas, sensibilidad, SEIR sin vacuna."""
        print("\n── Comparación de escenarios ──")
        res_con = self._correr(True)
        res_sin = self._correr(False)
        estadisticas(res_con, "Con vacuna")
        estadisticas(res_sin, "Sin vacuna")
        grafico_comparacion(res_con, res_sin)          # Gráfica 3
        histogramas(res_con, res_sin)                  # Gráfica 4 (4 en 1)
        grafico_sensibilidad(res_con)                  # Gráfica 5
        grafico_seir_completo(res_sin,                 # Gráfica 6
            "Curvas SEIR – Sin Vacuna (promedio ± IC 95%)")