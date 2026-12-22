"""Variante rack: jaula con rieles. Los módulos entran por el frente y se enchufan a la trasera; no usan separadores.
Mismas placas, tubo y tapa que carcasa.py. Piezas propias: jaula (base + espaldar + rieles), frente y mampara."""
import math
import build123d as b
import carcasa as c
from carcasa import caja, cil, PISO, MAMP, R_AJ

U_PARED, U_LABIO = 22.25, 20.8               # la placa llega a |U| = 22
# Varillas M3 pasantes de la base a la mampara; la izquierda en nailon por la antena
VARILLAS = [(-24.7, -12.7), (25.6, -7.8), (24.6, 13.4)]
TORN_FRENTE = (0, 25.5)

def riel(lado, piso, v0, v1, arriba=True, abajo=True):
    """Labios que abrazan 1,2 mm del borde; el inferior va a 45° para imprimir sin soportes."""
    s = None
    perfiles = []
    if abajo:
        perfiles.append([(U_PARED + 0.5, piso - 0.05), (U_LABIO, piso - 0.05), (U_LABIO, piso - 0.6), (U_PARED + 0.5, piso - 2.55)])
    if arriba:
        z = piso + c.PCB + 0.25
        perfiles.append([(U_PARED + 0.5, z), (U_LABIO, z), (U_LABIO, z + 1.0), (U_PARED + 0.5, z + 1.0)])
    for p in perfiles:
        cara = b.make_face(b.Polyline(*[(lado * u, v0, w) for u, w in p], close=True))
        q = b.extrude(cara, v1 - v0, dir=(0, 1, 0))
        s = q if s is None else s + q
    return s

def frente(h=0.0):
    """Marco que cierra el rack: dos barras contra los bordes de las placas. h = holgura para restarlo de la jaula,
    abierta hacia afuera: sale de frente y, montado, lo retiene el tubo."""
    p = None
    for s in (-1, 1):
        q = caja(min(s * 9.5, s * 15) - h, max(s * 9.5, s * 15) + h, 22.8 - h, 34 if h else 26.6, c.T_BASE + (0 if h else 0.1), MAMP)
        p = q if p is None else p + q
    if h:
        return p
    p += caja(-10, 10, 22.8, 26, 23.4, 27.2)                    # travesaño entre los dos USB
    p += caja(-10, 10, 22.8, 26.6, 44, MAMP) + caja(-6, 6, 21, 29.4, 44, MAMP)
    u, v = TORN_FRENTE
    p -= cil(1.7, 43, MAMP + 1, u, v)
    p -= caja(-2.9, 2.9, 22.4, 31, 45.8, 48.5)                  # tuerca M3, entra por delante
    return p

def jaula():
    p = c.base(tornillos=())
    alto = MAMP
    for s in (-1, 1):
        lado = cil(R_AJ, c.T_BASE, alto) & caja(min(s * U_PARED, s * 33), max(s * U_PARED, s * 33), -33, 33, 0, alto)
        lado -= caja(min(s * 24.6, s * 33), max(s * 24.6, s * 33), -5.4, 5.4, 13, 46)  # aligera y deja meter la tuerca radial
        p += lado
    d, i = 1, -1
    p += riel(i, PISO["pds"], -17.4, 17.4) + riel(d, PISO["pds"], -17.4, 4.3) + riel(d, PISO["pds"], 4.3, 17.4, arriba=False)
    p += riel(d, PISO["obcc"], -17.4, 17.4) + riel(i, PISO["obcc"], -17.4, -3)
    p += riel(i, PISO["sensores"], -17.4, -3) + riel(d, PISO["sensores"], -17.4, -3)
    # Paso de la antena (sale con la OBCC) y del interruptor (sale con la PDS)
    p -= caja(-33, -U_PARED + 0.35, -2.4, 33, PISO["obcc"] + 1.6, MAMP - 1) & caja(-33, 0, -33, 33, PISO["obcc"] + 1.6, MAMP + 1)
    p -= caja(U_PARED - 0.3, 23.0, 4.6, 33, PISO["pds"] + 1.0, PISO["pds"] + 3.6)
    p -= caja(20, 33, 4.6, 11.8, PISO["pds"] + 1.0, PISO["pds"] + 5.0)   # acceso al interruptor desde fuera
    p -= b.Pos(28, -12.1, PISO["pds"] + 2.9) * b.Rot(0, 90, 0) * b.Cylinder(1.2, 16)  # luz del LED
    for ang in c.ANG_FIJ[::2]:  # rehace los tornillos radiales, tapados por los lados
        p -= c.radial(1.7, 23.6, 32, ang, c.W_FIJ)
        p -= b.Rot(0, 0, ang) * caja(26.6, 29.3, -2.9, 2.9, c.W_FIJ - 3.3, 14)
    for u, v in VARILLAS:
        p -= cil(1.6, -1, alto + 1, u, v)
        p -= b.extrude(b.Plane(origin=(u, v, 0)) * b.RegularPolygon(5.7 / math.sqrt(3), 6), 2.6)
    return p - frente(0.25)

def mampara():
    # Marco del GPS abierto por delante: Sensores sale con el GPS puesto (pegado a la placa con espuma adhesiva)
    return c.mampara(tornillos=VARILLAS + [TORN_FRENTE]) - caja(-15, 7, 14.5, 18, 40, MAMP) \
        - caja(-15, 7, -5, 18, 40, PISO["sensores"] + 5.9)  # libra el zócalo al salir

def tornilleria():
    h, laton, nailon, acero = [], (0.80, 0.65, 0.30), (0.95, 0.95, 0.92), (0.3, 0.3, 0.3)
    hexa = lambda u, v, w0, w1: b.extrude(b.Plane(origin=(u, v, w0)) * b.RegularPolygon(5.5 / math.sqrt(3), 6), w1 - w0)
    arriba = MAMP + c.T_MAMP
    for u, v in VARILLAS:
        col = nailon if u < 0 else acero
        h += [(cil(1.5, 0.2, arriba + 3.5, u, v) - cil(0.01, 0, 1, u, v), col), (hexa(u, v, 0.2, 2.5) - cil(1.5, 0, 3, u, v), col), (hexa(u, v, arriba, arriba + 2.4) - cil(1.5, arriba, arriba + 3, u, v), col)]
    u, v = TORN_FRENTE
    h.append((cil(2.9, arriba, arriba + 2.2, u, v), acero))
    for u, w in c.TORN_TRAS:
        h.append((b.Pos(u, c.V_TRAS + 2.7, w) * b.Rot(90, 0, 0) * b.Cylinder(2.9, 2.2), acero))
        h.append((c.tuerca_v(u, w, c.V_TRAS - 3.6, c.V_TRAS - 1.2, 5.5), (0.6, 0.6, 0.6)))
    return h

def tuerca_frente():
    """Va dentro del marco frontal y sale con él."""
    u, v = TORN_FRENTE
    return b.extrude(b.Plane(origin=(u, v, 45.9)) * b.RegularPolygon(5.5 / math.sqrt(3), 6, rotation=30), 2.4)

PIEZAS = {"jaula": jaula, "tubo": c.tubo, "mampara": mampara, "frente": frente, "tapa": c.tapa}
GIRO = {"jaula": 0, "tubo": 0, "mampara": 180, "frente": 90, "tapa": 180}

if __name__ == "__main__":
    c.exportar({n: f for n, f in PIEZAS.items() if n in ("jaula", "mampara", "frente")}, GIRO, "rack")
