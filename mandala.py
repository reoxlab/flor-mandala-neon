"""Simulación geométrica y renderizado neón con Matplotlib para Flor mandala."""

from dataclasses import dataclass
from math import asin, cos, pi, sin
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
from matplotlib.backends.backend_agg import FigureCanvasAgg
from matplotlib.collections import LineCollection
from matplotlib.colors import to_rgb
from matplotlib.figure import Figure
import numpy as np
from PIL import Image

ORDEN_SIMETRIA = 8
RADIOS_ANILLOS = (1.00, 1.60, 2.30)
CONTORNOS_PETALO = 7
ESCALAS_CONTORNO = (0.28, 0.40, 0.52, 0.64, 0.76, 0.88, 1.00)
CIRCULOS_EXTERIORES = 16
PUNTOS_ESTRELLA = 12
SEMILLA_PUNTOS = 2026
LIMITE_EJES = 3.42

PALETA = {
    "fondo": "#000000",
    "nucleo": "#FFFFFF",
    "rojo": "#FF1744",
    "rosa": "#FF4081",
    "magenta": "#FF00FF",
    "violeta": "#8A2BE2",
    "azul": "#00AAFF",
    "cian": "#00FFFF",
    "lavanda": "#E6D6FF",
}

ANILLOS_CONFIG = (
    ("anillo_1", 0.14, RADIOS_ANILLOS[0], 0.23, 0.0,
     PALETA["rojo"], PALETA["rosa"]),
    ("anillo_2", 0.42, RADIOS_ANILLOS[1], 0.35, pi / 8,
     PALETA["rosa"], PALETA["rojo"]),
    ("anillo_3", 0.76, RADIOS_ANILLOS[2], 0.46, 0.0,
     PALETA["violeta"], PALETA["magenta"]),
)

PASADAS_NEON = (
    (15.0, 0.06),
    (8.5, 0.15),
    (4.0, 0.36),
    (1.65, 0.94),
    (0.85, 0.78),
)


@dataclass(frozen=True)
class Trayectoria:
    """Representa una trayectoria elemental de la flor mandala neón."""

    puntos: np.ndarray
    color: str
    grupo: str
    es_punto: bool = False


def contorno_vesica(longitud, semiancho, muestras=72):
    """Genera una vesica apuntada cerrada centrada en el origen.

    Parámetros:
        longitud: distancia entre las dos puntas del pétalo.
        semiancho: semiancho transversal en el centro del pétalo.
        muestras: número de vértices por cada arco simétrico.

    Devuelve:
        Matriz NumPy de forma (2 * muestras - 1, 2) en plano local.

    No obvio:
        Calcula el radio de dos arcos circulares secantes para conservar
        puntas agudas exactas en (-longitud/2, 0) y (+longitud/2, 0).
    """
    semi_l = longitud / 2.0
    radio_c = (semi_l**2 + semiancho**2) / (2.0 * semiancho)
    desfase_y = radio_c - semiancho
    beta = asin(min(1.0, semi_l / radio_c))
    ang_sup = np.linspace(pi / 2 + beta, pi / 2 - beta, muestras)
    arco_sup = np.column_stack((
        radio_c * np.cos(ang_sup),
        -desfase_y + radio_c * np.sin(ang_sup),
    ))
    ang_inf = np.linspace(pi / 2 - beta, pi / 2 + beta, muestras)[1:]
    arco_inf = np.column_stack((
        radio_c * np.cos(ang_inf),
        desfase_y - radio_c * np.sin(ang_inf),
    ))
    return np.vstack((arco_sup, arco_inf))


def rotar_puntos(puntos, angulo):
    """Rota una polilínea 2D alrededor del origen por angulo en radianes.

    Parámetros:
        puntos: matriz NumPy de forma (N, 2).
        angulo: rotación antihoraria en radianes.

    Devuelve:
        Matriz NumPy rotada de forma (N, 2).
    """
    c, s = cos(angulo), sin(angulo)
    matriz = np.array([[c, -s], [s, c]])
    return puntos @ matriz.T


def generar_circulo(cx, cy, radio, ang_ini=0.0, ang_fin=2 * pi, n=96):
    """Construye una polilínea circular o arco centrado en (cx, cy).

    Parámetros:
        cx, cy: coordenadas del centro.
        radio: radio del círculo o arco.
        ang_ini, ang_fin: intervalo angular en radianes.
        n: cantidad de vértices discretos.

    Devuelve:
        Matriz NumPy de forma (n, 2).
    """
    angulos = np.linspace(ang_ini, ang_fin, n)
    return np.column_stack((
        cx + radio * np.cos(angulos),
        cy + radio * np.sin(angulos),
    ))


def puntos_estrella(semilla=SEMILLA_PUNTOS):
    """Genera 12 puntos brillantes blanco/lavanda de forma determinista.

    Parámetros:
        semilla: entero fijo para reproducibilidad del generador.

    Devuelve:
        Lista de Trayectoria con los 12 puntos exteriores.

    No obvio:
        Reparte los puntos en sectores angulares con jitter acotado
        para distribuirlos sobre la red exterior tipo flor de la vida.
    """
    rng = np.random.default_rng(semilla)
    salida = []
    for i in range(PUNTOS_ESTRELLA):
        ang = 2 * pi * (i + rng.uniform(-0.28, 0.28)) / PUNTOS_ESTRELLA
        radio = float(rng.uniform(1.98, 3.12))
        xy = np.array([[radio * cos(ang), radio * sin(ang)]])
        color = PALETA["nucleo"] if i % 2 == 0 else PALETA["lavanda"]
        salida.append(Trayectoria(xy, color, "puntos", es_punto=True))
    return salida


def construir_trayectorias():
    """Construye la secuencia ordenada de trayectorias del mandala.

    Devuelve:
        Lista de Trayectoria en orden: núcleo, anillo 1, anillo 2,
        anillo 3, círculos/arcos exteriores y puntos brillantes.

    No obvio:
        Los círculos cian inician en su ángulo sectorial ang para que
        la rotación exacta de 45 grados preserve también el índice.
    """
    paths = []
    for r_nuc in (0.045, 0.095, 0.140):
        circ = generar_circulo(0.0, 0.0, r_nuc, n=64)
        paths.append(Trayectoria(circ, PALETA["nucleo"], "nucleo"))
    for grupo, r_in, r_out, semi_w, desfase, c_ext, c_int in ANILLOS_CONFIG:
        base = contorno_vesica(r_out - r_in, semi_w)
        r_med = 0.5 * (r_in + r_out)
        for k in range(ORDEN_SIMETRIA):
            theta = desfase + k * (2 * pi / ORDEN_SIMETRIA)
            for idx, esc in enumerate(ESCALAS_CONTORNO):
                desplazado = base * esc + np.array([r_med, 0.0])
                color = c_int if idx < 3 else c_ext
                pts = rotar_puntos(desplazado, theta)
                paths.append(Trayectoria(pts, color, grupo))
    for k in range(ORDEN_SIMETRIA):
        ang = k * (2 * pi / ORDEN_SIMETRIA)
        cx, cy = 1.75 * cos(ang), 1.75 * sin(ang)
        circ = generar_circulo(cx, cy, 1.18, ang, ang + 2 * pi)
        paths.append(Trayectoria(circ, PALETA["cian"], "exterior"))
    for k in range(ORDEN_SIMETRIA):
        ang = pi / 8 + k * (2 * pi / ORDEN_SIMETRIA)
        cx, cy = 2.02 * cos(ang), 2.02 * sin(ang)
        arco = generar_circulo(cx, cy, 1.18, ang - 0.72 * pi, ang + 0.72 * pi)
        paths.append(Trayectoria(arco, PALETA["azul"], "exterior"))
    paths.extend(puntos_estrella())
    return paths


def estado_progresivo(paths, fraccion):
    """Calcula índice actual, avance local y trazos parciales visibles.

    Parámetros:
        paths: lista completa de Trayectoria.
        fraccion: avance normalizado en [0, 1] del dibujo progresivo.

    Devuelve:
        Tupla (current, progress, visibles) con los trazos recortados.
    """
    total = len(paths)
    if fraccion <= 0.0:
        return 0, 0.0, []
    if fraccion >= 1.0:
        return total, 1.0, [(t, t.puntos) for t in paths]
    pos = fraccion * total
    current = int(pos)
    progress = pos - current
    visibles = [(t, t.puntos) for t in paths[:current]]
    activo = paths[current]
    if activo.es_punto or len(activo.puntos) < 2:
        visibles.append((activo, activo.puntos))
    else:
        n_seg = len(activo.puntos) - 1
        avance = progress * n_seg
        idx = min(n_seg - 1, int(avance))
        alfa = avance - idx
        p_fin = activo.puntos[idx] * (1.0 - alfa) + activo.puntos[idx + 1] * alfa
        visibles.append((activo, np.vstack((activo.puntos[:idx + 1], p_fin))))
    return current, progress, visibles


def mezclar_rgb(color_a, color_b, peso_b):
    """Interpola linealmente en RGB entre dos colores hexadecimales.

    Parámetros:
        color_a, color_b: colores hexadecimales o tuplas RGB en [0, 1].
        peso_b: coeficiente en [0, 1] hacia color_b.

    Devuelve:
        Tupla RGB normalizada (r, g, b).
    """
    a = np.array(to_rgb(color_a))
    b = np.array(to_rgb(color_b))
    t = max(0.0, min(1.0, peso_b))
    return tuple(((1.0 - t) * a + t * b).tolist())


def estilo_grupo(grupo, color_base, t_pulso):
    """Calcula color e intensidad durante pulsación y rotación cromática.

    Parámetros:
        grupo: capa ('nucleo', 'anillo_1..3', 'exterior', 'puntos').
        color_base: color hexadecimal base de la trayectoria.
        t_pulso: segundos transcurridos tras completar las trayectorias.

    Devuelve:
        Tupla (rgb, escala_alfa, escala_ancho) para el brillo neón.

    No obvio:
        De 0 a 6 s domina azul/violeta, de 6 a 12 s domina rojo/rosa y
        de 12 a 18 s convergen todos los colores a brillo pleno.
    """
    if t_pulso <= 0.0:
        return to_rgb(color_base), 1.0, 1.0
    osc = 0.85 + 0.15 * sin(2 * pi * 0.65 * t_pulso)
    if t_pulso < 6.0:
        fase = sin(pi * t_pulso / 6.0)
        dom_azul, dom_rojo = 0.72 + 0.45 * fase, 1.0 - 0.58 * fase
    elif t_pulso < 12.0:
        fase = sin(pi * (t_pulso - 6.0) / 6.0)
        dom_azul, dom_rojo = 1.0 - 0.58 * fase, 0.72 + 0.45 * fase
    else:
        fase = (t_pulso - 12.0) / 6.0
        dom_azul, dom_rojo = 0.92 + 0.18 * fase, 0.92 + 0.18 * fase
    if grupo in ("anillo_1", "anillo_2"):
        peso = max(0.0, (dom_azul - dom_rojo) * 0.42)
        rgb = mezclar_rgb(color_base, PALETA["violeta"], peso)
        return rgb, osc * dom_rojo, 0.94 + 0.20 * osc
    if grupo == "anillo_3":
        obj = PALETA["rosa"] if dom_rojo > dom_azul else PALETA["azul"]
        rgb = mezclar_rgb(color_base, obj, 0.35 * abs(dom_azul - dom_rojo))
        brillo = osc * (0.65 + 0.38 * max(dom_azul, dom_rojo))
        return rgb, brillo, 0.95 + 0.20 * osc
    if grupo == "exterior":
        peso = max(0.0, (dom_rojo - dom_azul) * 0.35)
        rgb = mezclar_rgb(color_base, PALETA["violeta"], peso)
        return rgb, osc * dom_azul, 0.94 + 0.22 * osc
    return to_rgb(color_base), min(1.15, osc * 1.08), 0.96 + 0.24 * osc


def crear_lienzo_matplotlib(tamano_px=1080):
    """Inicializa una figura Matplotlib Agg con colecciones neón.

    Parámetros:
        tamano_px: lado en píxeles de la imagen cuadrada resultante.

    Devuelve:
        Diccionario con fig, canvas, ax, colecciones y halos de puntos.
    """
    fig = Figure(figsize=(tamano_px / 100.0, tamano_px / 100.0),
                 dpi=100, facecolor=PALETA["fondo"])
    canvas = FigureCanvasAgg(fig)
    ax = fig.add_axes([0.0, 0.0, 1.0, 1.0], facecolor=PALETA["fondo"])
    ax.set_xlim(-LIMITE_EJES, LIMITE_EJES)
    ax.set_ylim(-LIMITE_EJES, LIMITE_EJES)
    ax.axis("off")
    colecciones = []
    for lw, _ in PASADAS_NEON:
        lc = LineCollection([], linewidths=lw, capstyle="round",
                            joinstyle="round")
        ax.add_collection(lc)
        colecciones.append(lc)
    halos = [ax.scatter([], [], s=s, edgecolors="none", zorder=10 + i)
             for i, s in enumerate((1800, 720, 260, 80))]
    return {
        "fig": fig, "canvas": canvas, "ax": ax,
        "colecciones": colecciones, "halos": halos,
    }


def renderizar_mandala(lienzo, visibles, t_pulso=0.0):
    """Dibuja las trayectorias visibles con brillo neón en Matplotlib.

    Parámetros:
        lienzo: diccionario devuelto por crear_lienzo_matplotlib.
        visibles: lista de pares (Trayectoria, puntos_recortados).
        t_pulso: tiempo en segundos dentro de la fase de pulsación.

    Devuelve:
        Arreglo NumPy RGBA de forma (tamano_px, tamano_px, 4).
    """
    segmentos, colores, anchos = [], [], []
    pts_x, pts_y, pts_rgb, pts_alfa, pts_nuc = [], [], [], [], []
    tiene_nucleo = any(t.grupo == "nucleo" for t, _ in visibles)
    if tiene_nucleo:
        _, esc_a, _ = estilo_grupo("nucleo", PALETA["nucleo"], t_pulso)
        pts_x.append(0.0)
        pts_y.append(0.0)
        pts_rgb.append(to_rgb(PALETA["nucleo"]))
        pts_alfa.append(min(1.0, esc_a))
        pts_nuc.append(True)
    for tray, pts in visibles:
        rgb, esc_a, esc_w = estilo_grupo(tray.grupo, tray.color, t_pulso)
        if tray.es_punto:
            pts_x.append(float(pts[0, 0]))
            pts_y.append(float(pts[0, 1]))
            pts_rgb.append(rgb)
            pts_alfa.append(min(1.0, esc_a))
            pts_nuc.append(False)
        else:
            segmentos.append(pts)
            colores.append((rgb, esc_a))
            anchos.append(esc_w * (1.35 if tray.grupo == "nucleo" else 1.0))
    for idx, (lw, alfa_base) in enumerate(PASADAS_NEON):
        lc = lienzo["colecciones"][idx]
        lc.set_segments(segmentos)
        if segmentos:
            lc.set_linewidths([lw * w for w in anchos])
            if idx < 4:
                rgba = [(*rgb, min(1.0, alfa_base * ea))
                        for rgb, ea in colores]
            else:
                rgba = [(*mezclar_rgb(rgb, "#FFFFFF", 0.58),
                         min(1.0, alfa_base * ea))
                        for rgb, ea in colores]
            lc.set_colors(rgba)
    pos_pts = np.column_stack((pts_x, pts_y)) if pts_x else np.empty((0, 2))
    tamanos = ((2100, 520), (850, 210), (320, 75), (95, 22))
    alfas_h = (0.09, 0.22, 0.50, 0.98)
    for sc, alfa_h, (tam_n, tam_e) in zip(lienzo["halos"], alfas_h, tamanos):
        sc.set_offsets(pos_pts)
        if pts_x:
            sc.set_sizes([tam_n if n else tam_e for n in pts_nuc])
            cols = [(*rgb, min(1.0, alfa_h * ea * (1.15 if n else 0.90)))
                    for rgb, ea, n in zip(pts_rgb, pts_alfa, pts_nuc)]
            sc.set_facecolors(cols)
        else:
            sc.set_sizes([])
            sc.set_facecolors([])
    lienzo["canvas"].draw()
    return np.asarray(lienzo["canvas"].buffer_rgba()).copy()


def medir_geometria():
    """Verifica y resume las magnitudes geométricas medidas del mandala.

    Devuelve:
        Diccionario con conteos, radios y residuo máximo de simetría C8.

    No obvio:
        Compara cada vértice de los anillos y la red exterior al rotarlo
        45 grados contra su homólogo exacto en el sector consecutivo.
    """
    paths = construir_trayectorias()
    residuos = []
    bloques = [paths[3:59], paths[59:115], paths[115:171],
               paths[171:179], paths[179:187]]
    for bloque in bloques:
        paso = len(bloque) // ORDEN_SIMETRIA
        for i, tray in enumerate(bloque):
            rot = rotar_puntos(tray.puntos, 2 * pi / ORDEN_SIMETRIA)
            sig = bloque[(i + paso) % len(bloque)].puntos
            residuos.append(float(np.max(np.linalg.norm(rot - sig, axis=1))))
    return {
        "anillos": len(ANILLOS_CONFIG),
        "petalos_por_anillo": ORDEN_SIMETRIA,
        "petalos_totales": len(ANILLOS_CONFIG) * ORDEN_SIMETRIA,
        "contornos_por_petalo": CONTORNOS_PETALO,
        "circulos_exteriores": CIRCULOS_EXTERIORES,
        "puntos_brillantes": PUNTOS_ESTRELLA,
        "trayectorias_totales": len(paths),
        "radios": RADIOS_ANILLOS,
        "residuo_c8": max(residuos),
    }


if __name__ == "__main__":
    lienzo = crear_lienzo_matplotlib(1080)
    trayectorias = construir_trayectorias()
    _, _, todas = estado_progresivo(trayectorias, 1.0)
    rgba = renderizar_mandala(lienzo, todas, t_pulso=15.0)
    salida = Path(__file__).resolve().parent / "mandala_preview.png"
    Image.fromarray(rgba, "RGBA").convert("RGB").save(salida)
    print(medir_geometria())
