"""Trazador en GPU: volumen |E| + lineas de campo sobre los cuadros de Cycles, con oclusion por profundidad. Genera los videos."""
import json
import subprocess
import numpy as np
import jax
import jax.numpy as jnp
import OpenEXR
from PIL import Image, ImageDraw, ImageFont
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


def cuadro(V, base, z, M, lo, hi, t, lente, sensor, cy0, alto):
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
    luz = C + lin
    m = jax.image.resize(luz, (alto // 4, AN // 4, 3), "linear")
    halo = jax.image.resize(0.20 * gau(m, 3) + 0.14 * gau(m, 11), luz.shape, "linear")
    x = base * T[..., None] + luz + halo
    x = jnp.clip(x * (2.51 * x + 0.03) / (x * (2.43 * x + 0.59) + 0.14), 0, 1)
    x = jnp.where(x <= 0.0031308, 12.92 * x, 1.055 * x ** (1 / 2.4) - 0.055)
    return (x * 255 + ran[..., None] - 0.5).clip(0, 255).astype(jnp.uint8)


CUADRO = jax.jit(cuadro, static_argnames=("alto", "cy0"))


def lee(ruta):
    c = OpenEXR.File(ruta, separate_channels=True).channels()
    bus = lambda f: next(c[k].pixels for k in c if k.endswith(f))
    k = [q for q in c if "Combined" in q]
    col = np.stack([next(c[q].pixels for q in k if q.endswith("." + s)) for s in "RGB"], -1) if k else np.stack([bus(s) for s in "RGB"], -1)
    z = next(c[q].pixels for q in c if "Depth" in q or q.endswith(".Z"))
    return col.astype(np.float32), np.minimum(z.astype(np.float32), 1e4)


def escala(archivo):
    """Limites comunes (log10 V/m), tomados del ultimo ciclo del caso con ajuste y lejos del cobre."""
    A = np.load(archivo, mmap_mode="r")
    z = [int(round((v - G0[2]) / HG)) for v in (4, 24)]
    x = [int(round((v - G0[0]) / HG)) for v in (-14, 6)]
    y = [int(round((v - G0[1]) / HG)) for v in (11, 31)]
    e = np.linalg.norm(np.asarray(A[-30::3, x[0]:x[1], y[0]:y[1], z[0]:z[1]], np.float32), axis=-1)
    hi = float(np.log10(np.percentile(e, 98)))
    return hi - 2.1, hi


def fuente(t):
    return ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", t)


def texto(im, xy, s, t, col=(255, 255, 255)):
    ImageDraw.Draw(im).text(xy, s, font=fuente(t), fill=col, stroke_width=max(2, t // 11), stroke_fill=(0, 0, 0))


def video(modo, datos, sal, cuadros=None, dir_="placa", lim=None, fps=30):
    """modo 'doble': sin y con ajuste, mitad y mitad. modo 'uno': pantalla completa. datos: [(archivo, rotulo, color)]"""
    A = [np.load(d[0], mmap_mode="r") for d in datos]
    cam = json.load(open(f"{dir_}/camara.json"))
    lo, hi = lim or escala(datos[-1][0])
    alto = AL // len(datos)
    cy0 = (AL - alto) // 2
    n = len(A[0])
    pipe = None if cuadros else subprocess.Popen(["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{AN}x{AL}", "-r", str(fps), "-i", "-", "-c:v", "libx264", "-preset", "slow", "-crf", "16", "-pix_fmt", "yuv420p", "-movflags", "+faststart", sal], stdin=subprocess.PIPE)
    for i in cuadros or range(n):
        col, z = lee(f"{dir_}/p{i:04d}.exr")
        M = jnp.asarray(cam["matriz"][str(i)], jnp.float32)
        r = [np.asarray(CUADRO(jnp.asarray(a[i], jnp.float32), jnp.asarray(col[cy0:cy0 + alto]), jnp.asarray(z[cy0:cy0 + alto]), M, lo, hi, i / fps, cam["lente"], cam["sensor"], cy0=cy0, alto=alto)) for a in A]
        im = Image.fromarray(np.concatenate(r))
        if len(r) > 1:
            ImageDraw.Draw(im).line([(0, alto), (AN, alto)], fill=(70, 78, 92), width=3)
        for k, (_, rot, c) in enumerate(datos):
            texto(im, (180, (225 if k == 0 else alto + 40)), rot, 40, c)
        texto(im, (180, 1385), "Valores calculados, no medidos", 24, (205, 212, 222))
        if pipe:
            pipe.stdin.write(im.tobytes())
        else:
            im.save(f"{sal}_{i:04d}.png")
        if i % 60 == 0:
            print(sal, i, flush=True)
    if pipe:
        pipe.stdin.close()
        assert pipe.wait() == 0
