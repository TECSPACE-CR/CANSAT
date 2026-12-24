"""La placa como red de 3 puertos (radio, hueco de R3, hueco de R5): Z(f) por FDTD y valores de L y C que llevan la entrada a 50 ohm."""
import time
import numpy as np
import jax
import jax.numpy as jnp
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from scipy.optimize import minimize
from fdtd import prepara, paso, cero, F0, DT, R0, E0

W, QL = 2 * np.pi * F0, 50                                    # QL: calidad supuesta de la bobina
gam = lambda z: (z - R0) / (z + R0)


def tres_puertos(m, ns=14, bloque_=600):
    S = prepara(m)
    dp = [np.r_[np.diff(m[k]), 1] * 1e-3 for k in "XYZ"]
    dd = [np.r_[d[0], (d[:-1] + d[1:]) / 2] for d in dp]
    a, b, j3, k = m["R3"]
    i5, j0, j1, _ = m["R5"]
    s = np.arange(a, b)
    q = np.arange(j0, j1)
    P = [(1, S["puerto"], dp[1][S["puerto"][1]], dd[0][S["puerto"][0]] * dd[2][k]),
         (0, (s, j3, k), dp[0][s], dd[1][j3] * dd[2][k]), (1, (i5, q, k), dp[1][q], dd[0][i5] * dd[2][k])]
    fu = []
    for n, (c, ix, dl, A) in enumerate(P):                     # los tres terminados en 50 ohm: respuesta corta
        r = R0 / len(dl)
        if n == 0:
            fu.append(S["fuente"])
            continue
        ca, cb = np.asarray(S["Ca"][c][ix], float), np.asarray(S["Cb"][c][ix], float)
        x = DT / cb                                            # eps (1 + s dt / 2 eps)
        be = DT * dl / (2 * r * A)
        S["Ca"][c] = S["Ca"][c].at[ix].set((ca * x - be) / (x + be))
        S["Cb"][c] = S["Cb"][c].at[ix].set(DT / (x + be))
        fu.append(jnp.asarray(DT / (r * A) / (x + be) / len(dl), jnp.float32))
    D = {k_: S[k_] for k_ in ("Ca", "Cb", "ip", "id", "pml", "fuente", "dy")}
    fijo = {"puerto": S["puerto"], "ind": None}
    dls = [jnp.asarray(p[2], jnp.float32) for p in P]
    n = int(ns * 1e-9 / DT) // bloque_ * bloque_
    t = np.arange(n) * DT
    T = 0.45e-9
    v = np.exp(-((t - 4 * T) / T) ** 2) * np.sin(2 * np.pi * F0 * (t - 4 * T))
    f = np.linspace(600e6, 1300e6, 351)
    ker = np.exp(-2j * np.pi * f[:, None] * t[None, ::20])
    VV, II = np.zeros((len(f), 3, 3), complex), np.zeros((len(f), 3, 3), complex)
    for e in range(3):
        c, ix = P[e][0], P[e][1]

        @jax.jit
        def corre_(D, est, vb):
            def uno(st, x):
                st, _ = paso({**D, **fijo}, st, 0.0)
                E = st[0]
                E[c] = E[c].at[ix].add(fu[e] * x)
                return (E, *st[1:]), jnp.stack([(E[p[0]][p[1]] * dl).sum() for p, dl in zip(P, dls)])
            return jax.lax.scan(uno, est, vb)
        est, V, t0 = cero(m["N"]), [], time.time()
        for b_ in range(n // bloque_):
            est, x = corre_(D, est, jnp.asarray(v[b_ * bloque_:(b_ + 1) * bloque_], jnp.float32))
            V.append(np.asarray(x))
        V = np.concatenate(V)
        VV[:, :, e] = ker @ V[::20]
        II[:, :, e] = -VV[:, :, e] / R0
        II[:, e, e] += ker @ v[::20] / R0
        print(f"puerto {e + 1}: {time.time() - t0:.0f} s, cola {abs(V[-1500:]).max() / abs(V).max():.1e}", flush=True)
    Z = VV @ np.linalg.inv(II)
    asim = np.abs(Z - Z.transpose(0, 2, 1)).max() / np.abs(Z).max()
    print(f"reciprocidad: asimetria {asim:.1e}")
    return f, Z


def entrada(Z, f, L, C, q=QL):
    """Impedancia vista por el radio con L (y su resistencia) en R3 y C en R5; devuelve tambien la corriente de la bobina por amperio de entrada."""
    w = 2 * np.pi * f
    ZL = w * L / q + 1j * w * L
    Y3 = 1j * w * C
    M = np.array([[Z[1, 1] + ZL, Z[1, 2]], [Y3 * Z[2, 1], 1 + Y3 * Z[2, 2]]])
    x = np.linalg.solve(M, [-Z[1, 0], -Y3 * Z[2, 0]])
    return Z[0, 0] + Z[0, 1] * x[0] + Z[0, 2] * x[1], x[0]


def busca(f, Z):
    k = int(np.argmin(abs(f - F0)))
    g = lambda p: abs(gam(entrada(Z[k], f[k], p[0] * 1e-9, p[1] * 1e-12)[0])) ** 2 if min(p) > 0 else 1
    r = min((minimize(g, (l, c), method="Nelder-Mead", options=dict(xatol=1e-3, fatol=1e-10, maxiter=600)) for l in (15, 22, 28, 34, 42) for c in (3, 8, 14)), key=lambda r: r.fun)
    L, C = r.x[0] * 1e-9, r.x[1] * 1e-12

    def reparto(L, C):
        z, i = entrada(Z[k], f[k], L, C)
        ref = abs(gam(z)) ** 2
        bob = (1 - ref) * abs(i) ** 2 * W * L / QL / z.real if L else 0
        return dict(Z=[z.real, z.imag], refleja=ref, bobina=bob, antena=1 - ref - bob)
    s = dict(L_nH=L * 1e9, C_pF=C * 1e12, sin_ajuste=reparto(0, 0), con_ajuste=reparto(L, C),
             tolerancia={f"L{a:+d}%": reparto(L * (1 + a / 100), C)["refleja"] for a in (-5, -2, 2, 5)})
    return L, C, s


def smith(f, Z, L, C, sal="smith.png"):
    k = int(np.argmin(abs(f - F0)))
    u = np.linspace(0, 1, 240)
    s1 = np.array([gam(entrada(Z[k], f[k], L * a, 0)[0]) for a in u]); s2 = np.array([gam(entrada(Z[k], f[k], L, C * a)[0]) for a in u])
    np.savez("smith_ruta.npz", serie=s1, paralelo=s2)
    fig, a = plt.subplots(1, 2, figsize=(17, 8.5), facecolor="#0b0f16", gridspec_kw=dict(width_ratios=[1, 1]))
    t = np.linspace(0, 2 * np.pi, 400)
    e = a[0]
    e.plot(np.cos(t), np.sin(t), color="#8a94a3", lw=2); e.axhline(0, 0.045, 0.955, color="#39424f", lw=1)
    for r in (0.2, 0.5, 1, 2, 5):
        e.plot((r + np.cos(t)) / (1 + r), np.sin(t) / (1 + r), color="#39424f", lw=1)
        for s in (1, -1):
            g = gam(R0 * (np.r_[np.linspace(0, 5, 800), np.geomspace(5, 5000, 800)] + 1j * s * r)); e.plot(g.real, g.imag, color="#39424f", lw=1)
    e.plot(s1.real, s1.imag, color="#ffb366", lw=4, label="bobina en serie"); e.plot(s2.real, s2.imag, color="#5cf0ff", lw=4, label="condensador en paralelo")
    e.plot(s1[0].real, s1[0].imag, "o", color="#ff5a4d", ms=14, label="sin ajuste"); e.plot(s2[-1].real, s2[-1].imag, "o", color="#5dff9b", ms=14, label="con ajuste")
    e.set_aspect("equal"); e.axis("off"); e.legend(loc="lower center", ncol=2, frameon=False, labelcolor="w", fontsize=13, bbox_to_anchor=(0.5, -0.1)); e.set_title("Carta de Smith a 915 MHz", color="w", fontsize=17)
    b = a[1]; b.set_facecolor("#0b0f16")
    for l, c, q, n in ((0, 0, "#ff5a4d", "sin ajuste"), (L, C, "#5dff9b", "con ajuste")):
        b.plot(f / 1e6, [100 * abs(gam(entrada(z, y, l, c)[0])) ** 2 for z, y in zip(Z, f)], color=q, lw=3, label=n)
    b.axvline(915, color="w", ls=":"); b.set_xlabel("MHz", color="w"); b.set_ylabel("potencia reflejada (%)", color="w"); b.tick_params(colors="w"); b.legend(frameon=False, labelcolor="w", fontsize=13); b.set_title("Reflexión según la frecuencia (calculada)", color="w", fontsize=17)
    fig.savefig(sal, dpi=80, facecolor=fig.get_facecolor(), bbox_inches="tight"); plt.close(fig)
