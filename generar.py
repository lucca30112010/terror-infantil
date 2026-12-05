#!/usr/bin/env python3
"""Genera un Short vertical (1080x1920) de una historia de miedo para niños.

Uso:  python3 generar.py historias/AAAA-MM-DD.json  [salida.mp4]

La historia es un JSON con:
  titulo        texto corto que se lee al principio (gancho)
  escenas       lista de {"fondo": bosque|casa|habitacion|escuela|desvan|parque, "texto": "..."}
  cierre        frase final (p. ej. "¿Te dio miedo? Suscríbete para otra historia mañana.")
  voz           opcional: ef_dora (por defecto), em_alex, em_santa
  titulo_youtube, descripcion, etiquetas   (los usa subir.py, no este script)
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

W, H, FPS = 1080, 1920, 30
SR = 24000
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
    for texto, pausa, etiqueta in lineas:
        a, sr = k.create(texto, voice=voz, speed=velocidad, lang="es")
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


def tarjeta_titulo(titulo, acento):
    f = fuente(118)
    lineas = envolver(titulo.upper(), f, 940)
    alto = 140 * len(lineas) + 120
    img = Image.new("RGBA", (W, alto), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    d.rounded_rectangle([30, 0, W - 30, alto], radius=50, fill=(8, 2, 18, 185))
    for i, l in enumerate(lineas):
        x = (W - f.getlength(l)) / 2
        d.text((x, 60 + i * 140), l, font=f, fill=acento + (255,), stroke_width=8, stroke_fill=(0, 0, 0, 255))
    return img


def cabecera(texto):
    f = fuente(44, FUENTE_TXT)
    img = Image.new("RGBA", (W, 110), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    tw = f.getlength(texto)
    d.rounded_rectangle([(W - tw) / 2 - 34, 22, (W + tw) / 2 + 34, 92], radius=35, fill=(0, 0, 0, 150))
    d.text(((W - tw) / 2, 32), texto, font=f, fill=(235, 225, 255, 255))
    return img


# ----------------------------------------------------------------------------- render

def alfa_sobre(base, rgba, x, y):
    """Compone una imagen RGBA (PIL) sobre base (float32 HxWx3) en (x, y)."""
    a = np.asarray(rgba, np.float32)
    h, w = a.shape[:2]
    x0, y0 = max(0, x), max(0, y)
    x1, y1 = min(W, x + w), min(H, y + h)
    if x1 <= x0 or y1 <= y0:
        return
    sub = a[y0 - y:y1 - y, x0 - x:x1 - x]
    al = sub[..., 3:4] / 255.0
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
        # título al inicio
        if t < self.plan["fin_titulo"] + 0.3:
            a = min(1, t / 0.3) * min(1, (self.plan["fin_titulo"] + 0.3 - t) / 0.3)
            img = self.titulo
            if a < 1:
                img = img.copy()
                img.putalpha(img.getchannel("A").point(lambda v: int(v * a)))
            alfa_sobre(base, img, 0, int(H * 0.36))
        else:
            self.subtitulos(base, t)
        return np.clip(base, 0, 255).astype(np.uint8)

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


def main():
    hist_ruta = sys.argv[1]
    salida = sys.argv[2] if len(sys.argv) > 2 else os.path.join(
        AQUI, "videos", os.path.splitext(os.path.basename(hist_ruta))[0] + ".mp4")
    h = json.load(open(hist_ruta, encoding="utf-8"))
    semilla = sum(map(ord, h["titulo"]))
    voz = h.get("voz", "ef_dora")

    lineas = [(h["titulo"], 0.7, "titulo")]
    for i, e in enumerate(h["escenas"]):
        fr = frases(e["texto"])
        for j, f in enumerate(fr):
            lineas.append((f, 0.65 if j == len(fr) - 1 else 0.28, f"e{i}"))
    lineas.append((h["cierre"], 0.3, "cierre"))
    voz_audio, palabras = sintetizar(lineas, voz, h.get("velocidad", 0.95))
    dur = len(voz_audio) / SR + 1.2

    escenas_plan = []
    for i, e in enumerate(h["escenas"]):
        ws = [w for w in palabras if w["etiqueta"] == f"e{i}"]
        escenas_plan.append({"fondo": e["fondo"], "ini": ws[0]["ini"] - 0.3})
    escenas_plan[0]["ini"] = 0.0
    for i in range(len(escenas_plan)):
        escenas_plan[i]["fin"] = escenas_plan[i + 1]["ini"] if i + 1 < len(escenas_plan) else dur
    fin_titulo = max(w["fin"] for w in palabras if w["etiqueta"] == "titulo")
    plan = {
        "escenas": escenas_plan, "semilla": semilla, "titulo": h["titulo"], "fin_titulo": fin_titulo,
        "cabecera": h.get("cabecera", "HISTORIAS DE MIEDO PARA NIÑOS"),
        "grupos": agrupar([w for w in palabras if w["etiqueta"] != "titulo"]),
    }

    tmp = tempfile.mkdtemp(prefix="video_")
    # audio: voz + música con la música agachada bajo la voz
    m = musica(dur, semilla)
    v = np.zeros_like(m)
    v[:len(voz_audio)] = voz_audio[:len(m)]
    v = v / (np.abs(v).max() + 1e-9) * 0.9
    sf.write(os.path.join(tmp, "voz.wav"), v, SR)
    sf.write(os.path.join(tmp, "musica.wav"), m / (np.abs(m).max() + 1e-9) * 0.9, SR)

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
        "-i", os.path.join(tmp, "voz.wav"), "-i", os.path.join(tmp, "musica.wav"),
        "-filter_complex",
        "[1:a]aresample=48000,asplit=2[vo][sc];[2:a]aresample=48000,volume=0.30[mu];"
        "[mu][sc]sidechaincompress=threshold=0.02:ratio=5:attack=15:release=350[duck];"
        "[duck][vo]amix=inputs=2:normalize=0,loudnorm=I=-14:TP=-1.5:LRA=11,aresample=48000[a]",
        "-map", "0:v", "-map", "[a]", "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-shortest",
        "-movflags", "+faststart", salida], check=True)
    print(f"OK {salida} ({dur:.1f} s)")


if __name__ == "__main__":
    main()
