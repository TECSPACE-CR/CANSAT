import subprocess
from PIL import Image, ImageDraw, ImageFont
K = "C:/Program Files/KiCad/10.0/bin/kicad-cli.exe"
vistas = (("bottom.png", ["--side", "bottom"], "Cara inferior: sensores"),
          ("top.png", ["--side", "top"], "Cara superior: GPS y conector"),
          ("iso.png", ["--rotate", "315,0,30", "--zoom", "0.8"], "Perspectiva"))
im = Image.new("RGB", (3060, 1070), "white"); d = ImageDraw.Draw(im); f = ImageFont.truetype("arialbd.ttf", 34)
for i, (n, op, t) in enumerate(vistas):
    subprocess.run([K, "pcb", "render", *op, "--width", "1000", "--height", "1000", "-o", n, "sensores.kicad_pcb"], check=True, capture_output=True)
    a = Image.open(n).convert("RGBA"); im.paste(a, (i * 1020, 70), a); d.text((i * 1020 + 500, 35), t, font=f, fill="black", anchor="mm")
im.save("caras.png")
