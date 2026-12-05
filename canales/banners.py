"""Banners (2560x1440) de los canales de terror y GTA. Zona segura central: 1546x423."""
import os, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont
R = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
sys.path[:0] = [R, os.path.join(R, "gta6")]
BW, BH = 2560, 1440
FU = os.path.join(R, "gta6", "fuentes")
def fnt(n, s): return ImageFont.truetype(os.path.join(FU, n), s)

def sombra_texto(img, xy, texto, f, color, trazo, col_trazo, sombra=14):
    s = Image.new("RGBA", img.size, (0, 0, 0, 0))
    ImageDraw.Draw(s).text((xy[0] + 8, xy[1] + 10), texto, font=f, fill=(0, 0, 0, 200), stroke_width=trazo, stroke_fill=(0, 0, 0, 200))
    img.alpha_composite(s.filter(ImageFilter.GaussianBlur(sombra)))
    ImageDraw.Draw(img).text(xy, texto, font=f, fill=color, stroke_width=trazo, stroke_fill=col_trazo)

def centrado(f, texto): return (BW - f.getlength(texto)) / 2

# ------------------------------------------------------------ terror
import escenas, generar
escenas.W2, escenas.H2 = BW, BH
img, _, pal = escenas.dibujar("bosque", 7)
ter = img.convert("RGBA")
oscu = Image.new("RGBA", (BW, BH), (0, 0, 0, 0))
ImageDraw.Draw(oscu).rounded_rectangle([540, 490, 2020, 950], radius=60, fill=(10, 5, 30, 130))
luna = Image.new("RGBA", (BW, BH), (0, 0, 0, 0))
ImageDraw.Draw(luna).ellipse([1720, 380, 2020, 680], fill=(255, 240, 200, 120))
ter.alpha_composite(luna.filter(ImageFilter.GaussianBlur(60)))
lu = Image.new("RGBA", (BW, BH), (0, 0, 0, 0))
dl = ImageDraw.Draw(lu); dl.ellipse([1800, 460, 1940, 600], fill=(255, 245, 210, 255)); dl.ellipse([1840, 450, 1980, 590], fill=(0, 0, 0, 0))
ter.alpha_composite(lu)
ter.alpha_composite(oscu.filter(ImageFilter.GaussianBlur(40)))
buho = generar.buho().resize((290, 348), Image.LANCZOS)
ter.alpha_composite(buho, (600, 530))
f1, f2 = fnt("BebasNeue-Bold.otf", 165), fnt("Montserrat-ExtraBold.ttf", 44)
x0 = 940
sombra_texto(ter, (x0, 510), "SUSURROS DE", f1, (255, 255, 255), 5, (40, 10, 60))
sombra_texto(ter, (x0, 655), "MEDIANOCHE", f1, (255, 200, 90), 5, (40, 10, 60))
sombra_texto(ter, (x0 + 4, 815), "Historias de miedo para niños valientes", f2, (230, 220, 255), 3, (30, 10, 50), 8)
pill = "🌙 NUEVA HISTORIA CADA DÍA · 19:00"
f3 = fnt("Montserrat-ExtraBold.ttf", 36)
t = "NUEVA HISTORIA CADA DÍA · 19:00"
w = f3.getlength(t) + 70
d = ImageDraw.Draw(ter)
d.rounded_rectangle([x0, 865, x0 + w, 925], radius=34, fill=(255, 200, 90))
d.text((x0 + 35, 872), t, font=f3, fill=(40, 10, 60))
ter.convert("RGB").save(os.path.join(R, "canales", "banner_terror.png"))

# ------------------------------------------------------------ GTA
import generar_gta as g
g.W, g.H = BW, BH
arr, _ = g.fondo(3)
gta = Image.fromarray(arr.astype(np.uint8)).convert("RGBA")
f1 = fnt("BebasNeue-Bold.otf", 185)
f2 = fnt("Montserrat-ExtraBold.ttf", 56)
t1 = "SECRETOS DE LOS SANTOS"
sombra_texto(gta, (centrado(f1, t1), 505), t1, f1, (255, 255, 255), 7, (60, 10, 80), 18)
t2 = "Datos, récords e historias de GTA 6"
sombra_texto(gta, (centrado(f2, t2), 715), t2, f2, (255, 225, 120), 4, (40, 8, 50), 8)
f3 = fnt("Montserrat-ExtraBold.ttf", 40)
t = "VIDEO NUEVO CADA DÍA · 19:00"
w = f3.getlength(t) + 70
d = ImageDraw.Draw(gta)
d.rounded_rectangle([(BW - w) / 2, 810, (BW + w) / 2, 878], radius=38, fill=(255, 70, 160))
d.text(((BW - f3.getlength(t)) / 2, 822), t, font=f3, fill=(255, 255, 255))
gta.convert("RGB").save(os.path.join(R, "canales", "banner_gta.png"))
print("ok")
