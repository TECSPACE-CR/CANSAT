"""FDTD 3D en JAX (GPU) de la antena LoRa de la OBCC: malla no uniforme, CPML, FR4 con perdidas y puerto de 50 ohm con fuente."""
import time
import numpy as np
import jax
import jax.numpy as jnp
from malla import construye, NPML, NZ_PCB

E0, M0 = 8.8541878128e-12, 4e-7 * np.pi
C0 = 1 / np.sqrt(E0 * M0)
F0, PPC, PPF = 915e6, 1800, 30                    # frecuencia, pasos por ciclo, pasos por cuadro
DT = 1 / F0 / PPC
ER, TAND, R0 = 4.3, 0.02, 50.0                    # FR4 supuesto
VS = 2 * np.sqrt(2 * R0 * 0.05)                   # +17 dBm (50 mW) disponibles


def prepara(m, L=0.0, RL=0.0, C=0.0):
    """L y RL (serie) van en R3 y C (paralelo) en R5; solo con construye(..., ajuste=True)."""
    ejes = [m[k] * 1e-3 for k in "XYZ"]
    N = m["N"]
    dp = [np.r_[np.diff(a), a[-1] - a[-2]] for a in ejes]                      # paso primal (borde i a i+1)
    dd = [np.r_[d[0], (d[:-1] + d[1:]) / 2] for d in dp]                       # paso dual (alrededor del nodo)
    dmin = min(d.min() for d in dp)
    assert DT < dmin / C0 / np.sqrt(3), "paso de tiempo inestable"
    X, Y, Z = m["X"], m["Y"], m["Z"]
    mitad = lambda a: np.r_[(a[1:] + a[:-1]) / 2, a[-1]]
    kB, kF = m["kB"], m["kF"]
    eps, sig = [], []
    for c in range(3):
        gx, gy = np.meshgrid(mitad(X) if c == 0 else X, mitad(Y) if c == 1 else Y, indexing="ij")
        dentro = m["borde"](gx, gy)
        w = np.zeros(N[2])                                                     # fraccion de FR4 alrededor del borde
        w[kB:kF + (c < 2)] = 1
        if c < 2:
            w[kB] = w[kF] = 0.5
        f = dentro[:, :, None] * w[None, None]
        eps.append(E0 * (1 + (ER - 1) * f))
        sig.append(2 * np.pi * F0 * E0 * ER * TAND * f)
    if C:
        i, j0, j1, k = m["R5"]
        js = np.arange(j0, j1)
        eps[1][i, js, k] += C * len(js) * dp[1][js] / (dd[0][i] * dd[2][k])
    Ca = [(1 - s * DT / (2 * e)) / (1 + s * DT / (2 * e)) for e, s in zip(eps, sig)]
    Cb = [DT / e / (1 + s * DT / (2 * e)) for e, s in zip(eps, sig)]
    for c in range(3):
        Ca[c][m["pec"][c]] = 0
        Cb[c][m["pec"][c]] = 0
    i, j0, j1, k = m["puerto"]                                                 # N bordes en serie, cada uno con R0/n y Vs/n
    n = j1 - j0
    js = np.arange(j0, j1)
    A = dd[0][i] * dd[2][k]
    e, dy = eps[1][i, js, k], dp[1][js]
    be = DT * dy / (2 * (R0 / n) * e * A)
    Ca[1][i, js, k], Cb[1][i, js, k] = (1 - be) / (1 + be), DT / e / (1 + be)
    fuente = DT / ((R0 / n) * e * A) / (1 + be) / n

    ind = None
    if L:                                                                      # bobina: L di/dt + R i = v, repartida en los bordes del hueco
        a, b, j, k = m["R3"]
        is_ = np.arange(a, b)
        l, r = L / len(is_), RL / len(is_)
        ind = dict(ij=(is_, j, k), a=(l / DT - r / 2) / (l / DT + r / 2), b=jnp.asarray(dp[0][is_] / (l / DT + r / 2), jnp.float32),
                   c=jnp.asarray(Cb[0][is_, j, k] / (dd[1][j] * dd[2][k]), jnp.float32))

    def cpml(q):
        a, L = ejes[q], len(ejes[q])
        d = dp[q][0]
        sm, al = 0.8 * 4 / (377 * d), 2 * np.pi * F0 * E0 * 0.1
        r = []
        for pos in (np.arange(L), np.arange(L) + 0.5):
            rho = np.clip(np.maximum(NPML - pos, pos - (L - 1 - NPML)) / NPML, 0, 1)
            s = sm * rho ** 3
            b = np.exp(-(s + al) * DT / E0)
            sh = [1, 1, 1]
            sh[q] = L
            r += [np.where(rho > 0, b, 0).reshape(sh), np.where(rho > 0, s * (b - 1) / (s + al), 0).reshape(sh)]
        return [jnp.asarray(x, jnp.float32) for x in r]
    forma = lambda d, q: jnp.asarray(1 / d, jnp.float32).reshape([-1 if t == q else 1 for t in range(3)])
    J = lambda L: [jnp.asarray(x, jnp.float32) for x in L]
    return dict(N=N, Ca=J(Ca), Cb=J(Cb), ip=[forma(dp[q], q) for q in range(3)], id=[forma(dd[q], q) for q in range(3)], pml=[cpml(q) for q in range(3)],
                puerto=(i, js, k), fuente=jnp.asarray(fuente, jnp.float32), dy=jnp.asarray(dy, jnp.float32), ind=ind)


def adel(a, q):
    s = [slice(None)] * 3; s[q] = slice(1, None)
    p = [(0, 0)] * 3; p[q] = (0, 1)
    return jnp.pad(a[tuple(s)], p) - a


def atras(a, q):
    s = [slice(None)] * 3; s[q] = slice(None, -1)
    p = [(0, 0)] * 3; p[q] = (1, 0)
    return a - jnp.pad(a[tuple(s)], p)


PARES = [(0, 1, 2), (1, 2, 0), (2, 0, 1)]         # rot_c = d_a(F_b) - d_b(F_a)


def paso(S, est, v):
    E, H, pE, pH, iL = est
    Hn, pHn, En, pEn = [], [], [], []
    for c, a, b in PARES:
        u = adel(E[b], a) * S["ip"][a]; w = adel(E[a], b) * S["ip"][b]
        p1 = S["pml"][a][2] * pH[c][0] + S["pml"][a][3] * u; p2 = S["pml"][b][2] * pH[c][1] + S["pml"][b][3] * w
        Hn.append(H[c] - DT / M0 * (u + p1 - w - p2)); pHn.append((p1, p2))
    for c, a, b in PARES:
        u = atras(Hn[b], a) * S["id"][a]; w = atras(Hn[a], b) * S["id"][b]
        p1 = S["pml"][a][0] * pE[c][0] + S["pml"][a][1] * u; p2 = S["pml"][b][0] * pE[c][1] + S["pml"][b][1] * w
        En.append(S["Ca"][c] * E[c] + S["Cb"][c] * (u + p1 - w - p2)); pEn.append((p1, p2))
    if S["ind"]:
        q = S["ind"]
        iL = q["a"] * iL + q["b"] * E[0][q["ij"]]
        En[0] = En[0].at[q["ij"]].add(-q["c"] * iL)
    i, js, k = S["puerto"]
    En[1] = En[1].at[i, js, k].add(-S["fuente"] * v)                           # + en la antena, - en tierra
    V = -(En[1][i, js, k] * S["dy"]).sum()
    return (En, Hn, pEn, pHn, iL), (V, iL.mean())


def cero(N, ni=1):
    z = lambda: jnp.zeros(N, jnp.float32)
    return [z() for _ in range(3)], [z() for _ in range(3)], [(z(), z()) for _ in range(3)], [(z(), z()) for _ in range(3)], jnp.zeros(ni, jnp.float32)


def corre(m, S, v, planos=None, por_bloque=PPF):
    """v: tension de la fuente en cada paso. planos = {nombre: (eje, indice)}: devuelve Ex, Ey, Ez en los nodos del nucleo."""
    n = m["nucleo"]
    planos = planos or {}

    def corte(E, q, ind):
        r = []
        for c in range(3):
            s = [slice(a, b + 1) for a, b in n]
            s[q] = slice(ind, ind + 1)
            t = list(s); t[c] = slice(s[c].start - 1, s[c].stop - 1)
            r.append((0.5 * (E[c][tuple(s)] + E[c][tuple(t)])).squeeze(q))     # borde -> nodo
        return jnp.stack(r)

    @jax.jit
    def bloque(S, est, vb):
        est, V = jax.lax.scan(lambda e, x: paso({**S, **fijo}, e, x), est, vb)
        return est, V, {k: corte(est[0], *p) for k, p in planos.items()}
    D = {k: S[k] for k in ("Ca", "Cb", "ip", "id", "pml", "fuente", "dy")}
    fijo = {"puerto": S["puerto"], "ind": S["ind"]}
    est, Vs, Is, cu = cero(m["N"], len(S["ind"]["ij"][0]) if S["ind"] else 1), [], [], {k: [] for k in planos}
    t0 = time.time()
    nb = len(v) // por_bloque
    for b in range(nb):
        est, (V, I), c = bloque(D, est, jnp.asarray(v[b * por_bloque:(b + 1) * por_bloque], jnp.float32))
        Vs.append(np.asarray(V)); Is.append(np.asarray(I))
        for k in c:
            cu[k].append(np.asarray(c[k], np.float32))
        if b in (0, nb // 4, nb // 2, nb - 1):
            print(f"bloque {b + 1}/{nb}, {time.time() - t0:.0f} s", flush=True)
    V = np.concatenate(Vs)
    assert np.isfinite(V).all(), "la simulacion diverge"
    corre.corriente = np.concatenate(Is)                                       # corriente en la bobina
    return V, {k: np.stack(x) for k, x in cu.items()}


def seno(ciclos):
    """Seno a 915 MHz desde el reposo; sube en el primer medio ciclo."""
    t = np.arange(ciclos * PPC) / PPC
    return VS * np.sin(2 * np.pi * t) * np.where(t < 0.5, 0.5 - 0.5 * np.cos(2 * np.pi * t), 1)


def impedancia(m, S, ns=40):
    """Pulso de banda ancha -> Z(f) en el puerto; cae fuera del registro = aviso."""
    n = int(ns * 1e-9 / DT) // 600 * 600
    t = np.arange(n) * DT
    T = 0.45e-9
    v = np.exp(-((t - 4 * T) / T) ** 2) * np.sin(2 * np.pi * F0 * (t - 4 * T))
    V, _ = corre(m, S, v, por_bloque=600)
    f = np.linspace(500e6, 1400e6, 451)
    k = np.exp(-2j * np.pi * f[:, None] * t[None, ::20])
    A, B = k @ V[::20], k @ v[::20]
    return f, A / ((B - A) / R0), np.abs(V[-3000:]).max() / np.abs(V).max()
