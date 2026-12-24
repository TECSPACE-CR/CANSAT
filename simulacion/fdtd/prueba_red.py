"""Pruebas rapidas sin GPU: la extrapolacion de la cola y el circuito contra soluciones exactas."""
import numpy as np
from red import cola, circuito, busca, QL, QC, F0, R0
h, f = 20 * 0.607e-12, np.linspace(600e6, 1300e6, 36)
T = np.arange(int(500e-9 / h)) * h
n = int(26e-9 / h)
modos = [(672e6, 11e-9), (1055e6, 5e-9), (1900e6, 1.5e-9), (300e6, 2e-9)]
g = np.stack([sum(a * np.exp(-T / tau) * np.cos(2 * np.pi * q * T + p) for (q, tau), a, p in zip(modos, r.uniform(.3, 1, 4), r.uniform(0, 6, 4))) for r in map(np.random.default_rng, range(4))], 1)
g += 1e-6 * np.random.default_rng(9).normal(size=g.shape)
tot = np.exp(-2j * np.pi * f[:, None] * T[None]) @ g
c = np.exp(-2j * np.pi * f[:, None] * T[None, :n]) @ g[:n]
e0, e1 = (abs(x - tot).max() / abs(tot).max() for x in (c, c + cola(g[:n], T[:n], f)[0]))
print(f"cola: error {e0:.1e} sin extrapolar, {e1:.1e} extrapolando"); assert e1 < 2e-3
# circuito ideal: puertos R4 y R5 a los lados de R3, antena Za detras; se compara con la cuenta en escalera
w, Za = 2 * np.pi * F0, 4.8 - 155j
B = np.array([[1, 1, 1, 0], [0, 1, 0, 0]], float)             # se agrega una fuga minima para que Z exista
Y1, Ya = 1e-9, 1 / Za
# nodos: a (radio, R5), b (antena, R4); puerto R3 entre b y a
inc = np.array([[1, 0], [-1, 1], [1, 0], [0, 1]], float)
Z = inc @ np.linalg.inv(np.diag([Y1, Ya + Y1])) @ inc.T
L, C5, C4 = 30e-9, 8e-12, 1e-12
yb = Ya + Y1 + w * C4 * (1 / QC + 1j); za = 1 / yb + w * L * (1 / QL + 1j); ref = 1 / (1 / za + Y1 + w * C5 * (1 / QC + 1j))
r = circuito(Z, w, L, C5, C4)
print("circuito", r["z"], "escalera", ref); assert abs(r["z"] - ref) < 1e-6 * abs(ref)
p, s = busca(np.array([F0]), Z[None]); print({k: v for k, v in s.items()})
