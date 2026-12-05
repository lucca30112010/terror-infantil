# Resumen de todo lo hablado (5 de diciembre de 2026)

## Tus 3 canales de YouTube (automáticos, sin pedirte autorización)

| Canal | Tema | Publica | Para niños | Voz |
|---|---|---|---|---|
| **Susurros de Medianoche** | Historias de miedo infantiles, con el búho Susurro como presentador | Cada día 19:00 | Sí | Dora rápida |
| **Secretos de Los Santos** (SLS-SANTOS17) | Datos, récords, mitos e historias de GTA 6 | Cada día 19:00 | No | Dora rápida |
| **Tu Mente, Explicada** | Historias animadas de salud mental con personajes | Cada día 21:30 | No | Dora pausada + voces de personajes |

### Tareas programadas (hora de Madrid)
- 09:13 → crea y sube el video de terror.
- 09:37 → crea y sube el video de GTA 6.
- 10:07 → crea y sube el video de salud mental (el primero será la historia de Marta).
- Lunes 10:47 → resumen semanal de estadísticas de los canales.

Los videos se suben por Windsor.ai y se alojan en el repositorio de GitHub `terror-infantil`.
La cuota de subidas de YouTube es compartida y se renueva a las 09:00; si se agota, se reintenta 2 h
después o al día siguiente.

## Mejoras acordadas tras analizar la competencia
1. Gancho en los 2 primeros segundos y títulos llamativos (sin mentir).
2. Videos más cortos (30-45 s).
3. Efectos de sonido y movimientos de cámara.
4. Protección contra la desmonetización por "contenido no auténtico": cada video nuevo, investigado,
   con fuentes, sin plantillas repetidas.
5. GTA: rotar series (datos, vida real, mito o verdad, noticia, récord, historia en primera persona).
6. Preguntas con dos opciones al final para que la gente comente.
7. Personaje recurrente (búho Susurro) en terror.
8. Finales en bucle (el final enlaza con el principio).
9. Voz elegida: **Dora rápida** (velocidad 1,25, un poco más aguda).

No se usó la voz del TikTok de otro creador (no se puede copiar la voz de otra persona).

## Canal de salud mental
- Puede monetizar si es divulgativo: explicar conceptos con estudios reales, no hacer de "terapeuta",
  incluir aviso y el teléfono 024 en la descripción.
- Formato elegido: **historias animadas** con personajes caricaturescos (caras que cambian, bocadillos,
  voces distintas, iconos), una narradora que explica la psicología y un consejo práctico.
- Primer video: Marta y el **sesgo de negatividad** + el ejercicio de las "3 cosas buenas"
  (Baumeister 2001; Seligman 2005).

## Cuántos videos subir y posibilidades
- Recomendado: 1 video al día por canal; mejor constancia y calidad que cantidad.
- Ningún canal tiene éxito garantizado: lo normal es tardar meses; se revisan estadísticas cada lunes
  para ajustar lo que funciona.

## Pendiente por tu parte
- Subir los banners de `imagenes-canales/` a cada canal (YouTube Studio → Personalización →
  Imagen de marca), y la foto de perfil de "Tu Mente, Explicada".

## Qué hay en esta carpeta
- `imagenes-canales/` → banners de los 3 canales, foto de perfil y descripción de "Tu Mente, Explicada".
- `videos-de-prueba/` → los videos de prueba que te envié (GTA con voz, terror nuevo, GTA historia,
  salud mental minimalista y la historia animada de Marta).
- `muestras-de-voz/` → las muestras de voces que comparamos.

El código que genera los videos está en las carpetas del proyecto: `generar.py` (terror),
`gta6/` (GTA 6) y `salud/` (salud mental), cada una con su `INSTRUCCIONES.md` y `registro.md`.
