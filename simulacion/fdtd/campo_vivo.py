"""Remuestreo del campo de la FDTD a una malla uniforme alrededor de la antena."""
import numpy as np
import jax.numpy as jnp

G0, G1, HG = np.array([-42.0, -18.0, -32.0]), np.array([50.0, 60.0, 50.0]), 0.8      # mm, ejes de KiCad
DIM = tuple(np.round((G1 - G0) / HG).astype(int) + 1)


def remuestreador(m):
    pes = []
    for q, k in enumerate("XYZ"):
        a, p = m[k], G0[q] + HG * np.arange(DIM[q])
        i = np.clip(np.searchsorted(a, p) - 1, 1, len(a) - 2)
        pes.append((jnp.asarray(i), jnp.asarray((p - a[i]) / (a[i + 1] - a[i]), jnp.float32)))

    def f(E):
        r = []
        for c in range(3):
            e = 0.5 * (E[c] + jnp.roll(E[c], 1, c))            # borde -> nodo
            for q in (2, 1, 0):
                i, w = pes[q]
                w = w.reshape([-1 if t == q else 1 for t in range(3)])
                e = jnp.take(e, i, q) * (1 - w) + jnp.take(e, i + 1, q) * w
            r.append(e)
        return jnp.stack(r, -1)
    return f
