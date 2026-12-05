#!/usr/bin/env python3
"""Genera un Short vertical (1080x1920) de una historia de miedo para niños.

Uso:  python3 generar.py historias/AAAA-MM-DD.json  [salida.mp4]

La historia es un JSON con:
  titulo        título que aparece en pantalla tras el gancho (no se lee en voz alta)
  escenas       lista de {"fondo": bosque|casa|habitacion|escuela|desvan|parque, "texto": "..."}
  cierre        frase final que enlaza con el gancho para que el video se vea en bucle (sin "suscríbete")
  gancho        frase inicial impactante (0-2 s), se muestra en grande
  voz           opcional: ef_dora (por defecto, a velocidad 1.25 y +1 semitono), em_santa, em_alex
  velocidad, tono  opcionales (por defecto 1.25 y 1)
  presentacion  opcional: frase del búho Susurro (si falta, se elige una)
  escenas[].susto  opcional true: golpe de sonido, flash y temblor al empezar esa escena
  titulo_youtube, descripcion, etiquetas   (se usan al subir a YouTube)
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

import escenas
import sfx

W, H, FPS = 1080, 1920, 30
SR = 24000
TONO = 1  # semitonos que se sube la voz (lo fija el JSON con "tono")
AQUI = os.path.dirname(os.path.abspath(__file__))
MODELOS = os.path.join(AQUI, "modelos")
URL_MODELOS = "https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0/"
FUENTE = "/usr/share/fonts/opentype/inter/Inter-Black.otf"
FUENTE_TXT = "/usr/share/fonts/opentype/inter/Inter-Bold.otf"


# ----------------------------------------------------------------------------- voz

def asegurar_modelos():
    os.makedirs(MODELOS, exist_ok=True)
    for f in ("kokoro-v1.0.onnx", "voices-v1.0.bin"):
        p = os.path.join(MODELOS, f)
        if not os.path.exists(p) or os.path.getsize(p) < 1_000_000:
            print("Descargando", f)
            urllib.request.urlretrieve(URL_MODELOS + f, p)


def frases(texto):
    partes = re.split(r"(?<=[.!?…])\s+", texto.strip())
    return [p for p in partes if p]


def sintetizar(lineas, voz, velocidad):
    """lineas: lista de (texto, pausa_despues). Devuelve audio y lista de palabras con tiempos."""
    from kokoro_onnx import Kokoro
    asegurar_modelos()
    k = Kokoro(os.path.join(MODELOS, "kokoro-v1.0.onnx"), os.path.join(MODELOS, "voices-v1.0.bin"))
    trozos, palabras, t = [], [], 0.35
    trozos.append(np.zeros(int(SR * t), np.float32))
    for linea in lineas:
        texto, pausa, etiqueta = linea[:3]
        v = linea[3] if len(linea) > 3 and linea[3] else voz
        vel = linea[4] if len(linea) > 4 and linea[4] else velocidad
        a, sr = k.create(texto, voice=v, speed=vel, lang="es")
        assert sr == SR
        idx = np.where(np.abs(a) > 0.012)[0]
        a = a[max(0, idx[0] - 200): idx[-1] + 400].astype(np.float32)
        dur = len(a) / SR
        ws = texto.split()
        pesos = [len(re.sub(r"[^\wáéíóúüñÁÉÍÓÚÜÑ]", "", w)) + 2 for w in ws]
        tot = sum(pesos)
        acc = 0.0
        for w, p in zip(ws, pesos):
            ini = t + dur * acc / tot
            acc += p
            palabras.append({"w": w, "ini": ini, "fin": t + dur * acc / tot, "etiqueta": etiqueta})
        trozos.append(a)
        trozos.append(np.zeros(int(SR * pausa), np.float32))
        t += dur + pausa
    return np.concatenate(trozos), palabras


# ----------------------------------------------------------------------------- música

def musica(dur, semilla):
    rng = np.random.default_rng(semilla)
    n = int(dur * SR)
    t = np.arange(n) / SR
    # dron grave que respira
    lfo = 0.6 + 0.4 * np.sin(2 * np.pi * 0.07 * t)
    dron = (np.sin(2 * np.pi * 55 * t) + 0.6 * np.sin(2 * np.pi * 82.4 * t + 1) +
            0.3 * np.sin(2 * np.pi * 110.3 * t)) * lfo * 0.10
    # viento: ruido marrón filtrado
    ruido = np.cumsum(rng.normal(0, 1, n)).astype(np.float64)
    ruido -= np.convolve(ruido, np.ones(4000) / 4000, mode="same")
    ruido /= (np.abs(ruido).max() + 1e-9)
    viento = ruido * (0.5 + 0.5 * np.sin(2 * np.pi * 0.11 * t + 2)) * 0.05
    # caja de música (nana en la menor)
    notas = [440.0, 523.25, 659.25, 587.33, 523.25, 493.88, 440.0, 329.63,
             349.23, 440.0, 523.25, 493.88, 440.0, 415.30, 440.0, 0]
    caja = np.zeros(n)
    paso = 0.62
    for i in range(int(dur / paso)):
        f = notas[i % len(notas)]
        if not f:
            continue
        s = int(i * paso * SR)
        L = min(int(SR * 1.6), n - s)
        tt = np.arange(L) / SR
        env = np.exp(-tt * 3.2)
        caja[s:s + L] += (np.sin(2 * np.pi * f * tt) + 0.35 * np.sin(2 * np.pi * 2 * f * tt) +
                          0.12 * np.sin(2 * np.pi * 3.01 * f * tt)) * env * 0.07
    # eco sencillo
    for retardo, g in ((0.29, 0.35), (0.53, 0.2)):
        d = int(retardo * SR)
        caja[d:] += caja[:-d] * g
    m = dron + viento + caja
    fade = np.minimum(1, np.minimum(t / 1.5, (dur - t) / 2.0))
    return (m * fade).astype(np.float32)


# ----------------------------------------------------------------------------- texto

_fuentes = {}


def fuente(tam, ruta=FUENTE):
    if (tam, ruta) not in _fuentes:
        _fuentes[(tam, ruta)] = ImageFont.truetype(ruta, tam)
    return _fuentes[(tam, ruta)]


def envolver(texto, f, ancho):
    lineas, actual = [], ""
    for w in texto.split():
        prueba = (actual + " " + w).strip()
        if f.getlength(prueba) <= ancho or not actual:
            actual = prueba
        else:
            lineas.append(actual)
            actual = w
    if actual:
        lineas.append(actual)
    return lineas


def imagen_subtitulo(ws, activa, acento):
    """Palabras del grupo con la palabra activa resaltada. Devuelve RGBA."""
    f = fuente(100)
    texto = [w.upper() for w in ws]
    esp = f.getlength(" ")
    anchos = [f.getlength(w) for w in texto]
    # partir en líneas de máximo 900 px
    lineas, act, ancho = [], [], 0
    for i, a in enumerate(anchos):
        if act and ancho + esp + a > 900:
            lineas.append(act)
            act, ancho = [], 0
        ancho += (esp if act else 0) + a
        act.append(i)
    lineas.append(act)
    alto_l = 122
    img = Image.new("RGBA", (1040, alto_l * len(lineas) + 40), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    for li, idxs in enumerate(lineas):
        total = sum(anchos[i] for i in idxs) + esp * (len(idxs) - 1)
        x = (1040 - total) / 2
        y = 20 + li * alto_l
        for i in idxs:
            col = acento if i == activa else (255, 255, 255)
            d.text((x, y), texto[i], font=f, fill=col + (255,), stroke_width=10, stroke_fill=(10, 4, 20, 255))
            x += anchos[i] + esp
    return img


def tarjeta_titulo(titulo, acento, tam=118):
    f = fuente(tam)
    lineas = envolver(titulo.upper(), f, 940)
    alto = int(tam * 1.19) * len(lineas) + 120
    img = Image.new("RGBA", (W, alto), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    d.rounded_rectangle([30, 0, W - 30, alto], radius=50, fill=(8, 2, 18, 185))
    for i, l in enumerate(lineas):
        x = (W - f.getlength(l)) / 2
        d.text((x, 60 + i * int(tam * 1.19)), l, font=f, fill=acento + (255,), stroke_width=8, stroke_fill=(0, 0, 0, 255))
    return img


def cabecera(texto):
    f = fuente(44, FUENTE_TXT)
    img = Image.new("RGBA", (W, 110), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    tw = f.getlength(texto)
    d.rounded_rectangle([(W - tw) / 2 - 34, 22, (W + tw) / 2 + 34, 92], radius=35, fill=(0, 0, 0, 150))
    d.text(((W - tw) / 2, 32), texto, font=f, fill=(235, 225, 255, 255))
    return img


def buho(parpado=False, pico=False):
    """Susurro, el búho presentador del canal."""
    img = Image.new("RGBA", (300, 360), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    cuerpo, ala, panza = (96, 70, 130), (74, 52, 108), (182, 164, 214)
    d.line([(0, 338), (300, 330)], fill=(40, 24, 30), width=18)  # rama
    d.polygon([(58, 118), (66, 28), (124, 92)], fill=cuerpo)
    d.polygon([(242, 118), (234, 28), (176, 92)], fill=cuerpo)
    d.ellipse([38, 60, 262, 330], fill=cuerpo)
    d.ellipse([22, 170, 92, 300], fill=ala)
    d.ellipse([208, 170, 278, 300], fill=ala)
    d.ellipse([86, 168, 214, 322], fill=panza)
    for fila in range(3):
        for k in range(3):
            x, y = 110 + k * 34 + (fila % 2) * 17 - 8, 210 + fila * 30
            d.arc([x, y, x + 24, y + 18], 20, 160, fill=cuerpo, width=4)
    for cx in (108, 192):
        d.ellipse([cx - 50, 100, cx + 50, 200], fill=(250, 246, 255))
        if parpado:
            d.ellipse([cx - 50, 100, cx + 50, 200], fill=cuerpo)
            d.arc([cx - 36, 130, cx + 36, 172], 20, 160, fill=(30, 16, 40), width=6)
        else:
            d.ellipse([cx - 36, 114, cx + 36, 186], fill=(255, 205, 50))
            d.ellipse([cx - 18, 132, cx + 18, 168], fill=(20, 10, 24))
            d.ellipse([cx - 4, 134, cx + 10, 148], fill=(255, 255, 255))
    if pico:
        d.polygon([(132, 186), (168, 186), (150, 204)], fill=(255, 150, 40))
        d.polygon([(138, 212), (162, 212), (150, 232)], fill=(230, 120, 30))
        d.polygon([(138, 204), (162, 204), (162, 212), (138, 212)], fill=(60, 20, 30))
    else:
        d.polygon([(132, 188), (168, 188), (150, 226)], fill=(255, 150, 40))
    for x in (112, 168):
        d.ellipse([x, 316, x + 34, 340], fill=(255, 150, 40))
    return img.resize((290, 348), Image.LANCZOS)


def aviso_suscripcion(acento):
    f = fuente(54)
    t1 = "NUEVA HISTORIA CADA DÍA"
    t2 = "¡SUSCRÍBETE!"
    w = int(max(f.getlength(t1), f.getlength(t2))) + 90
    img = Image.new("RGBA", (W, 170), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    d.rounded_rectangle([(W - w) / 2, 0, (W + w) / 2, 160], radius=36, fill=(255, 255, 255, 235))
    d.text(((W - f.getlength(t1)) / 2, 16), t1, font=f, fill=(30, 10, 40, 255))
    d.text(((W - f.getlength(t2)) / 2, 84), t2, font=f, fill=(200, 30, 60, 255))
    return img


# ----------------------------------------------------------------------------- render

def alfa_sobre(base, rgba, x, y, alfa=1.0):
    """Compone una imagen RGBA (PIL) sobre base (float32 HxWx3) en (x, y)."""
    a = np.asarray(rgba, np.float32)
    h, w = a.shape[:2]
    x0, y0 = max(0, x), max(0, y)
    x1, y1 = min(W, x + w), min(H, y + h)
    if x1 <= x0 or y1 <= y0:
        return
    sub = a[y0 - y:y1 - y, x0 - x:x1 - x]
    al = sub[..., 3:4] / 255.0 * alfa
    base[y0:y1, x0:x1] = base[y0:y1, x0:x1] * (1 - al) + sub[..., :3] * al


def textura_niebla(semilla):
    rng = np.random.default_rng(semilla)
    peq = rng.random((24, 80)).astype(np.float32)
    img = Image.fromarray((peq * 255).astype(np.uint8)).resize((W * 2, 700), Image.BICUBIC)
    img = img.filter(ImageFilter.GaussianBlur(40))
    a = np.asarray(img, np.float32) / 255.0
    a = np.clip((a - 0.35) * 1.8, 0, 1)
    rampa = np.linspace(0, 1, 700, dtype=np.float32)[:, None] ** 1.5
    return a * rampa


def vineta():
    y, x = np.mgrid[0:H, 0:W].astype(np.float32)
    d = np.sqrt(((x - W / 2) / (W * 0.62)) ** 2 + ((y - H / 2) / (H * 0.62)) ** 2)
    return np.clip(1.2 - d ** 2 * 0.55, 0.45, 1)[..., None].astype(np.float32)


class Render:
    def __init__(self, plan):
        self.plan = plan
        self.fondos = []
        for i, e in enumerate(plan["escenas"]):
            img, ojos, pal = escenas.dibujar(e["fondo"], plan["semilla"] + i * 17)
            self.fondos.append((img, ojos, pal))
        self.acento = self.fondos[0][2][3]
        self.niebla = textura_niebla(plan["semilla"])
        self.vin = vineta()
        self.cab = cabecera(plan["cabecera"])
        self.titulo = tarjeta_titulo(plan["titulo"], self.acento)
        self.gancho = tarjeta_titulo(plan["gancho"], (255, 255, 255), 96)
        self.cta = aviso_suscripcion(self.acento)
        self.buhos = {(p, b): buho(p, b) for p in (False, True) for b in (False, True)}
        self.cache_sub = {}
        rng = random.Random(plan["semilla"])
        self.luciernagas = [(rng.uniform(0, W), rng.uniform(H * 0.35, H), rng.uniform(0, 6.28),
                             rng.uniform(0.2, 0.6), rng.uniform(4, 9)) for _ in range(28)]
        r = 22
        yy, xx = np.mgrid[-r:r + 1, -r:r + 1].astype(np.float32)
        self.sprite = np.exp(-(xx ** 2 + yy ** 2) / (2 * 7.0 ** 2))[..., None]
        self.grupos = plan["grupos"]

    def fondo(self, i, t):
        ini, fin = self.plan["escenas"][i]["ini"], self.plan["escenas"][i]["fin"]
        p = min(1, max(0, (t - ini) / max(0.1, fin - ini)))
        img, ojos, pal = self.fondos[i]
        z = 1.0 + 0.07 * p
        cw, ch = escenas.W2 / z / 1.1 * 1.0, escenas.H2 / z / 1.1
        cx = escenas.W2 / 2 + (i % 2 * 2 - 1) * 30 * (p - 0.5)
        cy = escenas.H2 / 2
        caja = (cx - cw / 2, cy - ch / 2, cx + cw / 2, cy + ch / 2)
        arr = np.asarray(img.resize((W, H), Image.BILINEAR, box=caja), np.float32)
        esc = W / cw
        ojos_px = [((ox - caja[0]) * esc, (oy - caja[1]) * esc) for ox, oy in ojos]
        return arr, ojos_px, t - ini

    def ojos(self, base, ojos_px, t_esc, semilla):
        if t_esc < 1.2:
            return
        for k, (x, y) in enumerate(ojos_px):
            fase = (t_esc + k * 1.3 + semilla % 5) % 3.4
            if fase > 3.2:  # parpadeo
                continue
            aparece = min(1, (t_esc - 1.2 - k * 0.8) / 0.6)
            if aparece <= 0:
                continue
            for dx in (-26, 26):
                self.brillo(base, x + dx, y, (255, 230, 90), 1.6 * aparece)
                cx, cy = int(x + dx), int(y)
                if 8 < cx < W - 8 and 8 < cy < H - 8:
                    base[cy - 6:cy + 7, cx - 9:cx + 10] = base[cy - 6:cy + 7, cx - 9:cx + 10] * (1 - aparece) + \
                        np.array([255, 245, 170], np.float32) * aparece

    def brillo(self, base, x, y, color, fuerza):
        r = self.sprite.shape[0] // 2
        x, y = int(x), int(y)
        if x - r < 0 or y - r < 0 or x + r + 1 > W or y + r + 1 > H:
            return
        base[y - r:y + r + 1, x - r:x + r + 1] += self.sprite * np.array(color, np.float32) * fuerza

    def cuadro(self, n):
        t = n / FPS
        esc = self.plan["escenas"]
        i = max(k for k, e in enumerate(esc) if e["ini"] <= t + 1e-6) if t >= esc[0]["ini"] else 0
        base, ojos_px, t_esc = self.fondo(i, t)
        self.ojos(base, ojos_px, t_esc, i)
        fundido = 0.45
        if i + 1 < len(esc) and t > esc[i + 1]["ini"] - fundido:
            a = (t - (esc[i + 1]["ini"] - fundido)) / fundido
            sig, _, _ = self.fondo(i + 1, t)
            base = base * (1 - a) + sig * a
        # niebla que avanza
        off = int((t * 40) % W)
        nb = self.niebla[:, off:off + W]
        base[H - 700:] = base[H - 700:] * (1 - nb[..., None] * 0.35) + 200 * nb[..., None] * 0.35
        # luciérnagas
        for (x, y, f, v, a) in self.luciernagas:
            xx = (x + math.sin(t * v + f) * 60 + t * 12) % W
            yy = y + math.cos(t * v * 0.8 + f) * 50 - t * 8
            yy = H * 0.35 + (yy - H * 0.35) % (H * 0.65)
            fl = 0.5 + 0.5 * math.sin(t * a + f)
            self.brillo(base, xx, yy, (190, 255, 160), 0.9 * fl)
        # parpadeo de luz + viñeta
        parp = 0.95 + 0.05 * math.sin(t * 13.0) * math.sin(t * 3.1)
        base = base * self.vin * parp
        # cabecera
        alfa_sobre(base, self.cab, 0, 60)
        pl = self.plan
        fg = pl["fin_gancho"]
        if t < fg + 0.2:
            a = min(1, (fg + 0.2 - t) / 0.2)
            alfa_sobre(base, self.gancho, 0, int(H * 0.33), a)
        else:
            if t < fg + 2.4:
                a = min(1, (t - fg - 0.2) / 0.2) * min(1, (fg + 2.4 - t) / 0.25)
                alfa_sobre(base, self.titulo, 0, int(H * 0.27), a)
            self.subtitulos(base, t)
        # aviso de suscripción a mitad del video
        if pl["cta"] <= t < pl["cta"] + 3.5:
            a = min(1, (t - pl["cta"]) / 0.15) * min(1, (pl["cta"] + 3.5 - t) / 0.25)
            alfa_sobre(base, self.cta, 0, int(H * 0.43), a)
        # Susurro, el búho presentador
        if t >= fg:
            ap = min(1, (t - fg) / 0.3)
            parp = (t % 3.7) > 3.55
            habla = any(a0 <= t < a1 for a0, a1 in pl["habla_buho"]) and int(t * 9) % 2 == 0
            img = self.buhos[(parp, habla)]
            y = 125 + int(8 * math.sin(t * 2.2)) + int((1 - ap) * -300)
            alfa_sobre(base, img, 28, y, ap)
        base = self.efectos_camara(base, t)
        return np.clip(base, 0, 255).astype(np.uint8)

    def efectos_camara(self, base, t):
        zoom, dx, dy, flash = 0.0, 0, 0, 0.0
        for t0, fuerza, sacude in self.plan["golpes"]:
            if 0 <= t - t0 < 0.8:
                e = math.exp(-(t - t0) * 6)
                zoom = max(zoom, fuerza * e)
                if sacude:
                    dx += int(18 * e * math.sin((t - t0) * 70))
                    dy += int(14 * e * math.cos((t - t0) * 55))
                    flash = max(flash, 0.35 * math.exp(-(t - t0) * 12))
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

    def subtitulos(self, base, t):
        for gi, g in enumerate(self.grupos):
            if g["ini"] <= t < g["fin"]:
                activa = 0
                for k, w in enumerate(g["palabras"]):
                    if t >= w["ini"]:
                        activa = k
                clave = (gi, activa)
                if clave not in self.cache_sub:
                    self.cache_sub = {k: v for k, v in self.cache_sub.items() if k[0] >= gi - 1}
                    self.cache_sub[clave] = imagen_subtitulo([w["w"] for w in g["palabras"]], activa, self.acento)
                img = self.cache_sub[clave]
                pop = min(1, (t - g["ini"]) / 0.12)
                if pop < 1:
                    s = 0.85 + 0.15 * pop
                    img = img.resize((int(img.width * s), int(img.height * s)), Image.BILINEAR)
                alfa_sobre(base, img, (W - img.width) // 2, int(H * 0.60) - img.height // 2)
                return


def render_tramo(args):
    plan, a, b, ruta = args
    r = Render(plan)
    p = subprocess.Popen(["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
                          "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-preset", "veryfast", "-crf", "20",
                          "-pix_fmt", "yuv420p", ruta], stdin=subprocess.PIPE)
    for n in range(a, b):
        p.stdin.write(r.cuadro(n).tobytes())
    p.stdin.close()
    p.wait()
    return ruta


# ----------------------------------------------------------------------------- plan

def agrupar(palabras):
    grupos, act = [], []
    for w in palabras:
        act.append(w)
        corta = re.search(r"[.,!?…:;]$", w["w"])
        if len(act) >= 3 or corta:
            grupos.append(act)
            act = []
    if act:
        grupos.append(act)
    out = []
    for i, g in enumerate(grupos):
        fin = g[-1]["fin"] + 0.25
        if i + 1 < len(grupos):
            fin = min(fin, grupos[i + 1][0]["ini"]) if grupos[i + 1][0]["ini"] - g[-1]["fin"] < 0.6 else fin
        out.append({"ini": g[0]["ini"], "fin": fin, "palabras": g})
    return out


PRESENTACIONES = [
    "Shhh... soy Susurro, y esta historia da un poquito de miedo.",
    "Hola, soy Susurro. Apaga la luz... y escucha.",
    "Soy Susurro, el búho de medianoche. ¿Te atreves a escuchar?",
    "Shhh... acércate. Susurro tiene una historia para ti.",
]


def main():
    hist_ruta = sys.argv[1]
    salida = sys.argv[2] if len(sys.argv) > 2 else os.path.join(
        AQUI, "videos", os.path.splitext(os.path.basename(hist_ruta))[0] + ".mp4")
    h = json.load(open(hist_ruta, encoding="utf-8"))
    semilla = sum(map(ord, h["titulo"]))
    voz = h.get("voz", "ef_dora")
    vel = h.get("velocidad", 1.25)
    global TONO
    TONO = h.get("tono", 1)
    presentacion = h.get("presentacion") or PRESENTACIONES[semilla % len(PRESENTACIONES)]

    lineas = [(h["gancho"], 0.35, "gancho", None, vel * 0.95), (presentacion, 0.45, "buho")]
    for i, e in enumerate(h["escenas"]):
        fr = frases(e["texto"])
        for j, f in enumerate(fr):
            lineas.append((f, 0.5 if j == len(fr) - 1 else 0.22, f"e{i}"))
    lineas.append((h["cierre"], 0.2, "cierre"))
    voz_audio, palabras = sintetizar(lineas, voz, vel)
    dur = len(voz_audio) / SR + 1.0

    def tramo(etq):
        ws = [w for w in palabras if w["etiqueta"] == etq]
        return ws[0]["ini"], ws[-1]["fin"]

    escenas_plan = []
    for i, e in enumerate(h["escenas"]):
        escenas_plan.append({"fondo": e["fondo"], "ini": tramo(f"e{i}")[0] - 0.25, "susto": bool(e.get("susto"))})
    escenas_plan[0]["ini"] = 0.0
    for i in range(len(escenas_plan)):
        escenas_plan[i]["fin"] = escenas_plan[i + 1]["ini"] if i + 1 < len(escenas_plan) else dur
    ini_g, fin_g = tramo("gancho")
    ini_b, fin_b = tramo("buho")
    # aviso de suscripción hacia la mitad, en un hueco entre escenas
    cta = min((e["ini"] for e in escenas_plan[1:] if not e["susto"]), key=lambda x: abs(x - dur * 0.5), default=dur * 0.5)

    golpes = [(0.0, 0.07, False)]
    eventos = [(0.0, "impacto", 0.9), (fin_g + 0.15, "whoosh", 0.6), (fin_g + 0.05, "ulular", 0.55), (cta, "pop", 0.8)]
    for i, e in enumerate(escenas_plan[1:], 1):
        if e["susto"]:
            t0 = tramo(f"e{i}")[0]
            golpes.append((t0, 0.09, True))
            eventos += [(t0 - 1.0, "subida", 0.5), (t0, "susto", 0.85)]
        else:
            eventos.append((e["ini"] + 0.1, "whoosh", 0.35))
    plan = {
        "escenas": escenas_plan, "semilla": semilla, "titulo": h["titulo"], "gancho": h["gancho"],
        "fin_gancho": fin_g, "cta": cta, "habla_buho": [(ini_b, fin_b)], "golpes": golpes,
        "cabecera": h.get("cabecera", "HISTORIAS DE MIEDO PARA NIÑOS"),
        "grupos": agrupar([w for w in palabras if w["etiqueta"] != "gancho"]),
    }

    tmp = tempfile.mkdtemp(prefix="video_")
    m = musica(dur, semilla)
    v = np.zeros_like(m)
    v[:len(voz_audio)] = voz_audio[:len(m)]
    v = v / (np.abs(v).max() + 1e-9) * 0.9
    sf.write(os.path.join(tmp, "voz.wav"), v, SR)
    sf.write(os.path.join(tmp, "musica.wav"), m / (np.abs(m).max() + 1e-9) * 0.9, SR)
    sf.write(os.path.join(tmp, "efectos.wav"), np.clip(sfx.mezclar(eventos, dur), -1, 1), SR)

    total = int(dur * FPS)
    nproc = max(1, min(4, os.cpu_count() or 1))
    cortes = [total * k // nproc for k in range(nproc + 1)]
    tramos = [(plan, cortes[k], cortes[k + 1], os.path.join(tmp, f"t{k}.mp4")) for k in range(nproc)]
    with Pool(nproc) as pool:
        rutas = pool.map(render_tramo, tramos)
    with open(os.path.join(tmp, "lista.txt"), "w") as f:
        for r in rutas:
            f.write(f"file '{r}'\n")
    os.makedirs(os.path.dirname(os.path.abspath(salida)), exist_ok=True)
    subprocess.run([
        "ffmpeg", "-y", "-v", "error", "-f", "concat", "-safe", "0", "-i", os.path.join(tmp, "lista.txt"),
        "-i", os.path.join(tmp, "voz.wav"), "-i", os.path.join(tmp, "musica.wav"), "-i", os.path.join(tmp, "efectos.wav"),
        "-filter_complex",
        f"[1:a]asetrate={int(SR * 2 ** (TONO / 12))},aresample={SR},atempo={2 ** (-TONO / 12):.5f},aresample=48000,asplit=2[vo][sc];"
        "[2:a]aresample=48000,volume=0.30[mu];[3:a]aresample=48000,volume=0.55[fx];"
        "[mu][sc]sidechaincompress=threshold=0.02:ratio=5:attack=15:release=350[duck];"
        "[duck][vo][fx]amix=inputs=3:normalize=0,loudnorm=I=-14:TP=-1.5:LRA=11,aresample=48000[a]",
        "-map", "0:v", "-map", "[a]", "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-shortest",
        "-movflags", "+faststart", salida], check=True)
    print(f"OK {salida} ({dur:.1f} s)")


if __name__ == "__main__":
    main()
