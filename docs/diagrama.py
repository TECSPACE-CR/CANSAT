"""Genera docs/bloques.png: flujo izquierda a derecha, líneas a 90°, señales tipadas."""
import os
from PIL import Image, ImageDraw, ImageFont

W, H = 1600, 900
im = Image.new("RGB", (W, H), "white")
d = ImageDraw.Draw(im)
F = ImageFont.truetype("arial.ttf", 20)
B = ImageFont.truetype("arialbd.ttf", 23)
COL = {"potencia": "#c62828", "I²C": "#1565c0", "UART": "#2e7d32",
       "SPI": "#6a1b9a", "digital / PWM": "#ef6c00", "RF": "#444444"}


def box(x, y, w, h, title, sub=""):
    d.rectangle([x, y, x + w, y + h], outline="black", width=3, fill="#f5f5f5")
    d.text((x + w / 2, y + h / 2 - (13 if sub else 0)), title, font=B, fill="black", anchor="mm")
    if sub:
        d.text((x + w / 2, y + h / 2 + 17), sub, font=F, fill="#333333", anchor="mm")


def wire(kind, pts, label, at, arrow=True):
    for a, b in zip(pts, pts[1:]):
        assert a[0] == b[0] or a[1] == b[1], "línea no ortogonal"
    d.line(pts, fill=COL[kind], width=4)
    if arrow:
        (x0, y0), (x, y) = pts[-2], pts[-1]
        ux, uy = (x > x0) - (x < x0), (y > y0) - (y < y0)
        d.polygon([(x, y), (x - 14 * ux - 7 * uy, y - 14 * uy - 7 * ux),
                   (x - 14 * ux + 7 * uy, y - 14 * uy + 7 * ux)], fill=COL[kind])
    d.text(at, label, font=F, fill=COL[kind], anchor="lm")


box(40, 60, 230, 90, "USB-C + cargador", "PDS")
box(40, 220, 230, 90, "Batería 1S1P", "protegida")
box(380, 140, 270, 130, "PDS", "INA219 · 3V3 · 5 V")
box(380, 380, 270, 90, "ADS: ICM-20948", "0x68")
box(380, 520, 270, 90, "ADS: GPS", "UBX-G7020")
box(380, 660, 270, 90, "AMS: BME280", "0x76")
box(890, 330, 260, 440, "OBCC", "XIAO ESP32-S3")
box(1270, 360, 270, 90, "RFM95W 915 MHz", "OBCC")
box(1270, 500, 270, 90, "Antena", "81,4 mm")
box(1270, 660, 270, 90, "PDM: servo", "+ final de carrera · 5 V")

wire("potencia", [(270, 105), (325, 105), (325, 180), (380, 180)], "5 V USB", (282, 85))
wire("potencia", [(270, 265), (325, 265), (325, 230), (380, 230)], "VBAT", (280, 288))
wire("potencia", [(650, 175), (1020, 175), (1020, 330)], "3V3 (bus: todos los módulos)", (670, 152))
wire("potencia", [(650, 235), (950, 235), (950, 330)], "5V", (670, 214))
wire("I²C", [(650, 425), (890, 425)], "SDA / SCL", (665, 403), arrow=False)
wire("I²C", [(650, 705), (890, 705)], "SDA / SCL", (665, 683), arrow=False)
wire("I²C", [(650, 260), (760, 260), (760, 425)], "I²C", (770, 290), arrow=False)
wire("UART", [(650, 550), (890, 550)], "GPS_TX", (665, 528))
wire("UART", [(890, 585), (650, 585)], "OBC_TX", (665, 607))
wire("SPI", [(1150, 395), (1270, 395)], "SPI", (1185, 373), arrow=False)
wire("digital / PWM", [(1270, 430), (1150, 430)], "DIO0", (1180, 452))
wire("RF", [(1405, 450), (1405, 500)], "RF", (1418, 475))
wire("digital / PWM", [(1150, 685), (1270, 685)], "PWM", (1185, 663))
wire("digital / PWM", [(1270, 725), (1150, 725)], "PDM_FB", (1170, 747))

for i, (k, c) in enumerate(COL.items()):
    x = 40 + i * 250
    d.line([(x, 850), (x + 50, 850)], fill=c, width=5)
    d.text((x + 62, 850), k, font=F, fill="black", anchor="lm")

out = os.path.join(os.path.dirname(os.path.abspath(__file__)), "bloques.png")
im.save(out)
print(out)
