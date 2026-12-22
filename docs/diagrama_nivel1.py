"""Genera docs/bloques_nivel1.png: PCB como bloques, una línea ortogonal por interfaz."""
import os
from PIL import Image, ImageDraw, ImageFont

W, H, S = 1900, 1080, 1.5
im = Image.new("RGB", (int(W * S), int(H * S)), "white")
d = ImageDraw.Draw(im)
font = lambda n, b=False: ImageFont.truetype("arialbd.ttf" if b else "arial.ttf", int(n * S))
C = {"potencia": "#c62828", "I²C": "#1565c0", "UART": "#2e7d32", "PWM / digital": "#ef6c00",
     "RF": "#6a1b9a", "USB": "#00838f", "física": "#555555"}


def text(x, y, s, n=20, b=False, fill="#111111", anchor="mm"):
    d.text((x * S, y * S), s, font=font(n, b), fill=fill, anchor=anchor)


def board(x0, y0, x1, y1, name, sub, fill, edge):
    d.rounded_rectangle([x0 * S, y0 * S, x1 * S, y1 * S], radius=14 * S, fill=fill, outline=edge, width=int(4 * S))
    text((x0 + x1) / 2, (y0 + y1) / 2 - 16, name, 34, True, edge)
    text((x0 + x1) / 2, (y0 + y1) / 2 + 24, sub, 18, fill="#333333")


def head(c, a, b):
    (x0, y0), (x, y) = a, b
    ux, uy = (x > x0) - (x < x0), (y > y0) - (y < y0)
    d.polygon([(px * S, py * S) for px, py in ((x, y), (x - 17 * ux - 9 * uy, y - 17 * uy - 9 * ux),
                                               (x - 17 * ux + 9 * uy, y - 17 * uy + 9 * ux))], fill=c)


def link(kind, pts, label=None, at=None, start=False, end=True, anchor="mm"):
    for a, b in zip(pts, pts[1:]):
        assert a[0] == b[0] or a[1] == b[1], "línea no ortogonal"
    c = C[kind]
    d.line([(x * S, y * S) for x, y in pts], fill=c, width=int(6 * S))
    if end:
        head(c, pts[-2], pts[-1])
    if start:
        head(c, pts[1], pts[0])
    if label:
        text(*at, label, 19, True, c, anchor)


def dot(kind, x, y):
    d.ellipse([(x - 9) * S, (y - 9) * S, (x + 9) * S, (y + 9) * S], fill=C[kind])


text(W / 2, 45, "CanSat v2 · nivel 1: placas e interfaces", 32, True)
board(300, 160, 580, 420, "PDS", "energía y medición", "#fdecea", "#b71c1c")
board(820, 160, 1080, 860, "OBCC", "control y radio", "#e8eaf6", "#283593")
board(1430, 150, 1650, 330, "PDM", "paracaídas", "#fff3e0", "#e65100")
board(1430, 450, 1650, 660, "ADS", "posición y actitud", "#e8f5e9", "#1b5e20")
board(1430, 750, 1650, 920, "AMS", "atmósfera", "#e0f7fa", "#006064")

# Potencia: un tronco común
link("potencia", [(580, 215), (820, 215)], "3V3 · 5 V", (700, 190))
link("potencia", [(360, 420), (360, 990), (1330, 990), (1330, 195), (1430, 195)],
     "potencia a los módulos (vía placa trasera)", (750, 965))
for y in (490, 790):
    link("potencia", [(1330, y), (1430, y)])
    dot("potencia", 1330, y)

# I²C: un bus
link("I²C", [(580, 340), (820, 340)], "I²C", (700, 315), start=True)
link("I²C", [(1080, 530), (1430, 530)], "I²C", (1140, 505), start=True)
link("I²C", [(1250, 530), (1250, 830), (1430, 830)])
dot("I²C", 1250, 530)

link("UART", [(1080, 615), (1430, 615)], "UART", (1140, 590), start=True)
link("PWM / digital", [(1080, 240), (1430, 240)], "PWM", (1190, 215))
link("PWM / digital", [(1430, 295), (1080, 295)], "confirmación", (1190, 320))

# Interfaces externas
link("USB", [(60, 215), (300, 215)], "carga 5 V", (170, 190))
link("física", [(60, 340), (300, 340)], "encendido", (170, 315))
link("USB", [(60, 620), (820, 620)], "programación", (170, 595), start=True)
link("RF", [(60, 750), (820, 750)], "LoRa 915 MHz: telemetría y comandos", (590, 725), start=True)
link("física", [(1650, 240), (1850, 240)], "apertura", (1750, 215))
link("RF", [(1850, 505), (1650, 505)], "GNSS", (1760, 480))
link("física", [(1850, 605), (1650, 605)], "movimiento", (1760, 580))
link("física", [(1850, 835), (1650, 835)], "presión · temp.", (1765, 810))

for i, (k, c) in enumerate(C.items()):
    x = 130 + i * 250
    d.line([(x * S, 1040 * S), ((x + 45) * S, 1040 * S)], fill=c, width=int(6 * S))
    text(x + 57, 1040, k, 18, anchor="lm")

out = os.path.join(os.path.dirname(os.path.abspath(__file__)), "bloques_nivel1.png")
im.save(out)
print(out)
