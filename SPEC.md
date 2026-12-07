# SPEC — flor-mandala-neon v1.0.0 (Reox Lab)

## Objetivo
CONSTRUIR (no verificar) un vídeo Reox Lab de 45,0 s que replique en **Python** el
reel de Codewithayansh «Flower Animation» (Facebook reel 2553562695123636,
publicado 1 dic 2026 20:31 CST, 899 reacciones, 6 comentarios, 41 compartidos;
pie «Flower Animation 📌 #codinglife #WebDesign #animation #shorts #viralpost»).
El original es JavaScript con canvas 2D y su propio código se titula
«Neon Butterfly». Nuestra versión es Python real, con la misma flor y el mismo
dibujo progresivo por trayectorias, pero con marca Reox Lab, números medidos y
música propia. La publicación la hace el agente principal, no este trabajo.

## Lo que muestra el original (verificado por navegador el 7 dic 2026)
- 12 s, vertical, pantalla dividida: animación arriba (~45 % del alto) sobre
  lienzo negro; editor VS Code abajo con el código (líneas 1–33 visibles,
  estáticas, HTML/CSS/JS con `<canvas id="canvas">`, `let paths = [],
  current = 0, progress = 0` y paleta que empieza
  `["#00fff", "#00aaff", "#8a2be2", "#ff00ff", "#ff4081", ...]`).
- Mandala neón de simetría de orden 8, todo líneas luminosas con brillo (glow)
  sobre negro. Sin tallo, sin hojas, sin paisaje.
- Secuencia: 0:00 solo un orbe blanco brillante con halo en el centro;
  0:01 flor roja pequeña de 8 pétalos apuntados en contorno; 0:02 tres anillos
  concéntricos de 8 pétalos (interior rojo, medio rosa/rojo, exterior
  morado/magenta); 0:03 mandala grande y completo con grandes círculos y arcos
  azules y cian que se solapan y pequeños puntos brillantes; 0:03–0:12 la flor
  se completa y pulsa, y el color dominante rota (a 0:06 dominan azul y
  morado; a 0:09 rojo y rosa; a 0:12 todos a la vez). Las líneas aparecen y
  crecen por sí solas, sin cursor de dibujo. Termina brusco a 0:12 y entra en
  bucle.
- Cada pétalo está formado por 6–8 contornos anidados (líneas concéntricas
  iguales, cada vez más grandes). Capa exterior: grandes círculos y arcos
  finos en azul y cian que se solapan entre sí y con los pétalos (red tipo
  «flor de la vida»); sobre ellos 10–15 puntos pequeños brillantes
  blanco/lavanda, como estrellas. Colores: blanco en el centro; rojo, rosa,
  magenta y morado en los pétalos; azul y cian en los círculos. Sin verde,
  sin amarillo.
- Sin música identificable, sin voz, sin títulos, fórmulas ni contadores.

## Qué debe construir este trabajo
Repo `fpena/flor-mandala-neon` en Magi, rama `dev`. Python (matplotlib o
pygame; elegir una y documentarla). Todo el código con funciones comentadas
en español (qué hace, parámetros, qué devuelve y lo no obvio). Graphify en
`graphify-out/` (se ignora en git).

### Geometría (verificable por tests)
- Simetría de orden 8: 8 pétalos por anillo, a 45° entre sí.
- Tres anillos concéntricos de pétalos apuntados (forma de vesica/óvalo
  apuntado), con radios crecientes documentados (p. ej. r1, r2 ≈ 1,6·r1,
  r3 ≈ 2,3·r1; fijar valores finales y documentarlos).
- Cada pétalo dibujado con 6–8 contornos anidados (copias escaladas del mismo
  contorno), para dar grosor y efecto de capas.
- Capa exterior de círculos y arcos en azul y cian, centrados en un anillo
  (red tipo flor de la vida) que se solapan entre sí y con los pétalos.
- 10–15 puntos brillantes blanco/lavanda en posiciones deterministas
  (semilla fija, documentada).
- Núcleo central blanco brillante con halo (glow por trazos superpuestos
  con alfa decreciente).
- Paleta (la del original, documentada): cian #00FFFF, azul #00AAFF,
  violeta #8A2BE2, magenta #FF00FF, rosa #FF4081, rojo para el anillo
  interior, blanco #FFFFFF para el núcleo. Fondo negro #000000.
- Efecto neón (glow): cada línea se traza en varias pasadas con anchura
  decreciente y alfa creciente, o equivalente documentado.
- Dibujo progresivo por trayectorias, como el original (`paths`, `current`,
  `progress`): el núcleo aparece primero, luego anillo 1, anillo 2, anillo 3,
  círculos exteriores y puntos, en ese orden; después la flor completa pulsa
  (oscilación suave de brillo) y el color dominante rota entre azul/morado y
  rojo/rosa, como en el original.

### Vídeo (45,0 s, 1080×1920, 30 fps)
- 0–12 s: panel de código con desplazamiento por TODO el archivo fuente real
  (el programa Python completo, no solo unas líneas), con sintaxis legible.
- 12–42 s: la animación del mandala a pantalla casi completa (la flor llena
  el cuadro 9:16, paneles grandes, poco aire vacío), con el dibujo progresivo
  y la pulsación con rotación de color; título y subtítulo en pantalla;
  fórmulas o notas cortas en pantalla (p. ej. simetría de orden 8 y la idea
  de trayectorias progresivas).
- 42–45 s: tarjeta de resultado con los números medidos (anillos, pétalos
  por anillo, contornos por pétalo, círculos exteriores, puntos) y tarjeta de
  suscripción.
- Marca fija: logo v2 de circuito dorado visible en la pastilla superior
  todo el tiempo (`assets/logo-v2.png`), título «Flor mandala neón» y
  subtítulo «8 pétalos por anillo · dibujo progresivo por trayectorias»,
  «Simulado con Python» abajo en todos los fotogramas, tarjeta de
  suscripción solo al final («Ciencia y tecnología sin humo» + @reoxlab).
- Todo en español y sistema métrico. Música sintetizada propia, dedicada al
  dominio público (CC0 1.0), documentada (sin música con licencia ajena).
- Audio OBLIGATORIO (el vídeo no puede ser mudo).

### Tests exigidos (pytest, todos en verde)
1. La geometría tiene simetría de orden 8 (rotar 45° deja la flor igual
   dentro de tolerancia).
2. Hay 3 anillos de 8 pétalos cada uno, con radios crecientes.
3. Cada pétalo tiene entre 6 y 8 contornos anidados.
4. La capa exterior tiene al menos 6 círculos/arcos azules o cian.
5. El dibujo progresivo completa todas las trayectorias antes del final de
   la fase de animación.
6. El vídeo existe, dura 45,0 s, es 1080×1920, 30 fps y tiene audio real.
7. «Simulado con Python» y el logo v2 están presentes en los fotogramas
   (verificar por imagen, no por texto del código).
8. La tarjeta de suscripción aparece solo en los últimos 3 s.

### Entrega
- Commit en `dev` + push a `origin/dev`.
- Vídeo en `video/flor-mandala-neon-9x16-v100.mp4`.
- Informe con: HEAD, tests (n/n), md5 del vídeo, parámetros finales
  (radios de los anillos, contornos por pétalo, número de círculos y de
  puntos, paleta usada, duración de cada fase) y los números medidos de la
  tarjeta final.
- No afirmar que los parámetros son los del reel original: el original no
  publica su código completo. Decir «inspirado en Codewithayansh» en el
  README y en el texto de publicación, con el enlace al reel.
