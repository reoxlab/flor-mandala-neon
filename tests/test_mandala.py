"""Pruebas de geometría, dibujo progresivo y verificación visual del vídeo."""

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
    DURACION,
    FPS,
    RAIZ,
    T_DIBUJO,
    T_FINAL,
    VIDEO,
    construir_tarjeta_final,
    plantilla_base,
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
    """Verifica el orden de trayectorias, cierre antes de 42 s y pulsación."""
    paths = construir_trayectorias()
    orden_grupos = []
    for t in paths:
        if not orden_grupos or orden_grupos[-1] != t.grupo:
            orden_grupos.append(t.grupo)
    assert orden_grupos == [
        "nucleo", "anillo_1", "anillo_2", "anillo_3", "exterior", "puntos",
    ]
    assert T_DIBUJO < T_FINAL
    cur_ini, prog_ini, vis_ini = estado_progresivo(paths, 0.0)
    assert (cur_ini, prog_ini, len(vis_ini)) == (0, 0.0, 0)
    cur_fin, prog_fin, vis_fin = estado_progresivo(paths, 1.0)
    assert cur_fin == len(paths) and prog_fin == 1.0 and len(vis_fin) == len(paths)
    _, a_azul_dom, _ = estilo_grupo("exterior", PALETA["cian"], 3.0)
    _, a_rojo_dom_ext, _ = estilo_grupo("exterior", PALETA["cian"], 9.0)
    assert a_azul_dom > a_rojo_dom_ext


def test_6_video_formato_y_audio_real():
    """Comprueba con FFprobe duración, tamaño, fps y amplitud real de audio."""
    assert VIDEO.is_file()
    info = json.loads(subprocess.check_output([
        "ffprobe", "-v", "error", "-show_format", "-show_streams",
        "-of", "json", str(VIDEO),
    ]))
    assert float(info["format"]["duration"]) == pytest.approx(DURACION, abs=0.05)
    video, audio = info["streams"]
    assert (video["width"], video["height"]) == (ANCHO, ALTO)
    assert video["avg_frame_rate"] == f"{FPS}/1"
    assert int(video["nb_frames"]) == DURACION * FPS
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


def test_7_logo_v2_y_simulado_en_fotogramas():
    """Verifica por imagen en el MP4 el logo v2 y «Simulado con Python»."""
    base = plantilla_base().convert("RGB")
    caja_logo = (332, 103, 414, 185)
    caja_pie = (330, 1785, 750, 1845)
    ref_logo = np.asarray(base.crop(caja_logo))
    ref_pie = np.asarray(base.crop(caja_pie))
    assert ref_pie.max() > 150
    for t in (1.0, 6.0, 13.0, 21.0, 29.0, 37.0, 43.5):
        cuadro = extraer_cuadro_mp4(t)
        parche_logo = np.asarray(cuadro.crop(caja_logo))
        parche_pie = np.asarray(cuadro.crop(caja_pie))
        assert correlacion_normalizada(parche_logo, ref_logo) > 0.97, t
        assert correlacion_normalizada(parche_pie, ref_pie) > 0.96, t
        mae_pie = float(np.mean(np.abs(parche_pie.astype(float) - ref_pie.astype(float))))
        assert mae_pie < 6.0, t


def test_8_tarjeta_suscripcion_solo_ultimos_3_segundos():
    """Verifica por imagen que la tarjeta de suscripción solo sale en 42–45 s."""
    base = plantilla_base()
    tarjeta_ref = construir_tarjeta_final(base, medir_geometria())
    zona_suscripcion = (150, 1120, 930, 1660)
    ref = np.asarray(tarjeta_ref.crop(zona_suscripcion))
    for t in (1.0, 6.0, 15.0, 27.0, 35.0, 41.5):
        cuadro = extraer_cuadro_mp4(t)
        parche = np.asarray(cuadro.crop(zona_suscripcion))
        corr = correlacion_normalizada(parche, ref)
        mae = float(np.mean(np.abs(parche.astype(float) - ref.astype(float))))
        assert corr < 0.70 and mae > 18.0, (t, corr, mae)
    for t in (42.2, 43.5, 44.8):
        cuadro = extraer_cuadro_mp4(t)
        parche = np.asarray(cuadro.crop(zona_suscripcion))
        corr = correlacion_normalizada(parche, ref)
        mae = float(np.mean(np.abs(parche.astype(float) - ref.astype(float))))
        assert corr > 0.98 and mae < 5.0, (t, corr, mae)
