# Flor mandala neón

Simulación geométrica y animación neón en Python con **Matplotlib** (`FigureCanvasAgg` y `LineCollection` multipasada) y composición vertical **Reox Lab** (`1080×1920`, `30 fps`, `45,0 s`).

## Geometría y parámetros finales

- **Motor de renderizado del mandala**: Matplotlib (backend `Agg`, trazado neón en 5 pasadas de anchura decreciente y alfa creciente).
- **Simetría de orden 8 ($C_8$)**: 8 pétalos por anillo separados por $45^\circ$ ($\pi/4\text{ rad}$), con residuo máximo medido de $4{,}24 \times 10^{-15}$ bajo rotación de $45^\circ$.
- **Tres anillos concéntricos de vesicas apuntadas**:
  - Anillo 1 (rojo `#FF1744` / rosa `#FF4081`): $r_1 = 1{,}00$, base $0{,}14$, semiancho $0{,}23$, desfase $0^\circ$.
  - Anillo 2 (rosa `#FF4081` / rojo `#FF1744`): $r_2 = 1{,}60 = 1{,}6 \cdot r_1$, base $0{,}42$, semiancho $0{,}35$, desfase $22{,}5^\circ$.
  - Anillo 3 (violeta `#8A2BE2` / magenta `#FF00FF`): $r_3 = 2{,}30 = 2{,}3 \cdot r_1$, base $0{,}76$, semiancho $0{,}46$, desfase $0^\circ$.
- **Contornos anidados por pétalo**: `7` copias escaladas (`0,28` a `1,00`) alrededor del centro radial de cada pétalo (`168` contornos de pétalo en total).
- **Capa exterior tipo flor de la vida**: `16` trazos (`8` círculos cian `#00FFFF` centrados en radio `1,75` + `8` arcos azules `#00AAFF` centrados en radio `2,02`, todos de radio `1,18`).
- **Núcleo central y puntos brillantes**: núcleo blanco `#FFFFFF` con halo multicapa y `12` puntos deterministas blanco/lavanda (`#FFFFFF` / `#E6D6FF`) generados con semilla fija `2026`.
- **Paleta**: fondo negro `#000000`, blanco `#FFFFFF`, rojo `#FF1744`, rosa `#FF4081`, magenta `#FF00FF`, violeta `#8A2BE2`, azul `#00AAFF`, cian `#00FFFF` y lavanda `#E6D6FF` (sin verde ni amarillo).
- **Fases del vídeo (`45,0 s`)**:
  - `0–12 s`: panel de código completo de [`mandala.py`](mandala.py) con desplazamiento vertical y resaltado sintáctico.
  - `12–24 s`: dibujo progresivo por trayectorias (`199` trayectorias en orden: núcleo → anillo 1 → anillo 2 → anillo 3 → red exterior → puntos).
  - `24–42 s`: mandala completo con pulsación de brillo y rotación del color dominante (azul/violeta → rojo/rosa → resonancia conjunta).
  - `42–45 s`: tarjeta de resultados medidos y tarjeta de suscripción Reox Lab.

## Render y pruebas

Requiere Python 3, FFmpeg/FFprobe con soporte H.264 y AAC y fuentes DejaVu (`fonts-dejavu-core`).

```bash
python3 -m pip install -r requirements.txt
python3 render.py
python3 -m pytest tests/test_mandala.py -v
graphify extract . --code-only
graphify cluster-only . --no-label
```

El vídeo final se guarda en `video/flor-mandala-neon-9x16-v100.mp4`.

## Música

La pista estéreo de `45,0 s` a `48 kHz` se sintetiza en `render.py` con osciladores sinusoidales armónicos y envolventes modales en Re menor/Do mayor, sin muestras externas. Se dedica al dominio público mediante [CC0 1.0](https://creativecommons.org/publicdomain/zero/1.0/).

## Origen

Proyecto inspirado en Codewithayansh («Flower Animation»); los parámetros geométricos de esta implementación son propios y medidos en Python, ya que el original no publica su código completo. [Reel original](https://www.facebook.com/reel/2553562695123636)
