"""Renderiza el vídeo vertical v1.1.0 (esqueleto maestro) y la música CC0 1.0."""

import math
import os
import subprocess
import tempfile
import tokenize
import wave
from functools import lru_cache
from io import StringIO
from math import cos, pi, sin
from pathlib import Path

import numpy as np
from fontTools.ttLib import TTFont
from PIL import Image, ImageDraw, ImageEnhance, ImageFilter, ImageFont

from mandala import (
    LIMITE_EJES,
    construir_trayectorias,
    crear_lienzo_matplotlib,
    estado_progresivo,
    medir_geometria,
    puntos_estrella,
    renderizar_mandala,
)

RAIZ = Path(__file__).resolve().parent
VIDEO = RAIZ / "entrega" / "flor-mandala-neon-9x16-v110.mp4"
ANCHO, ALTO, FPS, DURACION = 1080, 1920, 30, 45
TOTAL_FRAMES = FPS * DURACION

# Límites temporales en fotogramas del esqueleto maestro (45,0 s a 30 fps).
HOOK_START = 0
REF_START = 3 * FPS
CHANGE_START = 10 * FPS
CODE_START = 20 * FPS
CONTRAST_START = 24 * FPS
VERDICT_START = 36 * FPS
CARD_START = 42 * FPS

# Paleta oficial de marca Reox Lab (§2.3) sobre lienzo negro neón.
BG = "#000000"
BG_RGB = (0, 0, 0)
WINE = "#80001E"
WINE_RGB = (128, 0, 30)
GOLD = "#CCA757"
GOLD_RGB = (204, 167, 87)
WHITE = "#FAF4E9"
MUTED = "#C6BCB9"
CIAN = "#00FFFF"
LAVANDA = "#E6D6FF"
PINK = "#FF79B0"

MANDALA_TAM = 1120
CENTRO_ESCENA = (540, 910)
MANDALA_TAM_VEREDICTO = 1000
CENTRO_VEREDICTO = (540, 790)

SOURCE = (RAIZ / "mandala.py").read_text(encoding="utf-8").splitlines()

ETIQUETAS_GRUPO = {
    "nucleo": "Núcleo central",
    "anillo_1": "Anillo 1 (rojo/rosa)",
    "anillo_2": "Anillo 2 (rosa/rojo)",
    "anillo_3": "Anillo 3 (violeta/magenta)",
    "exterior": "Red exterior (cian/azul)",
    "puntos": "Puntos brillantes",
}


def es_coma(valor: float, decimales: int = 2) -> str:
    """Formatea un número flotante con separador decimal español (coma).

    Parámetros:
    - valor: número real a formatear.
    - decimales: cantidad de cifras tras la coma.
    Devuelve la cadena formateada con coma decimal.
    """
    return f"{valor:.{decimales}f}".replace(".", ",")


def _extraer_lineas_codigo() -> list[tuple[int, str]]:
    """Extrae 4 líneas reales y sin recortar de constantes clave en mandala.py.

    No recibe parámetros. Busca las constantes de simetría, radios de anillos,
    contornos por pétalo y círculos exteriores para la escena 20–24 s.
    Devuelve una lista de tuplas (número_línea, texto_original).
    """
    objetivos = (
        "ORDEN_SIMETRIA = 8",
        "RADIOS_ANILLOS = (1.00, 1.60, 2.30)",
        "CONTORNOS_PETALO = 7",
        "CIRCULOS_EXTERIORES = 16",
    )
    seleccion: list[tuple[int, str]] = []
    for objetivo in objetivos:
        for numero, linea in enumerate(SOURCE, start=1):
            if linea == objetivo:
                seleccion.append((numero, linea))
                break
        else:
            raise ValueError(f"No se encontró la línea esperada en mandala.py: {objetivo!r}")
    return seleccion


CODE_LINES = _extraer_lineas_codigo()
CODE_SNIPPET = [texto for _, texto in CODE_LINES]


def _resolver_logo() -> Path:
    """Localiza logo-v2.png en /home/rixuko o dentro del repositorio.

    No recibe parámetros. Revisa REOX_LOGO_V2, la ruta verificada en Skynet
    y la carpeta assets/. Devuelve la primera ruta existente o lanza error.
    """
    candidatas: list[Path] = []
    if ruta_env := os.environ.get("REOX_LOGO_V2"):
        candidatas.append(Path(ruta_env))
    candidatas.extend([
        Path("/home/rixuko/logo-v2.png"),
        RAIZ / "assets" / "logo-v2.png",
        RAIZ / "logo-v2.png",
    ])
    for ruta in candidatas:
        if ruta.is_file():
            return ruta
    raise FileNotFoundError(f"No se encontró logo-v2.png en {candidatas}")


def _resolver_montserrat() -> Path:
    """Localiza el archivo Montserrat-Variable.ttf en el sistema.

    No recibe parámetros. Revisa MONTSERRAT_FONT y el directorio ~/.fonts.
    Devuelve la primera ruta válida o lanza FileNotFoundError si falta.
    """
    candidatas: list[Path] = []
    if ruta_env := os.environ.get("MONTSERRAT_FONT"):
        candidatas.append(Path(ruta_env))
    candidatas.extend([
        Path.home() / ".fonts" / "Montserrat-Variable.ttf",
        Path("/home/rixuko/.fonts/Montserrat-Variable.ttf"),
    ])
    for ruta in candidatas:
        if ruta.is_file():
            return ruta
    raise FileNotFoundError(f"No se encontró Montserrat-Variable.ttf en {candidatas}")


@lru_cache(maxsize=1)
def _glifo_montserrat() -> frozenset[int]:
    """Obtiene el conjunto de códigos Unicode disponibles en Montserrat.

    No recibe parámetros. Lee una sola vez la tabla cmap de Montserrat para
    decidir qué glifos requieren respaldo con DejaVu Sans.
    """
    with TTFont(str(_resolver_montserrat())) as tt:
        return frozenset(tt.getBestCmap().keys())


@lru_cache
def fuente(tamano: int, weight: int = 500, mono: bool = False,
           fallback: bool = False) -> ImageFont.FreeTypeFont:
    """Carga Montserrat Variable, DejaVu Sans de respaldo o DejaVu Sans Mono.

    Parámetros:
    - tamano: tamaño tipográfico en píxeles.
    - weight: peso del eje variable de Montserrat (400..800) o umbral >= 650
      para seleccionar la variante Bold de DejaVu.
    - mono: si es True carga DejaVu Sans Mono para fragmentos de código.
    - fallback: si es True carga DejaVu Sans para glifos ausentes en Montserrat.
    Devuelve una instancia ImageFont.FreeTypeFont en caché.
    """
    if mono:
        ruta = (
            "/usr/share/fonts/truetype/dejavu/DejaVuSansMono-Bold.ttf"
            if weight >= 650
            else "/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf"
        )
        return ImageFont.truetype(ruta, tamano)
    if fallback:
        ruta = (
            "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
            if weight >= 650
            else "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
        )
        return ImageFont.truetype(ruta, tamano)
    cara = ImageFont.truetype(str(_resolver_montserrat()), tamano)
    cara.set_variation_by_axes([weight])
    return cara


def _segmentar_texto(texto: str) -> list[tuple[str, bool]]:
    """Divide texto en tramos según disponibilidad de glifos en Montserrat.

    Parámetros:
    - texto: cadena Unicode a segmentar.
    Devuelve una lista de tuplas (subcadena, usar_dejavu) para evitar cajas.
    """
    disponibles = _glifo_montserrat()
    tramos: list[tuple[str, bool]] = []
    actual: list[str] = []
    actual_fb: bool | None = None
    for caracter in texto:
        es_fb = ord(caracter) not in disponibles
        if actual_fb is None or es_fb == actual_fb:
            actual.append(caracter)
            actual_fb = es_fb
        else:
            tramos.append(("".join(actual), actual_fb))
            actual = [caracter]
            actual_fb = es_fb
    if actual and actual_fb is not None:
        tramos.append(("".join(actual), actual_fb))
    return tramos


def _ancho_mixto(texto: str, tamano: int, weight: int = 500, mono: bool = False) -> float:
    """Calcula el ancho total en píxeles de texto con respaldo por glifo.

    Parámetros:
    - texto: cadena Unicode a medir.
    - tamano: tamaño en píxeles.
    - weight: peso tipográfico.
    - mono: si es True mide en DejaVu Sans Mono.
    Devuelve el ancho total en píxeles como float.
    """
    if mono:
        return fuente(tamano, weight=weight, mono=True).getlength(texto)
    return sum(
        fuente(tamano, weight=weight, fallback=usar_fb).getlength(tramo)
        for tramo, usar_fb in _segmentar_texto(texto)
    )


def etiqueta(lienzo: ImageDraw.ImageDraw, xy: tuple[float, float], texto: str,
             tamano: int, color: str | tuple[int, ...] = WHITE, weight: int = 500,
             anchor: str = "lt", mono: bool = False) -> None:
    """Pinta texto con Montserrat y respaldo DejaVu Sans solo si falta un glifo.

    Parámetros:
    - lienzo: contexto ImageDraw destino.
    - xy: coordenadas (x, y) según el anclaje Pillow indicado.
    - texto: cadena Unicode a renderizar.
    - tamano: tamaño de fuente en píxeles.
    - color: color hexadecimal o tupla RGB/RGBA.
    - weight: peso tipográfico (500 medio, 600 seminegrita, 700 negrita).
    - anchor: anclaje PIL ('lt', 'lm', 'mm', 'rt', 'ls', etc.).
    - mono: si es True usa DejaVu Sans Mono.
    No devuelve ningún valor.
    """
    if mono:
        lienzo.text(xy, texto, font=fuente(tamano, weight=weight, mono=True),
                    fill=color, anchor=anchor)
        return
    tramos = _segmentar_texto(texto)
    if len(tramos) == 1 and not tramos[0][1]:
        lienzo.text(xy, texto, font=fuente(tamano, weight=weight),
                    fill=color, anchor=anchor)
        return

    x, y = xy
    ancho_total = sum(
        fuente(tamano, weight=weight, fallback=fb).getlength(sub)
        for sub, fb in tramos
    )
    if anchor[0] == "m":
        x -= ancho_total / 2
    elif anchor[0] == "r":
        x -= ancho_total

    f_base = fuente(tamano, weight=weight)
    ascent, descent = f_base.getmetrics()
    v_anchor = anchor[1] if len(anchor) > 1 else "t"
    if v_anchor == "s":
        y_base = y
    elif v_anchor == "m":
        y_base = y + (ascent - descent) / 2
    elif v_anchor == "b":
        y_base = y - descent
    else:
        y_base = y + ascent

    cursor_x = x
    for sub, fb in tramos:
        f_tramo = fuente(tamano, weight=weight, fallback=fb)
        lienzo.text((cursor_x, y_base), sub, font=f_tramo, fill=color, anchor="ls")
        cursor_x += f_tramo.getlength(sub)


def _dibujar_medida_cientifica(lienzo: ImageDraw.ImageDraw, cx: int, cy: int,
                               mantisa: str, exponente: str, sufijo: str,
                               tamano: int, color: str | tuple[int, ...] = GOLD) -> None:
    """Dibuja centrada una cantidad en notación científica con superíndice limpio.

    Parámetros:
    - lienzo: contexto ImageDraw destino.
    - cx, cy: centro aproximado en píxeles.
    - mantisa: parte principal antes del exponente (p. ej. 'Residuo C₈: 4,24 × 10').
    - exponente: exponente elevado (p. ej. '−15').
    - sufijo: unidad o texto final.
    - tamano: tamaño principal en píxeles.
    - color: color del texto.
    No devuelve ningún valor.
    """
    sz_exp = round(tamano * 0.56)
    partes = (
        (mantisa, tamano, 0),
        (exponente, sz_exp, -round(tamano * 0.44)),
        (sufijo, tamano, 0),
    )
    anchos = [_ancho_mixto(txt, sz, weight=700) for txt, sz, _ in partes]
    cursor_x = cx - sum(anchos) / 2
    y_base = cy + round(tamano * 0.34)
    for (txt, sz, dy), ancho in zip(partes, anchos):
        etiqueta(lienzo, (cursor_x, y_base + dy), txt, sz, color, weight=700, anchor="ls")
        cursor_x += ancho


@lru_cache
def logo_v2(size: int = 56) -> Image.Image:
    """Carga logo-v2.png, refuerza el circuito dorado y quita el fondo oscuro.

    Parámetros:
    - size: lado en píxeles del emblema cuadrado resultante.
    Devuelve una imagen RGBA lista para pegarse con transparencia en cabecera.
    """
    cruda = Image.open(_resolver_logo()).convert("RGB").crop((270, 260, 1340, 1340))
    if size <= 80:
        cruda = cruda.filter(ImageFilter.MaxFilter(5))
    reducida = cruda.resize((size, size), Image.Resampling.LANCZOS)
    arr = np.array(reducida)
    alfa = np.clip((arr[:, :, 1].astype(np.float32) - 27.0) / 38.0, 0.0, 1.0)
    brillo = np.array(ImageEnhance.Brightness(reducida).enhance(1.22))
    rgba = np.dstack((brillo, (alfa * 255).astype(np.uint8)))
    return Image.fromarray(rgba, mode="RGBA")


@lru_cache
def plantilla_base() -> Image.Image:
    """Construye la capa fija superior (0–42 s) con logo v2 y pastilla bajo cabecera.

    No recibe parámetros. Coloca el emblema gráfico logo v2 junto a REOX LAB
    en la cabecera (y=46..114) y la pastilla «Simulado con Python» debajo
    (y=130..182, nunca en el pie), dejando limpia la zona segura inferior.
    Devuelve una imagen RGBA transparente sobre el centro para componer sobre
    el mandala.
    """
    capa = Image.new("RGBA", (ANCHO, ALTO), (0, 0, 0, 0))
    lienzo = ImageDraw.Draw(capa, "RGBA")
    lienzo.rectangle((0, 0, ANCHO, 8), fill=WINE_RGB + (255,))
    lienzo.rounded_rectangle(
        (52, 46, 120, 114), radius=16,
        fill=(36, 8, 18, 255), outline=GOLD_RGB + (255,), width=2,
    )
    emblema = logo_v2(56)
    capa.paste(emblema, (58, 52), emblema)
    etiqueta(lienzo, (138, 80), "REOX LAB", 35, GOLD, weight=700, anchor="lm")
    etiqueta(lienzo, (342, 81), "/  FLOR MANDALA NEÓN", 21, MUTED, weight=500, anchor="lm")

    # Pastilla obligatoria bajo la cabecera (y ≈ 130–200), nunca en el pie.
    lienzo.rounded_rectangle(
        (52, 130, 368, 182), radius=26,
        fill=(42, 14, 24, 245), outline=GOLD_RGB + (255,), width=2,
    )
    etiqueta(lienzo, (210, 156), "Simulado con Python", 22, WHITE, weight=600, anchor="mm")
    return capa


@lru_cache
def _overlay_codigo() -> Image.Image:
    """Precalcula la tarjeta RGBA del núcleo técnico (20–24 s) con 4 líneas reales.

    No recibe parámetros. Toma las líneas reales extraídas de mandala.py
    sin recortarlas ni truncarlas y devuelve una capa RGBA superponible.
    """
    capa = Image.new("RGBA", (ANCHO, ALTO), (0, 0, 0, 0))
    lienzo = ImageDraw.Draw(capa, "RGBA")
    izq, arr, der, aba = 44, 1020, 1036, 1525
    lienzo.rounded_rectangle(
        (izq, arr, der, aba), radius=26,
        fill=(14, 14, 22, 236), outline=GOLD_RGB + (255,), width=3,
    )
    lienzo.rounded_rectangle(
        (izq, arr, der, arr + 66), radius=26, fill=(48, 16, 28, 252),
    )
    lienzo.rectangle((izq, arr + 36, der, arr + 66), fill=(48, 16, 28, 252))
    etiqueta(lienzo, (76, arr + 33), "mandala.py  ·  constantes reales",
             24, GOLD_RGB + (255,), weight=700, anchor="lm", mono=True)

    f_num = fuente(25, weight=700, mono=True)
    f_cod = fuente(28, weight=700, mono=True)
    paso = f_cod.getlength(" ")
    colores_tok = {
        tokenize.NUMBER: "#F7CA77",
        tokenize.OP: CIAN,
    }
    y = arr + 124
    for num_linea, texto in CODE_LINES:
        lienzo.text((104, y), f"{num_linea:02}", font=f_num,
                    fill=GOLD_RGB + (225,), anchor="rm")
        lienzo.text((126, y), texto, font=f_cod, fill=WHITE, anchor="lm")
        for token in tokenize.generate_tokens(StringIO(texto).readline):
            color = colores_tok.get(token.type)
            if color:
                lienzo.text((126 + paso * token.start[1], y), token.string,
                            font=f_cod, fill=color, anchor="lm")
        y += 72

    lienzo.line((76, aba - 70, der - 32, aba - 70),
                fill=(120, 96, 104, 185), width=2)
    etiqueta(lienzo, (540, aba - 35),
             "Archivo completo en el repo y enlazado en la descripción",
             23, WHITE, weight=600, anchor="mm")
    return capa


@lru_cache
def subscription() -> Image.Image:
    """Devuelve la tarjeta final (42–45 s) en vino #80001E a pantalla completa.

    No recibe parámetros. Dibuja la onda v6 dorada con sobremuestreo 4x junto
    a «¡Suscríbete!» en dorado, «Ciencia y tecnología sin humo» en blanco y
    «@reoxlab» en dorado. Devuelve una imagen RGB cacheada.
    """
    imagen = Image.new("RGB", (ANCHO, ALTO), WINE)
    lienzo = ImageDraw.Draw(imagen)

    escala = 4
    capa_onda = Image.new("RGBA", (ANCHO * escala, 320 * escala), (0, 0, 0, 0))
    trazo_onda = ImageDraw.Draw(capa_onda)
    puntos = [
        (x * escala, (160 + 72 * math.sin((x - 180) * math.tau / 240)) * escala)
        for x in range(180, 901)
    ]
    trazo_onda.line(puntos, fill=GOLD_RGB + (255,), width=10 * escala, joint="curve")
    for px, py in (puntos[0], puntos[-1]):
        r = 5 * escala
        trazo_onda.ellipse((px - r, py - r, px + r, py + r), fill=GOLD_RGB + (255,))
    onda_suave = capa_onda.resize((ANCHO, 320), Image.Resampling.LANCZOS)
    imagen.paste(onda_suave, (0, 380), onda_suave)

    etiqueta(lienzo, (540, 775), "¡Suscríbete!", 76, GOLD, weight=700, anchor="mm")
    etiqueta(lienzo, (540, 965), "Ciencia y tecnología", 64, WHITE, weight=700, anchor="mm")
    etiqueta(lienzo, (540, 1055), "sin humo", 68, WHITE, weight=700, anchor="mm")
    etiqueta(lienzo, (540, 1265), "@reoxlab", 60, GOLD, weight=700, anchor="mm")
    return imagen


def _mundo_a_px(x: float, y: float, centro: tuple[int, int] = CENTRO_ESCENA,
                tamano: int = MANDALA_TAM) -> tuple[float, float]:
    """Convierte coordenadas matemáticas del mandala a píxeles de pantalla.

    Parámetros:
    - x, y: coordenadas en el plano del mandala [-LIMITE_EJES, LIMITE_EJES].
    - centro: coordenada (cx, cy) del centro del mandala en píxeles.
    - tamano: lado del lienzo cuadrado Matplotlib en píxeles.
    Devuelve la tupla (px, py) en píxeles de la imagen 1080×1920.
    """
    escala = tamano / (2.0 * LIMITE_EJES)
    return centro[0] + x * escala, centro[1] - y * escala


def _progreso_para_fotograma(f: int) -> tuple[float, float]:
    """Calcula (fraccion, t_pulso) del dibujo progresivo para el fotograma f.

    Parámetros:
    - f: índice de fotograma en [0, CARD_START - 1].
    Devuelve (fraccion, t_pulso): empieza ya en movimiento en f=0 (núcleo y
    anillo 1 creciendo), completa anillo 1 en 10 s, anillos 2–3 en 20 s,
    red exterior y 12 puntos en 28 s, y pulsa cromáticamente de 28 a 42 s.
    """
    if f < REF_START:
        frac = (10.0 + 18.0 * (f / (REF_START - 1))) / 199.0
        return frac, 0.0
    if f < CHANGE_START:
        frac = (28.0 + 31.0 * ((f - REF_START) / (CHANGE_START - REF_START))) / 199.0
        return frac, 0.0
    if f < CODE_START:
        frac = (59.0 + 112.0 * ((f - CHANGE_START) / (CODE_START - CHANGE_START))) / 199.0
        return frac, 0.0
    if f < CONTRAST_START:
        frac = (171.0 + 8.0 * ((f - CODE_START) / (CONTRAST_START - CODE_START))) / 199.0
        return frac, 0.0
    cierre_fin = CONTRAST_START + 4 * FPS
    if f < cierre_fin:
        frac = (179.0 + 20.0 * ((f - CONTRAST_START) / (cierre_fin - CONTRAST_START))) / 199.0
        return frac, 0.0
    return 1.0, (f - cierre_fin) / FPS


def _dibujar_tarjeta_inferior(lienzo: ImageDraw.ImageDraw, titulo: str,
                              valor: str | None, detalle: str,
                              color_valor: str = WHITE) -> None:
    """Dibuja una tarjeta compacta sobre la zona segura (y=1455..1605).

    Parámetros:
    - lienzo: contexto ImageDraw RGBA destino.
    - titulo: etiqueta superior breve en dorado.
    - valor: cifra o frase principal grande (o None si se dibuja aparte).
    - detalle: línea explicativa inferior en gris claro.
    - color_valor: color de la cifra principal.
    No devuelve ningún valor.
    """
    lienzo.rounded_rectangle(
        (52, 1455, 1028, 1608), radius=24,
        fill=(18, 16, 24, 232), outline=GOLD_RGB + (255,), width=2,
    )
    etiqueta(lienzo, (540, 1484), titulo, 21, GOLD, weight=700, anchor="mm")
    if valor is not None:
        etiqueta(lienzo, (540, 1532), valor, 44, color_valor, weight=700, anchor="mm")
    etiqueta(lienzo, (540, 1580), detalle, 22, MUTED, weight=500, anchor="mm")


def _dibujar_progreso(lienzo: ImageDraw.ImageDraw, current: int, total: int,
                      subtitulo: str, color: str = CIAN) -> None:
    """Dibuja el contador de trayectorias en vivo y su barra sobre la zona segura.

    Parámetros:
    - lienzo: contexto ImageDraw RGBA destino.
    - current: número de trayectorias dibujadas.
    - total: total de trayectorias (199).
    - subtitulo: leyenda explicativa bajo la barra.
    - color: color de acento de la barra y el contador.
    No devuelve ningún valor.
    """
    lienzo.rounded_rectangle(
        (52, 1455, 1028, 1608), radius=24,
        fill=(18, 16, 24, 228), outline=GOLD_RGB + (220,), width=2,
    )
    etiqueta(lienzo, (540, 1495), f"Trayectoria {current}/{total}", 40, color,
             weight=700, anchor="mm")
    lienzo.rounded_rectangle((130, 1534, 950, 1546), radius=6, fill="#282436")
    if current > 0:
        ancho_barra = max(12, round(820 * min(1.0, current / total)))
        lienzo.rounded_rectangle((130, 1534, 130 + ancho_barra, 1546),
                                 radius=6, fill=color)
    etiqueta(lienzo, (540, 1580), subtitulo, 22, MUTED, weight=500, anchor="mm")


def _dibujar_circulo_discontinuo(lienzo: ImageDraw.ImageDraw, cx: int, cy: int,
                                 radio_px: float, color: tuple[int, int, int, int]) -> None:
    """Traza una circunferencia guía discontinua para marcar divergencia de capas.

    Parámetros:
    - lienzo: contexto ImageDraw RGBA destino.
    - cx, cy: centro en píxeles.
    - radio_px: radio en píxeles.
    - color: tupla RGBA del trazo discontinuo.
    No devuelve ningún valor.
    """
    for ang in range(0, 360, 10):
        a0 = math.radians(ang)
        a1 = math.radians(ang + 5)
        lienzo.line(
            (cx + radio_px * cos(a0), cy + radio_px * sin(a0),
             cx + radio_px * cos(a1), cy + radio_px * sin(a1)),
            fill=color, width=3,
        )


def _componer_cuadro(f: int, paths: list, datos: dict,
                     flor_rgba: np.ndarray) -> Image.Image:
    """Compone todas las capas visuales del fotograma f (0..1259) sobre fondo negro.

    Parámetros:
    - f: índice del fotograma en [0, CARD_START - 1].
    - paths: lista completa de Trayectoria del mandala.
    - datos: diccionario de métricas devuelto por medir_geometria().
    - flor_rgba: arreglo NumPy RGBA de Matplotlib para el fotograma f.
    Devuelve la imagen PIL.Image RGB de 1080×1920 lista para codificar.
    """
    imagen = Image.new("RGBA", (ANCHO, ALTO), BG_RGB + (255,))
    flor = Image.fromarray(flor_rgba, "RGBA")
    if f < VERDICT_START:
        pos_paste = (CENTRO_ESCENA[0] - MANDALA_TAM // 2,
                     CENTRO_ESCENA[1] - MANDALA_TAM // 2)
    else:
        pos_paste = (CENTRO_VEREDICTO[0] - MANDALA_TAM_VEREDICTO // 2,
                     CENTRO_VEREDICTO[1] - MANDALA_TAM_VEREDICTO // 2)
    imagen.paste(flor, pos_paste, flor)
    imagen = Image.alpha_composite(imagen, plantilla_base())

    lienzo = ImageDraw.Draw(imagen, "RGBA")
    frac, _ = _progreso_para_fotograma(f)
    current = min(len(paths), int(frac * len(paths) + 1e-9))
    total = len(paths)

    if f < REF_START:
        # 0–3 s: Gancho en movimiento desde t=0 con pregunta en 1 línea, cero código.
        etiqueta(lienzo, (540, 248), "¿199 trazos dibujan una flor?",
                 50, WHITE, weight=700, anchor="mm")
        etiqueta(lienzo, (540, 308), "Mandala neón dibujándose en tiempo real",
                 26, GOLD, weight=600, anchor="mm")
        _dibujar_progreso(
            lienzo, current, total,
            "Núcleo blanco y primer anillo creciendo desde el inicio", CIAN,
        )

    elif f < CHANGE_START:
        # 3–10 s: Referencia — núcleo blanco y anillo 1, una cifra por plano.
        local = f - REF_START
        if local < 105:
            etiqueta(lienzo, (52, 212), "Núcleo y primer anillo",
                     48, WHITE, weight=700, anchor="lt")
            etiqueta(lienzo, (52, 274), "Centro blanco con halo y pétalos rojo/rosa",
                     25, MUTED, weight=500, anchor="lt")
            cx, cy = CENTRO_ESCENA
            px_p, py_p = _mundo_a_px(0.86, 0.28)
            # Señala el núcleo blanco (desde abajo sin cruzar pétalos) y el anillo 1.
            lienzo.rounded_rectangle((60, 1260, 326, 1316), radius=14,
                                     fill=(24, 18, 28, 232), outline=GOLD_RGB + (255,), width=2)
            etiqueta(lienzo, (193, 1288), "Núcleo blanco", 22, WHITE, weight=700, anchor="mm")
            lienzo.line((235, 1260, cx - 14, cy + 16), fill=GOLD_RGB + (225,), width=3)
            lienzo.ellipse((cx - 22, cy - 22, cx + 22, cy + 22),
                           outline=GOLD_RGB + (225,), width=3)

            lienzo.rounded_rectangle((700, 410, 1020, 466), radius=14,
                                     fill=(24, 18, 28, 232), outline=GOLD_RGB + (255,), width=2)
            etiqueta(lienzo, (860, 438), "Anillo 1 (rojo/rosa)", 22, PINK, weight=700, anchor="mm")
            lienzo.line((830, 466, px_p, py_p), fill=GOLD_RGB + (225,), width=3)
            lienzo.ellipse((px_p - 10, py_p - 10, px_p + 10, py_p + 10),
                           fill=GOLD_RGB + (255,))
            _dibujar_tarjeta_inferior(
                lienzo, "SIMETRÍA ROTACIONAL", "Orden 8 (C₈)",
                "Ocho pétalos idénticos distribuidos alrededor del centro",
            )
        else:
            etiqueta(lienzo, (52, 212), "Separación angular uniforme",
                     46, WHITE, weight=700, anchor="lt")
            etiqueta(lienzo, (52, 274), "Ejes radiales exactos del primer anillo",
                     25, MUTED, weight=500, anchor="lt")
            cx, cy = CENTRO_ESCENA
            for ang in (0.0, pi / 4):
                rx, ry = _mundo_a_px(1.25 * cos(ang), 1.25 * sin(ang))
                lienzo.line((cx, cy, rx, ry), fill=GOLD_RGB + (210,), width=3)
            r_arc = 115
            lienzo.arc((cx - r_arc, cy - r_arc, cx + r_arc, cy + r_arc),
                       start=-45, end=0, fill=GOLD_RGB + (240,), width=4)
            _dibujar_tarjeta_inferior(
                lienzo, "PASO ANGULAR", "Δθ = 45°",
                "Rotación exacta entre cada pétalo consecutivo",
            )

    elif f < CODE_START:
        # 10–20 s: Cambio — anillo 2 y anillo 3 con contador en vivo.
        if f < CHANGE_START + 5 * FPS:
            etiqueta(lienzo, (52, 212), "Anillo 2 · rosa y rojo",
                     48, WHITE, weight=700, anchor="lt")
            etiqueta(lienzo, (52, 274),
                     "7 contornos vesica anidados por pétalo · r₂ = 1,60",
                     25, GOLD, weight=600, anchor="lt")
        else:
            etiqueta(lienzo, (52, 212), "Anillo 3 · violeta y magenta",
                     48, WHITE, weight=700, anchor="lt")
            etiqueta(lienzo, (52, 274),
                     "Tercer anillo concéntrico en expansión · r₃ = 2,30",
                     25, GOLD, weight=600, anchor="lt")
        grupo_actual = ETIQUETAS_GRUPO.get(
            paths[min(current, total - 1)].grupo, "Mandala"
        )
        _dibujar_progreso(
            lienzo, current, total,
            f"Capa en curso: {grupo_actual}", CIAN,
        )

    elif f < CONTRAST_START:
        # 20–24 s: Núcleo técnico — fragmento fijo de 4 líneas reales de mandala.py.
        etiqueta(lienzo, (52, 212), "Núcleo en Python",
                 50, WHITE, weight=700, anchor="lt")
        etiqueta(lienzo, (52, 274), "Constantes geométricas reales de mandala.py",
                 25, GOLD, weight=600, anchor="lt")
        imagen = Image.alpha_composite(imagen, _overlay_codigo())

    elif f < VERDICT_START:
        # 24–36 s: Contraste a la misma escala — red exterior y 12 puntos frente a pétalos.
        if f < CONTRAST_START + 6 * FPS:
            etiqueta(lienzo, (52, 212), "Red exterior vs. pétalos",
                     48, WHITE, weight=700, anchor="lt")
            etiqueta(lienzo, (52, 274),
                     "Misma escala · la red circular diverge fuera de r₃ = 2,30",
                     24, CIAN, weight=600, anchor="lt")
            radio_r3 = 2.30 * MANDALA_TAM / (2.0 * LIMITE_EJES)
            _dibujar_circulo_discontinuo(
                lienzo, CENTRO_ESCENA[0], CENTRO_ESCENA[1],
                radio_r3, GOLD_RGB + (200,),
            )
            px_ext, py_ext = _mundo_a_px(2.45, 1.55)
            lienzo.rounded_rectangle((635, 398, 1028, 454), radius=14,
                                     fill=(16, 22, 32, 234), outline=CIAN, width=2)
            etiqueta(lienzo, (831, 426), "Red cian/azul (r ≤ 3,20)",
                     21, CIAN, weight=700, anchor="mm")
            lienzo.line((810, 454, px_ext, py_ext), fill=CIAN, width=3)
            lienzo.ellipse((px_ext - 9, py_ext - 9, px_ext + 9, py_ext + 9), fill=CIAN)
            _dibujar_tarjeta_inferior(
                lienzo, "CAPA EXTERIOR (MISMA ESCALA)", "16 círculos y arcos",
                "8 círculos cian + 8 arcos azules rodean los 24 pétalos", CIAN,
            )
        else:
            etiqueta(lienzo, (52, 212), "Puntos brillantes y pulsación",
                     46, WHITE, weight=700, anchor="lt")
            etiqueta(lienzo, (52, 274),
                     "12 estrellas deterministas sobre la red exterior",
                     25, LAVANDA, weight=600, anchor="lt")
            estrella = puntos_estrella()[1].puntos[0]
            sx, sy = _mundo_a_px(float(estrella[0]), float(estrella[1]))
            lienzo.ellipse((sx - 20, sy - 20, sx + 20, sy + 20),
                           outline=GOLD_RGB + (240,), width=3)
            lienzo.rounded_rectangle((650, 398, 1028, 454), radius=14,
                                     fill=(20, 18, 30, 234), outline=GOLD_RGB + (255,), width=2)
            etiqueta(lienzo, (839, 426), "Estrella blanco/lavanda",
                     21, LAVANDA, weight=700, anchor="mm")
            lienzo.line((815, 454, sx, sy - 20), fill=GOLD_RGB + (225,), width=3)
            _dibujar_tarjeta_inferior(
                lienzo, "PUNTOS Y RESONANCIA", "12 puntos (semilla 2026)",
                "Oscilación cromática entre rojo/rosa y azul/cian", LAVANDA,
            )

    else:
        # 36–42 s: Veredicto — responde la pregunta inicial con cifras medidas.
        etiqueta(lienzo, (52, 212), "Sí: 199 trazos dibujan la flor",
                 46, WHITE, weight=700, anchor="lt")
        etiqueta(lienzo, (52, 274), "Veredicto medido en Python + Matplotlib",
                 25, GOLD, weight=600, anchor="lt")
        lienzo.rounded_rectangle(
            (48, 1265, 1032, 1615), radius=26,
            fill=(18, 15, 24, 236), outline=GOLD_RGB + (255,), width=3,
        )
        local = f - VERDICT_START
        if local < 2 * FPS:
            etiqueta(lienzo, (540, 1312), "TRAYECTORIAS MEDIDAS",
                     22, GOLD, weight=700, anchor="mm")
            etiqueta(lienzo, (540, 1380), f"{datos['trayectorias_totales']} trayectorias",
                     58, GOLD, weight=700, anchor="mm")
            etiqueta(lienzo, (540, 1455),
                     "Núcleo, 3 anillos, 16 círculos exteriores y 12 puntos",
                     24, WHITE, weight=500, anchor="mm")
        elif local < 4 * FPS:
            etiqueta(lienzo, (540, 1312), "ARQUITECTURA DE PÉTALOS",
                     22, GOLD, weight=700, anchor="mm")
            etiqueta(lienzo, (540, 1380),
                     f"{datos['petalos_totales']} pétalos · "
                     f"{datos['petalos_totales'] * datos['contornos_por_petalo']} contornos",
                     48, GOLD, weight=700, anchor="mm")
            etiqueta(lienzo, (540, 1455),
                     f"{datos['anillos']} anillos de {datos['petalos_por_anillo']} pétalos"
                     f" · {datos['contornos_por_petalo']} contornos por pétalo",
                     24, WHITE, weight=500, anchor="mm")
        else:
            etiqueta(lienzo, (540, 1312), "RED EXTERIOR Y SIMETRÍA C₈",
                     22, GOLD, weight=700, anchor="mm")
            _dibujar_medida_cientifica(
                lienzo, 540, 1380, "Residuo C₈: 4,24 × 10", "−15", "", 48, GOLD,
            )
            etiqueta(lienzo, (540, 1455),
                     f"{datos['circulos_exteriores']} círculos exteriores (cian y azul)"
                     " · simetría exacta",
                     24, WHITE, weight=500, anchor="mm")

        lienzo.line((84, 1516, 996, 1516), fill=(120, 96, 104, 180), width=2)
        residuo_txt = f"{datos['residuo_c8']:.2e}".replace(".", ",")
        etiqueta(
            lienzo, (540, 1564),
            f"{datos['trayectorias_totales']} trazos · {datos['anillos']} anillos "
            f"({datos['petalos_totales']} pétalos, "
            f"{datos['petalos_totales'] * datos['contornos_por_petalo']} contornos) · "
            f"{datos['circulos_exteriores']} círculos · residuo C₈ {residuo_txt}",
            19, MUTED, weight=600, anchor="mm",
        )

    return imagen.convert("RGB")


def sintetizar_musica(ruta: Path) -> None:
    """Sintetiza música ambiental propia en WAV estéreo 48 kHz (CC0 1.0).

    Parámetros:
    - ruta: objeto Path de salida para el archivo WAV.
    Combina arpegios armónicos con envolvente exponencial y colchón modal
    en Re menor/Do mayor sin muestras externas ni licencias de terceros.
    """
    tasa = 48000
    n_muestras = DURACION * tasa
    mezcla = np.zeros((n_muestras, 2), dtype=np.float64)
    acordes = (
        (50, 57, 60, 64),
        (48, 55, 60, 62),
        (45, 52, 57, 60),
        (46, 53, 57, 62),
    )
    patron = (0, 1, 2, 3, 2, 1, 3, 0)
    paso_s = 0.375
    total_pasos = int(DURACION / paso_s)
    for i in range(total_pasos):
        acorde = acordes[(i // 8) % len(acordes)]
        inicio = int(i * paso_s * tasa)
        nota = acorde[patron[i % 8]] + (12 if i >= 32 else 0)
        largo = min(int(1.45 * tasa), n_muestras - inicio)
        if largo <= 0:
            break
        t = np.arange(largo) / tasa
        freq = 440.0 * 2.0 ** ((nota - 69) / 12.0)
        fase = 2 * pi * freq * t
        env = (1.0 - np.exp(-42.0 * t)) * np.exp(-2.8 * t) * np.minimum(1.0, (1.45 - t) * 8.0)
        voz = (0.16 * np.sin(fase) + 0.045 * np.sin(2 * fase) + 0.015 * np.sin(3 * fase)) * env
        pan = (0.72, 0.50) if i % 2 == 0 else (0.50, 0.72)
        mezcla[inicio:inicio + largo] += voz[:, None] * pan
        if i % 8 == 0:
            largo_pad = min(int(3.4 * tasa), n_muestras - inicio)
            tp = np.arange(largo_pad) / tasa
            fundido = np.minimum(1.0, tp / 0.55) * np.minimum(1.0, (3.4 - tp) / 0.65)
            pad = sum(np.sin(2 * pi * 440.0 * 2.0 ** ((n - 69) / 12.0) * tp) for n in acorde)
            mezcla[inicio:inicio + largo_pad] += (0.032 * fundido * pad)[:, None]
    mezcla[:tasa] *= np.linspace(0.0, 1.0, tasa)[:, None]
    mezcla[-tasa:] *= np.linspace(1.0, 0.0, tasa)[:, None]
    mezcla = np.clip(mezcla, -0.95, 0.95)
    with wave.open(str(ruta), "wb") as wav:
        wav.setparams((2, 2, tasa, 0, "NONE", "not compressed"))
        wav.writeframes(np.rint(32767.0 * mezcla).astype("<i2").tobytes())


def cuadros():
    """Genera secuencialmente los 1350 cuadros RGB de 1080×1920 del vídeo v1.1.0.

    No recibe parámetros. Rinde iterativamente cada imagen PIL.Image en modo RGB
    siguiendo las 7 fases del esqueleto maestro (0–45 s).
    """
    datos = medir_geometria()
    paths = construir_trayectorias()
    tarjeta_fin = subscription()
    lienzo_escena = crear_lienzo_matplotlib(MANDALA_TAM)
    lienzo_veredicto = crear_lienzo_matplotlib(MANDALA_TAM_VEREDICTO)

    for f in range(TOTAL_FRAMES):
        if f >= CARD_START:
            yield tarjeta_fin
            continue
        frac, t_pulso = _progreso_para_fotograma(f)
        _, _, visibles = estado_progresivo(paths, frac)
        lienzo = lienzo_escena if f < VERDICT_START else lienzo_veredicto
        flor_rgba = renderizar_mandala(lienzo, visibles, t_pulso)
        yield _componer_cuadro(f, paths, datos, flor_rgba)


@lru_cache(maxsize=16)
def frame(index: int) -> Image.Image:
    """Devuelve la imagen RGB correspondiente al fotograma index (0..1349).

    Parámetros:
    - index: índice del fotograma en [0, TOTAL_FRAMES - 1].
    Calcula directamente la escena del fotograma solicitado sin recorrer el
    vídeo completo. Devuelve una imagen PIL.Image en modo RGB.
    """
    if not 0 <= index < TOTAL_FRAMES:
        raise IndexError(f"Índice de fotograma fuera de rango: {index}")
    if index >= CARD_START:
        return subscription()
    datos = medir_geometria()
    paths = construir_trayectorias()
    frac, t_pulso = _progreso_para_fotograma(index)
    _, _, visibles = estado_progresivo(paths, frac)
    tam = MANDALA_TAM if index < VERDICT_START else MANDALA_TAM_VEREDICTO
    flor_rgba = renderizar_mandala(crear_lienzo_matplotlib(tam), visibles, t_pulso)
    return _componer_cuadro(index, paths, datos, flor_rgba)


def renderizar() -> Path:
    """Codifica los 1350 cuadros y la música CC0 en el MP4 final v1.1.0.

    No recibe parámetros. Escribe primero en un directorio temporal hermano y
    reemplaza atómicamente entrega/flor-mandala-neon-9x16-v110.mp4 al terminar.
    Devuelve la ruta Path del MP4 generado.
    """
    VIDEO.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=VIDEO.parent) as temporal:
        audio = Path(temporal) / "musica.wav"
        salida = Path(temporal) / VIDEO.name
        sintetizar_musica(audio)
        comando = [
            "ffmpeg", "-hide_banner", "-loglevel", "error", "-y",
            "-f", "rawvideo", "-pixel_format", "rgb24",
            "-video_size", f"{ANCHO}x{ALTO}",
            "-framerate", str(FPS), "-i", "pipe:0", "-i", str(audio),
            "-c:v", "libx264", "-threads", "6", "-preset", "veryfast",
            "-crf", "19", "-pix_fmt", "yuv420p",
            "-c:a", "aac", "-b:a", "160k", "-movflags", "+faststart",
            str(salida),
        ]
        with subprocess.Popen(comando, stdin=subprocess.PIPE) as proc:
            for imagen in cuadros():
                proc.stdin.write(imagen.tobytes())
            proc.stdin.close()
            if proc.wait() != 0:
                raise RuntimeError("FFmpeg falló al codificar el vídeo")
        salida.replace(VIDEO)
    return VIDEO


if __name__ == "__main__":
    print(renderizar())
