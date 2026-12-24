"""En una sesion nueva de Colab: subir campo.npz y correr esto; deja sin.npy y con.npy (sin repetir la FDTD)."""
import numpy as np
c = np.load("campo.npz")
for n in ("sin", "con"):
    np.save(n + ".npy", ((c[n][0].astype(np.float32) + 1j * c[n][1].astype(np.float32)) * 1000).astype(np.complex64))
