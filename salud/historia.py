#!/usr/bin/env python3
"""Historias animadas de salud mental con personajes caricaturescos.

Uso:  python3 historia.py guiones/nombre.json [salida.mp4]

Formato del guion (JSON):
{
  "cabecera": "TU MENTE, EXPLICADA",
  "cta": "UNA IDEA PARA TU MENTE CADA DÍA · SÍGUENOS",
  "narrador": {"voz": "ef_dora", "vel": 0.97, "tono": 0},
  "personajes": {
    "marta": {"peinado": "largo", "piel": 1, "pelo": 1, "ropa": 4, "pantalon": 0, "gafas": false,
              "voz": "ef_dora", "vel": 1.08, "tono": 3}
  },
  "escenas": [
    {"fondo": "oficina",                       # habitacion, habitacion_noche, oficina, calle, parque, cocina
     "personajes": [{"id": "marta", "x": 340, "cara": "neutral"}],
     "lineas": [
       {"quien": "narrador", "texto": "...", "tarjeta": "TEXTO GRANDE", "nota": "texto pequeño"},
       {"quien": "marta", "texto": "...", "pensamiento": true,
        "caras": {"marta": "triste"}, "poses": {"marta": "cara"},
        "icono": {"tipo": "nube|corazones|estrellas|bombilla|zzz", "sobre": "marta"}}
     ]}
  ]
}
El narrador sale con subtítulos palabra a palabra; los personajes hablan con bocadillos y mueven la boca.
Caras: feliz, neutral, triste, preocupado, sorprendido, pensativo, enfadado.
Poses: normal, arriba, abiertos, cara, escribe.
"""
import json
import math
import os
import subprocess
import sys
import tempfile
from multiprocessing import Pool

import numpy as np
import soundfile as sf
from PIL import Image, ImageDraw, ImageFilter

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, AQUI)
import generar_salud as gs  # noqa: E402  (también configura generar_gta con la paleta de calma)
import personajes as P  # noqa: E402

g = gs.g
sfx = g.sfx
W, H, FPS, SR = g.W, g.H, g.FPS, g.SR
EXTRA = os.path.join(AQUI, "..", "gta6", "fuentes", "Montserrat-ExtraBold.ttf")
ESC = 1.1                       # escala de los personajes
PIES_Y = 1560                   # altura de los pies en pantalla
SPR_W, SPR_H = int(420 * ESC), int(720 * ESC)
CABEZA_Y = PIES_Y - int((710 - 165) * ESC)
BOC_ABAJO = CABEZA_Y - int(135 * ESC)  # donde acaba la punta del bocadillo
AMARILLO = (255, 214, 120)


# ----------------------------------------------------------------------------- audio

def sintetizar(lineas):
    """lineas: [(texto, voz, vel, tono, pausa)] -> audio, [(ini, fin)]."""
    from kokoro_onnx import Kokoro
    g.asegurar_modelos()
    k = Kokoro(os.path.join(g.MODELOS, "kokoro-v1.0.onnx"), os.path.join(g.MODELOS, "voices-v1.0.bin"))
    tmp = tempfile.mkdtemp(prefix="voz_")
    t = 0.25
    trozos, tiempos = [np.zeros(int(SR * t), np.float32)], []
    for i, (texto, voz, vel, tono, pausa) in enumerate(lineas):
        a, _ = k.create(texto, voice=voz, speed=vel, lang="es")
        idx = np.where(np.abs(a) > 0.012)[0]
        a = a[max(0, idx[0] - 200): idx[-1] + 400].astype(np.float32)
        if tono:
            ent, sal = os.path.join(tmp, f"{i}.wav"), os.path.join(tmp, f"{i}_t.wav")
            sf.write(ent, a, SR)
            subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", ent, "-af",
                            f"asetrate={int(SR * 2 ** (tono / 12))},aresample={SR},atempo={2 ** (-tono / 12):.5f}",
                            "-ar", str(SR), sal], check=True)
            a = sf.read(sal, dtype="float32")[0]
        a = a / (np.abs(a).max() + 1e-9) * 0.9
        d = len(a) / SR
        tiempos.append((t, t + d))
        trozos += [a, np.zeros(int(SR * pausa), np.float32)]
        t += d + pausa
    return np.concatenate(trozos), tiempos


# ----------------------------------------------------------------------------- piezas gráficas

def tarjeta(texto, tam=84):
    f = g.fnt(g.BEBAS, tam)
    lineas = g.envolver(texto, f, 880)
    lh = int(tam * 1.02)
    ancho = int(max(f.getlength(l) for l in lineas)) + 90
    alto = lh * len(lineas) + 46
    img = Image.new("RGBA", (W, alto + 40), (0, 0, 0, 0))
    sombra = Image.new("RGBA", img.size, (0, 0, 0, 0))
    x0 = (W - ancho) // 2
    ImageDraw.Draw(sombra).rounded_rectangle([x0 + 6, 18, x0 + ancho + 6, alto + 18], radius=34, fill=(0, 0, 0, 110))
    img = Image.alpha_composite(img, sombra.filter(ImageFilter.GaussianBlur(8)))
    d = ImageDraw.Draw(img)
    d.rounded_rectangle([x0, 8, x0 + ancho, alto + 8], radius=34, fill=(255, 250, 240), outline=P.OSCURO, width=6)
    for i, l in enumerate(lineas):
        d.text(((W - f.getlength(l)) / 2, 30 + i * lh), l, font=f, fill=(90, 60, 160))
    return img


def nota_img(texto):
    f = g.fnt(g.MONT, 30)
    lineas = g.envolver(texto, f, 900)
    img = Image.new("RGBA", (W, 42 * len(lineas) + 24), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    anch = int(max(f.getlength(l) for l in lineas)) + 40
    d.rounded_rectangle([(W - anch) // 2, 0, (W + anch) // 2, img.height], radius=18, fill=(20, 20, 40, 170))
    for i, l in enumerate(lineas):
        d.text(((W - f.getlength(l)) / 2, 10 + i * 42), l, font=f, fill=(240, 240, 250))
    return img


class Subtitulo:
    """Texto del narrador con la palabra actual resaltada."""

    def __init__(self, texto):
        self.f = g.fnt(EXTRA, 60)
        self.palabras = texto.split()
        lineas, act = [], []
        for i, w in enumerate(self.palabras):
            prueba = " ".join(self.palabras[j] for j in act + [i])
            if act and self.f.getlength(prueba) > 900:
                lineas.append(act)
                act = []
            act.append(i)
        lineas.append(act)
        self.lineas = lineas
        pesos = np.array([len(w) + 2 for w in self.palabras], float)
        self.cortes = np.concatenate([[0], np.cumsum(pesos) / pesos.sum()])
        self.cache = {}

    def palabra(self, p):
        return int(np.searchsorted(self.cortes, p, side="right") - 1)

    def img(self, actual):
        if actual not in self.cache:
            lh = 78
            alto = lh * len(self.lineas) + 40
            img = Image.new("RGBA", (W, alto), (0, 0, 0, 0))
            d = ImageDraw.Draw(img)
            anch = max(self.f.getlength(" ".join(self.palabras[i] for i in l)) for l in self.lineas) + 70
            d.rounded_rectangle([(W - anch) // 2, 0, (W + anch) // 2, alto], radius=30, fill=(25, 22, 50, 200))
            esp = self.f.getlength(" ")
            for k, l in enumerate(self.lineas):
                x = (W - self.f.getlength(" ".join(self.palabras[i] for i in l))) / 2
                for i in l:
                    w = self.palabras[i]
                    col = AMARILLO if i == actual else (255, 255, 255)
                    d.text((x, 20 + k * lh), w, font=self.f, fill=col, stroke_width=2, stroke_fill=(25, 22, 50))
                    x += self.f.getlength(w) + esp
            self.cache[actual] = img
        return self.cache[actual]


def texto_zzz():
    f = g.fnt(g.BEBAS, 90)
    img = Image.new("RGBA", (260, 200), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    for k, (x, y, s) in enumerate(((20, 120, 50), (90, 60, 70), (170, 0, 90))):
        d.text((x, y), "Z", font=g.fnt(g.BEBAS, s), fill=(235, 235, 255), stroke_width=3, stroke_fill=P.OSCURO)
    return img


# ----------------------------------------------------------------------------- render

def a_np(img):
    return np.asarray(img, np.float32)


class Render:
    def __init__(self, plan):
        self.plan = plan
        self.fondos = {}
        self.sprites = {}
        self.estilos = plan["estilos"]
        self.cab = g.bloque_texto(plan["cabecera"].upper(), g.BEBAS, 46, (255, 255, 255), sombra=True)
        self.cta = g.elemento_img({"tipo": "insignia", "texto": plan["cta_texto"]})
        self.subs = {i: Subtitulo(l["texto"]) for i, l in enumerate(plan["lineas"]) if l["quien"] == "narrador"}
        self.tarjetas = {i: tarjeta(l["tarjeta"]) for i, l in enumerate(plan["lineas"]) if l.get("tarjeta")}
        self.notas = {i: nota_img(l["nota"]) for i, l in enumerate(plan["lineas"]) if l.get("nota")}
        f = g.fnt(g.MONT, 50)
        self.bocadillos = {i: P.bocadillo(l["texto"], f, 820, l.get("pensamiento", False))
                           for i, l in enumerate(plan["lineas"]) if l["quien"] != "narrador"}
        bom = P.bombilla()
        self.iconos = {"nube": P.nube_tormenta(0.8), "bombilla": bom.resize((140, 168), Image.LANCZOS), "zzz": texto_zzz(),
                       "corazon": P.corazon(70), "estrella": P.estrella(80)}

    def fondo(self, si):
        if si not in self.fondos:
            e = self.plan["escenas"][si]
            self.fondos[si] = a_np(P.fondo(e["fondo"], self.plan["semilla"] + si).convert("RGB"))
        return self.fondos[si]

    def sprite(self, pid, cara, parp, boca, pose):
        k = (pid, cara, parp, boca, pose)
        if k not in self.sprites:
            im = P.personaje(self.estilos[pid], cara, parp, boca, pose).resize((SPR_W, SPR_H), Image.LANCZOS)
            self.sprites[k] = im
        return self.sprites[k]

    def cuadro(self, n):
        t = n / FPS
        pl = self.plan
        si = max(i for i, e in enumerate(pl["escenas"]) if e["ini"] <= t or i == 0)
        esc = pl["escenas"][si]
        base = self.fondo(si).copy()
        lineas = [i for i in esc["idx"] if pl["lineas"][i]["ini"] - 0.05 <= t]
        actual = next((i for i in reversed(lineas) if t < pl["lineas"][i]["fin"] + 0.35), None)

        # estado de caras/poses acumulado en la escena
        caras = {p["id"]: p.get("cara", "neutral") for p in esc["personajes"]}
        poses = {p["id"]: p.get("pose") for p in esc["personajes"]}
        for i in lineas:
            caras.update(pl["lineas"][i].get("caras", {}))
            poses.update(pl["lineas"][i].get("poses", {}))
        hablando = None
        if actual is not None and pl["lineas"][actual]["quien"] != "narrador" and t < pl["lineas"][actual]["fin"]:
            hablando = pl["lineas"][actual]["quien"]

        # personajes
        pos = {}
        for k, p in enumerate(esc["personajes"]):
            pid = p["id"]
            fase = k * 1.7
            bob = int(5 * math.sin(t * 2.4 + fase))
            parp = (t + fase) % 3.6 < 0.13
            boca = pid == hablando and not pl["lineas"][actual].get("pensamiento") and pl["env"][min(n, len(pl["env"]) - 1)] > 0.05
            spr = self.sprite(pid, caras[pid], parp, boca, poses[pid])
            x = p["x"] - SPR_W // 2
            y = PIES_Y - int(710 * ESC) + bob
            # sombra en el suelo
            g.alfa_sobre(base, pl["sombra"], p["x"] - 110, PIES_Y - 22, 1.0)
            g.alfa_sobre(base, spr, x, y)
            pos[pid] = (p["x"], CABEZA_Y + bob)

        # iconos (desde su línea hasta el final de la escena)
        techo = {}  # parte más alta ocupada por un icono sobre cada personaje
        for i in lineas:
            ic = pl["lineas"][i].get("icono")
            if not ic or ic["sobre"] not in pos:
                continue
            cx, cy = pos[ic["sobre"]]
            dt = t - pl["lineas"][i]["ini"]
            ap = min(1, dt / 0.3)
            if ic["tipo"] in ("nube", "bombilla", "zzz"):
                im = self.iconos[ic["tipo"]]
                es = 0.6 + 0.4 * (1 - (1 - ap) ** 3)
                if ic["tipo"] == "bombilla":
                    es *= 1 + 0.05 * math.sin(t * 6)
                im2 = im.resize((max(1, int(im.width * es)), max(1, int(im.height * es))), Image.BILINEAR)
                dy = int(8 * math.sin(t * 2))
                yi = cy - int(125 * ESC) - im2.height + dy
                g.alfa_sobre(base, im2, cx - im2.width // 2 + (60 if ic["tipo"] == "zzz" else 0), yi, ap)
                techo[ic["sobre"]] = min(techo.get(ic["sobre"], 9999), cy - int(125 * ESC) - im.height - 10)
            else:  # corazones / estrellas que suben alrededor de la cabeza
                im = self.iconos["corazon" if ic["tipo"] == "corazones" else "estrella"]
                for j in range(5):
                    ciclo = ((dt * 0.55 + j / 5) % 1.0)
                    if dt < j * 0.12:
                        continue
                    xx = cx + int(math.sin(j * 2.3) * 190) + int(14 * math.sin(t * 3 + j))
                    yy = cy - 40 - int(ciclo * 320)
                    a = min(1, ciclo * 5) * min(1, (1 - ciclo) * 3)
                    g.alfa_sobre(base, im, xx - im.width // 2, yy, a)

        # bocadillo del que habla
        if actual is not None and pl["lineas"][actual]["quien"] != "narrador":
            L = pl["lineas"][actual]
            b = self.bocadillos[actual]
            cx = pos.get(L["quien"], (W // 2, 0))[0]
            dt, resto = t - L["ini"], L["fin"] + 0.35 - t
            ap = min(1, dt / 0.18) * min(1, resto / 0.2)
            es = 0.75 + 0.25 * min(1, dt / 0.18)
            bb = b.resize((max(1, int(b.width * es)), max(1, int(b.height * es))), Image.BILINEAR) if es < 1 else b
            x = int(min(max(20, cx - bb.width // 2), W - 20 - bb.width))
            abajo = min(BOC_ABAJO, techo.get(L["quien"], 9999))
            g.alfa_sobre(base, bb, x, abajo - bb.height, ap)

        # narrador: subtítulo + tarjeta + nota
        if actual is not None and pl["lineas"][actual]["quien"] == "narrador":
            L = pl["lineas"][actual]
            dur = L["fin"] - L["ini"]
            p = min(0.999, max(0, (t - L["ini"]) / dur))
            sub = self.subs[actual]
            resto = L["fin"] + 0.35 - t
            ap = min(1, (t - L["ini"] + 0.05) / 0.15) * min(1, resto / 0.2)
            img = sub.img(sub.palabra(p) if t < L["fin"] else -1)
            g.alfa_sobre(base, img, 0, 235, ap)
            y_t = 235 + img.height + 25
            if actual in self.tarjetas:
                tj = self.tarjetas[actual]
                a2 = min(1, (t - L["ini"]) / 0.22)
                es = 0.7 + 0.3 * (1 - (1 - a2) ** 3) + 0.05 * math.sin(a2 * math.pi)
                tj2 = tj.resize((max(1, int(W * es)), max(1, int(tj.height * es))), Image.BILINEAR) if a2 < 1 else tj
                g.alfa_sobre(base, tj2, (W - tj2.width) // 2, y_t, a2 * min(1, resto / 0.2))
                y_t += tj.height + 10
            if actual in self.notas:
                g.alfa_sobre(base, self.notas[actual], 0, y_t, ap)

        g.alfa_sobre(base, self.cab, 0, 70)
        c = pl["cta"]
        if c <= t < c + 3.5:
            a = min(1, (t - c) / 0.15) * min(1, (c + 3.5 - t) / 0.25)
            g.alfa_sobre(base, self.cta, 0, 128, a)

        base = self.camara(base, t, esc)
        # transición entre escenas (destello suave)
        if si > 0 and t - esc["ini"] < 0.3:
            f = 1 - (t - esc["ini"]) / 0.3
            base = base * (1 - 0.8 * f) + np.array((255, 248, 240), np.float32) * 0.8 * f
        return np.clip(base, 0, 255).astype(np.uint8)

    def camara(self, base, t, esc):
        """Zoom lento dentro de cada escena + golpes de cámara."""
        prog = (t - esc["ini"]) / max(0.1, esc["fin"] - esc["ini"])
        zoom = 0.045 * prog
        for t0, fuerza in self.plan["golpes"]:
            if 0 <= t - t0 < 0.8:
                zoom += fuerza * math.exp(-(t - t0) * 6)
        if zoom < 0.002:
            return base
        img = Image.fromarray(np.clip(base, 0, 255).astype(np.uint8))
        z = 1 + zoom
        cw, ch = W / z, H / z
        x0, y0 = (W - cw) / 2, (H - ch) * 0.55
        return np.asarray(img.resize((W, H), Image.BILINEAR, box=(x0, y0, x0 + cw, y0 + ch)), np.float32)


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


def sombra_suelo():
    img = Image.new("RGBA", (220, 44), (0, 0, 0, 0))
    ImageDraw.Draw(img).ellipse([0, 0, 220, 44], fill=(0, 0, 0, 70))
    return img.filter(ImageFilter.GaussianBlur(5))


# ----------------------------------------------------------------------------- plan

def estilo(d):
    def elegir(lista, v, defecto):
        if isinstance(v, (list, tuple)):
            return tuple(v)
        return lista[v if v is not None else defecto]
    return {"piel": elegir(P.PIEL, d.get("piel"), 0), "pelo": elegir(P.PELO, d.get("pelo"), 0),
            "ropa": elegir(P.ROPA, d.get("ropa"), 0), "pantalon": elegir(P.PANTALON, d.get("pantalon"), 0),
            "peinado": d.get("peinado", "corto"), "gafas": d.get("gafas", False)}


def main():
    ruta = sys.argv[1]
    salida = sys.argv[2] if len(sys.argv) > 2 else os.path.join(
        AQUI, "videos", os.path.splitext(os.path.basename(ruta))[0] + ".mp4")
    gu = json.load(open(ruta, encoding="utf-8"))
    semilla = sum(map(ord, json.dumps(gu["escenas"], ensure_ascii=False)[:400]))
    narr = {"voz": "ef_dora", "vel": 0.97, "tono": 0, **gu.get("narrador", {})}
    pers = gu["personajes"]

    lineas, escenas = [], []
    for e in gu["escenas"]:
        e = dict(e)
        e["idx"] = []
        for l in e["lineas"]:
            e["idx"].append(len(lineas))
            lineas.append(dict(l))
        escenas.append(e)
    entrada = []
    for i, l in enumerate(lineas):
        v = narr if l["quien"] == "narrador" else {"voz": "ef_dora", "vel": 1.05, "tono": 0, **pers[l["quien"]]}
        ultima_escena = any(e["idx"][-1] == i for e in escenas)
        pausa = l.get("pausa", 0.55 if ultima_escena else 0.28)
        voz_txt = l.get("voz", l["texto"])
        entrada.append((voz_txt, v["voz"], v["vel"], v["tono"], pausa))
    audio, tiempos = sintetizar(entrada)
    dur = len(audio) / SR + 1.2
    for l, (a, b) in zip(lineas, tiempos):
        l["ini"], l["fin"] = a, b
    for k, e in enumerate(escenas):
        e["ini"] = 0.0 if k == 0 else lineas[e["idx"][0]]["ini"] - 0.2
    for k, e in enumerate(escenas):
        e["fin"] = escenas[k + 1]["ini"] if k + 1 < len(escenas) else dur
        del e["lineas"]
    lineas[0]["ini"] = 0.0  # el gancho se ve desde el primer fotograma

    # envolvente de la voz por fotograma (para mover la boca)
    nf = int(dur * FPS) + 2
    hop = SR // FPS
    env = np.array([np.sqrt(np.mean(audio[k * hop:(k + 1) * hop] ** 2)) if k * hop < len(audio) else 0 for k in range(nf)])
    env = env / (env.max() + 1e-9)
    # alterna abierta/cerrada para que se note el habla
    env = env * (np.arange(nf) % 4 < 2) + env * 0.3 * (np.arange(nf) % 4 >= 2)

    eventos, golpes = [(0.0, "campana", 0.55)], [(0.0, 0.05)]
    for k, e in enumerate(escenas):
        if k:
            eventos.append((e["ini"], "whoosh", 0.35))
    for i, l in enumerate(lineas):
        if l["quien"] != "narrador":
            eventos.append((l["ini"], "pop", 0.35))
        if l.get("tarjeta") and i:
            eventos.append((l["ini"], "campana", 0.4))
        ic = (l.get("icono") or {}).get("tipo")
        if ic == "nube":
            eventos.append((l["ini"], "impacto", 0.35))
            golpes.append((l["ini"], 0.04))
        elif ic == "bombilla":
            eventos.append((l["ini"], "ding", 0.45))
        elif ic in ("corazones", "estrellas"):
            eventos.append((l["ini"], "subida", 0.12))
    inicios = [e["ini"] for e in escenas[1:]]
    cta = min(inicios, key=lambda x: abs(x - dur * 0.5)) + 1.0 if inicios else dur * 0.5
    eventos.append((cta, "pop", 0.5))

    plan = {"escenas": escenas, "lineas": lineas, "semilla": semilla, "env": env.tolist(),
            "estilos": {k: estilo(v) for k, v in pers.items()}, "cabecera": gu.get("cabecera", "TU MENTE, EXPLICADA"),
            "cta_texto": gu.get("cta", "UNA IDEA PARA TU MENTE CADA DÍA · SÍGUENOS"), "cta": cta,
            "golpes": golpes, "sombra": sombra_suelo()}

    tmp = tempfile.mkdtemp(prefix="historia_")
    m = gs.musica_calma(dur, semilla)
    vv = np.zeros_like(m)
    vv[:min(len(audio), len(m))] = audio[:len(m)]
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
        "[1:a]aresample=48000,asplit=2[vo][sc];"
        "[2:a]aresample=48000,volume=0.40[mu];[3:a]aresample=48000,volume=0.5[fx];"
        "[mu][sc]sidechaincompress=threshold=0.02:ratio=4:attack=15:release=300[duck];"
        "[duck][vo][fx]amix=inputs=3:normalize=0,loudnorm=I=-14:TP=-1.5:LRA=11,aresample=48000[a]",
        "-map", "0:v", "-map", "[a]", "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-shortest",
        "-movflags", "+faststart", salida], check=True)
    print(f"OK {salida} ({dur:.1f} s)")


if __name__ == "__main__":
    main()
