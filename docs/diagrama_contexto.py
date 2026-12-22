"""Genera docs/bloques_contexto.png: el CanSat como caja única con sus señales externas."""
import os
from PIL import Image, ImageDraw, ImageFont

W, H, S = 1800, 1000, 1.5
im = Image.new("RGB", (int(W * S), int(H * S)), "white")
d = ImageDraw.Draw(im)
font = lambda n, b=False: ImageFont.truetype("arialbd.ttf" if b else "arial.ttf", int(n * S))
C = {"energía": "#c62828", "RF": "#6a1b9a", "magnitud física": "#1565c0",
     "datos digitales": "#2e7d32", "acción manual o mecánica": "#ef6c00"}


def text(x, y, s, n=20, b=False, fill="#111111", anchor="mm"):
    d.text((x * S, y * S), s, font=font(n, b), fill=fill, anchor=anchor)


def head(c, x, y, dx):
    d.polygon([(x * S, y * S), ((x - 18 * dx) * S, (y - 9) * S), ((x - 18 * dx) * S, (y + 9) * S)], fill=c)


def signal(kind, x0, x1, y, name, detail, both=False):
    c = C[kind]
    d.line([(x0 * S, y * S), (x1 * S, y * S)], fill=c, width=int(5 * S))
    head(c, x1, y, 1)
    if both:
        head(c, x0, y, -1)
    text((x0 + x1) / 2, y - 18, name, 21, True, c)
    text((x0 + x1) / 2, y + 19, detail, 16, fill="#444444")


text(W / 2, 45, "CanSat v2 · diagrama de contexto", 32, True)
d.rounded_rectangle([680 * S, 110 * S, 1120 * S, 890 * S], radius=16 * S,
                    fill="#eeeeee", outline="#222222", width=int(5 * S))
text(900, 480, "CanSat", 52, True)
text(900, 535, "Ø66 × 122 mm · < 350 g", 20, fill="#444444")

L, R = 240, 680
for i, (kind, src, name, detail, both) in enumerate([
        ("energía", "Cargador USB", "Energía de carga", "5 V por USB-C", False),
        ("acción manual o mecánica", "Operador", "Encendido", "interruptor ON/OFF", False),
        ("datos digitales", "Computadora", "Programación", "USB: firmware y depuración", True),
        ("RF", "Estación terrena", "Comando", "LoRa 915 MHz: solicitud de datos", False),
        ("RF", "Satélites GNSS", "Señal de posición", "GPS L1, 1575,42 MHz", False),
        ("magnitud física", "Atmósfera", "Presión", "±1 hPa", False),
        ("magnitud física", "Atmósfera", "Temperatura", "10 a 40 °C, ±0,5 °C", False),
        ("magnitud física", "Vuelo", "Movimiento", "aceleración, giro, campo magnético", False)]):
    y = 165 + i * 96
    text(L - 15, y, src, 20, anchor="rm")
    signal(kind, L, R, y, name, detail, both)

for kind, y, dst, name, detail in [
        ("RF", 330, "Estación terrena", "Telemetría", "LoRa 915 MHz, 100 bytes cada 2 s, ≥ 500 m"),
        ("acción manual o mecánica", 670, "Paracaídas", "Apertura", "en 5 s o menos")]:
    signal(kind, 1120, 1560, y, name, detail)
    text(1575, y, dst, 20, anchor="lm")

for i, (k, c) in enumerate(C.items()):
    x = 180 + i * 300
    d.line([(x * S, 955 * S), ((x + 45) * S, 955 * S)], fill=c, width=int(6 * S))
    text(x + 57, 955, k, 18, anchor="lm")

out = os.path.join(os.path.dirname(os.path.abspath(__file__)), "bloques_contexto.png")
im.save(out)
print(out)
