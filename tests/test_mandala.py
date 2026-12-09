"""Pruebas de geometría, esqueleto maestro v1.1.0 y verificación del MP4 final."""

import json
import subprocess
from math import pi

import numpy as np
import pytest
from PIL import Image

from mandala import (
    ANILLOS_CONFIG,
    CONTORNOS_PETALO,
    ORDEN_SIMETRIA,
    PALETA,
    PUNTOS_ESTRELLA,
    RADIOS_ANILLOS,
    construir_trayectorias,
    estado_progresivo,
    estilo_grupo,
    medir_geometria,
    rotar_puntos,
)
from render import (
    ALTO,
    ANCHO,
    BG_RGB,
    CARD_START,
    CODE_LINES,
    CODE_SNIPPET,
    CODE_START,
    CONTRAST_START,
    DURACION,
    FPS,
    RAIZ,
    SOURCE,
    TOTAL_FRAMES,
    VERDICT_START,
    VIDEO,
    WINE_RGB,
    _overlay_codigo,
    frame,
    plantilla_base,
    subscription,
)


def extraer_cuadro_mp4(segundo):
    """Extrae un fotograma RGB real del MP4 codificado en el instante segundo.

    Parámetros:
        segundo: tiempo en segundos dentro del vídeo.

    Devuelve:
        Imagen PIL.Image.Image RGB de 1080x1920 decodificada por FFmpeg.
    """
    comando = [
        "ffmpeg", "-v", "error", "-ss", f"{segundo:.3f}", "-i", str(VIDEO),
        "-frames:v", "1", "-f", "rawvideo", "-pix_fmt", "rgb24", "pipe:1",
    ]
    crudo = subprocess.check_output(comando)
    assert len(crudo) == ANCHO * ALTO * 3
    return Image.frombytes("RGB", (ANCHO, ALTO), crudo)


def correlacion_normalizada(arr_a, arr_b):
    """Calcula la correlación de Pearson entre dos parches RGB en [0, 1].

    Parámetros:
        arr_a, arr_b: arreglos NumPy de igual forma.

    Devuelve:
        Coeficiente de correlación lineal entre -1 y 1.
    """
    a = arr_a.astype(np.float64).ravel()
    b = arr_b.astype(np.float64).ravel()
    a -= a.mean()
    b -= b.mean()
    denom = np.linalg.norm(a) * np.linalg.norm(b)
    return float(np.dot(a, b) / denom) if denom > 0 else 0.0


def test_1_simetria_orden_8():
    """Verifica la invariancia exacta de orden 8 (rotación de 45 grados)."""
    datos = medir_geometria()
    assert datos["residuo_c8"] <= 1e-12
    paths = construir_trayectorias()
    bloques = (paths[3:59], paths[59:115], paths[115:171],
               paths[171:179], paths[179:187])
    for bloque in bloques:
        paso = len(bloque) // ORDEN_SIMETRIA
        for i, tray in enumerate(bloque):
            rot = rotar_puntos(tray.puntos, 2 * pi / ORDEN_SIMETRIA)
            sig = bloque[(i + paso) % len(bloque)].puntos
            assert np.allclose(rot, sig, atol=1e-12, rtol=0.0)


def test_2_tres_anillos_ocho_petalos_radios_crecientes():
    """Comprueba 3 anillos de 8 pétalos con radios externos crecientes."""
    assert len(ANILLOS_CONFIG) == 3
    assert RADIOS_ANILLOS == (1.00, 1.60, 2.30)
    assert RADIOS_ANILLOS[0] < RADIOS_ANILLOS[1] < RADIOS_ANILLOS[2]
    paths = construir_trayectorias()
    for idx, grupo in enumerate(("anillo_1", "anillo_2", "anillo_3")):
        trazos = [t for t in paths if t.grupo == grupo]
        assert len(trazos) == ORDEN_SIMETRIA * CONTORNOS_PETALO
        radios_max = max(float(np.linalg.norm(t.puntos, axis=1).max())
                         for t in trazos)
        assert radios_max == pytest.approx(RADIOS_ANILLOS[idx], abs=1e-6)


def test_3_contornos_anidados_por_petalo():
    """Verifica que cada pétalo tiene entre 6 y 8 contornos anidados."""
    assert 6 <= CONTORNOS_PETALO <= 8
    paths = construir_trayectorias()
    for grupo in ("anillo_1", "anillo_2", "anillo_3"):
        trazos = [t for t in paths if t.grupo == grupo]
        for p in range(ORDEN_SIMETRIA):
            contornos = trazos[p * CONTORNOS_PETALO:(p + 1) * CONTORNOS_PETALO]
            assert len(contornos) == CONTORNOS_PETALO
            areas_caja = [
                float((c.puntos[:, 0].max() - c.puntos[:, 0].min())**2
                      + (c.puntos[:, 1].max() - c.puntos[:, 1].min())**2)
                for c in contornos
            ]
            assert all(a < b for a, b in zip(areas_caja, areas_caja[1:]))


def test_4_capa_exterior_puntos_y_paleta():
    """Comprueba al menos 6 círculos/arcos azul/cian y paleta sin verde/amarillo."""
    paths = construir_trayectorias()
    exterior = [t for t in paths if t.grupo == "exterior"]
    assert len(exterior) >= 6
    assert all(t.color in (PALETA["azul"], PALETA["cian"]) for t in exterior)
    puntos = [t for t in paths if t.grupo == "puntos"]
    assert 10 <= len(puntos) == PUNTOS_ESTRELLA <= 15
    assert all(t.color in (PALETA["nucleo"], PALETA["lavanda"]) for t in puntos)
    prohibidos = {"#00FF00", "#FFFF00", "#008000", "#FFD700"}
    assert not prohibidos.intersection({c.upper() for c in PALETA.values()})


def test_5_dibujo_progresivo_y_rotacion():
    """Verifica orden de trayectorias, límites de escena y pulsación cromática."""
    paths = construir_trayectorias()
    orden_grupos = []
    for t in paths:
        if not orden_grupos or orden_grupos[-1] != t.grupo:
            orden_grupos.append(t.grupo)
    assert orden_grupos == [
        "nucleo", "anillo_1", "anillo_2", "anillo_3", "exterior", "puntos",
    ]
    assert CODE_START == 20 * FPS
    assert CONTRAST_START == 24 * FPS
    assert VERDICT_START == 36 * FPS
    assert CARD_START == 42 * FPS
    cur_ini, prog_ini, vis_ini = estado_progresivo(paths, 0.0)
    assert (cur_ini, prog_ini, len(vis_ini)) == (0, 0.0, 0)
    cur_fin, prog_fin, vis_fin = estado_progresivo(paths, 1.0)
    assert cur_fin == len(paths) and prog_fin == 1.0 and len(vis_fin) == len(paths)
    _, a_azul_dom, _ = estilo_grupo("exterior", PALETA["cian"], 3.0)
    _, a_rojo_dom_ext, _ = estilo_grupo("exterior", PALETA["cian"], 9.0)
    assert a_azul_dom > a_rojo_dom_ext


def test_6_video_formato_y_audio_real():
    """Comprueba con FFprobe la entrega v1.1.0: 45,0 s, 1080×1920, 30 fps y audio."""
    assert VIDEO == RAIZ / "entrega" / "flor-mandala-neon-9x16-v110.mp4"
    assert VIDEO.is_file()
    info = json.loads(subprocess.check_output([
        "ffprobe", "-v", "error", "-show_format", "-show_streams",
        "-of", "json", str(VIDEO),
    ]))
    assert float(info["format"]["duration"]) == pytest.approx(DURACION, abs=0.05)
    video, audio = info["streams"]
    assert (video["width"], video["height"]) == (ANCHO, ALTO)
    assert video["avg_frame_rate"] == f"{FPS}/1"
    assert int(video["nb_frames"]) == TOTAL_FRAMES
    assert video["codec_name"] == "h264"
    assert audio["codec_name"] == "aac"
    assert float(audio["duration"]) == pytest.approx(DURACION, abs=0.05)
    pcm = subprocess.check_output([
        "ffmpeg", "-v", "error", "-i", str(VIDEO), "-vn",
        "-f", "s16le", "-ac", "2", "-ar", "48000", "pipe:1",
    ])
    muestras = np.frombuffer(pcm, dtype=np.int16).astype(np.float64) / 32768.0
    rms = float(np.sqrt(np.mean(muestras**2)))
    assert rms > 0.015


def test_7_logo_v2_pastilla_bajo_cabecera_y_zona_segura():
    """Verifica logo v2, pastilla «Simulado con Python» bajo cabecera y pie limpio."""
    base_rgb = plantilla_base().convert("RGB")
    caja_logo = (52, 46, 120, 114)
    caja_pastilla = (52, 130, 368, 182)
    ref_logo = np.asarray(base_rgb.crop(caja_logo))
    ref_pastilla = np.asarray(base_rgb.crop(caja_pastilla))
    assert ref_pastilla.max() > 150
    for t in (0.2, 5.0, 15.0, 22.0, 29.0, 39.0):
        cuadro = extraer_cuadro_mp4(t)
        parche_logo = np.asarray(cuadro.crop(caja_logo))
        parche_pastilla = np.asarray(cuadro.crop(caja_pastilla))
        assert correlacion_normalizada(parche_logo, ref_logo) > 0.96, t
        assert correlacion_normalizada(parche_pastilla, ref_pastilla) > 0.96, t
        mae_past = float(np.mean(np.abs(parche_pastilla.astype(float) - ref_pastilla.astype(float))))
        assert mae_past < 8.0, t
        pie = np.asarray(cuadro.crop((0, 1680, ANCHO, ALTO)))
        assert np.max(pie) <= 4, t


def test_8_esqueleto_maestro_gancho_codigo_fijo_y_tarjeta_vino():
    """Verifica t=0 en movimiento, código fijo solo en 20–24 s y tarjeta vino 42–45 s."""
    f0 = frame(0)
    f1 = frame(1)
    assert f0.tobytes() != f1.tobytes()
    zona_centro = np.array(f0.crop((300, 680, 880, 1140)))
    assert np.any(zona_centro > 40)

    # Fragmento real de 1–6 líneas presente solo en 20–24 s.
    assert 1 <= len(CODE_LINES) <= 6
    for num_linea, texto in CODE_LINES:
        assert SOURCE[num_linea - 1] == texto
    assert "ORDEN_SIMETRIA = 8" in CODE_SNIPPET
    assert "RADIOS_ANILLOS = (1.00, 1.60, 2.30)" in CODE_SNIPPET
    assert "CONTORNOS_PETALO = 7" in CODE_SNIPPET

    caja_cod = (44, 1020, 1036, 1086)
    ref_cod = np.asarray(_overlay_codigo().convert("RGB").crop(caja_cod))
    for t in (20.5, 22.0, 23.5):
        parche = np.asarray(extraer_cuadro_mp4(t).crop(caja_cod))
        mae = float(np.mean(np.abs(parche.astype(float) - ref_cod.astype(float))))
        assert correlacion_normalizada(parche, ref_cod) > 0.97 and mae < 6.0, t
    for t in (1.0, 6.0, 15.0, 25.0, 39.0):
        parche = np.asarray(extraer_cuadro_mp4(t).crop(caja_cod))
        mae = float(np.mean(np.abs(parche.astype(float) - ref_cod.astype(float))))
        assert mae > 18.0, (t, mae)

    # Tarjeta final vino #80001E a pantalla completa solo en los últimos 3 s (42–45 s).
    tarjeta_ref = subscription()
    assert tarjeta_ref.getpixel((0, 0)) == WINE_RGB
    assert tarjeta_ref.getpixel((ANCHO - 1, ALTO - 1)) == WINE_RGB
    ref_arr = np.asarray(tarjeta_ref)
    for t in (42.2, 43.5, 44.7):
        cuadro = extraer_cuadro_mp4(t)
        arr = np.asarray(cuadro)
        mae = float(np.mean(np.abs(arr.astype(float) - ref_arr.astype(float))))
        assert correlacion_normalizada(arr, ref_arr) > 0.98 and mae < 5.0, (t, mae)
    for t in (1.0, 6.0, 15.0, 22.0, 30.0, 39.0, 41.5):
        cuadro = extraer_cuadro_mp4(t)
        assert cuadro.getpixel((0, ALTO - 1))[0] <= 4, t
        arr = np.asarray(cuadro)
        mae = float(np.mean(np.abs(arr.astype(float) - ref_arr.astype(float))))
        assert mae > 40.0, (t, mae)


def test_9_sin_leyenda_credito_ni_etiquetas_prohibidas():
    """Comprueba ausencia de leyenda al autor original y ausencia de #cfd."""
    for archivo in ("README.md", "texto-publicacion.md", "render.py"):
        contenido = (RAIZ / archivo).read_text(encoding="utf-8").lower()
        assert "codewithayansh" not in contenido, archivo
        assert "#cfd" not in contenido, archivo
