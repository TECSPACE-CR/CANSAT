"""Cuaderno autocontenido de Colab. Uso: python arma3d.py ruta/obcc.blend"""
import base64, gzip, json, sys
b64 = lambda r, z=False: base64.b64encode(gzip.compress(open(r, "rb").read(), 9) if z else open(r, "rb").read()).decode()
C = lambda s: {"cell_type": "code", "metadata": {}, "execution_count": None, "outputs": [], "source": s}
cel = [{"cell_type": "markdown", "metadata": {}, "source": "# Antena LoRa en 3D: antes y después del ajuste\nFDTD en GPU con el cobre real, red de 4 puertos (radio, R3, R5, R4) para el ajuste, placa en Cycles y trazador del campo en JAX. **Supuesto:** resorte, FR4 y Q = 50 de la bobina, Q = 200 de los capacitores. **Fuera del cálculo:** módulos, otras placas y carcasa. Nada está medido."},
 C(f"import os, base64, gzip\nos.environ['XLA_PYTHON_CLIENT_PREALLOCATE'] = 'false'\nopen('obcc.json','wb').write(gzip.decompress(base64.b64decode('{b64('obcc.json', True)}')))\nopen('obcc.blend','wb').write(base64.b64decode('{b64(sys.argv[1])}'))\n!pip -q install OpenEXR\nimport jax; assert jax.default_backend() == 'gpu'; print(jax.devices())"),
 *[C(f"%%writefile {n}\n" + open(n, encoding="utf-8").read()) for n in ("malla.py", "fdtd.py", "red.py", "prueba_red.py", "campo_vivo.py", "tomas.py", "escena3d.py")],
 C("!python prueba_red.py"),
 C("""import json, numpy as np
from malla import construye
import red
from IPython.display import Image, display
m = construye('obcc.json', ajuste=True)
print('huecos', {k: m[k] for k in ('puerto', 'R3', 'R5', 'R4')})
f, Z, CAM = red.puertos(m); np.savez('red.npz', f=f, Z=Z, CAM=CAM)"""),
 C("""p, r = red.busca(f, Z); json.dump(dict(r, p=p), open('ajuste.json', 'w'), indent=1); print(json.dumps(r, indent=1))
np.save('sin.npy', red.campo(f, Z, CAM)); np.save('con.npy', red.campo(f, Z, CAM, p))
red.smith(f, Z, p); display(Image('smith.png', width=900))""")]
json.dump({"nbformat": 4, "nbformat_minor": 0, "metadata": {"accelerator": "GPU", "colab": {"gpuType": "T4"}, "kernelspec": {"name": "python3", "display_name": "Python 3"}}, "cells": cel}, open("antena_pi.ipynb", "w", encoding="utf-8"), ensure_ascii=False)
