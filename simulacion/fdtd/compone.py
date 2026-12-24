"""Trazador en GPU: volumen |E| + lineas de campo sobre los cuadros de Cycles, con oclusion por profundidad. Genera los videos."""
import json
import subprocess
import numpy as np
import jax
import jax.numpy as jnp
import OpenEXR
from PIL import Image, ImageDraw
import tomas
from campo_vivo import G0, G1, HG, DIM
from malla import RES, NZ_PCB, H

AN, AL = 1080, 1920
RAMPA = jnp.array([[0.02, 0.0, 0.10], [0.16, 0.02, 0.45], [0.60, 0.05, 0.50], [1.0, 0.25, 0.12], [1.0, 0.65, 0.15], [1.0, 0.95, 0.75]])
g0, g1 = jnp.asarray(G0, jnp.float32), jnp.asarray(G1, jnp.float32)
a_mm = lambda P: jnp.stack([22 + 10 * P[..., 0], 22.4 - 10 * P[..., 1], 10 * P[..., 2] - 27.6], -1)     # Blender -> KiCad
a_bu = lambda p: jnp.stack([(p[..., 0] - 22) / 10, (22.4 - p[..., 1]) / 10, (p[..., 2] + 27.6) / 10], -1)


def tri(V, p):
    """Muestreo trilineal; cero fuera de la caja."""
    q = (p - g0) / HG
    i = jnp.clip(jnp.floor(q).astype(jnp.int32), 0, jnp.array(DIM) - 2)
    f = jnp.clip(q - i, 0, 1)
    r = 0
    for a in (0, 1):
        for b in (0, 1):
            for c in (0, 1):
                w = jnp.abs(1 - a - f[..., 0]) * jnp.abs(1 - b - f[..., 1]) * jnp.abs(1 - c - f[..., 2])
                r = r + w[..., None] * V[i[..., 0] + a, i[..., 1] + b, i[..., 2] + c]
    return r * jnp.all((p >= g0) & (p <= g1), -1)[..., None]


def borde(p):                                                # desvanece hacia los lados de la caja
    d = jnp.min(jnp.minimum(p - g0, g1 - p), -1)
    s = jnp.clip(d / 14, 0, 1)
    return s * s * (3 - 2 * s)


def color(s):
    x = jnp.clip(s, 0, 1) * (len(RAMPA) - 1)
    i = jnp.clip(jnp.floor(x).astype(int), 0, len(RAMPA) - 2)
    f = (x - i)[..., None]
    return RAMPA[i] * (1 - f) + RAMPA[i + 1] * f


def semillas(na=20, nz=9):
    z0 = NZ_PCB * H + RES["z0"]
    a, z = np.meshgrid(np.arange(na) / na * 2 * np.pi, np.linspace(z0 - 0.5, z0 + RES["alto"] + 1.2, nz))
    r = RES["R"] + 1.4
    a = a + (np.arange(nz)[:, None] % 2) * np.pi / na
    p = np.stack([RES["x"] + r * np.cos(a), RES["y"] + r * np.sin(a), z], -1).reshape(-1, 3)
    t = np.array([[RES["x"] + q * np.cos(b), RES["y"] + q * np.sin(b), z0 + RES["alto"] + 1.3] for q in (0.8, 2.0) for b in np.arange(8) / 8 * 2 * np.pi])
    return jnp.asarray(np.r_[p, t], jnp.float32)


SEM = semillas()
LP, SUB = 120, 8                                              # pasos de 0,5 mm a cada lado; submuestras al dibujar


def cuadro(V, base, z, M, lo, hi, t, lente, sensor, brillo, cy0, alto):
    """base: imagen lineal; z: profundidad de camara (BU); M: matriz de camara; cy0: primera fila del recorte."""
    foc = lente / sensor * AN
    X, Y = jnp.meshgrid(jnp.arange(AN) + 0.5, jnp.arange(alto) + 0.5 + cy0)
    d = jnp.stack([(X - AN / 2) / foc, -(Y - AL / 2) / foc, -jnp.ones_like(X)], -1)
    R, o = M[:3, :3], M[:3, 3]
    w = d @ R.T                                               # sin normalizar: el parametro es la profundidad z
    nor = lambda e: (jnp.log10(jnp.maximum(e, 1e-3)) - lo) / (hi - lo)
    b0, b1 = a_bu(g0), a_bu(g1)
    ta, tb = (b0 - o) / w, (b1 - o) / w
    n, f = jnp.max(jnp.minimum(ta, tb), -1), jnp.min(jnp.maximum(ta, tb), -1)
    n, f = jnp.maximum(n, 0.1), jnp.minimum(f, z)
    K = 150
    paso = jnp.maximum(f - n, 0) / K
    lon = paso * jnp.linalg.norm(w, axis=-1) * 10             # mm por paso
    ran = jnp.modf(52.9829189 * jnp.modf(0.06711056 * X + 0.00583715 * Y)[0])[0]

    def marcha(k, e):
        C, T = e
        p = a_mm(o + (n + (k + ran) * paso)[..., None] * w)
        s = jnp.clip(nor(jnp.linalg.norm(tri(V, p), axis=-1)), 0, 1.15) * borde(p)
        den = (0.0045 * s ** 2.2 + 0.055 * s ** 6) * lon
        C = C + T[..., None] * color(s) * den[..., None] * 2.4
        return C, T * jnp.exp(-0.35 * den)
    C, T = jax.lax.fori_loop(0, K, marcha, (jnp.zeros((alto, AN, 3)), jnp.ones((alto, AN))))

    def rumbo(p):
        e = tri(V, p)
        return e / (jnp.linalg.norm(e, axis=-1, keepdims=True) + 1e-6)

    def linea(sg):
        def f_(p, _):
            q = p + sg * 0.5 * rumbo(p + sg * 0.25 * rumbo(p))
            return q, q
        return jax.lax.scan(f_, SEM, None, LP)[1]
    L = jnp.concatenate([linea(-1.0)[::-1], SEM[None], linea(1.0)])       # (2LP+1, semillas, 3) en el sentido de E
    u = jnp.arange(2 * LP * SUB) / SUB
    i = u.astype(int)
    fr = (u - i)[:, None, None]
    P = L[i] * (1 - fr) + L[i + 1] * fr
    s = jnp.clip(nor(jnp.linalg.norm(tri(V, P), axis=-1)), 0, 1) * borde(P)
    fase = (u[:, None] * 0.5 / 7.0 - t * 2.2 + jnp.arange(SEM.shape[0])[None] * 0.618) % 1      # pulsos que avanzan segun E
    bri = s ** 1.6 * (0.22 + 1.5 * jnp.exp(-((fase - 0.5) / 0.13) ** 2))
    pc = (a_bu(P) - o) @ R
    zc = -pc[..., 2]
    px, py = pc[..., 0] / zc * foc + AN / 2 - 0.5, -pc[..., 1] / zc * foc + AL / 2 - 0.5 - cy0
    ix, iy = jnp.floor(px).astype(int), jnp.floor(py).astype(int)
    fx, fy = px - ix, py - iy
    ok = (ix >= 0) & (ix < AN - 1) & (iy >= 0) & (iy < alto - 1) & (zc > 0.1)
    ix, iy = jnp.where(ok, ix, 0), jnp.where(ok, iy, 0)
    ok = ok & (zc < z[iy, ix] + 0.02)
    b = (bri * ok * (zc / 10) ** -1)
    I = jnp.zeros((alto, AN))
    for dy, wy in ((0, 1 - fy), (1, fy)):
        for dx, wx in ((0, 1 - fx), (1, fx)):
            I = I.at[iy + dy, ix + dx].add(b * wx * wy)

    def gau(A, sg):
        r = int(3 * sg)
        k = jnp.exp(-0.5 * (jnp.arange(-r, r + 1) / sg) ** 2)
        k = k / k.sum()
        A = jnp.moveaxis(A, -1, 0)[:, None]
        A = jax.lax.conv_general_dilated(A, k[None, None, :, None], (1, 1), "SAME")
        A = jax.lax.conv_general_dilated(A, k[None, None, None, :], (1, 1), "SAME")
        return jnp.moveaxis(A[:, 0], 0, -1)
    lin = gau(1 - jnp.exp(-1.1 * I[..., None]), 0.8) * jnp.array([0.72, 0.93, 1.0]) * 1.1
    luz = (C + lin) * brillo
    m = jax.image.resize(luz, (alto // 4, AN // 4, 3), "linear")
    halo = jax.image.resize(0.20 * gau(m, 3) + 0.14 * gau(m, 11), luz.shape, "linear")
    x = base * T[..., None] + luz + halo
    x = jnp.clip(x * (2.51 * x + 0.03) / (x * (2.43 * x + 0.59) + 0.14), 0, 1)
    x = jnp.where(x <= 0.0031308, 12.92 * x, 1.055 * x ** (1 / 2.4) - 0.055)
    return (x * 255 + ran[..., None] - 0.5).clip(0, 255).astype(jnp.uint8)


CUADRO = jax.jit(cuadro, static_argnames=("alto", "cy0"))


def lee(ruta):
    """Color lineal y profundidad de camara; Blender 5 guarda cada pase en una parte distinta del EXR."""
    c = {k: v.pixels for p in OpenEXR.File(ruta, separate_channels=True).parts for k, v in p.channels.items()}
    col = np.stack([next(v for k, v in c.items() if k.endswith("Combined." + s)) for s in "RGB"], -1)
    z = next(v for k, v in c.items() if k.endswith("Depth.Z"))
    return col.astype(np.float32), np.minimum(z.astype(np.float32), 1e4)


def escala(E):
    """Limites comunes (log10 V/m), tomados del caso con ajuste cerca del resorte."""
    q = [slice(*(int(round((v - G0[k]) / HG)) for v in lim)) for k, lim in enumerate(((-14, 6), (11, 31), (4, 24)))]
    hi = float(np.log10(np.percentile(np.linalg.norm(np.abs(E[tuple(q)]), axis=-1), 98)))
    return hi - 2.1, hi


def lejana(base, z, M, lente, Er, Ei, fase, g, r1):
    """Onda lejana en el plano horizontal de la antena. Calido: Ez > 0; azul: Ez < 0. Brillo compensado con la distancia."""
    foc = lente / 36 * AN
    X, Y = jnp.meshgrid(jnp.arange(AN) + 0.5, jnp.arange(AL) + 0.5)
    w = jnp.stack([(X - AN / 2) / foc, -(Y - AL / 2) / foc, -jnp.ones_like(X)], -1) @ M[:3, :3].T
    o, c = M[:3, 3], jnp.array([-1.7, 0.13, 3.7])
    h = g[1] - g[0]
    luz = jnp.zeros((AL, AN, 3))
    for nor, peso in ((jnp.array([0.0, 0.0, 1.0]), 1.0),):
        t = ((c - o) @ nor) / (w @ nor)
        p = o + t[..., None] * w
        q = (p / 100 - g[0]) / h                               # BU -> m
        i = jnp.clip(jnp.floor(q).astype(int), 0, len(g) - 2)
        f = jnp.clip(q - i, 0, 1)
        e = 0
        for a in (0, 1):
            for b in (0, 1):
                for d in (0, 1):
                    k = (i[..., 0] + a, i[..., 1] + b, i[..., 2] + d)
                    e = e + jnp.abs(1 - a - f[..., 0]) * jnp.abs(1 - b - f[..., 1]) * jnp.abs(1 - d - f[..., 2]) * (Er[k] * jnp.cos(fase) - Ei[k] * jnp.sin(fase))
        ra = jnp.linalg.norm(p - c, axis=-1)
        s = jnp.clip(e * jnp.maximum(ra, 6) * 1.0, -1.2, 1.2)
        dentro = jnp.clip((r1 - ra) / 4, 0, 1) * jnp.clip((ra - 7) / 6, 0, 1) ** 2 * jnp.clip((47 - ra) / 14, 0, 1) * (t > 0)
        tapa = jnp.where(t < z, 1.0, 0.15)
        cal, fri = jnp.array([1.0, 0.45, 0.12]), jnp.array([0.10, 0.50, 1.0])
        cresta = lambda v: 0.22 * jnp.clip(v, 0, 1.2) ** 2 + 1.7 * jnp.clip(v, 0, 1.05) ** 10      # cuerpo suave y cresta nitida
        luz = luz + (cresta(s)[..., None] * cal + cresta(-s)[..., None] * fri) * (dentro * tapa * peso)[..., None]
    return base + 0.9 * luz


LEJANA = jax.jit(lejana)
CAMINO = np.array([[14.475, 21.0], [11.6, 21.05], [3.0, 21.05]])                      # salida del radio -> pi -> antena (cara B)


def pulso(im, i, M, lente, u):
    """Paquete luminoso que recorre la pista real hasta la antena y vuelve: ilustra la onda reflejada."""
    foc = lente / 36 * AN
    L = np.r_[0, np.cumsum(np.hypot(*np.diff(CAMINO, axis=0).T))]
    q = np.linspace(0, 1, 160)
    ca = np.stack([np.interp(q * L[-1], L, CAMINO[:, 0]), np.interp(q * L[-1], L, CAMINO[:, 1]), np.full(160, -0.25)], 1)
    P = np.stack([(ca[:, 0] - 22) / 10, (22.4 - ca[:, 1]) / 10, (ca[:, 2] + 27.6) / 10], 1)
    pc = (P - np.asarray(M)[:3, 3]) @ np.asarray(M)[:3, :3]
    xy = np.stack([pc[:, 0] / -pc[:, 2] * foc + AN / 2, pc[:, 1] / pc[:, 2] * foc + AL / 2], 1)
    capa = Image.new("RGB", (AN // 2, AL // 2))
    d = ImageDraw.Draw(capa)
    for a, b, sg, col in ((0.12, 0.46, 1, (90, 225, 255)), (0.52, 0.86, -1, (255, 96, 70))):
        if a <= u <= b + 0.08:
            x = (u - a) / (b - a)
            c = x if sg > 0 else 1 - x
            for k in range(159):
                g = np.exp(-(((q[k] - c) * (1 if (q[k] - c) * sg > 0 else 0.35)) / 0.07) ** 2)
                if g > 0.03:
                    d.line([tuple(xy[k] / 2), tuple(xy[k + 1] / 2)], fill=tuple(int(v * g) for v in col), width=max(3, int(5 * foc / -pc[k, 2] / 200)))
    b = np.asarray(capa.resize((AN // 8, AL // 8), Image.BILINEAR).resize((AN, AL), Image.BICUBIC), np.float32)
    n = np.asarray(capa.resize((AN, AL), Image.BILINEAR), np.float32)
    return np.clip(im + n * 1.0 + b * 0.8, 0, 255).astype(np.uint8)


def barrido(im, z, Ma, Mb, la, lb):
    """Desenfoque de movimiento: cada pixel se promedia a lo largo de su trayecto entre dos posiciones de camara (180 grados de obturador)."""
    X, Y = jnp.meshgrid(jnp.arange(AN) + 0.5, jnp.arange(AL) + 0.5)
    fa, fb = la / 36 * AN, lb / 36 * AN
    zz = jnp.minimum(z, 60.0)
    p = jnp.stack([(X - AN / 2) / fa * zz, -(Y - AL / 2) / fa * zz, -zz], -1) @ Ma[:3, :3].T + Ma[:3, 3]
    q = (p - Mb[:3, 3]) @ Mb[:3, :3]
    v = jnp.stack([q[..., 0] / -q[..., 2] * fb + AN / 2 - X, q[..., 1] / q[..., 2] * fb + AL / 2 - Y], -1) * 0.5
    v = v * jnp.minimum(1, 160 / (jnp.linalg.norm(v, axis=-1, keepdims=True) + 1e-6))
    im = im.astype(jnp.float32)
    s = 0
    for k in np.linspace(-0.5, 0.5, 13):
        s = s + im[jnp.clip(Y + k * v[..., 1], 0, AL - 1).astype(int), jnp.clip(X + k * v[..., 0], 0, AN - 1).astype(int)]
    return (s / 13 + 0.5).astype(jnp.uint8)


BARRIDO = jax.jit(barrido)
LATIGO = 5                                                     # cuadros del barrido rapido al entrar a la toma 2


class Reel:
    def __init__(s, dir_="placa"):
        s.dir, s.cam = dir_, json.load(open(f"{dir_}/camara.json"))
        s.sin, s.con = jnp.asarray(np.load("sin.npy")), jnp.asarray(np.load("con.npy"))
        s.lo, s.hi = escala(np.load("con.npy"))
        l = np.load("lejos.npz")
        X = np.stack(np.meshgrid(l["g"], l["g"], l["g"], indexing="ij"), -1)
        r = np.linalg.norm(X, axis=-1)
        E = l["E"].astype(np.float32)[..., 2]
        n = np.abs((E[0] + 1j * E[1]) * r * 100)[(r > 0.25) & (r < 0.45)].max()
        s.Er, s.Ei, s.g = jnp.asarray(E[0] / n), jnp.asarray(E[1] / n), jnp.asarray(l["g"], jnp.float32)

    def cuadro(s, i):
        k, seg, u = tomas.toma(i)
        col, z = lee(f"{s.dir}/p{i:04d}.exr")
        M, le = jnp.asarray(s.cam["matriz"][str(i)], jnp.float32), s.cam["lente"][str(i)]
        fase = 2 * np.pi * i / 36                              # un ciclo de 915 MHz cada 1,2 s
        inst = lambda E: jnp.real(E * jnp.exp(1j * fase)).astype(jnp.float32)
        sube = lambda a, b: float(np.clip((u - a) / (b - a), 0, 1)) ** 2 * (3 - 2 * float(np.clip((u - a) / (b - a), 0, 1)))
        dib = lambda E, g, y0=0, al=AL, br=0.5: CUADRO(inst(E) * max(g, 1e-6), jnp.asarray(col[y0:y0 + al]), jnp.asarray(z[y0:y0 + al]), M, s.lo, s.hi, i / 30, le, 36, br, cy0=y0, alto=al)
        if k == 3:
            y0 = AL // 4
            im = jnp.concatenate([dib(E, 1.0, y0, AL // 2) for E in (s.sin, s.con)])
            return np.asarray(im)
        if k == 4:
            cerca, lejos = 1 - sube(0.38, 0.6), sube(0.40, 0.62)
            if lejos > 0:
                col = np.asarray(LEJANA(jnp.asarray(col), jnp.asarray(z), M, le, s.Er * lejos, s.Ei * lejos, fase, s.g, 8 + 70 * sube(0.4, 0.85)))
            im = dib(s.con, cerca)
        else:
            im = dib(*{0: (s.sin, 0.0), 1: (s.sin, sube(0.40, 0.55)), 2: (s.con, sube(0.42, 0.55)), 5: (s.con, 0.6)}[k], br=0.07 if k == 2 else 0.5)      # en el macro, tenue: no tapa el pi
        if k == 1:
            im = jnp.asarray(pulso(np.asarray(im), i, M, le, u))
        j = i + 1 if i + 1 < tomas.NF and tomas.toma(i + 1)[0] == k else i - 1
        im = np.asarray(BARRIDO(im, jnp.asarray(z), M, jnp.asarray(s.cam["matriz"][str(j)], jnp.float32), le, s.cam["lente"][str(j)]))
        q = round(seg * 30)
        if k == 2 and q < LATIGO:                              # la imagen entra corrida y borrosa, y frena
            d = int(AN * 0.9 * (1 - q / LATIGO) ** 2)
            anc = max(1, int(d * 0.5))
            a = np.concatenate([im, im[:, ::-1]], 1).astype(np.float32)
            c = np.cumsum(np.concatenate([a, a[:, :anc]], 1), 1)
            a = (c[:, anc:] - c[:, :-anc]) / anc
            im = np.roll(a, -d, 1)[:, :AN].clip(0, 255).astype(np.uint8)
        return im

    def video(s, sal="limpio.mp4"):
        p = subprocess.Popen(["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{AN}x{AL}", "-r", "30", "-i", "-", "-c:v", "libx264", "-preset", "medium", "-crf", "15", "-pix_fmt", "yuv420p", "-movflags", "+faststart", sal], stdin=subprocess.PIPE)
        for i in range(tomas.NF):
            p.stdin.write(s.cuadro(i).tobytes())
            if i % 75 == 0:
                print("cuadro", i, flush=True)
        p.stdin.close()
        assert p.wait() == 0
