"""Une cuadros/, voz/ y subtítulos en mision_previa.mp4 (ffmpeg y Pillow).  python montaje.py [paso]"""
import glob
import json
import os
import subprocess
import sys
import numpy as np
import soundfile as sf
from PIL import Image, ImageDraw, ImageFont

PASO, FPS = int(sys.argv[1]) if len(sys.argv) > 1 else 1, 24
SR = 48000
datos = json.load(open("narracion.json", encoding="utf-8"))
total = sum(x["seg"] for x in datos)
pista = np.zeros(int(total * SR) + SR)
W, H = Image.open(sorted(glob.glob("cuadros/t01_*.png"))[0]).size
fuente = ImageFont.truetype(glob.glob("/usr/share/fonts/truetype/lato/Lato-Bold.ttf")[0], round(H * 0.026))
logo = Image.open("logo_tecspace_blanco.png").convert("RGBA")
logo = logo.resize((round(W * 0.62), round(W * 0.62 * logo.height / logo.width)), Image.LANCZOS)
os.makedirs("final", exist_ok=True)


def voz(ruta, hueco):
    """Quita silencios de los extremos, ajusta el volumen y, si no cabe, acelera hasta 1,25 sin cambiar el tono."""
    a, sr = sf.read(ruta)
    fuerte = np.flatnonzero(np.abs(a) > 0.02 * np.abs(a).max())
    a = a[max(0, fuerte[0] - sr // 20):fuerte[-1] + sr // 8]
    v = min(1.25, max(1.0, len(a) / sr / hueco))
    if v > 1.0:
        print(f"  {ruta}: {len(a) / sr:.2f} s en {hueco:.2f} s, acelera {v:.2f}")
    sf.write("tmp.wav", a / np.abs(a).max() * 0.85, sr)
    subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-i", "tmp.wav", "-af", f"atempo={v},aresample={SR}", "-ac", "1", "tmp2.wav"], check=True)
    return sf.read("tmp2.wav")[0]


def parrafo(texto):
    lineas, d = [""], ImageDraw.Draw(Image.new("L", (1, 1)))
    for p in texto.split():
        if d.textlength((lineas[-1] + " " + p).strip(), font=fuente) > W * 0.84:
            lineas.append("")
        lineas[-1] = (lineas[-1] + " " + p).strip()
    return lineas


def trozos(texto, t0, t1):
    """Reparte el texto en subtítulos de hasta dos líneas, con tiempo proporcional a las letras."""
    l = parrafo(texto)
    b = ["\n".join(l[i:i + 2]) for i in range(0, len(l), 2)]
    n, r = sum(map(len, b)), []
    for x in b:
        r.append((x, t0, t0 + (t1 - t0) * len(x) / n))
        t0 = r[-1][2]
    return r


t, k = 0.0, 0
for x in datos:
    subs = []
    partes = x.get("pausas", [[x["texto"], 0.25]])
    for i, (texto, ini) in enumerate(partes):
        fin = partes[i + 1][1] if i + 1 < len(partes) else x["seg"]
        a = voz(f"voz/{x['toma']}_{i}.wav", fin - ini - 0.1)
        p = int((t + ini) * SR)
        pista[p:p + len(a)] += a[:len(pista) - p]
        subs += trozos(texto, ini, min(fin, ini + len(a) / SR + 0.15))
    for f in range(1, round(x["seg"] * FPS) + 1, PASO):
        im = Image.open(f"cuadros/{x['toma']}_{f:04d}.png").convert("RGB")
        s = (f - 1) / FPS
        capa = Image.new("RGBA", im.size)
        d = ImageDraw.Draw(capa)
        for texto, a, b in subs:
            if a <= s < b:
                d.multiline_text((W / 2, H * 0.87), texto, font=fuente, fill="white", anchor="mm", align="center", stroke_width=round(H * 0.0028), stroke_fill=(0, 0, 0, 220), spacing=8)
        if x["toma"] == "t07":
            d.text((W / 2, H * 0.10), "Onda calculada, no medida", font=fuente.font_variant(size=round(H * 0.017)), fill=(200, 206, 216), anchor="mm")
        if x["toma"] == "t11" and s > 1.8:
            q = logo.copy()
            q.putalpha(q.getchannel("A").point(lambda v: int(v * min(1, (s - 1.8) / 0.6))))
            capa.alpha_composite(q, ((W - q.width) // 2, round(H * 0.15)))
        if x["toma"] == "t01" and s > x["seg"] - 0.25:
            im = Image.new("RGB", im.size)
        im.paste(capa, (0, 0), capa)
        im.save(f"final/{k:05d}.jpg", quality=95)
        k += 1
    t += x["seg"]
sf.write("pista.wav", pista[:int(total * SR)], SR)
subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-framerate", str(FPS / PASO), "-i", "final/%05d.jpg", "-i", "pista.wav", "-r", str(FPS), "-c:v", "libx264", "-crf", "19",
                "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "160k", "-movflags", "+faststart", "mision_previa.mp4"], check=True)
print("mision_previa.mp4", round(os.path.getsize("mision_previa.mp4") / 1e6, 1), "MB", total, "s")
