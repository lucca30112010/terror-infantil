#!/usr/bin/env python3
"""Genera un Short vertical (1080x1920) de datos de GTA 6 con estética synthwave.

Uso:  python3 generar_gta.py guiones/AAAA-MM-DD.json [salida.mp4]

Formato del guion:
{
  "cabecera": "SECRETOS DE LOS SANTOS",
  "voz": "em_alex", "velocidad": 1.1,
  "secciones": [
    {"elementos": [ {"tipo": "titulo", "texto": "3 DATOS DE GTA 6", "voz": "Tres datos de GTA seis"}, ... ]},
    ...
  ],
  "titulo_youtube": "...", "descripcion": "...", "etiquetas": [...]
}

Tipos de elemento (todos con "texto"; "voz" opcional = lo que dice el narrador cuando aparece):
  insignia   pastilla amarilla, p. ej. "DATO #1"
  titulo     letras grandes amarillas
  subtitulo  letras blancas medianas
  nota       texto pequeño
  numero     cifra verde gigante que sube desde 0 (p. ej. "$3.790")
  unidad     línea blanca bajo la cifra (p. ej. "MILLONES DE DÓLARES")
  destacado  línea amarilla llamativa (p. ej. "¡EN UN SOLO DÍA!")
  parrafo    texto explicativo en recuadro oscuro
  fila       comparación "A = B" (usa "a" y "b" en vez de "texto")
  boton      botón blanco con flecha (llamada a seguir)
  sello      sello inclinado tipo "MITO" / "VERDAD" (usa "color": "rojo", "verde" o "amarillo" para RUMOR)
  opciones   pregunta de dos opciones para comentar (usa "a" y "b"), p. ej. LUCIA vs JASON
  frase      frase grande estilo subtítulo de TikTok; marca la palabra clave con *asteriscos*
             (sale en color). Ideal para la serie "historia" en primera persona.
El primer elemento es el GANCHO: debe enganchar en 2 segundos (cifra, afirmación o pregunta impactante).
A mitad del video aparece solo un aviso "SÍGUENOS"; no hace falta terminar con un botón.
Un elemento sin "voz" aparece a la vez que el anterior (o al empezar la sección).
"""
import json
import math
import os
import random
import re
import subprocess
import sys
import tempfile
import urllib.request
from multiprocessing import Pool

import numpy as np
import soundfile as sf
from PIL import Image, ImageDraw, ImageFilter, ImageFont

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import sfx  # noqa: E402

W, H, FPS, SR = 1080, 1920, 30, 24000
DEFECTOS_VOZ = ("ef_dora", 1.25)
MUSICA = None  # se asigna abajo; otros canales pueden cambiarla
TONO = 1  # semitonos que se sube la voz (lo fija el JSON con "tono")
AQUI = os.path.dirname(os.path.abspath(__file__))
MODELOS = os.path.join(AQUI, "..", "modelos")
URL_MODELOS = "https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0/"
BEBAS = os.path.join(AQUI, "fuentes", "BebasNeue-Bold.otf")
MONT = os.path.join(AQUI, "fuentes", "Montserrat-Bold.ttf")

AMARILLO = (255, 212, 40)
VERDE = (90, 255, 120)
BLANCO = (255, 255, 255)
OSCURO = (24, 8, 36)

# ----------------------------------------------------------------------------- voz

def asegurar_modelos():
    os.makedirs(MODELOS, exist_ok=True)
    for f in ("kokoro-v1.0.onnx", "voices-v1.0.bin"):
        p = os.path.join(MODELOS, f)
        if not os.path.exists(p) or os.path.getsize(p) < 1_000_000:
            print("Descargando", f)
            urllib.request.urlretrieve(URL_MODELOS + f, p)


def sintetizar(lineas, voz, velocidad):
    """lineas: [(texto, pausa)]. Devuelve audio y [(ini, fin)] de cada línea."""
    from kokoro_onnx import Kokoro
    asegurar_modelos()
    k = Kokoro(os.path.join(MODELOS, "kokoro-v1.0.onnx"), os.path.join(MODELOS, "voices-v1.0.bin"))
    t = 0.3
    trozos = [np.zeros(int(SR * t), np.float32)]
    tiempos = []
    for texto, pausa in lineas:
        a, sr = k.create(texto, voice=voz, speed=velocidad, lang="es")
        idx = np.where(np.abs(a) > 0.012)[0]
        a = a[max(0, idx[0] - 200): idx[-1] + 400].astype(np.float32)
        d = len(a) / SR
        tiempos.append((t, t + d))
        trozos += [a, np.zeros(int(SR * pausa), np.float32)]
        t += d + pausa
    return np.concatenate(trozos), tiempos


# ----------------------------------------------------------------------------- música synthwave

def saw(f, t, armonicos=7):
    s = np.zeros_like(t)
    for k in range(1, armonicos + 1):
        s += np.sin(2 * np.pi * f * k * t) / k
    return s


def musica(dur, semilla):
    rng = np.random.default_rng(semilla)
    n = int(dur * SR)
    out = np.zeros(n)
    bpm = 104
    beat = 60 / bpm
    progresiones = [
        [(110.0, "m"), (87.31, "M"), (130.81, "M"), (98.0, "M")],   # Am F C G
        [(98.0, "m"), (77.78, "M"), (116.54, "M"), (87.31, "M")],   # Gm Eb Bb F
        [(123.47, "m"), (98.0, "M"), (146.83, "M"), (110.0, "M")],  # Bm G D A
    ]
    prog = progresiones[int(rng.integers(len(progresiones)))]

    def acorde(i):
        r, cal = prog[(i // 8) % 4]
        return [r, r * (1.189 if cal == "m" else 1.26), r * 1.498]

    def nota(ini, durn, onda, vol, ataque=0.005, caida=6.0):
        s = int(ini * SR)
        L = min(int(durn * SR), n - s)
        if L <= 0:
            return
        tt = np.arange(L) / SR
        env = np.minimum(1, tt / ataque) * np.exp(-tt * caida)
        out[s:s + L] += onda(tt) * env * vol

    nbeats = int(dur / beat) + 1
    for b in range(nbeats):
        t0 = b * beat
        ac = acorde(b)
        if b % 8 == 0:  # pad
            for f in ac:
                for det in (0.997, 1.003):
                    nota(t0, beat * 8, lambda tt, f=f, d=det: saw(f * 2 * d, tt, 5), 0.018, 0.6, 0.15)
        for h in range(2):  # bajo en corcheas
            nota(t0 + h * beat / 2, beat / 2, lambda tt, f=ac[0] / 2: saw(f, tt, 6), 0.09, 0.004, 5)
        for s16 in range(4):  # arpegio en semicorcheas
            f = ac[(b * 4 + s16) % 3] * 4
            nota(t0 + s16 * beat / 4, beat / 4, lambda tt, f=f: np.sign(np.sin(2 * np.pi * f * tt)) * 0.5 +
                 0.5 * np.sin(2 * np.pi * f * tt), 0.022, 0.003, 14)
        # bombo
        nota(t0, 0.35, lambda tt: np.sin(2 * np.pi * (45 * tt + 75 / 22 * (1 - np.exp(-22 * tt)))), 0.35, 0.002, 9)
        if b % 2 == 1:  # caja
            nota(t0, 0.25, lambda tt: rng.normal(0, 1, len(tt)), 0.07, 0.002, 18)
        for h in range(2):  # charles
            nota(t0 + beat / 2 * h + beat / 4, 0.06, lambda tt: rng.normal(0, 1, len(tt)) * np.sin(2 * np.pi * 7000 * tt),
                 0.025, 0.001, 60)
    for retardo, g in ((beat * 0.75, 0.25),):
        d = int(retardo * SR)
        out[d:] += out[:-d] * g
    t = np.arange(n) / SR
    fade = np.minimum(1, np.minimum(t / 0.8, (dur - t) / 1.5))
    return (out * fade).astype(np.float32)


# ----------------------------------------------------------------------------- fondo

def degradado(paradas, h):
    ys = np.linspace(0, 1, h)
    col = np.zeros((h, 3))
    for i in range(3):
        col[:, i] = np.interp(ys, [p for p, _ in paradas], [c[i] for _, c in paradas])
    return np.repeat(col[:, None, :], W, axis=1).astype(np.float32)


def fondo(semilla):
    rng = random.Random(semilla)
    variantes = [
        [(0, (22, 10, 60)), (0.30, (70, 20, 110)), (0.47, (190, 50, 120)), (0.58, (240, 110, 110)), (0.62, (40, 14, 60)), (1, (14, 6, 28))],
        [(0, (12, 12, 50)), (0.30, (50, 20, 120)), (0.47, (220, 60, 140)), (0.58, (255, 140, 90)), (0.62, (36, 12, 56)), (1, (12, 6, 24))],
        [(0, (8, 18, 48)), (0.30, (40, 40, 120)), (0.47, (170, 60, 170)), (0.58, (255, 120, 140)), (0.62, (30, 12, 54)), (1, (10, 6, 22))],
    ]
    arr = degradado(variantes[rng.randrange(3)], H)
    img = Image.fromarray(arr.astype(np.uint8))
    d = ImageDraw.Draw(img)
    horizonte = int(H * 0.60)
    # estrellas
    estrellas = []
    for _ in range(220):
        x, y = rng.randrange(W), rng.randrange(int(H * 0.45))
        estrellas.append((x, y, rng.choice([1, 2, 2, 3]), rng.uniform(0, 6.28)))
    # sol con franjas
    sx, sy, sr = W // 2, int(H * 0.48), 270
    sol = Image.new("RGBA", (2 * sr, 2 * sr), (0, 0, 0, 0))
    sd = ImageDraw.Draw(sol)
    for yy in range(2 * sr):
        t = yy / (2 * sr)
        c = (255, int(235 - 120 * t), int(120 - 40 * t), 255)
        half = int(math.sqrt(max(0, sr ** 2 - (yy - sr) ** 2)))
        sd.line([(sr - half, yy), (sr + half, yy)], fill=c)
    for k in range(7):
        yy = int(sr * 1.05 + k * k * 4 + k * 14)
        sd.rectangle([0, yy, 2 * sr, yy + 4 + k * 2], fill=(0, 0, 0, 0))
    glow = Image.new("RGBA", img.size, (0, 0, 0, 0))
    ImageDraw.Draw(glow).ellipse([sx - sr * 1.5, sy - sr * 1.5, sx + sr * 1.5, sy + sr * 1.5], fill=(255, 120, 140, 90))
    img = Image.alpha_composite(img.convert("RGBA"), glow.filter(ImageFilter.GaussianBlur(90)))
    img.alpha_composite(sol, (sx - sr, sy - sr))
    d = ImageDraw.Draw(img)
    # rascacielos con ventanas
    ciudad = (30, 12, 50)
    x = -20
    while x < W:
        w = rng.randrange(70, 150)
        h = rng.randrange(80, 330) if abs(x + w / 2 - W / 2) < 300 else rng.randrange(150, 430)
        top = horizonte - h
        d.rectangle([x, top, x + w, horizonte + 40], fill=ciudad)
        if rng.random() < 0.3:
            d.rectangle([x + w // 2 - 4, top - 60, x + w // 2 + 4, top], fill=ciudad)
        for wy in range(top + 18, horizonte, 34):
            for wx in range(x + 12, x + w - 16, 26):
                if rng.random() < 0.38:
                    d.rectangle([wx, wy, wx + 10, wy + 14], fill=(255, rng.randrange(170, 230), 110))
        x += w + rng.randrange(-10, 14)
    # suelo con rejilla en perspectiva
    d.rectangle([0, horizonte + 40, W, H], fill=(20, 8, 34))
    for k in range(1, 18):
        y = horizonte + 40 + int((k / 17) ** 2.2 * (H - horizonte - 40))
        d.line([(0, y), (W, y)], fill=(120, 40, 140), width=2)
    for k in range(-12, 13):
        d.line([(W / 2 + k * 30, horizonte + 40), (W / 2 + k * 260, H)], fill=(120, 40, 140), width=2)
    # palmeras
    for (px, alto, lado) in [(60, 1100, 1), (230, 800, 1), (W - 60, 1150, -1), (W - 230, 820, -1)]:
        palmera(d, px + rng.randrange(-20, 20), H - 120, alto + rng.randrange(-60, 60), lado, rng)
    # viñeta inferior para que el texto respire
    img = img.convert("RGB")
    return np.asarray(img, np.float32), estrellas


def palmera(d, x, base, alto, lado, rng):
    c = (10, 4, 18)
    inclin = lado * alto * 0.10
    pts = [(x + inclin * (i / 29) ** 1.6, base - alto * i / 29) for i in range(30)]
    for i in range(len(pts) - 1):
        d.line([pts[i], pts[i + 1]], fill=c, width=int(30 - 14 * i / 29))
    cx, cy = pts[-1]
    for k in range(11):
        ang = math.radians(-25 + k * 23 + rng.uniform(-6, 6))
        largo = rng.uniform(260, 380)
        prev = (cx, cy)
        for s in range(1, 15):
            t = s / 14
            px = cx + math.cos(ang) * largo * t
            py = cy - math.sin(ang) * largo * t * 0.55 + largo * 0.75 * t ** 2
            ancho = int(16 * (1 - t) + 3)
            d.line([prev, (px, py)], fill=c, width=ancho)
            # foliolos
            dx, dy = px - prev[0], py - prev[1]
            nrm = math.hypot(dx, dy) or 1
            nx, ny = -dy / nrm, dx / nrm
            hoja = 52 * (1 - t * 0.6)
            for sg in (1, -1):
                d.line([(px, py), (px + sg * nx * hoja + dx * 0.6, py + sg * ny * hoja + dy * 0.6 + hoja * 0.4)], fill=c, width=8)
            prev = (px, py)
    d.ellipse([cx - 26, cy - 18, cx + 26, cy + 22], fill=c)


# ----------------------------------------------------------------------------- elementos

_f = {}


def fnt(ruta, tam):
    if (ruta, tam) not in _f:
        _f[(ruta, tam)] = ImageFont.truetype(ruta, tam)
    return _f[(ruta, tam)]


def envolver(texto, f, ancho):
    lineas, act = [], ""
    for w in texto.split():
        p = (act + " " + w).strip()
        if f.getlength(p) <= ancho or not act:
            act = p
        else:
            lineas.append(act)
            act = w
    if act:
        lineas.append(act)
    return lineas


def bloque_texto(texto, ruta, tam, color, ancho=980, interlinea=0.98, trazo=0, sombra=True):
    f = fnt(ruta, tam)
    lineas = envolver(texto, f, ancho)
    lh = int(tam * interlinea)
    alto = lh * len(lineas) + int(tam * 0.25) + 20
    img = Image.new("RGBA", (W, alto), (0, 0, 0, 0))
    if sombra:
        s = Image.new("RGBA", img.size, (0, 0, 0, 0))
        ds = ImageDraw.Draw(s)
        for i, l in enumerate(lineas):
            ds.text(((W - f.getlength(l)) / 2 + 5, 14 + i * lh), l, font=f, fill=(0, 0, 0, 200),
                    stroke_width=trazo, stroke_fill=(0, 0, 0, 200))
        img = Image.alpha_composite(img, s.filter(ImageFilter.GaussianBlur(6)))
    d = ImageDraw.Draw(img)
    for i, l in enumerate(lineas):
        d.text(((W - f.getlength(l)) / 2, 8 + i * lh), l, font=f, fill=color + (255,),
               stroke_width=trazo, stroke_fill=OSCURO + (255,))
    return img


def elemento_img(e, texto=None):
    tipo = e["tipo"]
    txt = texto if texto is not None else e.get("texto", "")
    if tipo == "insignia":
        f = fnt(BEBAS, 66)
        tw = f.getlength(txt)
        img = Image.new("RGBA", (W, 100), (0, 0, 0, 0))
        d = ImageDraw.Draw(img)
        d.rounded_rectangle([(W - tw) / 2 - 28, 8, (W + tw) / 2 + 28, 92], radius=18, fill=AMARILLO + (255,))
        d.text(((W - tw) / 2, 18), txt, font=f, fill=OSCURO + (255,))
        return img
    if tipo == "titulo":
        return bloque_texto(txt.upper(), BEBAS, 158 if len(txt) < 22 else 128, AMARILLO, trazo=5)
    if tipo == "subtitulo":
        return bloque_texto(txt.upper(), BEBAS, 92, BLANCO, trazo=4)
    if tipo == "nota":
        return bloque_texto(txt, MONT, 34, BLANCO, ancho=900, interlinea=1.25)
    if tipo == "numero":
        return bloque_texto(txt, BEBAS, 250, VERDE, trazo=6)
    if tipo == "unidad":
        return bloque_texto(txt.upper(), BEBAS, 88, BLANCO, trazo=4)
    if tipo == "destacado":
        return bloque_texto(txt.upper(), BEBAS, 112, AMARILLO, trazo=5)
    if tipo == "parrafo":
        f = fnt(MONT, 44)
        lineas = envolver(txt, f, 840)
        lh = 60
        alto = lh * len(lineas) + 56
        img = Image.new("RGBA", (W, alto), (0, 0, 0, 0))
        d = ImageDraw.Draw(img)
        d.rounded_rectangle([W / 2 - 470, 0, W / 2 + 470, alto], radius=26, fill=(12, 4, 24, 175))
        for i, l in enumerate(lineas):
            d.text(((W - f.getlength(l)) / 2, 26 + i * lh), l, font=f, fill=BLANCO + (255,))
        return img
    if tipo == "fila":
        a, b = e["a"].upper(), e["b"].upper()
        tam = 70
        while max(fnt(BEBAS, tam).getlength(a), fnt(BEBAS, tam).getlength(b)) > 400 and tam > 40:
            tam -= 4
        f = fnt(BEBAS, tam)
        img = Image.new("RGBA", (W, 112), (0, 0, 0, 0))
        d = ImageDraw.Draw(img)
        d.rounded_rectangle([50, 6, W - 50, 106], radius=22, fill=(12, 4, 24, 185))
        yt = 56 - tam * 0.45
        d.text((W * 0.27 - f.getlength(a) / 2, yt), a, font=f, fill=AMARILLO + (255,))
        d.text(((W - f.getlength("=")) / 2, yt), "=", font=f, fill=(255, 120, 200, 255))
        d.text((W * 0.73 - f.getlength(b) / 2, yt), b, font=f, fill=BLANCO + (255,))
        return img
    if tipo == "frase":
        return frase_img(txt)
    if tipo == "sello":
        col = {"verde": (60, 220, 100), "amarillo": (250, 200, 40)}.get(e.get("color"), (235, 50, 60))
        f = fnt(BEBAS, 170)
        tw = f.getlength(txt.upper())
        sello = Image.new("RGBA", (int(tw) + 120, 260), (0, 0, 0, 0))
        d = ImageDraw.Draw(sello)
        d.rounded_rectangle([10, 10, sello.width - 10, 250], radius=24, outline=col + (255,), width=16)
        bx = f.getbbox(txt.upper())
        d.text(((sello.width - (bx[2] - bx[0])) / 2 - bx[0], (260 - (bx[3] - bx[1])) / 2 - bx[1]), txt.upper(),
               font=f, fill=col + (255,))
        sello = sello.rotate(8, expand=True, resample=Image.BICUBIC)
        img = Image.new("RGBA", (W, sello.height), (0, 0, 0, 0))
        img.alpha_composite(sello, ((W - sello.width) // 2, 0))
        return img
    if tipo == "opciones":
        f = fnt(BEBAS, 84)
        img = Image.new("RGBA", (W, 170), (0, 0, 0, 0))
        d = ImageDraw.Draw(img)
        for k, (txt2, col) in enumerate(((e["a"], (255, 90, 160)), (e["b"], (70, 190, 255)))):
            x0 = 60 + k * 500
            d.rounded_rectangle([x0, 10, x0 + 460, 160], radius=30, fill=col + (255,))
            t2 = txt2.upper()
            tam = 84
            while fnt(BEBAS, tam).getlength(t2) > 420 and tam > 40:
                tam -= 4
            ff = fnt(BEBAS, tam)
            d.text((x0 + 230 - ff.getlength(t2) / 2, 85 - tam * 0.45), t2, font=ff, fill=BLANCO + (255,))
        fv = fnt(BEBAS, 70)
        d.ellipse([W / 2 - 46, 39, W / 2 + 46, 131], fill=OSCURO + (255,))
        d.text((W / 2 - fv.getlength("VS") / 2, 52), "VS", font=fv, fill=AMARILLO + (255,))
        return img
    if tipo == "boton":
        f = fnt(BEBAS, 74)
        lineas = envolver(txt.upper(), f, 860)
        alto = 82 * len(lineas) + 50
        img = Image.new("RGBA", (W, alto + 70), (0, 0, 0, 0))
        d = ImageDraw.Draw(img)
        d.rounded_rectangle([W / 2 - 470, 0, W / 2 + 470, alto], radius=24, fill=BLANCO + (255,))
        for i, l in enumerate(lineas):
            d.text(((W - f.getlength(l)) / 2, 26 + i * 82), l, font=f, fill=OSCURO + (255,))
        return img
    raise ValueError(f"tipo desconocido: {tipo}")


COLORES_CLAVE = [AMARILLO, (255, 90, 160), VERDE, (70, 190, 255)]


def frase_img(texto):
    """Frase grande en mayúsculas; las palabras entre *asteriscos* van en color."""
    f = fnt(BEBAS, 118)
    palabras, n_clave = [], 0
    for w in texto.split():
        clave = w.startswith("*") or w.endswith("*") or "*" in w
        limpio = w.replace("*", "").upper()
        col = BLANCO
        if clave:
            col = COLORES_CLAVE[n_clave % len(COLORES_CLAVE)]
            if w.endswith("*") or w.count("*") == 2:
                n_clave += 1
        palabras.append((limpio, col))
    esp = f.getlength(" ")
    lineas, act, ancho = [], [], 0
    for w, c in palabras:
        lw = f.getlength(w)
        if act and ancho + esp + lw > 960:
            lineas.append(act)
            act, ancho = [], 0
        ancho += (esp if act else 0) + lw
        act.append((w, c, lw))
    lineas.append(act)
    lh = 122
    img = Image.new("RGBA", (W, lh * len(lineas) + 40), (0, 0, 0, 0))
    s = Image.new("RGBA", img.size, (0, 0, 0, 0))
    for capa, sombra in ((s, True), (img, False)):
        d = ImageDraw.Draw(capa)
        for i, l in enumerate(lineas):
            total = sum(x[2] for x in l) + esp * (len(l) - 1)
            x = (W - total) / 2
            for w, c, lw in l:
                if sombra:
                    d.text((x + 5, 18 + i * lh), w, font=f, fill=(0, 0, 0, 200), stroke_width=7, stroke_fill=(0, 0, 0, 200))
                else:
                    d.text((x, 12 + i * lh), w, font=f, fill=c + (255,), stroke_width=7, stroke_fill=OSCURO + (255,))
                x += lw + esp
    return Image.alpha_composite(s.filter(ImageFilter.GaussianBlur(6)), img)


def numero_parcial(texto, p):
    """'$3.790' con p en [0,1] -> '$1.234' contando desde 0."""
    m = re.search(r"[\d.,]+", texto)
    if not m:
        return texto
    bruto = m.group(0)
    sep_miles = "." if re.search(r"\.\d{3}(?!\d)", bruto) else ""
    dec = ""
    if "," in bruto:
        ent, dec = bruto.split(",", 1)
    else:
        ent = bruto
    valor = int(ent.replace(".", "") or 0)
    v = int(round(valor * (1 - (1 - p) ** 3)))
    s = f"{v:,}".replace(",", sep_miles) if sep_miles else str(v)
    if dec:
        s += "," + (dec if p >= 1 else "0" * len(dec))
    return texto[:m.start()] + s + texto[m.end():]


# ----------------------------------------------------------------------------- render

def alfa_sobre(base, rgba, x, y, alfa=1.0):
    a = np.asarray(rgba, np.float32)
    h, w = a.shape[:2]
    x0, y0, x1, y1 = max(0, x), max(0, y), min(W, x + w), min(H, y + h)
    if x1 <= x0 or y1 <= y0:
        return
    sub = a[y0 - y:y1 - y, x0 - x:x1 - x]
    al = sub[..., 3:4] / 255.0 * alfa
    base[y0:y1, x0:x1] = base[y0:y1, x0:x1] * (1 - al) + sub[..., :3] * al


class Render:
    def __init__(self, plan):
        self.plan = plan
        self.bg, self.estrellas = fondo(plan["semilla"])
        self.cab = bloque_texto(plan["cabecera"].upper(), BEBAS, 46, (235, 230, 245), sombra=True)
        self.imgs = {}
        for si, s in enumerate(plan["secciones"]):
            for ei, e in enumerate(s["elementos"]):
                if e["tipo"] != "numero":
                    self.imgs[(si, ei)] = elemento_img(e)
        self.cache_num = {}
        self.cta = elemento_img({"tipo": "insignia", "texto": plan.get("cta_texto", "SÍGUENOS PARA MÁS SECRETOS DE GTA")})

    def fondo_cuadro(self, t):
        base = self.bg.copy()
        for (x, y, s, f) in self.estrellas:
            v = 0.5 + 0.5 * math.sin(t * 2.2 + f)
            base[y:y + s, x:x + s] = base[y:y + s, x:x + s] * (1 - v) + 255 * v
        return base

    def cuadro(self, n):
        t = n / FPS
        base = self.fondo_cuadro(t)
        alfa_sobre(base, self.cab, 0, 70)
        for si, s in enumerate(self.plan["secciones"]):
            if not (s["ini"] - 0.01 <= t < s["fin"]):
                continue
            salida = min(1, (s["fin"] - t) / 0.18)
            for ei, e in enumerate(s["elementos"]):
                if t < e["ini"]:
                    continue
                dt = t - e["ini"]
                aparece = min(1, dt / 0.22)
                if e["tipo"] == "numero":
                    p = min(1, dt / 1.3)
                    txt = numero_parcial(e["texto"], p)
                    if txt not in self.cache_num:
                        self.cache_num = {txt: elemento_img(e, txt)}
                    img = self.cache_num[txt]
                else:
                    img = self.imgs[(si, ei)]
                y = e["y"]
                if aparece < 1:
                    esc = 0.7 + 0.3 * (1 - (1 - aparece) ** 3) + 0.06 * math.sin(aparece * math.pi)
                    if e["tipo"] == "sello":
                        esc = 1.8 - 0.8 * aparece
                    nw, nh = max(1, int(img.width * esc)), max(1, int(img.height * esc))
                    img2 = img.resize((nw, nh), Image.BILINEAR)
                    alfa_sobre(base, img2, (W - nw) // 2, y + (img.height - nh) // 2, aparece * salida)
                else:
                    alfa_sobre(base, img, 0, y, salida)
                if e["tipo"] == "boton":
                    by = y + img.height - 60 + int(10 * math.sin(t * 6))
                    tri = Image.new("RGBA", (60, 40), (0, 0, 0, 0))
                    ImageDraw.Draw(tri).polygon([(0, 0), (60, 0), (30, 36)], fill=AMARILLO + (255,))
                    alfa_sobre(base, tri, W // 2 - 30, by, aparece * salida)
        c = self.plan["cta"]
        if c <= t < c + 3.5:
            a = min(1, (t - c) / 0.15) * min(1, (c + 3.5 - t) / 0.25)
            alfa_sobre(base, self.cta, 0, 128, a)
        base = self.efectos_camara(base, t)
        return np.clip(base, 0, 255).astype(np.uint8)

    def efectos_camara(self, base, t):
        zoom, dx, dy, flash = 0.0, 0, 0, 0.0
        for t0, fuerza, sacude in self.plan["golpes"]:
            if 0 <= t - t0 < 0.8:
                e = math.exp(-(t - t0) * 6)
                zoom = max(zoom, fuerza * e)
                if sacude:
                    dx += int(16 * e * math.sin((t - t0) * 70))
                    dy += int(12 * e * math.cos((t - t0) * 55))
                    flash = max(flash, 0.25 * math.exp(-(t - t0) * 12))
        if zoom < 0.004 and not dx and not dy and flash < 0.01:
            return base
        img = Image.fromarray(np.clip(base, 0, 255).astype(np.uint8))
        z = 1 + zoom
        cw, ch = W / z, H / z
        x0, y0 = (W - cw) / 2 - dx, (H - ch) / 2 - dy
        out = np.asarray(img.resize((W, H), Image.BILINEAR, box=(x0, y0, x0 + cw, y0 + ch)), np.float32)
        if flash > 0:
            out = out * (1 - flash) + 255 * flash
        return out


def render_tramo(args):
    plan, a, b, ruta = args
    r = Render(plan)
    p = subprocess.Popen(["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
                          "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-preset", "veryfast", "-crf", "20",
                          "-pix_fmt", "yuv420p", ruta], stdin=subprocess.PIPE)
    for k in range(a, b):
        p.stdin.write(r.cuadro(k).tobytes())
    p.stdin.close()
    p.wait()
    return ruta


# ----------------------------------------------------------------------------- plan

def main():
    ruta = sys.argv[1]
    salida = sys.argv[2] if len(sys.argv) > 2 else os.path.join(
        AQUI, "videos", os.path.splitext(os.path.basename(ruta))[0] + ".mp4")
    g = json.load(open(ruta, encoding="utf-8"))
    semilla = sum(map(ord, json.dumps(g["secciones"], ensure_ascii=False)[:400]))

    global TONO
    TONO = g.get("tono", 1)
    voz_def, vel_def = DEFECTOS_VOZ
    lineas, refs = [], []
    for si, s in enumerate(g["secciones"]):
        conv = [ei for ei, e in enumerate(s["elementos"]) if e.get("voz")]
        for k, ei in enumerate(conv):
            pausa = 0.55 if k == len(conv) - 1 else 0.18
            lineas.append((s["elementos"][ei]["voz"], pausa))
            refs.append((si, ei))
    audio, tiempos = sintetizar(lineas, g.get("voz", voz_def), g.get("velocidad", vel_def))
    dur = len(audio) / SR + 1.4

    secciones = []
    t_linea = {r: tiempos[i] for i, r in enumerate(refs)}
    for si, s in enumerate(g["secciones"]):
        ini_sec = min(t_linea[(si, ei)][0] for ei in range(len(s["elementos"])) if (si, ei) in t_linea) - 0.25
        ini_sec = 0.0 if si == 0 else ini_sec
        els, prev = [], ini_sec + 0.05
        for ei, e in enumerate(s["elementos"]):
            e = dict(e)
            e["ini"] = t_linea[(si, ei)][0] - 0.05 if (si, ei) in t_linea else prev
            prev = e["ini"]
            els.append(e)
        if si == 0:
            els[0]["ini"] = 0.0  # el gancho se ve desde el primer fotograma
        secciones.append({"ini": ini_sec, "elementos": els})
    for si, s in enumerate(secciones):
        s["fin"] = secciones[si + 1]["ini"] if si + 1 < len(secciones) else dur

    # maquetación vertical: cada sección apilada desde arriba
    for s in secciones:
        y = 255
        for e in s["elementos"]:
            alto = elemento_img(e).height
            e["y"] = y
            y += alto + (10 if e["tipo"] in ("numero", "insignia") else 18)
        if g.get("centrar"):  # centra el bloque de la sección hacia el centro de la pantalla
            desp = max(0, int(H * 0.40 - (y - 255) / 2) - 255)
            for e in s["elementos"]:
                e["y"] += desp
        if y > 1500:
            print(f"AVISO: una sección mide {y}px y puede tapar la interfaz de Shorts; acorta el texto.")

    eventos, golpes = [], []
    sonidos = {"insignia": ("ding", 0.45), "titulo": ("whoosh", 0.6), "subtitulo": ("whoosh", 0.4),
               "nota": ("pop", 0.35), "parrafo": ("pop", 0.35), "fila": ("whoosh", 0.4), "destacado": ("impacto", 0.55),
               "opciones": ("pop", 0.7), "frase": ("whoosh", 0.35), "boton": ("pop", 0.6), "sello": ("impacto", 0.9), "numero": ("impacto", 0.75)}
    suaves = g.get("efectos") == "suaves"
    if suaves:
        sonidos = {"insignia": ("campana", 0.35), "titulo": ("campana", 0.4), "frase": ("whoosh", 0.18),
                   "parrafo": ("pop", 0.2), "destacado": ("campana", 0.45), "opciones": ("pop", 0.35),
                   "numero": ("campana", 0.45), "fila": ("whoosh", 0.18)}
    for si, s in enumerate(secciones):
        for ei, e in enumerate(s["elementos"]):
            nombre, vol = sonidos.get(e["tipo"], (None, 0))
            if si == 0 and ei == 0:
                eventos.append((0.0, "campana" if suaves else "impacto", 0.6 if suaves else 0.9))
                golpes.append((0.0, 0.07, False))
            elif nombre:
                eventos.append((e["ini"], nombre, vol))
            if e["tipo"] == "numero" and not suaves:
                for k in range(18):
                    eventos.append((e["ini"] + k * 0.07, "tic", 0.5))
                if re.search(r"[$€]", e["texto"]):
                    eventos.append((e["ini"] + 1.3, "caja", 0.7))
                golpes.append((e["ini"] + 1.3, 0.06, False))
            if e["tipo"] in ("destacado",):
                golpes.append((e["ini"], 0.05, False))
            if e["tipo"] == "sello":
                golpes.append((e["ini"] + 0.2, 0.08, True))
    mitad = [s["ini"] for s in secciones[1:]]
    cta = min(mitad, key=lambda x: abs(x - dur * 0.5)) + 1.0 if mitad else dur * 0.5
    eventos.append((cta, "pop", 0.6))
    plan = {"secciones": secciones, "semilla": semilla, "cabecera": g.get("cabecera", "SECRETOS DE LOS SANTOS"),
            "golpes": [] if suaves else golpes, "cta": cta,
            "cta_texto": g.get("cta", "SÍGUENOS PARA MÁS SECRETOS DE GTA")}
    tmp = tempfile.mkdtemp(prefix="gta_")
    v = audio / (np.abs(audio).max() + 1e-9) * 0.9
    m = MUSICA(dur, semilla)
    vv = np.zeros_like(m)
    vv[:len(v)] = v[:len(m)]
    sf.write(os.path.join(tmp, "voz.wav"), vv, SR)
    sf.write(os.path.join(tmp, "musica.wav"), m / (np.abs(m).max() + 1e-9) * 0.9, SR)
    sf.write(os.path.join(tmp, "efectos.wav"), np.clip(sfx.mezclar(eventos, dur), -1, 1), SR)

    total = int(dur * FPS)
    nproc = max(1, min(4, os.cpu_count() or 1))
    cortes = [total * k // nproc for k in range(nproc + 1)]
    with Pool(nproc) as pool:
        rutas = pool.map(render_tramo, [(plan, cortes[k], cortes[k + 1], os.path.join(tmp, f"t{k}.mp4")) for k in range(nproc)])
    with open(os.path.join(tmp, "lista.txt"), "w") as f:
        for r in rutas:
            f.write(f"file '{r}'\n")
    os.makedirs(os.path.dirname(os.path.abspath(salida)), exist_ok=True)
    subprocess.run([
        "ffmpeg", "-y", "-v", "error", "-f", "concat", "-safe", "0", "-i", os.path.join(tmp, "lista.txt"),
        "-i", os.path.join(tmp, "voz.wav"), "-i", os.path.join(tmp, "musica.wav"), "-i", os.path.join(tmp, "efectos.wav"),
        "-filter_complex",
        f"[1:a]asetrate={int(SR * 2 ** (TONO / 12))},aresample={SR},atempo={2 ** (-TONO / 12):.5f},aresample=48000,asplit=2[vo][sc];"
        "[2:a]aresample=48000,volume=0.40[mu];[3:a]aresample=48000,volume=0.5[fx];"
        "[mu][sc]sidechaincompress=threshold=0.02:ratio=4:attack=15:release=300[duck];"
        "[duck][vo][fx]amix=inputs=3:normalize=0,loudnorm=I=-14:TP=-1.5:LRA=11,aresample=48000[a]",
        "-map", "0:v", "-map", "[a]", "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-shortest",
        "-movflags", "+faststart", salida], check=True)
    print(f"OK {salida} ({dur:.1f} s)")


MUSICA = musica

if __name__ == "__main__":
    main()
