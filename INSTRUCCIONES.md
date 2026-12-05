# Video diario: historias de miedo para niños

Cada día se publica en YouTube un Short vertical (1080x1920, 45-75 s) con una historia de
miedo **suave y apta para niños**, narrada y con subtítulos animados.

## Pasos de cada día

1. Dependencias: `pip install kokoro-onnx soundfile pillow numpy` (ffmpeg ya está instalado).
   El modelo de voz se descarga solo de GitHub la primera vez (carpeta `modelos/`, ignorada por git).
2. Lee `registro.md` para no repetir historias, personajes ni escenarios recientes.
3. Escribe `historias/AAAA-MM-DD.json` (formato abajo).
4. Genera: `python3 generar.py historias/AAAA-MM-DD.json` → `videos/AAAA-MM-DD.mp4` (~1 min).
5. Revisa unos fotogramas (ffmpeg `select` + `tile`) para comprobar que se ve bien.
6. Aloja el video: haz commit de `videos/AAAA-MM-DD.mp4` y push a `main` (esta sesión no puede crear releases).
   Enlace directo: `https://raw.githubusercontent.com/lucca30112010/terror-infantil/main/videos/AAAA-MM-DD.mp4`
   Comprueba con `curl -sL -o /dev/null -w "%{http_code}"` que devuelve 200 antes de subir.
7. Sube a YouTube con el conector Windsor.ai (`execute_action`, connector `youtube`, account `157954`,
   action `upload_video`) con:
   - `video_url`: el enlace del paso 6
   - `title`: `titulo_youtube` (máx. 100 caracteres), `description`: `descripcion`, `tags`: `etiquetas`
   - `made_for_kids`: **true** (obligatorio: el contenido es para niños)
   - `category_id`: "24" (Entretenimiento)
   - Si aún no son las 19:00 hora de Madrid: `privacy_status` "private" + `publish_at` = hoy 19:00 Europe/Madrid
     (ISO 8601 con zona, p. ej. `2026-12-06T19:00:00+01:00`). Si ya pasó: `privacy_status` "public".
8. Añade una línea a `registro.md` (fecha, título, escenarios, id del video) y haz commit + push a `main`.

## Formato de la historia

```json
{
  "gancho": "La frase más intrigante de la historia, dicha en los primeros 2 segundos...",
  "titulo": "Título corto para la pantalla",
  "escenas": [
    {"fondo": "habitacion", "texto": "Una o dos frases cortas."},
    {"fondo": "habitacion", "susto": true, "texto": "La revelación que da el susto."}
  ],
  "cierre": "Frase final que enlaza con el gancho (bucle)...",
  "titulo_youtube": "Título llamativo 👀 Historia de miedo para niños",
  "descripcion": "Gancho de 1-2 frases.\n\n¡Nueva historia cada día a las 19:00!\n\n#historiasdemiedo #cuentosparaniños #shorts",
  "etiquetas": ["historias de miedo para niños", "cuentos de terror infantil", "terror infantil", "shorts"]
}
```

- **Gancho (0-2 s):** la imagen o frase más intrigante de la historia, no un saludo ni el título.
  Bien: "Cada mañana, el osito aparecía con las patas llenas de tierra...". Mal: "Hoy os cuento una historia".
- Después del gancho, el búho **Susurro** (presentador fijo del canal) dice su frase; el generador la elige
  sola (o pon `"presentacion"` con una frase nueva de Susurro, corta y en su estilo).
- **Duración 30-45 s:** 70-100 palabras en total, 4-6 escenas, frases cortas.
- Marca con `"susto": true` la escena de la revelación (una o dos por historia): suena un golpe y la cámara tiembla.
- **Cierre en bucle:** la última frase debe enlazar con el gancho para que, al repetirse el video, tenga sentido
  ("Y a la mañana siguiente... adivina qué pasó."). **No** termines con "suscríbete": el aviso ya sale a mitad.
- **Título de YouTube llamativo:** curiosidad + emoji, máx. 60-70 caracteres útiles, sin mentir sobre el contenido.
- Fondos: `bosque`, `casa`, `habitacion`, `escuela`, `desvan`, `parque`. Voz por defecto: Dora rápida (`ef_dora`, velocidad 1.25, +1 semitono), elegida por el dueño; no la cambies.
- Escribe los números con letras y evita palabras en inglés.

## Reglas de contenido (es para niños)

- Miedo suave: misterio, sombras, ruidos, objetos que se mueven, ojos en la oscuridad, casas viejas.
- **Nada** de sangre, heridas, muerte explícita, secuestros, monstruos que hacen daño, ni que un niño quede
  en peligro real. Nada que invite a imitar algo peligroso (salir solo de noche, abrir a extraños...).
- Protagonistas niños valientes y curiosos. Final con giro sorpresa: tierno, gracioso o un pequeño
  "¿y si...?" inquietante, nunca cruel.
- Historias originales; no copies personajes ni cuentos de otras marcas o autores.
- Como es "hecho para niños", los comentarios están desactivados: no pidas que comenten.

## Casos especiales

- Si ya existen el guion y el video de hoy pero no están en `registro.md` (p. ej. no se pudieron subir),
  no crees otro: sube ese.
- Si Windsor responde que la cuota o capacidad diaria de YouTube está agotada (se reinicia a las 09:00 de
  Madrid), deja el video listo en el repo y programa un reintento con `send_later` 2 horas después.
  Si a las 18:30 sigue sin poder subirse, súbelo al día siguiente como público.
- Si Windsor dice que la cuenta `157954` no está disponible, usa `get_connectors` para ver el id actual
  de la misma cuenta (el id cambia si se vuelve a conectar) y actualiza este archivo.

## Proteger la monetización (política de "contenido no auténtico" de YouTube)

YouTube no paga por contenido repetitivo o producido en masa. Para que cada video aporte algo original:
- Historia **nueva cada día**: protagonista, objeto/criatura, lugar y giro final distintos a los de los últimos
  14 días del registro. Alterna tipos de giro: tierno, gracioso, misterio sin resolver, "era otra cosa".
- No reutilices frases del gancho ni del cierre de días anteriores.
- Varía los fondos y el orden de escenas; no repitas la misma combinación dos días seguidos.
- Nada de títulos con plantilla fija: cada título debe ser propio de su historia.
