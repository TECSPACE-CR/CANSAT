"""Bocetos (sin escala) de paracaídas exterior sin servo."""
import os
from PIL import Image, ImageDraw, ImageFont

im = Image.new("RGB", (1800, 760), "white")
d = ImageDraw.Draw(im)
F = lambda n, b=False: ImageFont.truetype("arialbd.ttf" if b else "arial.ttf", n)
CAN, CHUTE, BAND, ACT = "#555555", "#ef6c00", "#2e7d32", "#c62828"


def t(x, y, s, n=20, c="#222222", b=False, a="mm"):
    d.text((x, y), s, font=F(n, b), fill=c, anchor=a)


def panel(i, title, lines):
    x = 15 + i * 447
    d.rounded_rectangle([x, 15, x + 430, 745], 14, outline="#999999", width=2)
    t(x + 215, 48, title, 24, b=True)
    for k, s in enumerate(lines):
        t(x + 20, 590 + k * 34, s, 19, a="lm")
    return x + 215


def can(cx, y=340):
    d.rounded_rectangle([cx - 60, y, cx + 60, y + 200], 10, fill="#dddddd", outline=CAN, width=4)
    t(cx, y + 100, "CanSat", 21)


def opened(cx):
    d.pieslice([cx - 130, 100, cx + 130, 280], 180, 360, fill=CHUTE)
    for x in (-125, -45, 45, 125):
        d.line([(cx + x, 190), (cx, 340)], fill=CAN, width=2)


def bundle(cx):
    d.ellipse([cx - 55, 275, cx + 55, 340], fill=CHUTE)
    d.line([(cx - 68, 345), (cx - 52, 270), (cx + 52, 270), (cx + 68, 345)], fill=BAND, width=7)
    t(cx - 105, 290, "liga", 20, BAND)


cx = panel(0, "1 · Siempre abierto", ["Sale ya desplegado al soltarlo.", "+ Sin piezas ni electrónica",
                                      "− Más deriva con viento", "− No hay orden de apertura"])
opened(cx); can(cx)

cx = panel(1, "2 · Cordón de arranque", ["Un cordón atado al dron quita", "la liga al soltar el CanSat.",
                                         "+ Sin electrónica y muy fiable", "− Solo abre al soltarlo"])
bundle(cx); can(cx)
d.rectangle([cx - 100, 90, cx + 100, 118], fill=CAN); t(cx, 140, "dron / soporte", 20)
d.line([(cx + 55, 118), (cx + 55, 270)], fill=ACT, width=4); t(cx + 115, 200, "cordón", 20, ACT)

cx = panel(2, "3 · Tubo lanzador", ["Dentro del tubo no puede abrir;", "al salir, el aire lo infla.",
                                    "+ Sin piezas en el CanSat", "− Requiere un tubo (cohete, dron)"])
bundle(cx); can(cx)
for x in (cx - 90, cx + 90):
    d.line([(x, 230), (x, 560)], fill="#1565c0", width=8)
t(cx, 200, "tubo", 20, "#1565c0")
d.line([(cx + 120, 420), (cx + 120, 540)], fill=ACT, width=4)
d.polygon([(cx + 120, 552), (cx + 111, 534), (cx + 129, 534)], fill=ACT)

cx = panel(3, "4 · Liga atada con nylon", ["Un hilo caliente corta el nylon", "que mantiene tensa la liga.",
                                          "+ El CanSat decide cuándo abrir", "− Electrónica y reponer el nylon"])
bundle(cx); can(cx)
d.line([(cx + 68, 345), (cx + 68, 440)], fill=CAN, width=3); t(cx + 122, 385, "nylon", 20)
d.line([(cx + 52, 440), (cx + 84, 440)], fill=ACT, width=9); t(cx + 135, 450, "nicromo", 20, ACT)

out = os.path.join(os.path.dirname(os.path.abspath(__file__)), "paracaidas_exterior.png")
im.save(out)
print(out)
