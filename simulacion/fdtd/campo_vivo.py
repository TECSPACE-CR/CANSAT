"""Campo 3D de la FDTD cuadro a cuadro -> .npy (float16) en una malla uniforme alrededor de la antena."""
import time
import numpy as np
import jax
import jax.numpy as jnp
from fdtd import prepara, paso, cero, PPC

G0, G1, HG = np.array([-42.0, -18.0, -32.0]), np.array([50.0, 60.0, 50.0]), 0.8      # mm, ejes de KiCad
DIM = tuple(np.round((G1 - G0) / HG).astype(int) + 1)


def guarda(m, S, v, ruta, pasos=60):
    pes = []
    for q, k in enumerate("XYZ"):
        a, p = m[k], G0[q] + HG * np.arange(DIM[q])
        i = np.clip(np.searchsorted(a, p) - 1, 1, len(a) - 2)
        pes.append((jnp.asarray(i), jnp.asarray((p - a[i]) / (a[i + 1] - a[i]), jnp.float32)))

    def remuestrea(E):
        r = []
        for c in range(3):
            e = 0.5 * (E[c] + jnp.roll(E[c], 1, c))                            # borde -> nodo
            for q in (2, 1, 0):
                i, w = pes[q]
                w = w.reshape([-1 if t == q else 1 for t in range(3)])
                e = jnp.take(e, i, q) * (1 - w) + jnp.take(e, i + 1, q) * w
            r.append(e)
        return jnp.stack(r, -1)
    D = {k: S[k] for k in ("Ca", "Cb", "ip", "id", "pml", "fuente", "dy")}
    fijo = {"puerto": S["puerto"], "ind": S["ind"]}

    @jax.jit
    def bloque(D, est, vb):
        est, (V, I) = jax.lax.scan(lambda e, x: paso({**D, **fijo}, e, x), est, vb)
        return est, V, I, remuestrea(est[0])
    est = cero(m["N"], len(S["ind"]["ij"][0]) if S["ind"] else 1)
    n = len(v) // pasos
    sal = np.lib.format.open_memmap(ruta, "w+", np.float16, (n, *DIM, 3))
    Vs, Is, t0 = [], [], time.time()
    for b in range(n):
        est, V, I, g = bloque(D, est, jnp.asarray(v[b * pasos:(b + 1) * pasos], jnp.float32))
        sal[b] = np.asarray(jnp.clip(g, -6e4, 6e4).astype(jnp.float16))
        Vs.append(np.asarray(V)); Is.append(np.asarray(I))
        if b % 75 == 0:
            print(f"{ruta} {b}/{n}, {time.time() - t0:.0f} s", flush=True)
    sal.flush()
    V = np.concatenate(Vs)
    assert np.isfinite(V).all()
    return V, np.concatenate(Is)
