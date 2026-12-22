from PIL import Image, ImageDraw, ImageFont
im = Image.new("RGB", (3060, 1070), "white"); d = ImageDraw.Draw(im); f = ImageFont.truetype("arialbd.ttf", 34)
for i, (n, t) in enumerate((("top.png", "Cara superior"), ("bottom.png", "Cara inferior (lado batería)"), ("iso.png", "Perspectiva"))):
    a = Image.open(n).convert("RGBA"); im.paste(a, (i * 1020, 70), a); d.text((i * 1020 + 500, 35), t, font=f, fill="black", anchor="mm")
im.save("caras.png")
