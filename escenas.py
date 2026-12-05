"""Fondos ilustrados (estilo cartoon nocturno, apto para niños) dibujados con PIL.

Cada función devuelve (imagen RGB de W2xH2, lista de posiciones de "ojos" para animar).
Se dibujan un poco más grandes que el video para poder hacer zoom lento.
"""
import math
import random
from PIL import Image, ImageDraw, ImageFilter

W2, H2 = 1188, 2112  # 10 % mayor que 1080x1920

PALETAS = [
    # cielo arriba, cielo abajo, siluetas, acento
    ((18, 10, 48), (88, 38, 120), (12, 6, 26), (255, 214, 90)),
    ((6, 22, 44), (30, 90, 110), (4, 12, 22), (170, 255, 200)),
    ((24, 8, 40), (120, 40, 90), (14, 4, 22), (255, 170, 80)),
]


def degradado(w, h, top, bottom):
    img = Image.new("RGB", (w, h))
    d = ImageDraw.Draw(img)
    for y in range(h):
        t = y / (h - 1)
        c = tuple(int(top[i] * (1 - t) + bottom[i] * t) for i in range(3))
        d.line([(0, y), (w, y)], fill=c)
    return img


def resplandor(img, xy, r, color, fuerza=0.55):
    capa = Image.new("RGBA", img.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(capa)
    x, y = xy
    for k in range(12, 0, -1):
        rr = r * (1 + k * 0.35)
        a = int(255 * fuerza * (1 - k / 13) ** 2 * 0.35)
        d.ellipse([x - rr, y - rr, x + rr, y + rr], fill=color + (a,))
    capa = capa.filter(ImageFilter.GaussianBlur(r * 0.6))
    img.paste(Image.alpha_composite(img.convert("RGBA"), capa).convert("RGB"))


def cielo(rng, pal, luna=True):
    img = degradado(W2, H2, pal[0], pal[1])
    d = ImageDraw.Draw(img)
    for _ in range(170):
        x, y = rng.randrange(W2), rng.randrange(int(H2 * 0.55))
        s = rng.choice([1, 1, 2, 2, 3])
        v = rng.randrange(150, 255)
        d.ellipse([x, y, x + s, y + s], fill=(v, v, min(255, v + 20)))
    if luna:
        mx, my = rng.randrange(260, W2 - 260), rng.randrange(260, 520)
        resplandor(img, (mx, my), 130, (255, 240, 200), 0.8)
        d = ImageDraw.Draw(img)
        d.ellipse([mx - 120, my - 120, mx + 120, my + 120], fill=(255, 244, 214))
        for _ in range(5):
            cx, cy = mx + rng.randrange(-70, 70), my + rng.randrange(-70, 70)
            cr = rng.randrange(10, 26)
            d.ellipse([cx - cr, cy - cr, cx + cr, cy + cr], fill=(236, 222, 190))
    return img


def arbol(d, x, base, alto, color, rng):
    tronco = max(18, alto // 12)
    d.rectangle([x - tronco // 2, base - alto, x + tronco // 2, base], fill=color)
    # ramas retorcidas
    for i in range(5):
        y = base - alto * (0.45 + i * 0.11)
        lado = 1 if i % 2 else -1
        largo = alto * rng.uniform(0.18, 0.32)
        d.line([(x, y), (x + lado * largo, y - largo * 0.6)], fill=color, width=max(6, tronco // 3))
        d.line([(x + lado * largo, y - largo * 0.6), (x + lado * largo * 1.25, y - largo * 1.1)],
               fill=color, width=max(4, tronco // 5))
    for _ in range(9):
        cx = x + rng.uniform(-alto * 0.28, alto * 0.28)
        cy = base - alto + rng.uniform(-alto * 0.05, alto * 0.25)
        r = alto * rng.uniform(0.10, 0.18)
        d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=color)


def murcielago(d, x, y, s, color):
    d.polygon([(x, y), (x - s, y - s * 0.5), (x - s * 0.7, y), (x - s * 1.2, y + s * 0.1),
               (x - s * 0.4, y + s * 0.35), (x, y + s * 0.2), (x + s * 0.4, y + s * 0.35),
               (x + s * 1.2, y + s * 0.1), (x + s * 0.7, y), (x + s, y - s * 0.5)], fill=color)


def suelo(d, pal, y0, rng):
    puntos = [(0, H2)]
    for x in range(0, W2 + 60, 60):
        puntos.append((x, y0 + 25 * math.sin(x / 170.0 + rng.random())))
    puntos.append((W2, H2))
    d.polygon(puntos, fill=pal[2])


# --------------------------------------------------------------------------- escenas

def bosque(rng, pal):
    img = cielo(rng, pal)
    d = ImageDraw.Draw(img)
    lejano = tuple(int(c * 0.55 + p * 0.45) for c, p in zip(pal[2], pal[1]))
    for x in range(-40, W2 + 80, 150):
        arbol(d, x + rng.randrange(-30, 30), int(H2 * 0.70), rng.randrange(520, 760), lejano, rng)
    suelo(d, pal, int(H2 * 0.70), rng)
    for x in [80, 330, 880, 1120]:
        arbol(d, x + rng.randrange(-40, 40), int(H2 * 0.86), rng.randrange(900, 1150), pal[2], rng)
    # camino
    d.polygon([(W2 * 0.42, H2 * 0.70), (W2 * 0.58, H2 * 0.70), (W2 * 0.85, H2), (W2 * 0.15, H2)],
              fill=tuple(int(c * 1.8) for c in pal[2]))
    for _ in range(3):
        murcielago(d, rng.randrange(150, W2 - 150), rng.randrange(600, 900), rng.randrange(30, 55), pal[2])
    ojos = [(rng.randrange(150, W2 - 150), rng.randrange(int(H2 * 0.72), int(H2 * 0.80))) for _ in range(3)]
    return img, ojos


def casa(rng, pal):
    img = cielo(rng, pal)
    d = ImageDraw.Draw(img)
    suelo(d, pal, int(H2 * 0.74), rng)
    cx, base = W2 // 2, int(H2 * 0.76)
    c = pal[2]
    d.rectangle([cx - 300, base - 560, cx + 300, base], fill=c)
    d.polygon([(cx - 360, base - 540), (cx, base - 860), (cx + 360, base - 540)], fill=c)
    d.rectangle([cx + 150, base - 900, cx + 230, base - 650], fill=c)  # chimenea
    d.rectangle([cx - 250, base - 760, cx - 130, base - 470], fill=c)  # torre
    d.polygon([(cx - 280, base - 760), (cx - 190, base - 960), (cx - 100, base - 760)], fill=c)
    luz = pal[3]
    ventanas = [(cx - 220, base - 700), (cx - 200, base - 420), (cx + 60, base - 420),
                (cx + 170, base - 420), (cx - 40, base - 640)]
    for i, (x, y) in enumerate(ventanas):
        col = luz if i % 2 == 0 else tuple(int(v * 0.35) for v in luz)
        d.rectangle([x, y, x + 70, y + 100], fill=col)
        d.line([(x + 35, y), (x + 35, y + 100)], fill=c, width=8)
        d.line([(x, y + 50), (x + 70, y + 50)], fill=c, width=8)
    d.rectangle([cx - 60, base - 220, cx + 40, base], fill=tuple(int(v * 0.5) for v in luz))
    # valla
    for x in range(0, W2, 70):
        d.polygon([(x, base + 260), (x + 20, base + 120), (x + 40, base + 260)], fill=c)
    d.rectangle([0, base + 180, W2, base + 205], fill=c)
    arbol(d, 120, int(H2 * 0.93), 1000, c, rng)
    for _ in range(4):
        murcielago(d, rng.randrange(150, W2 - 150), rng.randrange(500, 850), rng.randrange(28, 50), c)
    ojos = [(cx + 60 + 35, base - 380), (rng.randrange(300, W2 - 300), base + 330)]
    return img, ojos


def habitacion(rng, pal):
    pared = tuple(int(v * 0.55) for v in pal[1])
    img = degradado(W2, H2, tuple(int(v * 0.7) for v in pal[0]), pared)
    d = ImageDraw.Draw(img)
    # ventana con luna
    vx, vy, vw, vh = 200, 330, 520, 620
    ventana = cielo(rng, pal).crop((300, 150, 300 + vw, 150 + vh))
    img.paste(ventana, (vx, vy))
    d = ImageDraw.Draw(img)
    marco = tuple(int(v * 0.45) for v in pal[0])
    d.rectangle([vx - 20, vy - 20, vx + vw + 20, vy + vh + 20], outline=marco, width=28)
    d.line([(vx + vw // 2, vy), (vx + vw // 2, vy + vh)], fill=marco, width=18)
    d.line([(vx, vy + vh // 2), (vx + vw, vy + vh // 2)], fill=marco, width=18)
    cort = tuple(int(v * 0.9) for v in pal[2])
    d.polygon([(vx - 80, vy - 60), (vx + 110, vy - 60), (vx + 30, vy + vh + 120), (vx - 80, vy + vh + 120)], fill=cort)
    d.polygon([(vx + vw - 110, vy - 60), (vx + vw + 80, vy - 60), (vx + vw + 80, vy + vh + 120), (vx + vw - 30, vy + vh + 120)], fill=cort)
    # suelo
    d.rectangle([0, int(H2 * 0.70), W2, H2], fill=tuple(int(v * 0.5) for v in pal[2]))
    for y in range(int(H2 * 0.70), H2, 70):
        d.line([(0, y), (W2, y)], fill=pal[2], width=4)
    # rayo de luna en el suelo
    capa = Image.new("RGBA", img.size, (0, 0, 0, 0))
    ImageDraw.Draw(capa).polygon([(vx, vy + vh), (vx + vw, vy + vh), (vx + vw + 260, H2), (vx + 60, H2)],
                                 fill=(220, 220, 255, 38))
    img = Image.alpha_composite(img.convert("RGBA"), capa.filter(ImageFilter.GaussianBlur(25))).convert("RGB")
    d = ImageDraw.Draw(img)
    # cama
    c = pal[2]
    by = int(H2 * 0.80)
    d.rectangle([520, by - 260, 1188, by + 40], fill=c)
    d.rectangle([520, by - 420, 560, by + 120], fill=c)
    d.rounded_rectangle([590, by - 330, 800, by - 240], radius=40, fill=tuple(int(v * 2.2) for v in c))
    # armario entreabierto (los ojos viven aquí)
    ax = 60
    d.rectangle([ax, int(H2 * 0.40), ax + 330, int(H2 * 0.78)], fill=c)
    d.rectangle([ax + 150, int(H2 * 0.41), ax + 175, int(H2 * 0.77)], fill=(0, 0, 0))
    # osito de peluche
    tx, ty = 900, by - 330
    d.ellipse([tx - 60, ty - 60, tx + 60, ty + 60], fill=c)
    d.ellipse([tx - 70, ty - 80, tx - 30, ty - 40], fill=c)
    d.ellipse([tx + 30, ty - 80, tx + 70, ty - 40], fill=c)
    d.ellipse([tx - 75, ty + 30, tx + 75, ty + 170], fill=c)
    ojos = [(ax + 162, int(H2 * 0.52)), (tx, ty - 5)]
    return img, ojos


def escuela(rng, pal):
    img = cielo(rng, pal)
    d = ImageDraw.Draw(img)
    suelo(d, pal, int(H2 * 0.75), rng)
    c = pal[2]
    base = int(H2 * 0.77)
    d.rectangle([90, base - 520, W2 - 90, base], fill=c)
    d.rectangle([W2 // 2 - 130, base - 900, W2 // 2 + 130, base - 500], fill=c)
    d.polygon([(W2 // 2 - 170, base - 900), (W2 // 2, base - 1080), (W2 // 2 + 170, base - 900)], fill=c)
    # reloj
    rx, ry = W2 // 2, base - 750
    d.ellipse([rx - 85, ry - 85, rx + 85, ry + 85], fill=pal[3])
    d.line([(rx, ry), (rx, ry - 65)], fill=c, width=10)
    d.line([(rx, ry), (rx + 45, ry + 10)], fill=c, width=10)
    luz = pal[3]
    for fila in range(2):
        for col in range(6):
            x = 150 + col * 160 + (40 if col >= 3 else 0)
            y = base - 450 + fila * 210
            encendida = rng.random() < 0.25
            d.rectangle([x, y, x + 100, y + 140], fill=luz if encendida else tuple(int(v * 0.25) for v in luz))
    d.rectangle([W2 // 2 - 80, base - 230, W2 // 2 + 80, base], fill=(0, 0, 0))
    # columpio
    sx = 960
    d.line([(sx - 120, base + 420), (sx - 60, base + 100)], fill=c, width=14)
    d.line([(sx + 120, base + 420), (sx + 60, base + 100)], fill=c, width=14)
    d.line([(sx - 70, base + 100), (sx + 70, base + 100)], fill=c, width=14)
    arbol(d, 150, int(H2 * 0.97), 950, c, rng)
    ojos = [(W2 // 2, base - 120), (150 + 2 * 160 + 50, base - 380)]
    return img, ojos


def desvan(rng, pal):
    img = degradado(W2, H2, tuple(int(v * 0.7) for v in pal[0]), tuple(int(v * 0.85) for v in pal[1]))
    d = ImageDraw.Draw(img)
    c = pal[2]
    # vigas del tejado
    d.polygon([(0, 0), (W2 // 2, -200), (W2, 0), (W2, 520), (W2 // 2, 120), (0, 520)], fill=c)
    for k in range(5):
        x = 80 + k * 260
        d.line([(x, 0), (W2 // 2 + (x - W2 // 2) * 0.2, H2 * 0.62)], fill=c, width=30)
    # ventana redonda con luna
    ox, oy, r = W2 // 2, 620, 190
    ventana = cielo(rng, pal).crop((ox - r, 200, ox + r, 200 + 2 * r))
    mask = Image.new("L", ventana.size, 0)
    ImageDraw.Draw(mask).ellipse([0, 0, 2 * r, 2 * r], fill=255)
    img.paste(ventana, (ox - r, oy - r), mask)
    d = ImageDraw.Draw(img)
    d.ellipse([ox - r - 20, oy - r - 20, ox + r + 20, oy + r + 20], outline=c, width=34)
    d.line([(ox - r, oy), (ox + r, oy)], fill=c, width=16)
    d.line([(ox, oy - r), (ox, oy + r)], fill=c, width=16)
    d.rectangle([0, int(H2 * 0.68), W2, H2], fill=tuple(int(v * 0.6) for v in c))
    # cajas, baúl y mecedora
    for (x, y, w, h) in [(60, 1180, 260, 260), (110, 980, 200, 200), (860, 1220, 300, 230)]:
        d.rectangle([x, y, x + w, y + h], fill=c)
    d.rounded_rectangle([380, 1260, 760, 1460], radius=40, fill=c)
    mx = 700
    d.line([(mx, 1100), (mx + 60, 1330)], fill=c, width=22)
    d.line([(mx + 200, 1100), (mx + 230, 1330)], fill=c, width=22)
    d.arc([mx - 40, 1280, mx + 320, 1420], 0, 180, fill=c, width=22)
    # telarañas
    for (x, y, s) in [(0, 0, 260), (W2, 0, -260)]:
        for k in range(1, 5):
            d.arc([x - abs(s) * k / 4, y - abs(s) * k / 4, x + abs(s) * k / 4, y + abs(s) * k / 4],
                  0 if s > 0 else 90, 90 if s > 0 else 180, fill=(190, 190, 220), width=4)
    ojos = [(210, 1080), (980, 1330)]
    return img, ojos


def parque(rng, pal):
    img = cielo(rng, pal)
    d = ImageDraw.Draw(img)
    suelo(d, pal, int(H2 * 0.74), rng)
    c = pal[2]
    base = int(H2 * 0.82)
    # farola con cono de luz
    fx = 820
    capa = Image.new("RGBA", img.size, (0, 0, 0, 0))
    ImageDraw.Draw(capa).polygon([(fx - 30, base - 780), (fx + 30, base - 780), (fx + 300, base + 120), (fx - 300, base + 120)],
                                 fill=pal[3] + (45,))
    img = Image.alpha_composite(img.convert("RGBA"), capa.filter(ImageFilter.GaussianBlur(30))).convert("RGB")
    d = ImageDraw.Draw(img)
    d.rectangle([fx - 14, base - 800, fx + 14, base + 120], fill=c)
    d.ellipse([fx - 45, base - 830, fx + 45, base - 760], fill=pal[3])
    # tobogán
    d.line([(150, base + 60), (150, base - 420)], fill=c, width=18)
    d.line([(150, base - 420), (520, base + 60)], fill=c, width=40)
    for k in range(6):
        d.line([(130, base - 400 + k * 80), (170, base - 400 + k * 80)], fill=c, width=10)
    # columpio que se mueve solo
    d.line([(380, base - 600), (700, base - 600)], fill=c, width=18)
    d.line([(400, base - 600), (330, base + 60)], fill=c, width=16)
    d.line([(680, base - 600), (750, base + 60)], fill=c, width=16)
    d.line([(540, base - 600), (580, base - 200)], fill=c, width=6)
    d.line([(600, base - 600), (640, base - 200)], fill=c, width=6)
    d.rectangle([560, base - 210, 660, base - 180], fill=c)
    arbol(d, 1080, int(H2 * 0.95), 1000, c, rng)
    for _ in range(3):
        murcielago(d, rng.randrange(150, W2 - 150), rng.randrange(550, 850), rng.randrange(28, 48), c)
    ojos = [(1080, int(H2 * 0.62)), (rng.randrange(200, 500), base + 200)]
    return img, ojos


ESCENAS = {
    "bosque": bosque,
    "casa": casa,
    "habitacion": habitacion,
    "escuela": escuela,
    "desvan": desvan,
    "parque": parque,
}


def dibujar(nombre, semilla):
    rng = random.Random(semilla)
    pal = PALETAS[rng.randrange(len(PALETAS))]
    img, ojos = ESCENAS[nombre](rng, pal)
    return img, ojos, pal
