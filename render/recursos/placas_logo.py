"""Vectoriza el logo TECSPACE (PNG blanco) a polígonos para la serigrafía: placas_logo.json.
Unidades: fracción del ancho del logo, origen en el centro. Ejecutar con venv/Scripts/python.exe."""
import json, os
import numpy as np
from PIL import Image

AQUI = os.path.dirname(os.path.abspath(__file__))
a = Image.open(AQUI + "/logo_tecspace_blanco.png").split()[-1]
a = a.crop(a.getbbox())
m = np.pad(np.array(a) > 127, 1)

# aristas de borde entre píxeles, con el relleno siempre a la derecha del recorrido
sig = {}
for y, x in zip(*np.nonzero(m)):
    for dy, dx, p, q in ((-1, 0, (x, y), (x + 1, y)), (0, 1, (x + 1, y), (x + 1, y + 1)),
                         (1, 0, (x + 1, y + 1), (x, y + 1)), (0, -1, (x, y + 1), (x, y))):
        if not m[y + dy, x + dx]:
            sig.setdefault((int(p[0]), int(p[1])), []).append((int(q[0]), int(q[1])))

def simplifica(p, tol=1.0):  # Douglas-Peucker
    if len(p) < 3:
        return p
    d = p[-1] - p[0]
    r = p - p[0]
    n = np.hypot(*d)
    dist = np.abs(d[0] * r[:, 1] - d[1] * r[:, 0]) / n if n else np.hypot(*r.T)
    i = int(dist.argmax())
    if dist[i] <= tol:
        return p[[0, -1]]
    return np.vstack([simplifica(p[:i + 1], tol)[:-1], simplifica(p[i:], tol)])

lazos = []
while sig:
    ini = p = next(iter(sig))
    lazo = [p]
    while True:
        q = sig[p].pop()
        if not sig[p]:
            del sig[p]
        p = q
        if p == ini:
            break
        lazo.append(p)
    v = np.array(lazo + [ini], float)
    lejos = int(np.hypot(*(v - v[0]).T).argmax())
    v = np.vstack([simplifica(v[:lejos + 1])[:-1], simplifica(v[lejos:])[:-1]])
    area = float(np.sum(v[:, 0] * np.roll(v[:, 1], -1) - np.roll(v[:, 0], -1) * v[:, 1]) / 2)
    if abs(area) > 40:
        lazos.append((area, v))

W, H = m.shape[1] / 2, m.shape[0] / 2
def dentro(p, v):
    x, y = p
    r = np.roll(v, -1, axis=0)
    cruza = (v[:, 1] > y) != (r[:, 1] > y)
    return bool(np.sum(x < (r[cruza, 0] - v[cruza, 0]) * (y - v[cruza, 1]) / (r[cruza, 1] - v[cruza, 1]) + v[cruza, 0]) % 2)

norm = lambda v: np.round((v - [W, H]) / a.width, 6).tolist()
polis = [dict(borde=v, huecos=[]) for s, v in lazos if s > 0]
for s, v in lazos:
    if s < 0:
        medio = (v[0] + v[1]) / 2
        min((p for p in polis if dentro(medio, p["borde"])), key=lambda p: np.ptp(p["borde"], axis=0).prod())["huecos"].append(v)
json.dump([dict(borde=norm(p["borde"]), huecos=[norm(h) for h in p["huecos"]]) for p in polis],
          open(AQUI + "/placas_logo.json", "w"))
print(len(polis), "polígonos,", sum(len(p["huecos"]) for p in polis), "huecos,", a.size)
