import base64, gzip, json
g = base64.b64encode(gzip.compress(open("obcc.json", "rb").read(), 9)).decode()
print("geometria", len(g) // 1000, "kB")
C = lambda s: {"cell_type": "code", "metadata": {}, "execution_count": None, "outputs": [], "source": s}
T = lambda s: {"cell_type": "markdown", "metadata": {}, "source": s}
cel = [T("# Antena LoRa de la OBCC: primeros 4 ciclos (FDTD en GPU)\nPolígonos de cobre reales exportados de KiCad. **Supuesto:** medidas del resorte, FR4 (εr 4,3; tan δ 0,02), metal sin pérdidas. **Ausente:** módulos, otras placas, batería y carcasa. Nada está medido."),
 C(f"import base64, gzip\nopen('obcc.json','wb').write(gzip.decompress(base64.b64decode('{g}')))\nimport jax; print(jax.devices())"),
 *[C(f"%%writefile {n}\n" + open(n, encoding="utf-8").read()) for n in ("malla.py", "fdtd.py", "dibuja.py")],
 C("""import numpy as np, jax
from malla import construye, H
from fdtd import *
assert jax.default_backend() == 'gpu', 'activa la GPU: Entorno de ejecucion > Cambiar tipo'
m = construye('obcc.json'); S = prepara(m); print(m['N'])
kS = m['kB'] - 3; ALT = 3 * H                                  # superficie: 0,96 mm por fuera de la cara de las pistas
v = seno(4)
V, cu = corre(m, S, v, dict(superficie=(2, kS), corte=(1, int(np.argmin(abs(m['Y'] - 21.05))))))
np.savez_compressed('campo_4ciclos.npz', V=V, v=v, x=m['X'], y=m['Y'], z=m['Z'], nucleo=np.array(m['nucleo']), **{k: x.astype('f2') for k, x in cu.items()})
print('Vmax puerto', abs(V).max(), 'Emax', {k: float(abs(x).max()) for k, x in cu.items()})"""),
 C("""from dibuja import anima
anima(m, cu, V, v, ALT)
from IPython.display import Image, display
display(Image('cuadro_240.png', width=520))"""),
 C("""f, Z, cola = impedancia(m, S)
k = int(np.argmin(abs(f - F0))); g = abs((Z[k] - 50) / (Z[k] + 50)) ** 2
cr = [round(f[i] / 1e6) for i in range(len(f) - 1) if Z[i].imag < 0 <= Z[i + 1].imag]
print(f'Z(915) = {Z[k]:.1f} ohm · entra {100 * (1 - g):.1f} % · resonancias {cr} MHz · cola {cola:.1e} · R minima {Z.real.min():.2f}')
np.savez('impedancia.npz', f=f, Z=Z)""")]
json.dump({"nbformat": 4, "nbformat_minor": 0, "metadata": {"accelerator": "GPU", "colab": {"gpuType": "T4", "name": "antena_lora_fdtd.ipynb"}, "kernelspec": {"name": "python3", "display_name": "Python 3"}}, "cells": cel}, open("antena_lora_fdtd.ipynb", "w", encoding="utf-8"), ensure_ascii=False)
