"""Banda sonora propia, sintetizada con numpy (sin muestras de terceros): música y efectos sincronizados con las tomas.  mezcla(datos, voz) -> estéreo"""
import numpy as np

SR = 48000
rng = np.random.default_rng(1)
t_ = lambda d: np.arange(int(d * SR)) / SR


def filtra(x, f0, f1):
    X, f = np.fft.rfft(x), np.fft.rfftfreq(len(x), 1 / SR)
    X *= 1 / (1 + (f / f1) ** 4) * (f / f0) ** 2 / (1 + (f / f0) ** 2)
    return np.fft.irfft(X, len(x))


def barrido(d=0.5, pico=0.6):
    """Silbido de transición."""
    t = t_(d)
    n, e = rng.normal(size=len(t)), np.where(t < d * pico, (t / d / pico) ** 3, ((d - t) / d / (1 - pico)) ** 2)
    return e * (filtra(n, 300, 1400) * np.linspace(1, .3, len(t)) + filtra(n, 1500, 6000) * np.linspace(0, 1, len(t))) * 0.9


def golpe(d=0.9, f=52):
    t = t_(d)
    return np.sin(2 * np.pi * (f * t + 90 * 0.04 * (1 - np.exp(-t / 0.04)))) * np.exp(-t / (d / 4)) + 0.25 * filtra(rng.normal(size=len(t)), 80, 900) * np.exp(-t / 0.05)


def tono(f, d, tau, arm=(1, .35, .12)):
    t = t_(d)
    return sum(a * np.sin(2 * np.pi * f * (i + 1) * t) for i, a in enumerate(arm)) * np.exp(-t / tau) * np.minimum(1, t / 0.004)


def viento(d, f=900):
    n = filtra(rng.normal(size=int(d * SR)), 150, f)
    t = t_(d)[:len(n)]
    return n * (0.7 + 0.3 * np.sin(2 * np.pi * 0.9 * t) * np.sin(2 * np.pi * 0.37 * t)) * np.minimum(1, np.minimum(t / 0.15, (d - t) / 0.15))


def helices(d):
    t = t_(d)
    f = 2 * np.pi * np.cumsum(105 + 5 * np.sin(2 * np.pi * .8 * t)) / SR
    return (np.sign(np.sin(f)) * .3 + np.sin(2 * f) * .5 + np.sin(3.02 * f) * .4) * (.8 + .2 * np.sin(2 * np.pi * 21 * t)) * np.minimum(1, np.minimum(t / 0.05, (d - t) / 0.4))


def motor(d):
    t = t_(d)
    f = 2 * np.pi * np.cumsum(330 + 160 * np.minimum(1, t / 0.15)) / SR
    return (np.sign(np.sin(f)) * .35 + filtra(rng.normal(size=len(t)), 900, 3500) * .5) * np.minimum(1, np.minimum(t / 0.03, (d - t) / 0.05))


def mezcla(datos, voz):
    ini, T = {}, 0.0
    for n, d in datos["tomas"]:
        ini[n], T = T, T + d
    N = int(T * SR)
    mus, efx = np.zeros((N + SR * 3, 2)), np.zeros((N + SR * 3, 2))

    def pone(pista, x, t, g=1.0, pan=0.0):
        i = max(0, int(t * SR))
        x = x[:len(pista) - i]
        pista[i:i + len(x), 0] += x * g * (1 - max(0, pan))
        pista[i:i + len(x), 1] += x * g * (1 + min(0, pan))
    # música: 120 pulsos por minuto, la menor; se vacía al soltar y al abrir el paracaídas
    nota = lambda n: 440 * 2 ** ((n - 69) / 12)
    acordes = [(57, 60, 64), (53, 57, 60), (48, 52, 55), (55, 59, 62)]
    tension = ini["t11"]
    bombo, plat = golpe(0.35, 48), filtra(rng.normal(size=int(.06 * SR)), 5000, 14000) * np.exp(-t_(.06) / .014)
    k = 0
    while k * 0.125 < T - 0.3:
        t, a = k * 0.125, acordes[int(k * 0.125 // 2) % 4]
        calma = t < ini["t02"] or tension <= t < tension + 3.9
        if k % 16 == 0:
            d = 2.3
            u = t_(d)
            colch = sum(np.sin(2 * np.pi * nota(n - 12) * u * c) for n in a for c in (1, 1.004, 2.003)) * np.minimum(1, np.minimum(u / .25, (d - u) / .35))
            pone(mus, colch, t, 0.020)
        if k % (4 if calma else 2) == 0:
            pone(mus, tono(nota(a[(k // 2) % 3] + 12 * ((k // 2) % 4 > 2)), .5, .13), t, 0.05 if calma else 0.075, 0.5 * (-1) ** (k // 2))
        if not calma:
            if k % 4 == 0:
                pone(mus, bombo, t, 0.34)
            if k % 4 == 2:
                pone(mus, plat, t, 0.10, 0.3)
            pone(mus, plat, t, 0.035, -0.3)
            if k % 2 == 0:
                pone(mus, tono(nota(a[0] - 24), .22, .10, (1, .6, .3)), t, 0.13)
        k += 1
    # efectos
    for n in ("t02", "t03", "t04", "t09", "t13"):
        pone(efx, barrido(), ini[n] - 0.30, 0.34)
    for n, dt, g in (("t01", 1.12, .5), ("t03", .70, .45), ("t05", 1.72, .75), ("t06", .42, .5), ("t08", .40, .5), ("t09", 1.5, .8), ("t10", 2.15, .3), ("t11", 3.95, 1.0), ("t12", 1.70, .95), ("t13", 3.05, .9)):
        pone(efx, golpe(), ini[n] + dt, 0.75 * g)
    for t, d, g in ((1.15, 2.85, .30), (ini["t05"], 1.75, .42), (ini["t07"], 4.0, .20), (ini["t11"], 3.9, .34), (ini["t11"] + 3.9, 3.6, .10)):
        pone(efx, viento(d), t, g)
    pone(efx, helices(4.0) * np.linspace(1, .15, int(4 * SR)), 0, 0.060)
    pone(efx, helices(4.0) * np.linspace(1, .45, int(4 * SR)), ini["t04"], 0.045)
    pone(efx, motor(1.1), ini["t11"] + 0.65, 0.10)
    pone(efx, barrido(1.0, .85), ini["t11"] + 3.0, 0.45)
    for n, ts in (("t03", (2.4, 3.8, 4.9)), ("t08", (.9, 1.6, 3.1)), ("t13", (.45, .73, 1.01, 1.29)), ("t02", (1.5, 1.9)), ("t06", (.9,)), ("t09", (1.7,))):
        for i, x in enumerate(ts):
            pone(efx, tono(nota(81 + 3 * i), .25, .05), ini[n] + x, 0.12)
    for i in range(6):
        pone(efx, tono(1900 if i % 2 else 1500, .06, .05, (1,)), ini["t10"] + 1.35 + .16 * i, 0.06)
    pone(efx, barrido(1.15, .97), ini["t01"] + 2.85, 0.40)
    corte = int(ini["t02"] * SR)
    mus[corte - int(.12 * SR):corte] *= 0.0
    efx[corte - int(.06 * SR):corte] *= 0.2
    # la música baja cuando hay voz
    v = np.pad(voz, (0, len(mus) - len(voz)))
    env = np.sqrt(np.maximum(0, np.convolve(v ** 2, np.ones(4800) / 4800, "same")))
    duck = 1 - 0.55 * np.clip(np.convolve(env, np.ones(9600) / 9600, "same") / 0.06, 0, 1)
    y = (mus * duck[:, None] + efx * (0.55 + 0.45 * duck[:, None])) * 0.85 + v[:, None] * 1.0
    y = np.tanh(y[:N] * 1.05)
    y[-int(.5 * SR):] *= np.linspace(1, 0, int(.5 * SR))[:, None]
    return y / np.abs(y).max() * 0.92
