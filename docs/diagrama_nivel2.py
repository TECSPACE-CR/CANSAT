"""Genera docs/bloques_nivel2.png: una caja por PCB y la placa trasera como bus central (líneas a 90°)."""
import os
from PIL import Image, ImageDraw, ImageFont

S = 1.5  # escala de salida
W, H = 2100, 1330
im = Image.new("RGB", (int(W * S), int(H * S)), "white")
d = ImageDraw.Draw(im)
font = lambda n, b=False: ImageFont.truetype("arialbd.ttf" if b else "arial.ttf", int(n * S))
C = {"pot": "#c62828", "gnd": "#555555", "i2c": "#1565c0", "uart": "#2e7d32",
     "dig": "#ef6c00", "spi": "#6a1b9a", "rf": "#111111"}


def P(*v):
    return [x * S for x in v]


def rect(x, y, w, h, fill, edge, width=2, r=12):
    d.rounded_rectangle(P(x, y, x + w, y + h), radius=r * S, fill=fill, outline=edge, width=int(width * S))


def text(x, y, s, n=18, b=False, fill="#111111", anchor="mm"):
    d.text(P(x, y), s, font=font(n, b), fill=fill, anchor=anchor)


def line(kind, *pts, w=4):
    for a, b in zip(pts, pts[1:]):
        assert a[0] == b[0] or a[1] == b[1], "línea no ortogonal"
    d.line([tuple(P(*p)) for p in pts], fill=C[kind], width=int(w * S))


def arrow(kind, x, y, dx, dy):
    d.polygon([tuple(P(*p)) for p in ((x, y), (x - 14 * dx - 7 * dy, y - 14 * dy - 7 * dx),
                                      (x - 14 * dx + 7 * dy, y - 14 * dy + 7 * dx))], fill=C[kind])


def dot(kind, x, y):
    d.ellipse(P(x - 7, y - 7, x + 7, y + 7), fill=C[kind])


def chip(x, y, w, h, title, sub=""):
    rect(x, y, w, h, "white", "#333333", 2, 6)
    text(x + w / 2, y + h / 2 - (11 if sub else 0), title, 18, True)
    if sub:
        text(x + w / 2, y + h / 2 + 14, sub, 15, fill="#444444")


def board(x, y, w, h, title, fill, edge):
    rect(x, y, w, h, fill, edge, 4)
    text(x + w / 2, y + 26, title, 23, True, edge)


text(W / 2, 34, "CanSat v2 · arquitectura por PCB", 32, True)

# Placa trasera: rieles verticales = nets del conector 2×6
RAILS = [("BAT", "5·12", "pot"), ("5V", "3", "pot"), ("3V3", "1", "pot"), ("GND", "2·11", "gnd"), ("SCL", "4", "i2c"),
         ("SDA", "6", "i2c"), ("OBC_TX", "9", "uart"), ("GPS_TX", "10", "uart"),
         ("PWM", "8", "dig"), ("GPS_EN", "7", "dig")]
X = {name: 772 + i * 66 for i, (name, _, _) in enumerate(RAILS)}
K = {name: k for name, _, k in RAILS}
board(740, 80, 660, 1150, "PCB trasera · 65 × 28 mm · conectores 2×6, paso 2 mm", "#eeeeee", "#424242")
for name, pin, k in RAILS:
    text(X[name], 134, name, 14, True, C[k])
    text(X[name], 155, "pin " + pin, 14, fill="#555555")
    line(k, (X[name], 172), (X[name], 1205))


def port(net, y, edge, label=None):
    """Conexión de una placa (borde x=edge) con un riel."""
    line(K[net], (edge, y), (X[net], y))
    dot(K[net], X[net], y)
    left = edge < X[net]
    text(edge + (-10 if left else 10), y, label or net, 16, True, C[K[net]], "rm" if left else "lm")


# PDS (izquierda, fuente)
board(230, 180, 440, 560, "PCB PDS · 44 × 44", "#fdecea", "#b71c1c")
chip(270, 240, 190, 70, "USB-C + cargador")
chip(270, 360, 190, 80, "INA219", "0x40 · V, I, P")
chip(270, 500, 190, 70, "3V3 buck-boost", "TPS631000")
chip(270, 610, 190, 70, "5 V elevador", "TPS61023")
# La batería llega por la trasera; el cargador y el INA219 comparten ese nodo
line("pot", (365, 310), (365, 360)); arrow("pot", 365, 360, 0, 1)
port("BAT", 335, 670); line("pot", (365, 335), (600, 335)); dot("pot", 365, 335)
line("pot", (365, 440), (365, 500)); arrow("pot", 365, 500, 0, 1)
text(378, 470, "VSYS", 15, fill=C["pot"], anchor="lm")
line("pot", (365, 470), (250, 470), (250, 645), (270, 645)); arrow("pot", 270, 645, 1, 0)
dot("pot", 365, 470)
line("pot", (460, 645), (500, 645), (500, 600)); line("pot", (460, 535), (500, 535))
port("5V", 600, 670); line("pot", (500, 600), (600, 600))
port("3V3", 535, 670); line("pot", (500, 535), (600, 535))
port("GND", 705, 670)
port("SCL", 385, 670); line("i2c", (460, 385), (600, 385))
port("SDA", 420, 670); line("i2c", (460, 420), (600, 420))
chip(20, 240, 180, 70, "USB (externo)", "5 V de carga")
chip(20, 760, 180, 70, "Batería 1S1P", "802540 protegida")
line("pot", (200, 275), (270, 275)); arrow("pot", 270, 275, 1, 0)
line("pot", (200, 795), (X["BAT"], 795)); dot("pot", X["BAT"], 795)
text(470, 780, "conector JST PH en la trasera; BAT va solo a la ranura 1", 15, fill=C["pot"])

# PDM (en el conector de servo de la placa trasera)
board(250, 850, 420, 300, "PDM · conector en la trasera", "#fff3e0", "#e65100")
chip(270, 910, 190, 90, "Servo 180°", "paracaídas ≤ 30 cm")
port("5V", 910, 670); line("pot", (460, 930), (520, 930), (520, 910), (600, 910))
port("GND", 960, 670); line("gnd", (460, 955), (540, 955), (540, 960), (600, 960))
port("PWM", 1010, 670); line("dig", (600, 1010), (560, 1010), (560, 980), (460, 980))
arrow("dig", 460, 980, -1, 0)

# OBCC
board(1470, 180, 420, 470, "PCB OBCC · 44 × 44", "#e8eaf6", "#283593")
chip(1560, 240, 130, 390, "XIAO", "ESP32-S3")
for net, y, lab in [("5V", 260, "5V"), ("3V3", 290, "3V3"), ("GND", 320, "GND"), ("SCL", 360, "SCL D5"),
                    ("SDA", 395, "SDA D4"), ("OBC_TX", 450, "TX D6"), ("GPS_TX", 490, "RX D7"),
                    ("PWM", 550, "PWM D0"), ("GPS_EN", 595, "EN D1")]:
    port(net, y, 1470, lab)
    line(K[net], (1550, y), (1560, y))
chip(1740, 340, 135, 100, "RFM95W", "915 MHz")
line("spi", (1690, 370), (1740, 370)); text(1715, 352, "SPI", 15, True, C["spi"])
line("dig", (1740, 415), (1690, 415)); arrow("dig", 1690, 415, -1, 0)
text(1715, 433, "DIO0", 15, True, C["dig"])
chip(1940, 340, 140, 100, "Antena", "de resorte")
line("rf", (1875, 390), (1940, 390)); arrow("rf", 1940, 390, 1, 0)

# Sensores (ADS + AMS)
board(1470, 690, 420, 550, "PCB Sensores · 44 × 44", "#e8f5e9", "#1b5e20")
chip(1700, 750, 170, 110, "ICM-20948", "1,8 V · 0x68")
chip(1700, 890, 170, 110, "Conector GPS", "JST PH 6 vías")
chip(1700, 1080, 170, 110, "BME280", "chip · 0x76")
for net, y, to in [("3V3", 740, 0), ("GND", 770, 0), ("SCL", 800, 1), ("SDA", 835, 1),
                   ("OBC_TX", 915, 1), ("GPS_TX", 960, 1), ("GPS_EN", 1000, 0)]:
    port(net, y, 1470)
    if to:
        line(K[net], (1550, y), (1700, y))
arrow("uart", 1700, 915, 1, 0)
line("dig", (1550, 1000), (1700, 1000))
for x, y, by in [(1660, 800, 1115), (1630, 835, 1155)]:
    line("i2c", (x, y), (x, by), (1700, by))
    dot("i2c", x, y)
chip(1940, 890, 140, 110, "GPS", "UBX-G7020")
line("uart", (1870, 945), (1940, 945))

for i, (name, k) in enumerate([("potencia", "pot"), ("tierra", "gnd"), ("I²C", "i2c"), ("UART", "uart"),
                               ("digital / PWM", "dig"), ("SPI", "spi"), ("RF", "rf")]):
    x = 80 + i * 200
    line(k, (x, 1290), (x + 45, 1290), w=6)
    text(x + 57, 1290, name, 18, anchor="lm")
text(2080, 1290, "punto = conexión al bus; cruce sin punto = no conecta", 16, fill="#555555", anchor="rm")

out = os.path.join(os.path.dirname(os.path.abspath(__file__)), "bloques_nivel2.png")
im.save(out)
print(out)
