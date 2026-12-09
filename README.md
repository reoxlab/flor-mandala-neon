# Flor mandala neón

Simulación geométrica y animación neón en Python con **Matplotlib** (`FigureCanvasAgg` y `LineCollection` multipasada) y composición vertical **Reox Lab** (`1080×1920`, `30 fps`, `45,0 s`, v1.1.0).

## Geometría y parámetros medidos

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
- **Estructura del vídeo (`45,0 s`, esqueleto maestro v1.1.0)**:
  - `0–3 s` (**Gancho**): mandala ya dibujándose desde el fotograma 0 (núcleo blanco + anillo 1) con la pregunta «¿199 trazos dibujan una flor?».
  - `3–10 s` (**Referencia**): señalamiento del núcleo blanco y el anillo 1 (orden 8, $\Delta\theta = 45^\circ$).
  - `10–20 s` (**Cambio**): avance progresivo de los anillos 2 (rosa/rojo) y 3 (violeta/magenta) con contador de trayectorias en vivo.
  - `20–24 s` (**Núcleo técnico**): fragmento fijo de 4 líneas reales de [`mandala.py`](mandala.py) sobre la simulación en marcha.
  - `24–36 s` (**Contraste**): red exterior de 16 círculos y arcos (cian/azul) y 12 puntos brillantes frente a los pétalos interiores a la misma escala, más pulsación cromática.
  - `36–42 s` (**Veredicto**): respuesta con las cifras medidas (`199` trayectorias, `3` anillos de `8` pétalos, `168` contornos, `16` círculos exteriores, residuo $C_8 = 4{,}24 \times 10^{-15}$).
  - `42–45 s` (**Tarjeta final**): pantalla completa en vino `#80001E` con onda v6 dorada, «¡Suscríbete!», «Ciencia y tecnología sin humo» y `@reoxlab`.

## Render y pruebas

Requiere Python 3, FFmpeg/FFprobe con soporte H.264 y AAC, Montserrat Variable (`~/.fonts/Montserrat-Variable.ttf`) y fuentes DejaVu (`fonts-dejavu-core`).

```bash
python3 -m pip install -r requirements.txt
python3 render.py
python3 -m pytest tests/test_mandala.py -v
```

El vídeo final se guarda en `entrega/flor-mandala-neon-9x16-v110.mp4`.

## Música

La pista estéreo de `45,0 s` a `48 kHz` se sintetiza en `render.py` con osciladores sinusoidales armónicos y envolventes modales en Re menor/Do mayor, sin muestras externas. Se dedica al dominio público mediante [CC0 1.0](https://creativecommons.org/publicdomain/zero/1.0/).
