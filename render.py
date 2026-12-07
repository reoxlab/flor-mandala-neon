"""Renderiza el vídeo vertical 9:16 y sintetiza la música CC0 1.0."""

import io
import subprocess
import tempfile
import tokenize
import wave
from functools import lru_cache
from keyword import iskeyword
from math import pi, sin
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

from mandala import (
    construir_trayectorias,
    crear_lienzo_matplotlib,
    estado_progresivo,
    medir_geometria,
    renderizar_mandala,
)

RAIZ = Path(__file__).resolve().parent
VIDEO = RAIZ / "video" / "flor-mandala-neon-9x16-v100.mp4"
ANCHO, ALTO, FPS, DURACION = 1080, 1920, 30, 45
T_CODIGO = 12.0
T_DIBUJO = 24.0
T_FINAL = 42.0

ORO = "#F7CA77"
BLANCO = "#F1EDE8"
GRIS = "#B8B8C6"
CIAN = "#00FFFF"
LAVANDA = "#E6D6FF"

ETIQUETAS_GRUPO = {
    "nucleo": "Núcleo central",
    "anillo_1": "Anillo 1 (rojo)",
    "anillo_2": "Anillo 2 (rosa)",
    "anillo_3": "Anillo 3 (violeta/magenta)",
    "exterior": "Red exterior (cian/azul)",
    "puntos": "Puntos brillantes",
}


def es_coma(valor, decimales=2):
    """Formatea un número flotante con separador decimal español (coma).

    Parámetros:
        valor: número real a formatear.
        decimales: cantidad de cifras tras la coma.

    Devuelve:
        Cadena formateada con coma decimal.
    """
    return f"{valor:.{decimales}f}".replace(".", ",")


@lru_cache
def fuente(tamano, familia="Sans"):
    """Carga una tipografía DejaVu del sistema al tamaño indicado en píxeles.

    Parámetros:
        tamano: altura de fuente en píxeles.
        familia: sufijo DejaVu ('Sans', 'Sans-Bold', 'SansMono', 'SansMono-Bold').

    Devuelve:
        Objeto ImageFont.FreeTypeFont en caché.
    """
    ruta = Path("/usr/share/fonts/truetype/dejavu")
    return ImageFont.truetype(str(ruta / f"DejaVu{familia}.ttf"), tamano)


def plantilla_base():
    """Construye el fondo negro con marca fija superior e inferior.

    Devuelve:
        Imagen RGBA de 1080x1920 con la pastilla del logo v2, título,
        subtítulo y el crédito inferior «Simulado con Python».

    No obvio:
        Recorta el margen negro de logo-v2.png antes de aplicar máscara
        circular para que el circuito dorado llene la pastilla superior.
    """
    imagen = Image.new("RGBA", (ANCHO, ALTO), "#000000")
    lienzo = ImageDraw.Draw(imagen)
    lienzo.rounded_rectangle((319, 92, 761, 196), 52, "#14121B", "#80623C", 2)
    with Image.open(RAIZ / "assets" / "logo-v2.png") as archivo:
        margen = archivo.width // 7
        recorte = archivo.crop((margen, margen,
                                archivo.width - margen, archivo.height - margen))
        logo = recorte.resize((82, 82), Image.Resampling.LANCZOS).convert("RGBA")
    mascara = Image.new("L", logo.size, 0)
    ImageDraw.Draw(mascara).ellipse((0, 0, 81, 81), fill=255)
    imagen.paste(logo, (332, 103), mascara)
    lienzo.text((439, 144), "REOX LAB", font=fuente(38, "Sans-Bold"),
                fill=ORO, anchor="lm")
    lienzo.text((540, 268), "Flor mandala neón",
                font=fuente(62, "Sans-Bold"), fill=BLANCO, anchor="mm")
    lienzo.text((540, 340),
                "8 pétalos por anillo · dibujo progresivo por trayectorias",
                font=fuente(29), fill=ORO, anchor="mm")
    lienzo.text((540, 1815), "Simulado con Python",
                font=fuente(31), fill=GRIS, anchor="mm")
    return imagen


def preparar_panel_codigo(base, codigo):
    """Prepara el marco del editor y la cinta RGBA con todo mandala.py.

    Parámetros:
        base: imagen RGBA devuelta por plantilla_base.
        codigo: texto fuente completo del archivo mandala.py.

    Devuelve:
        Tupla (marco_panel, cinta_codigo, alto_visor) para recorte vertical.

    No obvio:
        Ajusta el tamaño monoespaciado de forma automática para que la línea
        más larga de mandala.py quepa íntegra sin recortes horizontales.
    """
    marco = base.copy()
    lienzo = ImageDraw.Draw(marco)
    lienzo.rounded_rectangle((38, 405, 1042, 1735), 24, "#0B0D14", "#3B3748", 2)
    lienzo.line((40, 476, 1040, 476), fill="#3B3748", width=2)
    lineas = codigo.splitlines()
    encabezado = f"mandala.py · programa completo ({len(lineas)} líneas)"
    lienzo.text((68, 441), encabezado, font=fuente(26, "SansMono-Bold"),
                fill=BLANCO, anchor="lm")
    tipo = fuente(20, "SansMono")
    while tipo.size > 14 and any(tipo.getlength(l) > 885 for l in lineas):
        tipo = fuente(tipo.size - 1, "SansMono")
    paso_y = tipo.size + 10
    cinta = Image.new("RGBA", (968, paso_y * len(lineas)), "#0B0D14")
    trazo = ImageDraw.Draw(cinta)
    paleta_tok = {
        tokenize.COMMENT: "#A1A9BB",
        tokenize.STRING: "#A4E2BC",
        tokenize.NUMBER: ORO,
        tokenize.OP: "#BBB9EB",
    }
    for i, linea in enumerate(lineas):
        yc = paso_y * i + paso_y // 2
        trazo.text((48, yc), str(i + 1), font=tipo, fill="#7E8799", anchor="rm")
        trazo.text((64, yc), linea, font=tipo, fill=BLANCO, anchor="lm")
    ancho_m = tipo.getlength("M")
    for token in tokenize.generate_tokens(io.StringIO(codigo).readline):
        color = "#FBADCB" if iskeyword(token.string) else paleta_tok.get(token.type)
        if color:
            for fila, frag in enumerate(token.string.splitlines(),
                                      token.start[0] - 1):
                col = token.start[1] if fila == token.start[0] - 1 else 0
                yc = paso_y * fila + paso_y // 2
                trazo.text((64 + ancho_m * col, yc), frag, font=tipo,
                           fill=color, anchor="lm")
    alto_visor = 1230
    return marco, cinta, alto_visor


def dibujar_onda_reox(lienzo):
    """Dibuja la onda sinusoidal dorada de marca sobre la tarjeta final.

    Parámetros:
        lienzo: objeto ImageDraw.ImageDraw de Pillow.

    Devuelve:
        None.
    """
    puntos = [(x, 1205 - 64 * sin(2 * pi * (x - 325) / 215))
              for x in range(325, 756)]
    lienzo.line(puntos, fill="#422B17", width=16)
    lienzo.line(puntos, fill=ORO, width=7)


def construir_tarjeta_final(base, datos):
    """Genera la escena final (42–45 s) con números medidos y suscripción.

    Parámetros:
        base: imagen RGBA devuelta por plantilla_base.
        datos: diccionario de métricas devuelto por medir_geometria.

    Devuelve:
        Imagen RGB de 1080x1920 lista para codificar.
    """
    imagen = base.copy()
    lienzo = ImageDraw.Draw(imagen)
    lienzo.rounded_rectangle((68, 410, 1012, 1020), 34, "#0E1019", "#80623C", 2)
    lienzo.text((540, 464), "Resultados medidos (Python + Matplotlib)",
                font=fuente(33, "Sans-Bold"), fill=ORO, anchor="mm")
    lienzo.line((100, 504, 980, 504), fill="#3B3748", width=2)
    r1, r2, r3 = datos["radios"]
    residuo = datos["residuo_c8"]
    filas = (
        ("Anillos concéntricos",
         f"{datos['anillos']}  (r₁={es_coma(r1)} · r₂={es_coma(r2)} · r₃={es_coma(r3)})"),
        ("Pétalos por anillo",
         f"{datos['petalos_por_anillo']}  ({datos['petalos_totales']} totales, Δθ = 45°)"),
        ("Contornos por pétalo",
         f"{datos['contornos_por_petalo']}  ({datos['petalos_totales'] * datos['contornos_por_petalo']} contornos)"),
        ("Círculos/arcos exteriores",
         f"{datos['circulos_exteriores']}  (8 cian + 8 azul)"),
        ("Puntos brillantes",
         f"{datos['puntos_brillantes']}  (blanco/lavanda, semilla 2026)"),
        ("Trayectorias y simetría C₈",
         f"{datos['trayectorias_totales']}  (residuo ≤ {residuo:.1e})".replace(".", ",")),
    )
    for idx, (clave, valor) in enumerate(filas):
        y = 558 + idx * 78
        lienzo.text((112, y), clave, font=fuente(27), fill=GRIS, anchor="lm")
        lienzo.text((968, y), valor, font=fuente(27, "Sans-Bold"),
                    fill=BLANCO, anchor="rm")
    lienzo.rounded_rectangle((68, 1060, 1012, 1715), 38, "#10101A", "#80623C", 2)
    dibujar_onda_reox(lienzo)
    for y, texto, tipo, color in (
        (1355, "Ciencia y tecnología", fuente(54, "Sans-Bold"), BLANCO),
        (1427, "sin humo", fuente(54, "Sans-Bold"), BLANCO),
        (1542, "Suscríbete", fuente(36, "Sans-Bold"), ORO),
        (1616, "@reoxlab", fuente(38), GRIS),
    ):
        lienzo.text((540, y), texto, font=tipo, fill=color, anchor="mm")
    return imagen.convert("RGB")


def sintetizar_musica(ruta):
    """Sintetiza música ambiental propia en WAV estéreo 48 kHz (CC0 1.0).

    Parámetros:
        ruta: objeto Path de salida para el archivo WAV.

    Devuelve:
        None.

    No obvio:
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


def describir_fase_animacion(segundo, current, total, paths):
    """Devuelve texto breve y fracción de progreso para la fase 12–42 s.

    Parámetros:
        segundo: instante actual del vídeo en segundos.
        current: índice de trayectoria en curso.
        total: número total de trayectorias.
        paths: lista completa de Trayectoria.

    Devuelve:
        Tupla (texto_estado, progreso_barra) para el HUD de animación.
    """
    if segundo < T_DIBUJO:
        idx = min(current, total - 1)
        grupo = ETIQUETAS_GRUPO.get(paths[idx].grupo, "Mandala")
        return f"Trayectoria {current}/{total} · {grupo}", current / total
    t_pulso = segundo - T_DIBUJO
    if t_pulso < 6.0:
        return "Mandala completo · pulsación (dominio azul y violeta)", 1.0
    if t_pulso < 12.0:
        return "Mandala completo · pulsación (dominio rojo y rosa)", 1.0
    return "Mandala completo · todos los colores en resonancia", 1.0


def cuadros():
    """Genera secuencialmente los 1350 cuadros RGB de 1080x1920 del vídeo.

    Devuelve:
        Iterador de objetos PIL.Image.Image en modo RGB.
    """
    base = plantilla_base()
    codigo = (RAIZ / "mandala.py").read_text(encoding="utf-8")
    marco_codigo, cinta, alto_visor = preparar_panel_codigo(base, codigo)
    datos = medir_geometria()
    tarjeta_fin = construir_tarjeta_final(base, datos)
    paths = construir_trayectorias()
    total_paths = len(paths)
    lienzo_mpl = crear_lienzo_matplotlib(1080)
    fondo_anim = base.copy()
    ImageDraw.Draw(fondo_anim).text(
        (540, 412),
        "Simetría C₈: θₖ = k·45° (k = 0…7)   ·   r₁ = 1,00   r₂ = 1,60   r₃ = 2,30",
        font=fuente(26), fill=LAVANDA, anchor="mm",
    )
    max_scroll = max(0, cinta.height - alto_visor)
    for f in range(DURACION * FPS):
        segundo = f / FPS
        if segundo < T_CODIGO:
            imagen = marco_codigo.copy()
            avance = min(1.0, max(0.0, (f - 15) / (T_CODIGO * FPS - 36)))
            desp = round(avance * max_scroll)
            recorte = cinta.crop((0, desp, cinta.width, desp + alto_visor))
            imagen.paste(recorte, (56, 488))
            yield imagen.convert("RGB")
        elif segundo >= T_FINAL:
            yield tarjeta_fin
        else:
            if segundo < T_DIBUJO:
                frac = 0.015 + 0.985 * ((segundo - T_CODIGO) / (T_DIBUJO - T_CODIGO))
                t_pulso = 0.0
            else:
                frac = 1.0
                t_pulso = segundo - T_DIBUJO
            current, _, visibles = estado_progresivo(paths, frac)
            rgba_mandala = renderizar_mandala(lienzo_mpl, visibles, t_pulso)
            flor = Image.fromarray(rgba_mandala, "RGBA")
            imagen = fondo_anim.copy()
            imagen.paste(flor, (0, 515))
            estado_txt, prog = describir_fase_animacion(
                segundo, current, total_paths, paths)
            dibujo = ImageDraw.Draw(imagen)
            dibujo.text((540, 462), estado_txt, font=fuente(26, "Sans-Bold"),
                        fill=CIAN if prog < 1.0 else ORO, anchor="mm")
            dibujo.rounded_rectangle((170, 1645, 910, 1655), 5, "#262335")
            if prog > 0.0:
                dibujo.rounded_rectangle(
                    (170, 1645, 170 + 740 * prog, 1655), 5,
                    CIAN if prog < 1.0 else ORO,
                )
            dibujo.text(
                (540, 1692),
                "Núcleo → Anillo 1 → Anillo 2 → Anillo 3 → Red exterior → Puntos",
                font=fuente(22), fill=GRIS, anchor="mm",
            )
            yield imagen.convert("RGB")


def renderizar():
    """Codifica todos los cuadros y la pista de audio con FFmpeg en MP4.

    Devuelve:
        Objeto Path al archivo MP4 final creado atómicamente.

    No obvio:
        Escribe primero en un directorio temporal hermano y sustituye el
        destino al finalizar FFmpeg para evitar archivos truncados.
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
