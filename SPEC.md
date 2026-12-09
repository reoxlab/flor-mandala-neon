# SPEC — flor-mandala-neon v1.1.0 (RE-RENDER, esqueleto maestro)

## Contexto

Re-render de `flor-mandala-neon` v1.0.0 a v1.1.0. La v1.0.0 NO
cumple el esqueleto maestro (guía de marca §2.3). La regla del
2026-12-07 (decisión de Francisco con Codex y agy de acuerdo)
RETIRA el panel de código al inicio — ningún vídeo abre con
código. Los números medidos NO cambian. El texto de publicación
se conserva tal cual (sin #cfd: no es vídeo de fluidos; sin
leyenda de crédito al autor original — el texto vigente ya no
la lleva, correcto).
**Publica vie 29 ene 2027 19:00 CST.**

Repo: `/home/rixuko/flor-mandala-neon` (rama `dev`, remoto
`origin` Gitea `fpena/flor-mandala-neon`). Entorno Skynet: venv
`/home/rixuko/venvs/reoxlab-render`. Logo v2:
`/home/rixuko/logo-v2.png` (verificado en Skynet en re-renders
anteriores, 739 078 bytes; la ruta
`logotipo-horizontal-v2-blanco.png` de la SPEC de cnn-gato NO
existe en Skynet).

## Triaje de la v1.0.0 (fotogramas leídos 2026-12-09 00:35 CST)

Vídeo vigente `flor-mandala-neon-9x16-v100.mp4`: 1080×1920,
30 fps, h264 + AAC, 45,000000 s, md5
8a0dd69cde6824b4d248653ef44ea07f. Audio real (media −24,2 dB,
máx −12,5 dB). No conformidades:

1. **t=0 — tarjeta de título estática** («Flor mandala neón» +
   subtítulo) + **panel de código `mandala.py` completo
   (418 líneas) 0–12 s**. El esqueleto maestro exige gancho con
   el fenómeno YA en movimiento + pregunta, cero código al
   inicio.
2. **«Simulado con Python» en la barra inferior** (y ≈ 1870,
   zona del pie, bajo la UI de las apps) en los 4 fotogramas:
   debe ir en pastilla bajo la cabecera (y ≈ 130–200), nunca en
   el pie.
3. **Sin fragmento de código a 20–24 s**: a t=22 solo se ve el
   dibujo progresivo en vivo («Trayectoria 166/199 · Anillo 3
   (violeta/magenta)»), sin núcleo técnico.
4. **Sin veredicto a 36–42 s**: a t=39 solo «Mandala completo ·
   todos los colores en resonancia», sin cifras y sin responder
   ninguna pregunta inicial (no hay pregunta inicial).
5. **Tarjeta final incorrecta**: a t=43,5 NO hay fondo vino —
   dos cajas oscuras redondeadas sobre negro («Resultados
   medidos» + suscripción con onda v6), «Suscríbete» sin ¡! y
   `@reoxlab` en blanco/gris, no dorado. Debe ser pantalla
   completa vino `#80001E`, 42–45 s, diseño único.
6. **La simulación no llena el cuadro 9:16**: el mandala ocupa
   solo la franja central (~1/3 del alto a t=22, ~1/2 a t=39)
   con grandes bandas negras arriba y abajo (título + subtítulo
   + fórmulas ocupan los ~500 px superiores). En la v1.1.0 la
   geometría va más grande en pantalla (regla 2026-12-05/06).
7. **Música sin verificar**: el texto no la menciona y la SPEC
   v1.0.0 solo dice «música sintetizada propia, dedicada al
   dominio público (CC0 1.0), documentada».
   **Verificar en el repo (README/assets/código) qué pista es:
   si es «Heroic Age» u otra con licencia, sustituirla por
   música propia CC0 sintetizada** (replicar `soundtrack()` de
   `pong-ia/render.py`: variante ambiente armónico suave) y
   corregir el pie en el cron y en el texto.
8. **Leyenda de crédito**: la SPEC v1.0.0 ordenaba «Decir
   «inspirado en Codewithayansh» en el README y en el texto de
   publicación». El texto vigente NO la lleva (correcto) y los
   fotogramas tampoco. **La v1.1.0 RETIRA esa instrucción: ni
   README ni texto ni vídeo llevan leyenda de crédito al autor
   original** (regla 2026-12-07 14:48); la fuente queda solo en
   SPEC/README internos.

Conforme y se conserva: **logo v2 circuito dorado (gráfico) en
la cabecera en los 4 fotogramas** (píldora con la «R» + REOX
LAB); números en vivo correctos (trayectoria 166/199, anillo 3,
simetría C₈, r₁ = 1,00 · r₂ = 1,60 · r₃ = 2,30); tarjeta de
resultados con los números medidos correctos; paleta neón
correcta (rojo/rosa/magenta/violeta en pétalos, cian/azul en la
red exterior, núcleo blanco); sin #cfd; coma decimal en
pantalla.

## Entrega

- Vídeo: `entrega/flor-mandala-neon-9x16-v110.mp4`, **45,0 s
  exactos**, 1080×1920, 30 fps, h264, **con pista de audio real**
  (música propia CC0 sintetizada si la actual es con licencia;
  sin voz genérica, sin narración).
- Español en pantalla, **una cifra por plano**.
- Sin leyenda de crédito al autor original en el vídeo, ni en
  el README, ni en el texto de publicación.
- Toda función nueva o tocada lleva comentario/docstring en
  español.
- Tests en verde (pytest del proyecto; los 8 de v1.0.0 se
  actualizan: el panel de código ya NO está activo en t < 12 s;
  el fragmento fijo vive en 20–24 s; la tarjeta final es vino a
  pantalla completa solo en los últimos 3 s; «Simulado con
  Python» en pastilla bajo cabecera, no en el pie).
- Commit en `dev` + push a `origin/dev`. Informe con HEAD,
  tests, md5 del vídeo y números medidos.

## Esqueleto maestro (45 s, guía §2.3)

Capas fijas: logo v2 (gráfico, no solo texto) en cabecera desde
el fotograma 0 junto a `REOX LAB`; pastilla «Simulado con
Python» bajo la cabecera (y ≈ 130–200, NUNCA en el pie);
simulación a cuadro completo 9:16, mandala GRANDE; música
propia CC0; zonas seguras libres.

1. **0–3 s — Gancho:** el mandala YA dibujándose en movimiento
   desde el fotograma 0 (núcleo + anillo 1 creciendo), con la
   pregunta en grande encima (1 línea): «¿199 trazos dibujan
   una flor?». Cero código. Nada de tarjeta de título estática
   ni de panel de código.
2. **3–10 s — Referencia:** se señala el núcleo blanco y el
   anillo 1 (rojo/rosa); una cifra por plano (simetría de orden
   8, Δθ = 45°).
3. **10–20 s — Cambio:** el dibujo progresivo avanza anillo 2
   (rosa/rojo) y anillo 3 (violeta/magenta); contador de
   trayectorias en vivo.
4. **20–24 s — Núcleo técnico:** sobre la simulación, fragmento
   FIJO de 1–6 líneas clave del código real, letra grande, sin
   recortar. Líneas reales de `mandala.py`:
   `ORDEN_SIMETRIA = 8`, `RADIOS_ANILLOS = (1.00, 1.60, 2.30)`
   y `CONTORNOS_PETALO = 7`. El archivo completo queda en el
   repo y enlazado en la descripción.
5. **24–36 s — Contraste:** la red exterior (16 círculos y
   arcos en cian y azul) y los 12 puntos brillantes frente a
   los pétalos; misma escala, se señala dónde divergen.
6. **36–42 s — Veredicto:** se responde la pregunta inicial
   con los números medidos: 199 trayectorias; 3 anillos de 8
   pétalos (24 totales); 7 contornos por pétalo (168
   contornos); 16 círculos exteriores; simetría C₈ con residuo
   ≤ 4,2e-15.
7. **42–45 s — Tarjeta final (3 s, diseño único):** fondo vino
   `#80001E` a pantalla completa, «¡Suscríbete!» en dorado,
   lema «Ciencia y tecnología sin humo» en blanco, `@reoxlab`
   en dorado. Solo al final; la simulación NO sigue detrás.

## Números (NO cambian; medidos en v1.0.0)

- Simetría de orden 8 (C₈): 8 pétalos por anillo, Δθ = 45°,
  θ_k = k·45° (k = 0…7).
- **3 anillos concéntricos** de 8 pétalos con
  r₁ = 1,00 · r₂ = 1,60 · r₃ = 2,30.
- **7 contornos de vesica anidados por pétalo** (168
  contornos en total); escalas de contorno
  (0,28 · 0,40 · 0,52 · 0,64 · 0,76 · 0,88 · 1,00).
- **16 círculos y arcos exteriores** (8 cian + 8 azul), red
  tipo flor de la vida.
- **12 puntos brillantes** blanco/lavanda, semilla 2026.
- **199 trayectorias** de dibujo progresivo, en orden: núcleo
  → anillo 1 → anillo 2 → anillo 3 → red exterior → puntos;
  después pulsación cromática.
- Simetría C₈ con residuo ≤ 4,2e-15.
- Herramienta: Python + Matplotlib.

## Qué quitar respecto a v1.0.0

- La tarjeta de título estática del inicio.
- El panel de código completo de 12 s al inicio.
- «Simulado con Python» en el pie (ahora en la pastilla bajo
  la cabecera).
- La tarjeta final en cajas oscuras sobre negro (ahora vino a
  pantalla completa, 3 s, con «¡Suscríbete!» y `@reoxlab` en
  dorado).
- La música con licencia, si la actual lo es (ver punto 7 del
  triaje): pasa a música propia CC0 sintetizada.
- La instrucción de leyenda de crédito «inspirado en
  Codewithayansh» del README/texto (regla 2026-12-07 14:48).

## Render

Reutilizar `mandala.py` y el render existente adaptando
duraciones y escenas al esqueleto de arriba (el modelo y los
números no cambian). Añadir/actualizar tests: duración 45,0 s;
1080×1920; 30 fps; pista de audio presente; primer fotograma
con simulación en movimiento (sin tarjeta estática ni código);
fragmento de código visible solo en 20–24 s; tarjeta final
vino solo en los últimos 3 s; pastilla «Simulado con Python»
bajo cabecera.

## Verificación antes de entregar

- `ffprobe`: 1080×1920, 30 fps, 45,0 s, pista de audio presente.
- Fotogramas leídos: t≈0 (gancho en movimiento), t≈22 (núcleo
  técnico), t≈39 (veredicto), t≈43,5 (tarjeta vino).
- `md5sum` del vídeo anotado en el informe.
- `git log --oneline -3` y `git status` limpio tras el push;
  HEAD = origin/dev.
- Crons (SOLO tras verificar): actualizar el cron de IG/Threads
  `publish-flor-mandala-neon-ig-threads` a v1.1.0. Los crons de
  FB/YT (`schedule-flor-mandala-neon-fb-yt-jan4`) y X
  (`schedule-flor-mandala-neon-x-jan4`) disparan vie 1 ene 19:00
  y programarán la v1.0.0: NO tocarlos sin indicación expresa
  del coordinador (avisarle si el re-render termina antes de
  que disparen).
