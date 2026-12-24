"""Guion de camara del reel: 6 tomas. La misma funcion la usan Blender y el trazador. Tiempos en segundos; BU = 10 mm."""
import json
import math
import os

FPS = 30
INI = [0, 4, 8.5, 14.5, 18, 22.5, 25]                          # se reemplaza con los tiempos de la voz (tiempos.json)
if os.path.exists("tiempos.json"):
    INI = json.load(open("tiempos.json"))
NF = round(INI[-1] * FPS)
RADIO, PI, ANT = (0.0, 0.84, 2.7), (-1.27, 0.25, 2.72), (-2.36, 0.13, 3.75)
suave = lambda t: (lambda t: t * t * t * (t * (6 * t - 15) + 10))(min(max(t, 0), 1))
golpe = lambda t: 1 - (1 - min(max(t, 0), 1)) ** 4             # arranca de golpe y frena: crash zoom
# claves (fraccion, acimut, elevacion, distancia, foco, lente mm, curva)
CLAVES = [
    [(0, 196, -62, 19, (0, 0, 2.8), 50, suave), (.05, 196, -62, 18.6, (0, 0, 2.8), 50, suave), (.2, 203, -56, 7.6, (-0.95, 0.35, 2.9), 50, golpe), (1, 214, -44, 7.0, (-1.2, 0.3, 3.0), 50, suave)],
    [(0, 200, -52, 4.6, (-0.5, 0.6, 2.7), 50, suave), (.5, 212, -34, 6.2, (-1.7, 0.2, 3.3), 50, suave), (1, 206, -42, 5.2, (-1.2, 0.35, 2.9), 50, suave)],
    [(0, 198, -60, 4.6, (-1.0, 0.45, 2.7), 60, suave), (.4, 192, -66, 2.3, PI, 60, suave), (1, 198, -60, 2.1, PI, 60, suave)],
    [(0, 218, 4, 9.6, (-1.7, 0.13, 3.6), 50, suave), (1, 246, 14, 8.8, (-1.7, 0.13, 3.6), 50, suave)],
    [(0, 236, 10, 13, (-1.7, 0.13, 3.7), 85, suave), (.3, 240, 11, 5.0, (-1.7, 0.13, 3.7), 85 * 5.0 / 13, suave), (.72, 250, 50, 84, (0, 0, 3.6), 85 * 5.0 / 13, suave), (1, 254, 52, 86, (0, 0, 3.6), 85 * 5.0 / 13, suave)],
    [(0, 236, 26, 12.5, (-0.3, 0, 3.0), 50, suave), (1, 246, 24, 11, (-0.3, 0, 3.0), 50, suave)]]
TEMBLOR = {1: (0.52, 0.055)}                                   # toma: (fraccion en que rebota la onda, amplitud)


def toma(i):
    t = i / FPS
    k = max(q for q in range(6) if t >= INI[q] - 1e-6)
    return k, t - INI[k], (t - INI[k]) / (INI[k + 1] - INI[k])


def camara(i, k=None, u=None):
    """-> (posicion, foco, lente)."""
    if k is None:
        k, s, u = toma(i)
    s = u * (INI[k + 1] - INI[k])
    c = CLAVES[k]
    a, b = next(((p, q) for p, q in zip(c, c[1:]) if u <= q[0]), (c[-2], c[-1]))
    w = b[6]((u - a[0]) / (b[0] - a[0]))
    m = lambda p, q: p + (q - p) * w
    az, el = math.radians(m(a[1], b[1])), math.radians(m(a[2], b[2]))
    f = [m(p, q) for p, q in zip(a[4], b[4])]
    if c is CLAVES[4] and a[0] == 0:                           # dolly zoom: distancia/lente constante, la antena no cambia de tamano
        d = m(a[3], b[3])
        le = 85 * d / 13
    else:
        d, le = (a[3] * (b[3] / a[3]) ** w), m(a[5], b[5])
    d_ = [math.cos(el) * math.cos(az), math.cos(el) * math.sin(az), math.sin(el)]
    am = 0.0035 * d                                            # camara en mano, casi imperceptible
    if k in TEMBLOR:
        x = s - TEMBLOR[k][0] * (INI[k + 1] - INI[k])
        am += TEMBLOR[k][1] * math.exp(-x / 0.16) if x >= 0 else 0
    tt = i / FPS
    r = [am * (math.sin(tt * a_ + p) + 0.6 * math.sin(tt * b_ + 2 * p)) / 1.6 for a_, b_, p in ((1.7, 31, 0), (1.3, 37, 1.1), (1.9, 41, 2.3))]
    f = [p + q for p, q in zip(f, r)]
    return [p + d * q for p, q in zip(f, d_)], f, le
