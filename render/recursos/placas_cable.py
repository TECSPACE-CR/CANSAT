"""Trayectoria de los 4 hilos del GPS (mm locales de la placa de sensores: x, y hacia arriba, h) -> placas_cable.json.
Cadena de nodos relajada: longitud fija, radio de curvatura mínimo, sin tocarse entre sí, ni placa, GPS, conectores o bahía.
Ejecutar con venv/Scripts/python.exe."""
import json, os
import numpy as np

AQUI = os.path.dirname(os.path.abspath(__file__))
D, DS, RMIN, RECTO = 0.8, 0.6, 3.8, 1.5      # Ø exterior, paso, radio 3xØ, salida recta (mm)
XG, HG, XP, HP = 28.0, 6.75, 33.95, 4.0       # cara de salida y eje de SHR-04 (GPS) y PHR-6 (J2)
TECHO, PLACA = 11.6, 1.6                      # suelo de la bahía y cara superior de la placa
CAJAS = [  # (x0, x1, y0, y1, h0, h1)
    (8.9, 27.0, -25.1, -6.9, 1.6, 8.15),       # módulo BE-180 con blindaje y etiqueta
    (22.7, XG - 0.5, -18.6, -13.4, 5.3, 8.2),        # conector del GPS con su carcasa
    (XP + 0.5, 43.6, -24.0, -10.0, 1.6, 6.45),       # J2 con la PHR-6
]
CIL = [(40, -4, 3.0, 4.2), (40, -40, 3.0, 4.2)]  # cabezas M3 (x, y, radio, h)
# señal, color, y en el GPS (orden G T R V), y en J2 (pines 2 a 5 de gen_sensores.py)
HILOS = [("GND", "negro", -17.5, -14.0), ("TXD_GPS", "verde", -16.5, -18.0),
         ("RXD_GPS", "blanco", -15.5, -16.0), ("VCC", "rojo", -14.5, -20.0)]

def remuestrea(p, n):
    s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))]
    t = np.linspace(0, s[-1], n)
    return np.c_[[np.interp(t, s, p[:, k]) for k in range(3)]].T, s[-1]

azar = np.random.default_rng(int(os.environ.get("SEMILLA", 7)))
P = []
for i, (_, _, yg, yp) in enumerate(HILOS):
    o = (-1.5, -0.5, 0.5, 1.5)[i]             # carril dentro del lazo
    q = [(XG, yg, HG), (XG + RECTO, yg, HG), (30.8, yg + 1.2, 7.7), (29.6 + 0.3 * o, -8, 9.8 + 0.35 * o),
         (28.6 + 0.9 * o, 0, 10.0 + 0.3 * o), (32.2, 5.0 + 1.1 * o, 9.8 + 0.3 * o), (35.8 - 0.9 * o, 0, 9.4 + 0.3 * o),
         (33.6 - 0.4 * o, -8, 9.0), (31.6, yp + 2.0, 7.4), (31.4, yp, 4.7), (XP - RECTO, yp, HP), (XP, yp, HP)]
    q = np.array(q, float)
    q[3:-4] += azar.normal(0, 0.25, q[3:-4].shape)
    P.append(q)
largo = max(remuestrea(q, 200)[1] for q in P)
N = int(largo / DS) + 1
P = np.array([remuestrea(q, N)[0] for q in P])
ds = [np.linalg.norm(np.diff(p, axis=0), axis=1).mean() for p in P]
fijo = np.zeros(N, bool)
for p, d in zip(P, ds):
    k = int(round(RECTO / d)) + 1
    fijo[:k] = fijo[-k:] = True
P0 = P.copy()

for it in range(int(os.environ.get("ITER", 6000))):
    for w in range(4):
        p = P[w]
        q = p.copy()
        q[1:-1] += 0.12 * (0.5 * (p[:-2] + p[2:]) - p[1:-1])          # tiende a suavizar
        for k in (1, 2, 4):                                           # radio mínimo: flecha máxima
            v = q[k:-k] - 0.5 * (q[:-2 * k] + q[2 * k:])
            d = np.linalg.norm(v, axis=1, keepdims=True)
            sobra = np.clip(d - (k * ds[w]) ** 2 / (2 * RMIN), 0, None) * v / (d + 1e-9)
            movil = ~fijo[:, None]
            q[k:-k] -= 0.3 * sobra * movil[k:-k]
            q[:-2 * k] += 0.15 * sobra * movil[:-2 * k]
            q[2 * k:] += 0.15 * sobra * movil[2 * k:]
        for par in (0, 1):                                            # longitud de cada tramo
            a, b = q[par:-1:2], q[par + 1::2]
            v = b - a
            d = np.linalg.norm(v, axis=1, keepdims=True)
            c = 0.45 * (d - ds[w]) * v / (d + 1e-9)
            a += c
            b -= c
        P[w] = np.where(fijo[:, None], P0[w], q)
    for a in range(4):                                                # hilo contra hilo
        for b in range(a + 1, 4):
            v = P[b][None, :, :] - P[a][:, None, :]
            d = np.linalg.norm(v, axis=2)
            i, j = np.nonzero(d < D + 0.08)
            if len(i):
                c = v[i, j] / (d[i, j, None] + 1e-9) * (D + 0.08 - d[i, j, None]) * 0.25
                np.add.at(P[a], i, -c)
                np.add.at(P[b], j, c)
    for w in range(4):                                                # obstáculos
        p = P[w]
        p[:, 2] = np.clip(p[:, 2], PLACA + D / 2 + 0.1, TECHO - D / 2 - 0.1)
        r = D / 2 + 0.08
        for x0, x1, y0, y1, h0, h1 in CAJAS:
            lo, hi = np.array((x0 - r, y0 - r, h0 - r)), np.array((x1 + r, y1 + r, h1 + r))
            d = np.where(((p > lo) & (p < hi)).all(1))[0]
            for i in d:
                sale = np.r_[p[i] - lo, hi - p[i]]
                k = int(sale.argmin())
                p[i, k % 3] = (lo, hi)[k // 3][k % 3]
        for cx, cy, rc, hc in CIL:
            v = p[:, :2] - (cx, cy)
            d = np.linalg.norm(v, axis=1)
            m = (d < rc + r) & (p[:, 2] < hc + r)
            p[m, :2] = (cx, cy) + v[m] / d[m, None] * (rc + r)
        P[w] = np.where(fijo[:, None], P0[w], p)

def radio(p):
    a, b, c = p[:-4], p[2:-2], p[4:]
    area = np.linalg.norm(np.cross(b - a, c - a), axis=1)
    lados = np.linalg.norm(b - a, axis=1) * np.linalg.norm(c - b, axis=1) * np.linalg.norm(c - a, axis=1)
    return np.min(lados / (2 * area + 1e-9))

sep = min(np.linalg.norm(P[a][:, None] - P[b][None], axis=2).min() for a in range(4) for b in range(a + 1, 4))
for (n, *_), p in zip(HILOS, P):
    print(n, "largo %.0f mm, radio mín %.2f mm, h %.1f-%.1f" % (np.linalg.norm(np.diff(p, axis=0), axis=1).sum(), radio(p), p[:, 2].min(), p[:, 2].max()))
print("separación mínima entre ejes %.2f mm (Ø %.1f)" % (sep, D))
json.dump(dict(diametro=D, hilos=[dict(senal=n, color=c, yg=yg, yp=yp, puntos=np.round(p, 3).tolist()) for (n, c, yg, yp), p in zip(HILOS, P)]),
          open(AQUI + "/placas_cable.json", "w"), separators=(",", ":"))
