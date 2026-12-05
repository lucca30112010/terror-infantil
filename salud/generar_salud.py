#!/usr/bin/env python3
"""Shorts de divulgación sobre salud mental: estética de calma, voz pausada, piano suave.

Uso:  python3 generar_salud.py guiones/AAAA-MM-DD.json [salida.mp4]

Usa el mismo formato de guion que gta6/generar_gta.py (secciones con elementos: frase, titulo,
parrafo, insignia, nota, opciones...), con estos valores recomendados en el JSON:
  "efectos": "suaves", "tono": 0, "cabecera": "...", "cta": "..."
"""
import math
import os
import random
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(AQUI, "..", "gta6"))
import generar_gta as g  # noqa: E402

W, H, SR = g.W, g.H, g.SR

# ---------------------------------------------------------------- paleta de calma
g.AMARILLO = (255, 216, 160)
g.VERDE = (160, 236, 205)
g.OSCURO = (18, 20, 44)
g.COLORES_CLAVE = [(255, 205, 150), (170, 215, 255), (205, 185, 255), (160, 236, 205)]
g.DEFECTOS_VOZ = ("ef_dora", 0.97)

PALETAS = [
    [(0, (16, 20, 48)), (0.55, (58, 52, 110)), (1, (150, 112, 160))],    # noche lila
    [(0, (20, 34, 70)), (0.55, (92, 86, 150)), (1, (236, 168, 150))],    # amanecer
    [(0, (8, 36, 52)), (0.55, (28, 86, 104)), (1, (132, 186, 182))],     # mar en calma
    [(0, (34, 24, 52)), (0.55, (110, 70, 110)), (1, (232, 150, 130))],   # atardecer
]


def fondo_calma(semilla):
    rng = random.Random(semilla)
    arr = g.degradado(PALETAS[rng.randrange(len(PALETAS))], H)
    return arr, []


def orbe(r, color):
    yy, xx = np.mgrid[-r:r, -r:r].astype(np.float32)
    d2 = (xx ** 2 + yy ** 2) / r ** 2
    a = (np.exp(-d2 / (2 * 0.28 ** 2)) * np.clip(1 - d2, 0, 1) ** 2)[..., None]
    return a * np.array(color, np.float32)


def ondas(semilla):
    rng = random.Random(semilla)
    capas = []
    for k in range(3):
        img = Image.new("RGBA", (W * 2, 520), (0, 0, 0, 0))
        d = ImageDraw.Draw(img)
        amp, base = rng.uniform(30, 55), 160 + k * 110
        ciclos = 2 + k  # periodo que encaja en W para que el bucle no tenga saltos
        pts = [(x, base + amp * math.sin(2 * math.pi * x * ciclos / W + k)) for x in range(0, W * 2 + 10, 10)]
        d.polygon(pts + [(W * 2, 520), (0, 520)], fill=(255, 255, 255, 14 + k * 7))
        capas.append((np.asarray(img.filter(ImageFilter.GaussianBlur(14)), np.float32), 10 + k * 8))
    return capas


class RenderSalud(g.Render):
    def __init__(self, plan):
        super().__init__(plan)
        rng = random.Random(plan["semilla"])
        cols = [(255, 190, 170), (170, 200, 255), (210, 180, 255), (170, 240, 220)]
        self.orbes = [(orbe(rng.randrange(260, 380), cols[k % 4]), rng.uniform(0, W), rng.uniform(150, H * 0.75),
                       rng.uniform(0.03, 0.07), rng.uniform(0, 6.28), rng.uniform(0.16, 0.26)) for k in range(5)]
        self.respira = orbe(520, (255, 235, 220))
        self.ondas = ondas(plan["semilla"])

    def fondo_cuadro(self, t):
        base = self.bg.copy()
        # orbes de luz que flotan despacio
        for spr, x0, y0, vel, fase, fuerza in self.orbes:
            r = spr.shape[0] // 2
            x = int(x0 + math.sin(t * vel * 2 * math.pi + fase) * 140)
            y = int(y0 + math.cos(t * vel * 1.6 * math.pi + fase) * 90)
            self._sumar(base, spr * fuerza, x - r, y - r)
        # luz central que "respira" (ciclo de 8 s)
        resp = 0.12 + 0.12 * (0.5 - 0.5 * math.cos(2 * math.pi * t / 8))
        r = self.respira.shape[0] // 2
        self._sumar(base, self.respira * resp, W // 2 - r, int(H * 0.42) - r)
        # olas suaves abajo
        for capa, vel in self.ondas:
            off = int(t * vel) % W
            trozo = capa[:, off:off + W]
            al = trozo[..., 3:4] / 255.0
            base[H - 520:] = base[H - 520:] * (1 - al) + trozo[..., :3] * al
        return base

    @staticmethod
    def _sumar(base, spr, x, y):
        h, w = spr.shape[:2]
        x0, y0, x1, y1 = max(0, x), max(0, y), min(W, x + w), min(H, y + h)
        if x1 > x0 and y1 > y0:
            base[y0:y1, x0:x1] += spr[y0 - y:y1 - y, x0 - x:x1 - x]


def musica_calma(dur, semilla):
    """Piano suave con acordes abiertos y un colchón de fondo."""
    rng = np.random.default_rng(semilla)
    n = int(dur * SR)
    out = np.zeros(n)
    progs = [
        [[261.63, 329.63, 392.0, 493.88], [220.0, 261.63, 329.63, 392.0], [174.61, 220.0, 261.63, 329.63], [196.0, 246.94, 293.66, 392.0]],
        [[220.0, 261.63, 329.63, 392.0], [174.61, 220.0, 261.63, 329.63], [261.63, 329.63, 392.0, 493.88], [196.0, 246.94, 293.66, 349.23]],
    ]
    prog = progs[int(rng.integers(len(progs)))]
    compas = 4.0

    def piano(f, ini, vol):
        s = int(ini * SR)
        L = min(int(SR * 3.5), n - s)
        if L <= 0:
            return
        t = np.arange(L) / SR
        x = sum(np.sin(2 * np.pi * f * k * t * (1 + 0.0004 * k * k)) * np.exp(-t * (1.2 + 0.9 * k)) / k ** 1.4
                for k in range(1, 6))
        out[s:s + L] += x * np.minimum(1, t / 0.004) * vol

    for c in range(int(dur / compas) + 1):
        ac = prog[c % 4]
        t0 = c * compas
        piano(ac[0] / 2, t0, 0.10)
        orden = [0, 1, 2, 3, 2, 1, 2, 3]
        for i, j in enumerate(orden):
            piano(ac[j] * 2, t0 + i * 0.5 + rng.uniform(0, 0.02), 0.035 if i else 0.05)
        # colchón
        s, L = int(t0 * SR), int(compas * SR)
        L = min(L, n - s)
        if L > 0:
            t = np.arange(L) / SR
            pad = sum(np.sin(2 * np.pi * f * t) for f in ac) * 0.012
            out[s:s + L] += pad * np.sin(np.pi * t / compas)
    for retardo, gan in ((0.37, 0.3), (0.71, 0.18), (1.13, 0.1)):
        d = int(retardo * SR)
        out[d:] += out[:-d] * gan
    t = np.arange(n) / SR
    return (out * np.minimum(1, np.minimum(t / 1.5, (dur - t) / 2.5))).astype(np.float32)


g.fondo = fondo_calma
g.Render = RenderSalud
g.MUSICA = musica_calma

if __name__ == "__main__":
    if len(sys.argv) == 2:
        nombre = os.path.splitext(os.path.basename(sys.argv[1]))[0] + ".mp4"
        sys.argv.append(os.path.join(AQUI, "videos", nombre))
    g.main()
