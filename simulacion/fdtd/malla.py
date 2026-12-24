"""Malla FDTD de la OBCC: poligonos reales de cobre (obcc.json, de KiCad) + resorte de 915 MHz. Unidades mm; z = 0 cara B (radio), z = 1,6 cara F."""
import json
import numpy as np
from PIL import Image, ImageDraw

H = 0.32                                                     # celda del nucleo: 1,6 mm = 5 celdas
NZ_PCB = 5
CAJA = ((-8.0, 45.12), (-1.28, 45.12), (-4.16, 21.76))       # nucleo uniforme
CREC, HMAX, NPML = 1.2, 8.0, 10
RES = dict(R=2.35, h=0.35, paso=1.4, x=-3.6, y=21.05, z0=1.5, alto=17.0, pad=3.0)   # medidas SUPUESTAS (pcb/lib/antena.py)


def eje(a, b):
    n = round((b - a) / H)
    c = a + H * np.arange(n + 1)
    p, s = [], H
    while s * CREC < HMAX:
        s *= CREC
        p.append(s)
    p += [HMAX] * (4 + NPML)
    q = np.cumsum(p)
    return np.concatenate([(a - q)[::-1], c, b + q]), len(p), len(p) + n     # nodos, inicio y fin del nucleo


def pinta(polis, esc=20, x0=-10.0, n=1200):
    """Mascara de una lista de poligonos con huecos, a 0,05 mm."""
    t = np.zeros((n, n), bool)
    for p in polis:
        im = Image.new("1", (n, n))
        d = ImageDraw.Draw(im)
        f = lambda c: [((x - x0) * esc, (y - x0) * esc) for x, y in c]
        d.polygon(f(p["ext"]), fill=1)
        for h in p["huecos"]:
            if len(h) > 2:
                d.polygon(f(h), fill=0)
        t |= np.array(im)
    return lambda x, y: t[np.clip(np.round((np.asarray(y) - x0) * esc).astype(int), 0, n - 1), np.clip(np.round((np.asarray(x) - x0) * esc).astype(int), 0, n - 1)]


def helice():
    r = RES
    z0 = NZ_PCB * H + r["z0"]
    s = np.arange(0, r["alto"], 0.004)
    f = 2 * np.pi * s / r["paso"]
    hel = np.c_[r["x"] + r["R"] * np.cos(f), r["y"] + r["R"] * np.sin(f), z0 + s]
    brazo = np.c_[np.linspace(r["pad"], r["x"] + r["R"], 200), np.full(200, r["y"]), np.full(200, z0)]
    pie = np.c_[np.full(200, r["pad"]), np.full(200, r["y"]), np.linspace(-0.4, z0, 200)]
    return np.r_[pie, brazo, hel]


def construye(datos, con_antena=True, ajuste=False):
    """ajuste: quita el puente R3 y deja libres los huecos de R3 (serie), R5 (paralelo, lado del radio) y R4 (paralelo, lado de la antena)."""
    D = json.load(open(datos))
    ejes = [eje(*c) for c in CAJA]
    X, Y, Z = (e[0] for e in ejes)
    kB = int(np.argmin(abs(Z))); kF = kB + NZ_PCB
    N = (len(X), len(Y), len(Z))
    gx, gy = np.meshgrid(X, Y, indexing="ij")
    mx, my = np.r_[(X[1:] + X[:-1]) / 2, X[-1]], np.r_[(Y[1:] + Y[:-1]) / 2, Y[-1]]
    pec = [np.zeros(N, bool) for _ in range(3)]
    redes = {}
    puente = {"ext": [[8.1, 20.65], [10.6, 20.65], [10.6, 21.45], [8.1, 21.45]], "huecos": []}     # R3 = 0 ohm
    for cara, k in (("B", kB), ("F", kF)):
        grupos = {}
        for p in D["capas"][cara]:
            grupos.setdefault("ANT" if p["red"] == "ANT_RF" and not ajuste else p["red"], []).append(p)
        if cara == "B" and not ajuste:
            grupos["ANT"].append(puente)
        nodo = np.zeros(N[:2], int)
        orden = sorted(grupos, key=lambda r: (r in ("ANT", "ANT_RF"), r != "GND"))       # la antena manda sobre lo demas
        for i, r in enumerate(orden, 1):
            f = pinta(grupos[r])
            nodo[f(gx, gy)] = i
        # un borde es metal solo si sus dos nodos son de la misma red: no puede haber cortos por la malla
        for i, r in enumerate(orden, 1):
            f, n = pinta(grupos[r]), nodo == i
            pec[0][:-1, :, k] |= n[:-1] & n[1:] & f(*np.meshgrid(mx, Y, indexing="ij"))[:-1]
            pec[1][:, :-1, k] |= n[:, :-1] & n[:, 1:] & f(*np.meshgrid(X, my, indexing="ij"))[:, :-1]
        redes[cara] = (nodo, {r: i for i, r in enumerate(orden, 1)})
    nv = 0
    for x, y, d, r in D["vias"] + [[p[3], p[4], p[5], p[2]] for p in D["pads"] if p[5] > 0 and p[6] and p[7]]:
        r = "ANT" if r == "ANT_RF" and not ajuste else r
        i, j = np.argmin(abs(X - x)), np.argmin(abs(Y - y))
        if all(redes[c][0][i, j] == redes[c][1].get(r, -1) for c in "BF"):
            pec[2][i, j, kB:kF] = True
            nv += 1
    if con_antena:
        P = helice()
        ix = [np.searchsorted(a, P[:, q]) for q, a in enumerate((X, Y, Z))]
        for c in range(3):                                   # bordes cuyo centro cae dentro del hilo
            mid = [X, Y, Z]
            mid[c] = np.r_[(mid[c][1:] + mid[c][:-1]) / 2, mid[c][-1]]
            for di in range(-2, 3):
                for dj in range(-2, 3):
                    for dk in range(-2, 3):
                        a, b, e = ix[0] + di, ix[1] + dj, ix[2] + dk
                        ok = (mid[0][a] - P[:, 0]) ** 2 + (mid[1][b] - P[:, 1]) ** 2 + (mid[2][e] - P[:, 2]) ** 2 <= RES["h"] ** 2
                        pec[c][a[ok], b[ok], e[ok]] = True
    borde = pinta(D["borde"])
    # puerto: hueco entre el pad 9 (ANT_RF) y el pad 10 (GND) del radio, en la cara B
    nodo, idx = redes["B"]
    rf = idx["ANT_RF" if ajuste else "ANT"]

    def hueco_y(x, y, red=rf):                                       # bordes en y entre la pista del radio y tierra
        i, j1 = int(np.argmin(abs(X - x))), int(np.argmin(abs(Y - y)))
        while nodo[i, j1 - 1] == red:
            j1 -= 1
        j0 = j1 - 1
        while nodo[i, j0] != idx["GND"]:
            j0 -= 1
        return i, j0, j1, kB
    i, j0, j1, _ = hueco_y(14.475, 21.0)
    extra = {}
    if ajuste:
        j = int(np.argmin(abs(Y - 21.05)))
        a = int(np.argmin(abs(X - 8.525)))
        while nodo[a + 1, j] == idx["ANT"]:
            a += 1
        b = a + 1
        while nodo[b, j] != rf:
            b += 1
        extra = dict(R3=(a, b, j, kB), R5=hueco_y(11.6, 21.045), R4=hueco_y(7.1, 21.045, idx["ANT"]))
    return dict(X=X, Y=Y, Z=Z, N=N, kB=kB, kF=kF, pec=pec, nucleo=[(e[1], e[2]) for e in ejes], borde=borde, redes=redes,
                puerto=(i, j0, j1, kB), vias=nv, datos=D, **extra)


def componentes(m):
    """Red electrica de cada nodo segun la malla: sirve para comprobar que ANT y GND no se tocan."""
    from scipy.sparse import coo_matrix
    from scipy.sparse.csgraph import connected_components
    n = np.arange(np.prod(m["N"])).reshape(m["N"])
    a, b = [], []
    for c in range(3):
        i = np.argwhere(m["pec"][c])
        j = i.copy(); j[:, c] += 1
        a.append(n[tuple(i.T)]); b.append(n[tuple(j.T)])
    a, b = np.concatenate(a), np.concatenate(b)
    u, inv = np.unique(np.r_[a, b], return_inverse=True)
    q, et = connected_components(coo_matrix((np.ones(len(a)), (inv[:len(a)], inv[len(a):])), (len(u),) * 2), directed=False)
    return n, dict(zip(u, et))


if __name__ == "__main__":
    m = construye("obcc.json")
    X, Y, Z = m["X"], m["Y"], m["Z"]
    print("malla", m["N"], f"{np.prod(m['N'])/1e6:.1f} M celdas; puerto", m["puerto"], "de", Y[m["puerto"][1]].round(2), "a", Y[m["puerto"][2]].round(2), "vias", m["vias"])
    n, et = componentes(m)
    ij = lambda x, y, k: et.get(n[np.argmin(abs(X - x)), np.argmin(abs(Y - y)), k])
    kt = int(np.argmin(abs(Z - (3.1 + 16.9))))
    punta = {et[v] for v in n[:, :, kt - 2:kt + 1].ravel() if v in et}
    r = dict(radio=ij(14.475, 21, m["kB"]), R3=ij(9.35, 21.05, m["kB"]), pad_antena=ij(3, 21.05, m["kB"]), punta=punta, tierra_pad10=ij(14.475, 19, m["kB"]), tierra_F=ij(40, 25, m["kF"]))
    print(r)
    assert r["radio"] == r["R3"] == r["pad_antena"] and punta == {r["radio"]} and r["tierra_pad10"] == r["tierra_F"] != r["radio"]
    print("conectividad correcta: radio-R3-antena unidos hasta la punta, sin corto a tierra")
