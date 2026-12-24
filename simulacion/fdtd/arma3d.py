"""Cuaderno autocontenido de Colab. Uso: python arma3d.py ruta/obcc.blend"""
import base64, gzip, json, sys
b64 = lambda r, z=False: base64.b64encode(gzip.compress(open(r, "rb").read(), 9) if z else open(r, "rb").read()).decode()
C = lambda s: {"cell_type": "code", "metadata": {}, "execution_count": None, "outputs": [], "source": s}
cel = [{"cell_type": "markdown", "metadata": {}, "source": "# Antena LoRa en 3D: antes y después del ajuste\nFDTD en GPU con el cobre real, red de 3 puertos para el ajuste, placa en Cycles y trazador del campo en JAX. **Supuesto:** resorte, FR4 y Q = 50 de la bobina. **Fuera del cálculo:** módulos, otras placas y carcasa. Nada está medido."},
 C(f"import os, base64, gzip\nos.environ['XLA_PYTHON_CLIENT_PREALLOCATE'] = 'false'\nopen('obcc.json','wb').write(gzip.decompress(base64.b64decode('{b64('obcc.json', True)}')))\nopen('obcc.blend','wb').write(base64.b64decode('{b64(sys.argv[1])}'))\n!pip -q install OpenEXR\nimport jax; assert jax.default_backend() == 'gpu'; print(jax.devices())"),
 *[C(f"%%writefile {n}\n" + open(n, encoding="utf-8").read()) for n in ("malla.py", "fdtd.py", "red.py", "campo_vivo.py", "compone.py", "escena3d.py")],
 C("""import json, numpy as np
from malla import construye
from fdtd import *
import red
from IPython.display import Image, Video, display
m1 = construye('obcc.json', ajuste=True)
f, Z = red.tres_puertos(m1); np.savez('red.npz', f=f, Z=Z)
L, C, r = red.busca(f, Z); json.dump(r, open('ajuste.json', 'w'), indent=1); print(json.dumps(r, indent=1))
red.smith(f, Z, L, C); display(Image('smith.png', width=900))"""),
 C("""from campo_vivo import guarda
v = seno(10); t = np.arange(len(v)) / PPC
fas = lambda x: 2 * np.mean(x[-2 * PPC:] * np.exp(-2j * np.pi * t[-2 * PPC:]))
def refleja(V):
    a, b = fas(V), fas(v); z = a / ((b - a) / R0); return z, abs((z - R0) / (z + R0)) ** 2
m0 = construye('obcc.json')
VA, _ = guarda(m0, prepara(m0), v, 'sin.npy'); print('sin ajuste, onda continua:', refleja(VA))
VB, IB = guarda(m1, prepara(m1, L, L * red.W / red.QL, C), v, 'con.npy'); print('con ajuste, onda continua:', refleja(VB))
np.savez('ondas.npz', v=v, VA=VA, VB=VB, IB=IB)"""),
 C("""import subprocess, urllib.request, re, os
base = 'https://download.blender.org/release/Blender5.2/'
nom = max(re.findall(r'blender-5\\.2\\.\\d+-linux-x64(?=\\.tar\\.xz)', urllib.request.urlopen(urllib.request.Request(base, headers={'User-Agent': 'render'})).read().decode()), key=lambda s: int(s.split('.')[2].split('-')[0]))
!apt-get -qq install -y libxi6 libxxf86vm1 libxfixes3 libxrender1 libxkbcommon0 libsm6 libice6 libgl1 libegl1 xz-utils > /dev/null 2>&1
if not os.path.exists(nom): subprocess.run(f'wget -q {base}{nom}.tar.xz && tar -xf {nom}.tar.xz && rm {nom}.tar.xz', shell=True, check=True)
BL = f'./{nom}/blender -b obcc.blend --python-exit-code 1 --python escena3d.py -- --salida placa --ancho 1080 --alto 1920 '
import time; t0 = time.time()
q = subprocess.run(BL + '--cuadros 30,120,215,290', shell=True, capture_output=True, text=True); print(q.returncode, time.time() - t0, (q.stdout + q.stderr)[-600:])
import compone
r = json.load(open('ajuste.json')); lim = compone.escala('con.npy'); print('escala', lim)
ROJO, VERDE = (255, 122, 107), (93, 255, 155)
DOBLE = [('sin.npy', f"Sin ajuste: refleja el {100 * r['sin_ajuste']['refleja']:.0f} %", ROJO), ('con.npy', f"Con ajuste: refleja el {100 * r['con_ajuste']['refleja']:.0f} %", VERDE)]
compone.video('doble', DOBLE, 'prev', cuadros=[30, 120, 215, 290], lim=lim)
from PIL import Image as I
h = I.new('RGB', (2160, 960)); [h.paste(I.open(f'prev_{i:04d}.png').resize((540, 960)), (540 * k, 0)) for k, i in enumerate((30, 120, 215, 290))]; h.save('prev_hoja.png'); display(Image('prev_hoja.png', width=1000))""")]
json.dump({"nbformat": 4, "nbformat_minor": 0, "metadata": {"accelerator": "GPU", "colab": {"gpuType": "T4"}, "kernelspec": {"name": "python3", "display_name": "Python 3"}}, "cells": cel}, open("antena_3d.ipynb", "w", encoding="utf-8"), ensure_ascii=False)
