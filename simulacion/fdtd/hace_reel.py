"""En Colab: python hace_reel.py prueba | final. Instala Blender, renderiza la placa (reanudable) y compone el campo -> limpio.mp4"""
import os
import re
import subprocess
import sys
import time
import urllib.request

BASE = "https://download.blender.org/release/Blender5.2/"
modo = sys.argv[1]
h = urllib.request.urlopen(urllib.request.Request(BASE, headers={"User-Agent": "render"}), timeout=60).read().decode()
nom = max(set(re.findall(r"blender-5\.2\.\d+-linux-x64(?=\.tar\.xz)", h)), key=lambda s: int(s.split(".")[2].split("-")[0]))
if not os.path.exists(nom + "/blender"):
    subprocess.run("apt-get -qq update; apt-get -qq install -y libxi6 libxxf86vm1 libxfixes3 libxrender1 libxkbcommon0 libsm6 libice6 libgl1 libegl1 xz-utils", shell=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    subprocess.run(f"wget -q {BASE}{nom}.tar.xz && tar -xf {nom}.tar.xz && rm {nom}.tar.xz", shell=True, check=True)
import tomas

PRUEBA = [int((tomas.INI[k] + u * (tomas.INI[k + 1] - tomas.INI[k])) * 30) for k, u in ((0, .5), (1, .36), (1, .75), (2, .45), (2, .8), (3, .5), (4, .28), (4, .85))]
cu = ",".join(map(str, PRUEBA)) if modo == "prueba" else f"0:{tomas.NF}"
t0, n = time.time(), 0
p = subprocess.Popen([f"./{nom}/blender", "-b", "obcc.blend", "--python-exit-code", "1", "--python", "escena3d.py", "--", "--salida", "placa", "--ancho", "1080", "--alto", "1920", "--cuadros", cu],
                     stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, errors="replace")
ult = []
for l in p.stdout:
    ult = (ult + [l])[-25:]
    if l.startswith("CUADRO"):
        n += 1
        if n < 3 or n % 50 == 0 or modo == "prueba":
            print(l.strip(), f"{(time.time() - t0) / n:.1f} s por cuadro", flush=True)
if p.wait():
    sys.exit("".join(ult))
import compone
from PIL import Image

R = compone.Reel()
if modo == "prueba":
    H = Image.new("RGB", (4 * 540, 2 * 960))
    for k, i in enumerate(PRUEBA):
        t1 = time.time()
        im = Image.fromarray(R.cuadro(i))
        im.save(f"previa_{i:04d}.png")
        print("campo", i, f"{time.time() - t1:.1f} s", flush=True)
        H.paste(im.resize((540, 960), Image.LANCZOS), (k % 4 * 540, k // 4 * 960))
    H.save("previa.jpg", quality=92)
else:
    R.video()
    print("limpio.mp4", os.path.getsize("limpio.mp4") / 1e6, "MB")
