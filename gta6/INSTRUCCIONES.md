# Video diario: datos y secretos de GTA 6 (canal SLS-SANTOS17)

Short vertical (1080x1920, 40-60 s) con estética synthwave (atardecer, palmeras, ciudad), formato
"3 datos de GTA 6 que casi nadie sabe", narrado con voz y textos que aparecen sincronizados.

## Pasos de cada día

1. Dependencias: `pip install kokoro-onnx soundfile pillow numpy` (ffmpeg ya está). El modelo de voz se
   guarda en `../modelos/` y se descarga solo de GitHub si falta. Las fuentes están en `fuentes/`.
2. Lee `registro.md` para no repetir datos ni temas.
3. **Investiga con búsquedas web** (WebSearch) 3 datos REALES y comprobables de GTA 6: récords, ventas,
   mapa de Leonida y sus equivalentes reales, personajes (Lucia, Jason), easter eggs, detalles de jugabilidad,
   historia del desarrollo, noticias recientes de Rockstar/Take-Two. Usa fuentes fiables (Rockstar, Take-Two,
   IGN, GameSpot, Eurogamer, PC Gamer, Kotaku, The Verge, Forbes...). Si una cifra solo aparece en blogs
   o rumores, no la uses o di claramente "se rumorea". Nunca inventes datos.
4. Escribe `guiones/AAAA-MM-DD.json` (formato en la cabecera de `generar_gta.py`; usa el de 2026-12-06 como
   plantilla de estructura, no de contenido). Incluye la lista `fuentes` con las URLs usadas. El tercer dato debe ser el más sorprendente.
5. Genera: `python3 generar_gta.py guiones/AAAA-MM-DD.json` → `videos/AAAA-MM-DD.mp4` (~1 min).
   Si avisa de que una sección es demasiado alta, acorta textos.
6. Revisa unos fotogramas (ffmpeg `select` + `tile`).
7. Commit + push a `main`. Enlace directo:
   `https://raw.githubusercontent.com/lucca30112010/terror-infantil/main/gta6/videos/AAAA-MM-DD.mp4`
   (comprueba que da 200).
8. Sube con Windsor.ai: `execute_action`, connector `youtube`, **account `158043`** (canal SLS-SANTOS17),
   action `upload_video`, `made_for_kids`: **false**, `category_id`: "20" (Juegos), título/descr./etiquetas
   del guion. Si aún no son las 19:00 de Madrid: `privacy_status` "private" + `publish_at` hoy 19:00
   Europe/Madrid; si ya pasó: "public".
9. Añade la línea a `registro.md` y haz commit + push.

## Series (rota entre ellas; no repitas la misma serie más de 2 días seguidos)

| Serie | Idea | Elementos típicos |
|---|---|---|
| `datos` | "X datos de GTA 6 que casi nadie sabe" (2-3 datos) | insignia, titulo, numero, unidad, parrafo |
| `real` | "GTA 6 vs la vida real": lugares de Leonida y su equivalente real | titulo, fila, destacado |
| `mito` | "¿Mito o verdad?": 2-3 afirmaciones y su veredicto | titulo, parrafo, sello (rojo MITO / verde VERDAD / amarillo RUMOR para lo no confirmado) |
| `noticia` | La noticia de GTA 6 del día/semana (solo si hay una de fuente fiable) | destacado, titulo, parrafo |
| `record` | Récords y cifras de GTA 6 | numero, unidad, destacado |
| `historia` | Historia en primera persona, graciosa y con la que el jugador se identifique ("Estuve 3 días sin dormir por GTA 6..."), con un dato real dentro | frase (palabra clave entre *asteriscos*), opciones |

Pon `"serie"` en el guion y apúntala en el registro.

## Reglas

- **Gancho en el primer segundo:** el primer elemento es lo más impactante del video (una cifra, una
  afirmación increíble o una pregunta). Nunca empieces con "Hola" ni con el nombre de la serie.
- **Duración 30-45 s.** Pocas palabras en pantalla (Bebas en mayúsculas); el detalle va en `parrafo`.
- **Termina con una pregunta para comentar**, idealmente con `opciones` (dos opciones: "¿Lucia o Jason?",
  "¿Vice City o Los Santos?", "¿Mito o verdad?"). El aviso "SÍGUENOS" ya sale solo a mitad del video.
- **Título de YouTube llamativo** con la cifra o el dato más fuerte + emoji, sin mentir (máx. 100 caracteres).
- En `voz` escribe los números con letras y los nombres en inglés como suenan
  ("Vais Siti", "Místerbist", "GTA seis"). Voz por defecto: Dora rápida (`ef_dora`, velocidad 1.25, +1 semitono), elegida por el dueño; no pongas `voz` ni `velocidad` en el guion.
- No uses imágenes, logos, capturas ni música de Rockstar: solo los gráficos propios del generador.
- Descripción con las fuentes y hashtags `#gta6 #gtavi #gta #shorts`.

## Proteger la monetización (política de "contenido no auténtico" de YouTube)

- Cada video debe aportar información nueva e investigada ese día, con fuentes en la descripción.
- No repitas datos, ganchos ni preguntas de los últimos 30 días del registro.
- Rota las series (tabla de arriba) y la estructura dentro de cada serie.
- Nada de títulos con plantilla fija: cada título debe ser propio de su video.

## Casos especiales

- Si ya existen el guion y el video de hoy pero no están en `registro.md` (p. ej. no se pudieron subir),
  no crees otro: sube ese.
- Si Windsor responde que la cuota o capacidad diaria de YouTube está agotada (se reinicia a las 09:00 de
  Madrid), deja el video listo en el repo y programa un reintento con `send_later` 2 horas después.
  Si a las 18:30 sigue sin poder subirse, súbelo al día siguiente como público.
- Si Windsor dice que la cuenta `158043` no está disponible, usa `get_connectors` para ver el id actual
  de la misma cuenta (el id cambia si se vuelve a conectar) y actualiza este archivo.

- La serie `historia` es humor/sketch: que se note que es una historia, no la presentes como noticia real.
  Los datos que meta dentro sí deben ser reales y con fuente.

## Aprendido de las estadísticas

- Semana 21-27 dic 2026: `mito` («¿GTA 6 GRATIS en PC?», gancho de aviso) 1.137 visitas y 54 % visto;
  `real` (Leonida vs vida real) 913 visitas y solo 32 % visto. Prioriza `mito` y `record`
  (gancho con aviso o cifra fuerte); usa `real` como mucho una vez cada dos semanas y solo con un lugar
  muy sorprendente en el primer segundo.
