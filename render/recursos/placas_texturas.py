"""Genera las texturas de placas.py: máscara de soldadura de cada cara (color + relieve) y etiqueta del GPS.
Ejecutar con venv/Scripts/python.exe después de placas_datos.py."""
import json, os, random
from PIL import Image, ImageDraw, ImageFilter, ImageFont

AQUI = os.path.dirname(os.path.abspath(__file__))
D = json.load(open(f"{AQUI}/placas_datos.json"))
PX = 36  # píxeles por mm en las caras
SIN, COBRE = (3, 29, 17), (30, 101, 47)  # máscara sobre FR4 y sobre cobre (sRGB)

def fuente(t, estilo="Bold"):
    f = ImageFont.truetype("C:/Windows/Fonts/bahnschrift.ttf", t)
    f.set_variation_by_name(estilo)
    return f

for nombre, d in D.items():
    W, H = (65, 28) if nombre == "trasera" else (44, 44)
    for cara in "FB":
        cu = Image.new("L", (W * PX, H * PX), 0)
        g = ImageDraw.Draw(cu)
        P = lambda q: (q[0] * PX, q[1] * PX)
        for z in d["zonas"]:
            if z["cara"] == cara:
                for lazos in z["polis"]:
                    g.polygon([P(q) for q in lazos[0]], fill=255)
                    for hueco in lazos[1:]:
                        g.polygon([P(q) for q in hueco], fill=0)
        for t in d["pistas"]:
            if t["cara"] == cara:
                w = t["w"] * PX
                g.line([P(t["a"]), P(t["b"])], fill=255, width=round(w))
                for q in (t["a"], t["b"]):
                    x, y = P(q)
                    g.ellipse([x - w / 2, y - w / 2, x + w / 2, y + w / 2], fill=255)
        hoyo = Image.new("L", cu.size, 0)
        h = ImageDraw.Draw(hoyo)
        for q in d["vias"]:
            x, y = P(q)
            for r, dib in ((0.45, lambda c: g.ellipse(c, fill=0)), (0.3, lambda c: g.ellipse(c, fill=255)), (0.15, lambda c: h.ellipse(c, fill=255))):
                dib([x - r * PX, y - r * PX, x + r * PX, y + r * PX])
        cu_s = cu.filter(ImageFilter.GaussianBlur(0.9))
        color = Image.composite(Image.new("RGB", cu.size, COBRE), Image.new("RGB", cu.size, SIN), cu_s)
        color = Image.composite(Image.new("RGB", cu.size, (7, 40, 23)), color, hoyo.filter(ImageFilter.GaussianBlur(0.6)))
        # trama leve de la fibra de vidrio
        ruido = Image.effect_noise((W * 6, H * 6), 18).resize(cu.size, Image.BICUBIC)
        color = Image.blend(color, Image.composite(Image.new("RGB", cu.size, (14, 62, 32)), color, ruido), 0.12)
        color.save(f"{AQUI}/placas_{nombre}_{cara}.png", optimize=True)
        alto = cu.point(lambda v: 90 + v * 120 // 255)
        alto.paste(75, mask=hoyo)
        alto.filter(ImageFilter.GaussianBlur(1.3)).resize((W * PX // 2, H * PX // 2)).save(f"{AQUI}/placas_{nombre}_{cara}_h.png", optimize=True)

def qr(g, x, y, lado, semilla):  # adorno con aspecto de QR: no codifica nada
    r, n = random.Random(semilla), 21
    m = lado / n
    for i in range(n):
        for j in range(n):
            esquina = next(((a, b) for a, b in ((0, 0), (14, 0), (0, 14)) if a <= i < a + 7 and b <= j < b + 7), None)
            if esquina:
                k = max(abs(i - esquina[0] - 3), abs(j - esquina[1] - 3))
                negro = k in (0, 1, 3)
            else:
                negro = r.random() < 0.5
            if negro:
                g.rectangle([x + i * m, y + j * m, x + (i + 1) * m, y + (j + 1) * m], fill=(12, 12, 12))

# Etiqueta del BE-180 (17 x 11,5 mm), redibujada a partir de las fotos del fabricante; sin número de serie
im = Image.new("RGB", (1360, 920), (226, 228, 228))
g = ImageDraw.Draw(im)
g.ellipse([70, 50, 330, 310], fill=(10, 10, 10))
g.text((203, 180), "B", font=fuente(220), fill=(235, 236, 236), anchor="mm")
g.text((345, 180), "eitian", font=fuente(255), fill=(10, 10, 10), anchor="lm")
g.text((70, 455), "BE-180", font=fuente(200), fill=(10, 10, 10), anchor="lm")
g.text((75, 650), "GNSS Module", font=fuente(112), fill=(10, 10, 10), anchor="lm")
g.text((75, 815), "M10 · GPS / BDS", font=fuente(105, "SemiBold"), fill=(10, 10, 10), anchor="lm")
qr(g, 790, 360, 250, 3)
qr(g, 1070, 460, 230, 7)
im.save(f"{AQUI}/placas_gps_etiqueta.png")

# Etiqueta blanca del blindaje del XIAO ESP32-S3 (12,2 x 10 mm), redibujada de la foto y el pinout de Seeed.
# Solo lo legible en la foto del producto (la del pinout añade además la marca japonesa; no se incluye).
im = Image.new("RGBA", (1464, 1200), (0, 0, 0, 0))
g = ImageDraw.Draw(im)
g.rounded_rectangle([4, 4, 1459, 1195], radius=70, fill=(240, 241, 240, 255))
tinta = (12, 12, 14, 255)
gruesa = lambda t: ImageFont.truetype("C:/Windows/Fonts/GOTHICB.TTF", t)
fina = lambda t: ImageFont.truetype("C:/Windows/Fonts/arial.ttf", t)

def ajustado(y, texto, f, ancho):  # centra el texto con el ancho pedido
    caja_ = f(200).getbbox(texto)
    g.text((732, y), texto, font=f(int(200 * ancho / (caja_[2] - caja_[0]))), fill=tinta, anchor="mm", stroke_width=2 if f is gruesa else 0, stroke_fill=tinta)

ajustado(210, "seeed studio", gruesa, 1290)
ajustado(430, "Model:XIAO-ESP32-S3", fina, 1160)
ajustado(575, "FCC ID:Z4T-XIAOESP32S3", fina, 1290)

def arco(cx, cy, r, grosor, a, b):
    g.arc([cx - r, cy - r, cx + r, cy + r], a, b, fill=tinta, width=grosor)

# marca FC: la F y dos C concéntricas
x0, y0 = 150, 720
g.rectangle([x0, y0 + 110, x0 + 62, y0 + 370], fill=tinta)
g.pieslice([x0, y0, x0 + 220, y0 + 220], 180, 270, fill=tinta)
g.pieslice([x0 + 62, y0 + 62, x0 + 158, y0 + 158], 180, 270, fill=(240, 241, 240, 255))
g.rectangle([x0 + 110, y0, x0 + 330, y0 + 62], fill=tinta)
g.rectangle([x0 + 62, y0 + 160, x0 + 190, y0 + 215], fill=tinta)
arco(x0 + 350, y0 + 190, 185, 58, 48, 312)
arco(x0 + 360, y0 + 190, 95, 50, 45, 315)
# marca CE
for cx in (900, 1190):
    arco(cx + 70, 910, 180, 62, 90, 270)
g.rectangle([1090, 882, 1225, 938], fill=tinta)
im.save(f"{AQUI}/placas_xiao_etiqueta.png")
