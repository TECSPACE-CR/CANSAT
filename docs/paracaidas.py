"""Bocetos (sin escala, vista lateral) de cuatro aperturas de paracaídas con servo."""
import os
from PIL import Image, ImageDraw, ImageFont

im = Image.new("RGB", (1800, 1240), "white")
d = ImageDraw.Draw(im)
F = lambda n, b=False: ImageFont.truetype("arialbd.ttf" if b else "arial.ttf", n)
INK, SERVO, PIN, LID, SPR = "#222222", "#1565c0", "#c62828", "#8d6e63", "#2e7d32"


def t(x, y, s, n=21, c=INK, b=False, a="mm"):
    d.text((x, y), s, font=F(n, b), fill=c, anchor=a)


def arrow(x0, y0, x1, y1):
    d.line([(x0, y0), (x1, y1)], fill=PIN, width=4)
    ux, uy = (x1 > x0) - (x1 < x0), (y1 > y0) - (y1 < y0)
    d.polygon([(x1, y1), (x1 - 14 * ux - 8 * uy, y1 - 14 * uy - 8 * ux),
               (x1 - 14 * ux + 8 * uy, y1 - 14 * uy + 8 * ux)], fill=PIN)


def panel(ox, oy, title, lines, lid=True):
    d.rounded_rectangle([ox, oy, ox + 870, oy + 570], 14, outline="#999999", width=2)
    t(ox + 435, oy + 32, title, 27, b=True)
    for x in (ox + 230, ox + 640):                       # paredes de la lata
        d.line([(x, oy + 130), (x, oy + 420)], fill=INK, width=7)
    d.line([(ox + 230, oy + 300), (ox + 640, oy + 300)], fill=INK, width=5)   # piso del compartimiento
    if lid:
        d.rectangle([ox + 222, oy + 112, ox + 648, oy + 132], fill=LID)
        t(ox + 435, oy + 90, "tapa", 20, LID)
    d.arc([ox + 330, oy + 165, ox + 540, oy + 275], 180, 360, fill="#ef6c00", width=6)
    t(ox + 435, oy + 245, "paracaídas", 19, "#ef6c00")
    for i, s in enumerate(lines):
        t(ox + 30, oy + 462 + i * 34, s, 21, a="lm")


def servo(x, y):
    d.rectangle([x, y, x + 100, y + 60], fill=SERVO)
    t(x + 50, y + 30, "servo", 20, "white", True)


def spring(x, y0, y1):
    n = 9
    d.line([(x + (16 if i % 2 else -16), y0 + (y1 - y0) * i / n) for i in range(n + 1)], fill=SPR, width=4)


# A: pasador de doble apoyo
panel(20, 20, "A · Pasador con doble apoyo (recomendado)",
      ["+ La carga va al apoyo, no a los engranajes", "+ Poco par; fácil de rearmar", "− Dos agujeros que alinear"])
servo(270, 355)
for x in (300, 420):
    d.rectangle([x, 182, x + 18, 222], fill=INK)
d.rectangle([280, 196, 450, 208], fill=PIN)                      # pasador
d.line([(429, 132), (429, 196)], fill=LID, width=8)              # pestaña de la tapa
d.line([(320, 355), (285, 208)], fill=SERVO, width=6)            # biela
arrow(280, 202, 215, 202)
spring(580, 300, 135)

# B: brazo del servo como pestillo
panel(910, 20, "B · El brazo del servo es el pestillo",
      ["+ La más simple: cero piezas extra", "− El resorte carga siempre el servo", "− Un golpe puede soltarlo o dañarlo"])
servo(1150, 210)
d.line([(1240, 222), (1330, 172)], fill=PIN, width=12)
d.line([(1330, 132), (1330, 172), (1305, 172)], fill=LID, width=8)
arrow(1340, 190, 1340, 250)
spring(1490, 320, 155)

# C: lazo de nylon sobre pasador
panel(20, 610, "C · Lazo de nylon y pasador corredizo",
      ["+ Tolera piezas impresas imprecisas", "+ La tapa sale completa, sin bisagra", "− Hay que anudar el lazo a la medida"])
servo(270, 945)
d.line([(455, 742), (455, 800)], fill="#555555", width=4)        # lazo
d.ellipse([440, 790, 470, 816], outline="#555555", width=4)
d.rectangle([300, 798, 500, 808], fill=PIN)
d.rectangle([495, 782, 515, 824], fill=INK)
d.line([(320, 945), (305, 808)], fill=SERVO, width=6)
arrow(300, 803, 215, 803)
spring(580, 890, 745)

# D: anillo giratorio (bayoneta)
panel(910, 610, "D · Anillo giratorio (bayoneta)",
      ["+ Sujeta la tapa en 3 puntos, muy firme", "+ Interior libre para el paracaídas", "− Más difícil de imprimir y ajustar"])
d.rectangle([1140, 743, 1550, 765], fill=PIN)
t(1345, 790, "anillo que gira unos 30°", 20, PIN)
for x in (1175, 1345, 1500):
    d.line([(x, 742), (x, 758), (x + 22, 758)], fill=LID, width=8)
servo(1150, 945)
d.line([(1175, 945), (1175, 765)], fill=SERVO, width=6)
arrow(1420, 725, 1520, 725)
spring(1600, 890, 745)

out = os.path.join(os.path.dirname(os.path.abspath(__file__)), "paracaidas_servo.png")
im.save(out)
print(out)
