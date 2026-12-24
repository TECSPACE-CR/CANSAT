"""La placa como red de 4 puertos (radio, R3 serie, R5 y R4 paralelo): Z(f) por FDTD y valores comerciales de la bobina y los dos capacitores."""
import itertools
import time
import numpy as np

F0, R0 = 915e6, 50.0
W, QL, QC = 2 * np.pi * F0, 50, 200                            # calidades supuestas de la bobina y los capacitores
E24 = np.array([1, 1.1, 1.2, 1.3, 1.5, 1.6, 1.8, 2, 2.2, 2.4, 2.7, 3, 3.3, 3.6, 3.9, 4.3, 4.7, 5.1, 5.6, 6.2, 6.8, 7.5, 8.2, 9.1])
gam = lambda z: (z - R0) / (z + R0)


def cola(V, t, f, desde=6e-9, orden=16, hasta=None):
    """Matrix pencil sobre todos los puertos a la vez: espectro de lo que falta despues del ultimo instante. V (nt, puertos)."""
    d = 10                                                     # V viene cada 20 pasos; el ajuste usa cada 200
    n1 = len(t) if hasta is None else int(np.searchsorted(t, hasta))
    ix = np.arange(n1 - 1, int(np.searchsorted(t, desde)), -d)[::-1]
    y, dt = V[ix], t[ix[1]] - t[ix[0]]
    L = len(ix) // 2
    H = np.concatenate([np.lib.stride_tricks.sliding_window_view(y[:, q], L + 1) for q in range(y.shape[1])])
    v = np.linalg.svd(H, full_matrices=False)[2][:orden]
    z = np.linalg.eigvals(np.linalg.pinv(v[:, :-1].T) @ v[:, 1:].T)
    z = z[(abs(z) < 1) & (abs(z) > 0.3)]
    c = np.linalg.lstsq(z[None] ** np.arange(len(ix))[:, None], y.astype(complex), rcond=None)[0] * (z ** (len(ix) - 1))[:, None]
    s, h = np.log(z) / dt, t[1] - t[0]
    q = np.exp(np.subtract.outer(-2j * np.pi * f, -s) * h)     # suma geometrica de los puntos que faltan
    return np.exp(-2j * np.pi * f * t[n1 - 1])[:, None] * ((q / (1 - q)) @ c), lambda tau: (np.exp(np.outer(tau, s)) @ c).real


def puertos(m, ns=26, bloque_=60):
    import jax
    import jax.numpy as jnp
    import fdtd
    from fdtd import prepara, paso, cero, DT
    from campo_vivo import remuestreador, DIM
    assert (fdtd.F0, fdtd.R0) == (F0, R0)
    S = prepara(m)
    dp = [np.r_[np.diff(m[k]), 1] * 1e-3 for k in "XYZ"]
    dd = [np.r_[d[0], (d[:-1] + d[1:]) / 2] for d in dp]
    a, b, j3, k = m["R3"]
    s = np.arange(a, b)
    P = [(1, S["puerto"], dp[1][S["puerto"][1]], dd[0][S["puerto"][0]] * dd[2][k]), (0, (s, j3, k), dp[0][s], dd[1][j3] * dd[2][k])]
    for n in ("R5", "R4"):
        i, j0, j1, _ = m[n]
        q = np.arange(j0, j1)
        P.append((1, (i, q, k), dp[1][q], dd[0][i] * dd[2][k]))
    fu = []
    for n, (c, ix, dl, A) in enumerate(P):                     # los cuatro terminados en 50 ohm: respuesta corta
        if n == 0:
            fu.append(S["fuente"])
            continue
        r = R0 / len(dl)
        ca, cb = np.asarray(S["Ca"][c][ix], float), np.asarray(S["Cb"][c][ix], float)
        x, be = DT / cb, DT * dl / (2 * r * A)
        S["Ca"][c] = S["Ca"][c].at[ix].set((ca * x - be) / (x + be))
        S["Cb"][c] = S["Cb"][c].at[ix].set(DT / (x + be))
        fu.append(jnp.asarray(DT / (r * A) / (x + be) / len(dl), jnp.float32))
    D = {k_: S[k_] for k_ in ("Ca", "Cb", "ip", "id", "pml", "fuente", "dy")}
    fijo = {"puerto": S["puerto"], "ind": None}
    dls = [jnp.asarray(p[2], jnp.float32) for p in P]
    n = int(ns * 1e-9 / DT) // bloque_ * bloque_
    t, T = np.arange(n) * DT, 0.45e-9
    v = np.exp(-((t - 4 * T) / T) ** 2) * np.sin(2 * np.pi * F0 * (t - 4 * T))
    f = np.linspace(600e6, 1300e6, 351)
    k0, t2 = int(np.argmin(abs(f - F0))), t[::20]
    ker = np.exp(-2j * np.pi * f[:, None] * t2[None])
    vf = ker @ v[::20]
    rem, NP = remuestreador(m), len(P)
    pF = np.exp(-2j * np.pi * F0 * np.arange(1, n // bloque_ + 1) * bloque_ * DT) * bloque_ * DT
    VV, II, CAM = np.zeros((len(f), NP, NP), complex), np.zeros((len(f), NP, NP), complex), []
    for e in range(NP):
        c, ix = P[e][0], P[e][1]

        @jax.jit
        def corre_(D, est, F, vb, w):
            def uno(st, x):
                st, _ = paso({**D, **fijo}, st, 0.0)
                E = st[0]
                E[c] = E[c].at[ix].add(fu[e] * x)
                return (E, *st[1:]), jnp.stack([(E[p[0]][p[1]] * dl).sum() for p, dl in zip(P, dls)])
            est, V = jax.lax.scan(uno, est, vb)
            g = rem(est[0])
            return est, (F[0] + g * w[0], F[1] + g * w[1]), V
        est, F, V, t0 = cero(m["N"]), (jnp.zeros((*DIM, 3), jnp.float32),) * 2, [], time.time()
        for b_ in range(n // bloque_):
            est, F, x = corre_(D, est, F, jnp.asarray(v[b_ * bloque_:(b_ + 1) * bloque_], jnp.float32), jnp.asarray([pF[b_].real, pF[b_].imag], jnp.float32))
            V.append(np.asarray(x))
        V2 = np.concatenate(V).astype(float)[::20]
        assert np.isfinite(V2).all()
        ex, _ = cola(V2, t2, f)
        VV[:, :, e] = ker @ V2 + ex
        pr = cola(V2, t2, f, hasta=0.75 * t2[-1])[1]           # prueba a ciegas: predecir el ultimo cuarto
        n1 = int(np.searchsorted(t2, 0.75 * t2[-1]))
        err = np.sqrt(np.mean((pr(t2[n1:] - t2[n1 - 1]) - V2[n1:]) ** 2) / np.mean(V2[n1:] ** 2))
        II[:, :, e] = -VV[:, :, e] / R0
        II[:, e, e] += vf / R0
        CAM.append((np.asarray(F[0]) + 1j * np.asarray(F[1])).astype(np.complex64) / (vf[k0] * 20 * DT))
        np.save(f"puerto{e}.npy", V2)
        print(f"puerto {e + 1}/{NP}: {time.time() - t0:.0f} s, cola {abs(V2[-75:]).max() / abs(V2).max():.1e}, fallo de la prueba a ciegas {100 * err:.1f} %", flush=True)
    Z = VV @ np.linalg.inv(II)
    print(f"reciprocidad: asimetria {np.abs(Z - Z.transpose(0, 2, 1)).max() / np.abs(Z).max():.1e}")
    return f, Z, np.stack(CAM)


def circuito(Z, w, L=0.0, C5=0.0, C4=0.0, vs=1.0):
    """Corrientes y tensiones de los puertos con el radio (vs, 50 ohm) y el pi puesto. L, C5 y C4 admiten arreglos."""
    L, C5, C4 = np.broadcast_arrays(*(np.asarray(x, float) for x in (L, C5, C4)))
    ZL = w * L * (1 / QL + 1j)
    Y5, Y4 = (w * c * (1 / QC + 1j) for c in (C5, C4))
    A = np.zeros((*L.shape, 4, 4), complex)
    A[..., 0, :] = Z[0]; A[..., 0, 0] += R0
    A[..., 1, :] = Z[1]; A[..., 1, 1] += ZL
    A[..., 2, :] = Y5[..., None] * Z[2]; A[..., 2, 2] += 1
    A[..., 3, :] = Y4[..., None] * Z[3]; A[..., 3, 3] += 1
    I = np.linalg.solve(A, np.broadcast_to(np.array([vs, 0, 0, 0], complex)[:, None], (*L.shape, 4, 1)))[..., 0]
    V = I @ Z.T
    ent = 0.5 * (V[..., 0] * I[..., 0].conj()).real
    return dict(I=I, V=V, z=V[..., 0] / I[..., 0], disp=vs ** 2 / 8 / R0, entra=ent, bobina=0.5 * abs(I[..., 1]) ** 2 * ZL.real,
                caps=0.5 * (abs(V[..., 2]) ** 2 * Y5.real + abs(V[..., 3]) ** 2 * Y4.real))


def reparto(Z, w, *p):
    c = circuito(Z, w, *p)
    d = c["disp"]
    return dict(Z=[float(c["z"].real), float(c["z"].imag)], refleja=float(1 - c["entra"] / d), bobina=float(c["bobina"] / d), capacitores=float(c["caps"] / d),
                antena=float((c["entra"] - c["bobina"] - c["caps"]) / d))


def busca(f, Z):
    """Recorre valores comerciales E24; exige los dos capacitores (>= 1 pF) y maximiza lo que llega a la antena."""
    k = int(np.argmin(abs(f - F0)))
    w = 2 * np.pi * f[k]
    Ls, Cs = np.r_[E24[E24 >= 2], E24 * 10, 100, 110, 120] * 1e-9, np.r_[E24, E24[E24 <= 3.3] * 10] * 1e-12
    G = np.meshgrid(Ls, Cs, Cs, indexing="ij")
    c = circuito(Z[k], w, *G)
    q = c["entra"] - c["bobina"] - c["caps"]
    i = np.unravel_index(np.argmax(q), q.shape)
    p = [float(g[i]) for g in G]
    tol = [reparto(Z[k], w, *(x * (1 + 0.05 * e) for x, e in zip(p, s))) for s in itertools.product((-1, 0, 1), repeat=3)]
    s = dict(L_nH=p[0] * 1e9, C5_pF=p[1] * 1e12, C4_pF=p[2] * 1e12, sin_ajuste=reparto(Z[k], w), con_ajuste=reparto(Z[k], w, *p),
             con_tolerancia_5=dict(refleja=[min(x["refleja"] for x in tol), max(x["refleja"] for x in tol)], antena=[min(x["antena"] for x in tol), max(x["antena"] for x in tol)]))
    return p, s


def campo(f, Z, CAM, p=(0, 0, 0), vs=4.47):
    """Fasor del campo con el pi puesto: superposicion de las cuatro soluciones de puerto."""
    k = int(np.argmin(abs(f - F0)))
    c = circuito(Z[k], 2 * np.pi * f[k], *p, vs)
    return np.tensordot(c["V"] + R0 * c["I"], CAM, 1).astype(np.complex64)


def smith(f, Z, p, sal="smith.png"):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    k = int(np.argmin(abs(f - F0)))
    w, u, o = 2 * np.pi * f[k], np.linspace(0, 1, 240), np.zeros(240)
    ru = [gam(circuito(Z[k], w, *a)["z"]) for a in ((o, o, u * p[2]), (u * p[0], o, o + p[2]), (o + p[0], u * p[1], o + p[2]))]
    np.savez("smith_ruta.npz", R4=ru[0], R3=ru[1], R5=ru[2])
    fig, (e, b) = plt.subplots(1, 2, figsize=(17, 8.5), facecolor="#0b0f16")
    t = np.linspace(0, 2 * np.pi, 400)
    e.plot(np.cos(t), np.sin(t), color="#8a94a3", lw=2); e.plot([-1, 1], [0, 0], color="#39424f", lw=1)
    for r in (0.2, 0.5, 1, 2, 5):
        e.plot((r + np.cos(t)) / (1 + r), np.sin(t) / (1 + r), color="#39424f", lw=1)
        for s in (1, -1):
            g = gam(R0 * (np.r_[np.linspace(0, 5, 800), np.geomspace(5, 5000, 800)] + 1j * s * r)); e.plot(g.real, g.imag, color="#39424f", lw=1)
    for x, c, n in zip(ru, ("#c79bff", "#ffb366", "#5cf0ff"), (f"R4: {p[2] * 1e12:.1f} pF", f"R3: {p[0] * 1e9:.1f} nH", f"R5: {p[1] * 1e12:.1f} pF")):
        e.plot(x.real, x.imag, color=c, lw=4, label=n)
    e.plot(ru[0][0].real, ru[0][0].imag, "o", color="#ff5a4d", ms=14, label="sin ajuste"); e.plot(ru[2][-1].real, ru[2][-1].imag, "o", color="#5dff9b", ms=14, label="con ajuste")
    e.set_aspect("equal"); e.axis("off"); e.legend(loc="lower center", ncol=3, frameon=False, labelcolor="w", fontsize=13, bbox_to_anchor=(0.5, -0.12)); e.set_title("Carta de Smith a 915 MHz", color="w", fontsize=17)
    b.set_facecolor("#0b0f16")
    for a, q, n in (((0, 0, 0), "#ff5a4d", "sin ajuste"), (p, "#5dff9b", "con ajuste")):
        b.plot(f / 1e6, [100 * abs(gam(circuito(z, 2 * np.pi * y, *a)["z"])) ** 2 for z, y in zip(Z, f)], color=q, lw=3, label=n)
    b.axvline(915, color="w", ls=":"); b.set_xlabel("MHz", color="w"); b.set_ylabel("potencia reflejada (%)", color="w"); b.tick_params(colors="w"); b.legend(frameon=False, labelcolor="w", fontsize=13); b.set_title("Reflexión según la frecuencia (calculada)", color="w", fontsize=17)
    fig.savefig(sal, dpi=80, facecolor=fig.get_facecolor(), bbox_inches="tight"); plt.close(fig)
