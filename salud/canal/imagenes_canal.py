"""Genera la foto de perfil y el banner del canal de salud mental."""
import math, os, sys
from PIL import Image, ImageDraw, ImageFilter
AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(AQUI, ".."))
import personajes as P
FU = os.path.join(AQUI, "..", "..", "gta6", "fuentes")
from PIL import ImageFont
def fnt(n, s): return ImageFont.truetype(os.path.join(FU, n), s)
OSC = (40, 30, 70)

def degradado(w, h, a, b):
    img = Image.new("RGB", (w, h))
    d = ImageDraw.Draw(img)
    for y in range(h):
        k = y / h
        d.line([(0, y), (w, y)], fill=tuple(int(a[i] + (b[i] - a[i]) * k) for i in range(3)))
    return img

def cerebro(tam):
    """Cerebro sonriente estilo caricatura."""
    S = 4
    t = tam * S
    img = Image.new("RGBA", (t, t), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    rosa, borde = (255, 170, 190), (200, 90, 130)
    lobulos = [(0.30, 0.38, 0.20), (0.50, 0.30, 0.22), (0.70, 0.38, 0.20), (0.24, 0.58, 0.18),
               (0.76, 0.58, 0.18), (0.42, 0.62, 0.22), (0.60, 0.62, 0.22), (0.50, 0.46, 0.25)]
    for x, y, r in lobulos:
        d.ellipse([(x - r) * t - 8 * S, (y - r) * t - 8 * S, (x + r) * t + 8 * S, (y + r) * t + 8 * S], fill=borde)
    for x, y, r in lobulos:
        d.ellipse([(x - r) * t, (y - r) * t, (x + r) * t, (y + r) * t], fill=rosa)
    # surcos
    for pts in ([(0.5, 0.12), (0.47, 0.25), (0.52, 0.36)], [(0.2, 0.42), (0.3, 0.45), (0.33, 0.52)],
                [(0.8, 0.42), (0.7, 0.45), (0.67, 0.52)], [(0.36, 0.22), (0.4, 0.3)], [(0.64, 0.22), (0.6, 0.3)]):
        d.line([(x * t, y * t) for x, y in pts], fill=borde, width=7 * S, joint="curve")
    # cara
    for ex in (0.40, 0.60):
        d.ellipse([(ex - 0.045) * t, 0.47 * t, (ex + 0.045) * t, 0.57 * t], fill=OSC)
        d.ellipse([(ex - 0.02) * t, 0.48 * t, (ex + 0.005) * t, 0.51 * t], fill=(255, 255, 255))
    d.arc([0.42 * t, 0.54 * t, 0.58 * t, 0.67 * t], 15, 165, fill=OSC, width=7 * S)
    for ex in (0.31, 0.69):
        d.ellipse([(ex - 0.045) * t, 0.58 * t, (ex + 0.045) * t, 0.63 * t], fill=(255, 120, 150))
    return img.resize((tam, tam), Image.LANCZOS)

def brillo(img, cx, cy, r, color, alfa):
    g = Image.new("RGBA", img.size, (0, 0, 0, 0))
    ImageDraw.Draw(g).ellipse([cx - r, cy - r, cx + r, cy + r], fill=color + (alfa,))
    return Image.alpha_composite(img, g.filter(ImageFilter.GaussianBlur(r // 3)))

# ---------- foto de perfil 800x800
av = degradado(800, 800, (110, 90, 200), (240, 160, 170)).convert("RGBA")
av = brillo(av, 400, 380, 300, (255, 240, 220), 120)
cb = cerebro(560)
av.alpha_composite(cb, (120, 110))
for (x, y, s) in ((130, 150, 70), (650, 170, 55), (640, 560, 60)):
    e = P.estrella(s, (255, 235, 150)); av.alpha_composite(e, (x - s // 2, y - s // 2))
h = P.corazon(70); av.alpha_composite(h, (150, 560))
av.convert("RGB").save(os.path.join(AQUI, "foto_perfil.png"))

# ---------- banner 2560x1440 (zona segura central 1546x423)
bn = degradado(2560, 1440, (70, 60, 140), (230, 150, 165)).convert("RGBA")
bn = brillo(bn, 1280, 720, 700, (255, 235, 220), 90)
d = ImageDraw.Draw(bn)
cb = cerebro(360)
bn.alpha_composite(cb, (510, 540))
f1, f2 = fnt("BebasNeue-Bold.otf", 170), fnt("Montserrat-Bold.ttf", 52)
d.text((900, 548), "TU MENTE, EXPLICADA", font=f1, fill=(255, 255, 255), stroke_width=4, stroke_fill=OSC)
d.text((906, 735), "Historias cortas sobre tu mente · cada día", font=f2, fill=(255, 240, 225))
for (x, y, s) in ((470, 560, 60), (2040, 600, 70), (2000, 820, 50)):
    e = P.estrella(s, (255, 235, 150)); bn.alpha_composite(e, (x, y))
bn.convert("RGB").save(os.path.join(AQUI, "banner.png"))
print("ok")
