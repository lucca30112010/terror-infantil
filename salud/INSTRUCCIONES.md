# Video diario: salud mental en historias animadas (canal "Tu Mente, Explicada")

Short vertical (1080x1920, 30-45 s) con personajes caricaturescos: una situación cotidiana con la que
cualquiera se identifica, una narradora que explica la psicología que hay detrás (con un estudio real)
y un consejo práctico. Generador: `historia.py` (formato del guion en su cabecera). Plantilla de
estructura (no de contenido): `guiones/prueba-historia-critica.json`.

## Cuenta de YouTube

- Account de Windsor: **PENDIENTE** (el dueño tiene que crear el canal y conectarlo). Para encontrarla:
  `get_connectors` y busca una cuenta de `youtube` que NO sea `157954` (terror) ni `158043` (GTA).
  Si la encuentras, escribe aquí su id y úsala. Si no existe todavía, no subas nada: genera y guarda el
  video del día igualmente (se subirá cuando esté conectada) y termina.
- Primer video del canal: si `registro.md` está vacío, sube primero `videos/prueba-historia-critica.mp4`
  (guion `guiones/prueba-historia-critica.json`) en lugar de crear uno nuevo ese día.

## Pasos de cada día

1. Dependencias: `pip install kokoro-onnx soundfile pillow numpy` (ffmpeg ya está). El modelo de voz se
   guarda en `../modelos/`.
2. Lee `registro.md` para no repetir temas, situaciones ni ejercicios.
3. Elige un tema básico y diario pero profundo (ver lista) e **investiga con WebSearch** el estudio o
   concepto en fuentes fiables (artículos científicos, PubMed, APA, OMS, NHS, universidades). Nunca inventes
   cifras ni estudios.
4. Escribe `guiones/AAAA-MM-DD.json`: 2-4 escenas, 7-10 líneas, 80-110 palabras en total.
   - Línea 1 = gancho (narrador, con `tarjeta`): una pregunta o afirmación que duela de lo real que es.
   - Escena con la situación (personajes hablando o pensando, caras e `icono`).
   - Narrador explica el porqué (con `tarjeta` con el nombre del concepto).
   - Consejo práctico concreto que se pueda hacer hoy, y el personaje lo prueba y mejora.
   - Cierre: pregunta para comentar con `tarjeta` + `nota` "Contenido divulgativo. No sustituye la ayuda
     de un profesional."
   - Varía personajes (peinado, piel, ropa, nombres), fondos (habitacion, habitacion_noche, oficina, calle,
     parque, cocina) y edades/situaciones (estudiantes, trabajo, familia, amigos, pareja).
   - En `voz` escribe los números con letras.
5. Genera: `python3 historia.py guiones/AAAA-MM-DD.json` → `videos/AAAA-MM-DD.mp4`.
6. Revisa fotogramas (ffmpeg + hstack) y que bocadillos, iconos y tarjetas no se tapen.
7. Commit + push a `main`. Enlace:
   `https://raw.githubusercontent.com/lucca30112010/terror-infantil/main/salud/videos/AAAA-MM-DD.mp4`
   (comprueba que da 200).
8. Sube con Windsor.ai: `execute_action`, connector `youtube`, account del canal (arriba), action
   `upload_video`, `made_for_kids`: **false**, `category_id`: "27" (Educación), título/descr./etiquetas del
   guion. Antes de las 21:30 de Madrid: `privacy_status` "private" + `publish_at` hoy 21:30 Europe/Madrid;
   si ya pasó: "public".
9. Añade la línea a `registro.md`; commit + push.

## Temas (rota; no repitas en 30 días)

Sesgo de negatividad, rumiación, síndrome del impostor, procrastinación, comparación en redes, ansiedad
anticipatoria, autocrítica vs autocompasión, poner límites / decir que no, efecto foco ("todos me miran"),
soledad, sueño y estado de ánimo, respiración lenta, ejercicio y ánimo, gratitud, perfeccionismo,
catastrofizar, regla de los 2 minutos, efecto Zeigarnik, validación emocional, nombrar emociones
(etiquetado afectivo), burnout, hábitos, pantallas antes de dormir, pedir ayuda.

## Reglas de seguridad y de contenido (obligatorias)

- Divulgación, nunca diagnóstico ni terapia. La narradora no es "tu terapeuta": explica conceptos.
- Nada de métodos de autolesión ni detalles de suicidio; trastornos graves solo de forma general y
  remitiendo a profesionales.
- Descripción siempre con: fuentes, aviso divulgativo y "En España puedes llamar gratis al 024 (24 h).
  Si estás en otro país, busca la línea de ayuda de tu zona."
- Hashtags `#saludmental #psicologia #bienestar #shorts`. Título llamativo pero honesto (máx. 100).
- Voz: narradora `ef_dora` 0.97; personajes con voces y tonos distintos (mujeres `ef_dora` tono +2..+5,
  hombres `em_alex`/`em_santa` tono -2..0).

## Proteger la monetización

- Historia, situación, personajes y consejo nuevos cada día, investigados, con fuentes.
- No repitas ganchos, preguntas ni títulos de los últimos 30 días.

## Casos especiales

- Si existe el video de hoy pero no está en `registro.md`, súbelo en vez de crear otro.
- Cuota de YouTube agotada (se reinicia a las 09:00 de Madrid): deja el video en el repo y programa
  `send_later` 2 h después. Si a las 21:00 sigue sin poder subirse, súbelo mañana como público.
- Si la cuenta del canal deja de estar disponible: `get_connectors`, busca el nuevo id y actualiza este archivo.
