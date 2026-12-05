"""Personajes caricaturescos y escenarios para las historias de salud mental (dibujados con PIL).

personaje(estilo, cara, parpadeo, boca_abierta, pose) -> RGBA 420x720, pies en (210, 710).
fondo(nombre, semilla) -> RGB 1080x1920.
"""
import math
import random

from PIL import Image, ImageDraw, ImageFilter

W, H = 1080, 1920
PIEL = [(255, 214, 180), (238, 190, 150), (198, 140, 100), (141, 94, 62), (250, 226, 205)]
PELO = [(40, 28, 24), (92, 58, 34), (200, 150, 80), (150, 60, 40), (30, 30, 40), (230, 220, 200)]
ROPA = [(90, 140, 230), (240, 110, 120), (110, 190, 150), (250, 190, 80), (160, 120, 220), (70, 80, 110)]
PANTALON = [(50, 60, 90), (70, 70, 80), (90, 110, 160), (120, 90, 70)]
OSCURO = (40, 30, 50)


def _c(v, k):
    return tuple(max(0, min(255, int(c * k))) for c in v)


# ------------------------------------------------------------------ personajes

def personaje(est, cara="neutral", parpadeo=False, boca=False, pose=None):
    """est: dict con piel, pelo, ropa, pantalon, peinado (corto|largo|rizado|coleta|calvo), gafas (bool)."""
    img = Image.new("RGBA", (420, 720), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    piel, pelo, ropa, pant = est["piel"], est["pelo"], est["ropa"], est["pantalon"]
    pose = pose or {"sorprendido": "arriba", "feliz": "abiertos"}.get(cara, "normal")
    hx, hy, r = 210, 165, 105
    # pelo largo por detrás
    if est["peinado"] in ("largo", "coleta"):
        d.rounded_rectangle([hx - r - 10, hy - 40, hx + r + 10, hy + (150 if est["peinado"] == "largo" else 40)], radius=60, fill=pelo)
        if est["peinado"] == "coleta":
            d.ellipse([hx + r - 20, hy - 30, hx + r + 60, hy + 120], fill=pelo)
    # piernas y zapatos
    d.rounded_rectangle([150, 470, 202, 680], radius=20, fill=pant)
    d.rounded_rectangle([218, 470, 270, 680], radius=20, fill=pant)
    d.ellipse([132, 660, 206, 712], fill=OSCURO)
    d.ellipse([214, 660, 288, 712], fill=OSCURO)
    # brazos (detrás del cuerpo)
    hombros = [(150, 300), (270, 300)]
    manos = {"normal": [(118, 455), (302, 455)], "arriba": [(92, 175), (328, 175)],
             "abiertos": [(72, 395), (348, 395)], "cara": [(118, 455), (255, 235)],
             "escribe": [(150, 430), (275, 425)]}[pose]
    for (sx, sy), (mx, my) in zip(hombros, manos):
        d.line([(sx, sy), (mx, my)], fill=_c(ropa, 0.85), width=40)
        d.ellipse([mx - 22, my - 22, mx + 22, my + 22], fill=piel)
    # cuerpo
    d.rounded_rectangle([128, 262, 292, 492], radius=58, fill=ropa)
    d.rectangle([190, 245, 230, 275], fill=piel)
    d.polygon([(185, 262), (235, 262), (210, 300)], fill=_c(ropa, 0.75))
    if pose == "escribe":  # libreta y lápiz delante del cuerpo
        d.rounded_rectangle([140, 360, 280, 450], radius=8, fill=(255, 252, 235), outline=OSCURO, width=4)
        for ly in (385, 405, 425):
            d.line([(155, ly), (265, ly)], fill=(150, 170, 220), width=3)
        d.line([(262, 330), (232, 410)], fill=(255, 200, 60), width=10)
        d.ellipse([140, 418, 180, 458], fill=piel)
        d.ellipse([250, 395, 290, 435], fill=piel)
    # cabeza
    d.ellipse([hx - r, hy - r, hx + r, hy + r], fill=piel)
    d.ellipse([hx - r - 14, hy - 10, hx - r + 18, hy + 30], fill=piel)
    d.ellipse([hx + r - 18, hy - 10, hx + r + 14, hy + 30], fill=piel)
    # pelo por delante
    p = est["peinado"]
    if p in ("corto", "largo", "coleta"):
        d.chord([hx - r - 6, hy - r - 12, hx + r + 6, hy + r * 0.55], 180, 360, fill=pelo)
        d.ellipse([hx - r - 4, hy - 60, hx - r + 40, hy + 20], fill=pelo)
        if p != "corto":
            d.ellipse([hx + r - 40, hy - 60, hx + r + 4, hy + 20], fill=pelo)
        d.pieslice([hx - 60, hy - r - 20, hx + 90, hy - 10], 0, 180, fill=pelo)
    elif p == "rizado":
        for k in range(11):
            a = math.pi * (1.0 + k / 10)
            cx, cy = hx + math.cos(a) * r * 0.95, hy + math.sin(a) * r * 0.9 - 10
            d.ellipse([cx - 38, cy - 38, cx + 38, cy + 38], fill=pelo)
    # cara
    _cara(d, hx, hy, cara, parpadeo, boca)
    if est.get("gafas"):
        for ex in (hx - 40, hx + 40):
            d.rounded_rectangle([ex - 32, hy - 24, ex + 32, hy + 22], radius=12, outline=OSCURO, width=6)
        d.line([(hx - 8, hy - 4), (hx + 8, hy - 4)], fill=OSCURO, width=6)
    return img


def _cara(d, hx, hy, cara, parpadeo, boca):
    ey = hy - 2
    mira = {"pensativo": (6, -8), "triste": (0, 6), "preocupado": (-4, 2)}.get(cara, (0, 0))
    for ex in (hx - 40, hx + 40):
        if parpadeo:
            d.arc([ex - 18, ey - 6, ex + 18, ey + 14], 200, 340, fill=OSCURO, width=6)
        else:
            alto = 30 if cara == "sorprendido" else 24
            d.ellipse([ex - 18, ey - alto, ex + 18, ey + alto], fill=(255, 255, 255))
            px, py = ex + mira[0], ey + mira[1]
            d.ellipse([px - 11, py - 12, px + 11, py + 12], fill=OSCURO)
            d.ellipse([px - 3, py - 8, px + 4, py - 1], fill=(255, 255, 255))
    # cejas
    cejas = {"triste": (12, -6), "preocupado": (10, -10), "enfadado": (-12, 8), "sorprendido": (0, -18),
             "feliz": (0, -4), "pensativo": (6, -6)}.get(cara, (0, 0))
    for lado, ex in ((-1, hx - 40), (1, hx + 40)):
        interior = ex - lado * 22
        exterior = ex + lado * 22
        by = ey - 42 + cejas[1]
        d.line([(exterior, by), (interior, by - cejas[0])], fill=OSCURO, width=8)
    # mejillas
    if cara in ("feliz", "sorprendido"):
        for ex in (hx - 62, hx + 62):
            d.ellipse([ex - 20, hy + 22, ex + 20, hy + 40], fill=(255, 150, 150))
    # boca
    my = hy + 52
    if boca:
        d.ellipse([hx - 22, my - 14, hx + 22, my + 22], fill=(120, 30, 50))
        d.ellipse([hx - 12, my + 6, hx + 12, my + 20], fill=(240, 110, 120))
    elif cara == "feliz":
        d.chord([hx - 36, my - 26, hx + 36, my + 24], 0, 180, fill=(120, 30, 50))
    elif cara == "triste":
        d.arc([hx - 28, my, hx + 28, my + 34], 200, 340, fill=OSCURO, width=7)
        d.ellipse([hx - 52, hy + 14, hx - 38, hy + 36], fill=(120, 190, 255))
    elif cara == "sorprendido":
        d.ellipse([hx - 16, my - 10, hx + 16, my + 24], fill=(120, 30, 50))
    elif cara == "preocupado":
        pts = [(hx - 28 + k * 8, my + 8 + (5 if k % 2 else -5)) for k in range(8)]
        d.line(pts, fill=OSCURO, width=6)
    elif cara == "pensativo":
        d.line([(hx - 18, my + 8), (hx + 22, my + 2)], fill=OSCURO, width=7)
    else:
        d.arc([hx - 24, my - 12, hx + 24, my + 14], 20, 160, fill=OSCURO, width=7)


def estilo_aleatorio(rng, peinado=None, piel=None):
    return {"piel": PIEL[piel] if piel is not None else rng.choice(PIEL), "pelo": rng.choice(PELO),
            "ropa": rng.choice(ROPA), "pantalon": rng.choice(PANTALON),
            "peinado": peinado or rng.choice(["corto", "largo", "rizado", "coleta"]), "gafas": rng.random() < 0.25}


# ------------------------------------------------------------------ iconos y bocadillos

def nube_tormenta(esc=1.0):
    img = Image.new("RGBA", (300, 240), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    gris = (90, 95, 115)
    for (x, y, r) in ((90, 90, 55), (150, 70, 70), (215, 95, 52), (150, 115, 60)):
        d.ellipse([x - r, y - r, x + r, y + r], fill=gris)
    d.polygon([(150, 140), (125, 195), (148, 192), (132, 236), (180, 175), (156, 178), (172, 140)], fill=(255, 220, 60))
    for x in (85, 110, 200, 225):
        d.line([(x, 150), (x - 10, 180)], fill=(140, 190, 255), width=6)
    if esc != 1.0:
        img = img.resize((max(1, int(300 * esc)), max(1, int(240 * esc))), Image.LANCZOS)
    return img


def corazon(tam, color=(255, 100, 140)):
    img = Image.new("RGBA", (tam, tam), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    r = tam // 4
    d.ellipse([0, 0, 2 * r, 2 * r], fill=color)
    d.ellipse([2 * r, 0, 4 * r, 2 * r], fill=color)
    d.polygon([(0, r + 4), (tam, r + 4), (tam // 2, tam)], fill=color)
    return img


def estrella(tam, color=(255, 230, 120)):
    img = Image.new("RGBA", (tam, tam), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    c = tam / 2
    pts = []
    for k in range(8):
        a = k * math.pi / 4
        rr = c if k % 2 == 0 else c * 0.3
        pts.append((c + math.cos(a) * rr, c + math.sin(a) * rr))
    d.polygon(pts, fill=color)
    return img


def bombilla():
    img = Image.new("RGBA", (200, 240), (0, 0, 0, 0))
    glow = Image.new("RGBA", img.size, (0, 0, 0, 0))
    ImageDraw.Draw(glow).ellipse([10, 0, 190, 180], fill=(255, 240, 150, 150))
    img = Image.alpha_composite(img, glow.filter(ImageFilter.GaussianBlur(18)))
    d = ImageDraw.Draw(img)
    d.ellipse([50, 30, 150, 130], fill=(255, 230, 90))
    d.rectangle([75, 120, 125, 160], fill=(255, 230, 90))
    d.rounded_rectangle([72, 160, 128, 195], radius=8, fill=(150, 150, 170))
    return img


def bocadillo(texto, fuente, ancho_max=760, pensamiento=False):
    """Devuelve (RGBA, punta_x) con el bocadillo; la punta queda abajo."""
    palabras, lineas, act = texto.split(), [], ""
    for w in palabras:
        p = (act + " " + w).strip()
        if fuente.getlength(p) <= ancho_max - 70 or not act:
            act = p
        else:
            lineas.append(act)
            act = w
    lineas.append(act)
    lh = int(fuente.size * 1.25)
    ancho = int(max(fuente.getlength(l) for l in lineas)) + 70
    alto = lh * len(lineas) + 50
    img = Image.new("RGBA", (ancho + 20, alto + 70), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    blanco = (255, 255, 255, 250)
    if pensamiento:
        d.rounded_rectangle([10, 0, ancho + 10, alto], radius=alto // 2 if len(lineas) == 1 else 60, fill=blanco,
                            outline=OSCURO, width=5)
        for k, (x, y, r) in enumerate(((ancho // 2 - 10, alto + 18, 14), (ancho // 2 - 30, alto + 46, 9))):
            d.ellipse([x - r, y - r, x + r, y + r], fill=blanco, outline=OSCURO, width=4)
    else:
        d.polygon([(ancho // 2 - 26, alto - 6), (ancho // 2 + 26, alto - 6), (ancho // 2 - 6, alto + 60)],
                  fill=blanco, outline=OSCURO)
        d.rounded_rectangle([10, 0, ancho + 10, alto], radius=40, fill=blanco, outline=OSCURO, width=5)
        d.polygon([(ancho // 2 - 22, alto - 8), (ancho // 2 + 22, alto - 8), (ancho // 2 - 5, alto + 50)], fill=blanco)
    for i, l in enumerate(lineas):
        d.text((10 + (ancho - fuente.getlength(l)) / 2, 25 + i * lh), l, font=fuente, fill=OSCURO)
    return img


# ------------------------------------------------------------------ escenarios

def _degradado(top, bottom, h=H):
    img = Image.new("RGB", (W, h))
    d = ImageDraw.Draw(img)
    for y in range(h):
        t = y / (h - 1)
        d.line([(0, y), (W, y)], fill=tuple(int(top[i] * (1 - t) + bottom[i] * t) for i in range(3)))
    return img


def _ventana(d, x, y, w, h, noche, marco=(245, 240, 235)):
    cielo = (40, 50, 100) if noche else (150, 210, 245)
    d.rectangle([x, y, x + w, y + h], fill=cielo)
    if noche:
        d.ellipse([x + w - 90, y + 30, x + w - 30, y + 90], fill=(255, 245, 200))
        for k in range(6):
            sx, sy = x + 20 + (k * 53) % (w - 40), y + 20 + (k * 37) % (h - 60)
            d.ellipse([sx, sy, sx + 5, sy + 5], fill=(255, 255, 255))
    else:
        d.ellipse([x + 30, y + 40, x + 130, y + 80], fill=(255, 255, 255))
        d.ellipse([x + 80, y + 25, x + 170, y + 75], fill=(255, 255, 255))
    d.rectangle([x, y, x + w, y + h], outline=marco, width=18)
    d.line([(x + w // 2, y), (x + w // 2, y + h)], fill=marco, width=12)


def fondo(nombre, semilla):
    rng = random.Random(semilla)
    suelo_y = int(H * 0.74)
    if nombre in ("habitacion", "habitacion_noche"):
        noche = nombre == "habitacion_noche"
        pared = (70, 70, 120) if noche else (250, 222, 200)
        img = _degradado(_c(pared, 0.9), pared)
        d = ImageDraw.Draw(img)
        _ventana(d, 120, 380, 360, 420, noche)
        d.rectangle([0, suelo_y, W, H], fill=(120, 90, 130) if noche else (200, 160, 130))
        # cama
        d.rounded_rectangle([560, suelo_y - 230, 1080, suelo_y + 40], radius=30, fill=(110, 140, 220) if not noche else (70, 80, 150))
        d.rounded_rectangle([600, suelo_y - 300, 800, suelo_y - 220], radius=36, fill=(250, 250, 255))
        d.rectangle([560, suelo_y - 380, 590, suelo_y + 60], fill=(140, 100, 80))
        # lámpara y cuadro
        d.rectangle([880, 420, 1040, 560], fill=(255, 200, 120), outline=(140, 100, 80), width=10)
        if noche:
            glow = Image.new("RGBA", img.size, (0, 0, 0, 0))
            ImageDraw.Draw(glow).ellipse([380, 760, 620, 1000], fill=(255, 210, 140, 110))
            img = Image.alpha_composite(img.convert("RGBA"), glow.filter(ImageFilter.GaussianBlur(40))).convert("RGB")
            d = ImageDraw.Draw(img)
        d.rectangle([440, suelo_y - 150, 560, suelo_y], fill=(160, 120, 90))
        d.polygon([(455, suelo_y - 260), (545, suelo_y - 260), (525, suelo_y - 190), (475, suelo_y - 190)], fill=(255, 220, 150))
        d.rectangle([496, suelo_y - 190, 504, suelo_y - 150], fill=(90, 70, 60))
    elif nombre == "oficina":
        img = _degradado((225, 235, 245), (200, 215, 230))
        d = ImageDraw.Draw(img)
        _ventana(d, 60, 300, 960, 420, False, marco=(170, 180, 200))
        for k in range(7):  # edificios por la ventana
            x = 80 + k * 140
            h = rng.randrange(120, 300)
            d.rectangle([x, 720 - h, x + 110, 720], fill=(170, 190, 215))
        d.rectangle([60, 300, 1020, 720], outline=(170, 180, 200), width=18)
        d.rectangle([0, suelo_y, W, H], fill=(150, 160, 180))
        d.rectangle([0, suelo_y - 150, W, suelo_y - 120], fill=(130, 100, 80))  # mesa larga
        d.rectangle([60, suelo_y - 120, 90, suelo_y + 60], fill=(110, 85, 70))
        d.rectangle([990, suelo_y - 120, 1020, suelo_y + 60], fill=(110, 85, 70))
        d.rounded_rectangle([780, suelo_y - 260, 1000, suelo_y - 150], radius=10, fill=(60, 65, 80))  # portátil
        d.ellipse([90, suelo_y - 300, 230, suelo_y - 150], fill=(90, 170, 110))  # planta
        d.rectangle([130, suelo_y - 170, 190, suelo_y - 120], fill=(200, 120, 90))
    elif nombre == "calle":
        img = _degradado((150, 205, 245), (230, 240, 250))
        d = ImageDraw.Draw(img)
        x = 0
        while x < W:
            w, h = rng.randrange(160, 260), rng.randrange(500, 900)
            col = rng.choice([(240, 180, 150), (180, 200, 230), (250, 220, 160), (200, 170, 210)])
            d.rectangle([x, suelo_y - h, x + w, suelo_y], fill=col)
            for wy in range(suelo_y - h + 50, suelo_y - 80, 110):
                for wx in range(x + 30, x + w - 50, 75):
                    d.rectangle([wx, wy, wx + 45, wy + 60], fill=(255, 255, 255))
            x += w + 10
        d.rectangle([0, suelo_y, W, H], fill=(180, 180, 190))
        d.rectangle([0, suelo_y, W, suelo_y + 20], fill=(150, 150, 160))
    elif nombre == "parque":
        img = _degradado((140, 200, 245), (210, 235, 250))
        d = ImageDraw.Draw(img)
        d.ellipse([780, 200, 940, 360], fill=(255, 230, 120))
        d.ellipse([-200, suelo_y - 160, 700, suelo_y + 200], fill=(120, 200, 120))
        d.ellipse([400, suelo_y - 120, 1300, suelo_y + 200], fill=(110, 190, 110))
        d.rectangle([0, suelo_y, W, H], fill=(130, 205, 120))
        for tx in (140, 930):
            d.rectangle([tx - 20, suelo_y - 380, tx + 20, suelo_y], fill=(140, 100, 70))
            for (ox, oy, r) in ((0, -440, 140), (-90, -380, 100), (90, -380, 100)):
                d.ellipse([tx + ox - r, suelo_y + oy - r, tx + ox + r, suelo_y + oy + r], fill=(80, 170, 100))
        d.rounded_rectangle([380, suelo_y - 120, 700, suelo_y - 90], radius=10, fill=(170, 110, 70))  # banco
        d.rectangle([400, suelo_y - 90, 420, suelo_y], fill=(120, 80, 50))
        d.rectangle([660, suelo_y - 90, 680, suelo_y], fill=(120, 80, 50))
    elif nombre == "cocina":
        img = _degradado((250, 240, 220), (240, 225, 200))
        d = ImageDraw.Draw(img)
        for y in range(300, suelo_y - 200, 60):
            for x in range(0, W, 60):
                d.rectangle([x, y, x + 56, y + 56], outline=(230, 215, 190), width=3)
        d.rectangle([0, suelo_y - 200, W, suelo_y], fill=(170, 130, 100))
        d.rectangle([0, suelo_y - 220, W, suelo_y - 200], fill=(230, 230, 235))
        d.rounded_rectangle([820, 360, 1060, suelo_y], radius=20, fill=(220, 225, 235))  # nevera
        d.line([(840, 640), (1040, 640)], fill=(180, 185, 200), width=6)
        d.rectangle([0, suelo_y, W, H], fill=(200, 170, 140))
        d.ellipse([200, suelo_y - 300, 300, suelo_y - 220], fill=(255, 255, 255))  # taza
    else:
        raise ValueError(f"fondo desconocido: {nombre}")
    return img


FONDOS = ["habitacion", "habitacion_noche", "oficina", "calle", "parque", "cocina"]
