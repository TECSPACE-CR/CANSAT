"""CONCEPTO (sin integrar en exo.py): servo acostado bajo una cubierta y pistón con resorte cónico que expulsa el paracaídas.
La leva del servo es un dedo curvo, concéntrico con el eje, que retiene el gancho del vástago del pistón: la fuerza del
resorte apunta al eje y no lo hace girar. Al girar 40° el dedo suelta el gancho. Dibuja eyector.png y comprueba choques."""
import math
import build123d as b
import pyvista as pv
from PIL import Image, ImageDraw, ImageFont
import carcasa as c
import exo
import modelos
from ensamble_hojas import hojas

W_CUB = 72.0                                 # cara inferior de la cubierta, justo sobre la punta de la trasera
EJE_V, EJE_W, R_DEDO = -2.85, 60.4, 9.0      # eje del servo (paralelo a U) y radio interior del dedo
SUBE = 40.0                                  # recorrido dibujado del pistón
R_PIS = c.R_INT - 0.6
ANG_CUB = (15, 165, 270 + 50)                # tornillos M3 x 6 de la cubierta

def servo():
    r = []
    for nombre, s in modelos._solidos("servo_SG90.step"):
        if any(x in nombre for x in ("Pro.2_", "Pro.3_", "Pro.4_", "Pro.5_")):
            continue                         # palancas de fábrica y tornillos de las orejas
        t = b.Plane(origin=(-23.2, EJE_V - 1.55, EJE_W + 27.8), x_dir=(0, 1, 0), z_dir=(0, 0, -1)).location
        r.append((t * s, modelos.AZUL if s.volume > 200 else modelos.BLANCO))
    return r

def sector(r0, r1, a0, a1, u0, u1):
    """Trozo de tubo alrededor del eje del servo; ángulo 90 = arriba, 180 = hacia la trasera."""
    n = 12
    p = [(r * math.cos(math.radians(a)), r * math.sin(math.radians(a)))
         for r, t in ((r0, range(n + 1)), (r1, range(n, -1, -1))) for a in (a0 + (a1 - a0) * k / n for k in t)]
    pts = [(u0, EJE_V + x, EJE_W + y) for x, y in p]
    return b.extrude(b.make_face(b.Polyline(*pts, close=True)), u1 - u0, dir=(1, 0, 0))

def leva(giro=0.0):
    g = lambda a: a + giro
    p = sector(R_DEDO, R_DEDO + 2, g(72), g(124), 5.6, 13.4)                 # dedo que retiene el gancho
    p += sector(2.6, R_DEDO + 2, g(104), g(124), 10.6, 13.4)
    p += b.Pos(12.0, EJE_V, EJE_W) * b.Rot(0, 90, 0) * (b.Cylinder(4.2, 2.8) - b.Cylinder(2.5, 4))
    return p

def cubierta():
    p = c.cil(c.R_INT - 0.3, W_CUB, W_CUB + 2)
    p -= c.caja(2.3, 11.2, EJE_V - 2.6, EJE_V + 2.6, W_CUB - 1, W_CUB + 3)   # paso del gancho
    # Colgantes que toman las orejas del servo (se atornilla en la mesa y baja todo junto)
    for v0, v1 in ((-14.6, -9.4), (13.9, 18.6)):
        p += c.caja(1.4, 4.4, v0, v1, 55.5, W_CUB + 0.5)
    for a in ANG_CUB:
        p -= c.cil(1.7, W_CUB - 1, W_CUB + 3, 27.2 * math.cos(math.radians(a)), 27.2 * math.sin(math.radians(a)))
    return p

def piston(sube=0.0):
    w = W_CUB + 7.4
    p = c.cil(R_PIS, w, w + 1.8) + (c.cil(R_PIS, w - 1.6, w + 9) - c.cil(R_PIS - 1.2, w - 2, w + 10))
    p += c.caja(3.0, 5.3, EJE_V - 1.8, EJE_V + 1.8, EJE_W + 6.6, w)          # vástago y gancho
    p += c.caja(3.0, 10.3, EJE_V - 1.8, EJE_V + 1.8, EJE_W + 6.6, EJE_W + R_DEDO - 0.25)
    p -= c.caja(-3, 3, 27, 32, w - 3, w + 12)                                # paso del cordón
    return b.Pos(0, 0, sube) * p

def resorte(alto):
    h = b.Helix(alto / 5, alto, 20, cone_angle=-math.degrees(math.atan2(11, alto)))
    s = b.sweep(b.Plane(origin=h @ 0, z_dir=h % 0) * b.Circle(0.6), path=h)
    return b.Pos(0, 0, W_CUB + 2.7) * s

def tacos():
    """Apoyos de la cubierta que habría que sumar a la bahía."""
    r = []
    for a in ANG_CUB:
        x, y = 27.2 * math.cos(math.radians(a)), 27.2 * math.sin(math.radians(a))
        t = c.cil(3.9, W_CUB - 7, W_CUB, x, y) + b.Pos(x, y, W_CUB - 9.5) * b.Cone(0.6, 3.9, 5)
        r.append((t & c.cil(c.R_INT + 0.5, 0, 200)) - c.cil(2.0, W_CUB - 4.6, W_CUB + 1, x, y))
    return r

def tornillos():
    return modelos.tornillos([((27.2 * math.cos(math.radians(a)), 27.2 * math.sin(math.radians(a)), W_CUB + 2), (0, 0, -1)) for a in ANG_CUB])

NAR, GRIS, VERDE, ROJO, MOR = (0.95, 0.5, 0.12), (0.36, 0.39, 0.43), (0.25, 0.62, 0.35), (0.80, 0.12, 0.12), (0.55, 0.35, 0.75)
plano = b.Plane(origin=(14, c.V_TRAS, c.W_TRAS), x_dir=(0, 0, 1), z_dir=(0, 1, 0)).location
TRAS = [(s.moved(plano), k) for s, k in hojas(b.import_step(f"{c.AQUI}/pasos/trasera.step"))]
TRAS = [(s, k) for s, k in TRAS if s.bounding_box().max.Z > 52]
BAHIA = b.import_step(f"{c.AQUI}/exo/bahia.step").solids()[0]
G = {"servo": servo(), "leva": [(leva(), ROJO)], "leva suelta": [(leva(40), ROJO)], "cubierta": [(cubierta(), VERDE)], "piston": [(piston(), NAR)],
     "bahia": [(BAHIA, GRIS)], "trasera": TRAS, "tapa": [(c.tapa(), NAR)], "tacos": [(t, GRIS) for t in tacos()], "tornillos": tornillos(),
     "enchufe JST": [(c.caja(4.6, 12.4, c.V_TRAS + 1.6, -13.6, 57.0, 62.0), GRIS)],
     "tornillos bahia": exo.envolventes(exo.sitios_tornillos()[0][:3])}

def choque(g1, g2):
    peor = 0, None
    for s1, _ in G[g1]:
        k1 = s1.bounding_box()
        for s2, _ in G[g2]:
            k2 = s2.bounding_box()
            if all(getattr(k1.min, e) < getattr(k2.max, e) - .05 and getattr(k2.min, e) < getattr(k1.max, e) - .05 for e in "XYZ"):
                i = s1 & s2
                v = sum(x.volume for x in i.solids()) if i is not None else 0
                if v > max(0.5, peor[0]):
                    q = b.Compound(i.solids()).bounding_box()
                    peor = v, [[round(x, 1) for x in q.min], [round(x, 1) for x in q.max]]
    return peor

fallos = 0
nombres = list(G)
for i, g1 in enumerate(nombres):
    for g2 in nombres[i + 1:]:
        if {g1, g2} <= {"leva", "leva suelta"} or {g1, g2} == {"tacos", "bahia"} or {g1, g2} == {"tacos", "tornillos"}:
            continue
        if {g1, g2} == {"enchufe JST", "trasera"}:
            continue
        v, donde = choque(g1, g2)
        if v:
            fallos += 1
            print(f"FALLA {g1} toca {g2}: {v:.1f} mm3 en {donde}")
sube = {}
for h in (1, 2, 4, 7, 11):                   # al subir, el gancho debe chocar con la leva puesta y pasar libre con la girada
    G["sube"] = [(piston(h), NAR)]
    sube[h] = choque("sube", "leva")[0] > 0, choque("sube", "leva suelta")[0] + choque("sube", "cubierta")[0] > 0
fallos += not sube[1][0] or any(x[1] for x in sube.values())
print("retiene con la leva puesta:", sube[1][0], "| se traba al soltar:", any(x[1] for x in sube.values()))
G["dupont"] = [(c.caja(4, 9.5, c.V_TRAS + 4, -8.1, 58.2, 60.8), GRIS)]
print("enchufe Dupont recto en J4: ", "choca con el servo" if choque("dupont", "servo")[0] else "cabe")
print("FALLOS:", fallos)

# Resorte: alambre 1,2 mm, 40 a 18 mm de diámetro, 5 espiras, 80 mm libre
d, D1, D2, n, libre, GG = 1.2, 40, 18, 5, 80, 78500
k = GG * d**4 / (2 * n * (D1**2 + D2**2) * (D1 + D2))
f0, f1 = k * (libre - 5), k * (libre - 5 - SUBE)
E = (f0 + f1) / 2 * SUBE / 1000
m = 0.014 + 0.010 + 0.008
print(f"resorte k={k:.3f} N/mm, {f0:.1f} N comprimido, {f1:.1f} N tras {SUBE:.0f} mm, esfuerzo {8 * f0 * D1 / (math.pi * d**3):.0f} MPa")
print(f"energía {E:.2f} J, salida ideal {math.sqrt(2 * E / m):.1f} m/s con {m * 1000:.0f} g")
par = 0.3 * f0 * (R_DEDO / 1000) / 0.0981
print(f"par para soltar (roce 0,3): {par:.2f} kg·cm frente a 1,2 a 1,8 del SG90")
print(f"cámara: {115 - (W_CUB + 9.2):.0f} mm de alto, {math.pi * (R_PIS - 1.2)**2 * (115 - W_CUB - 9.2) / 1000:.0f} cm3")
print(f"piezas: cubierta {cubierta().volume * 1.27e-3:.0f} g, pistón {piston().volume * 1.27e-3:.0f} g, leva {leva().volume * 1.27e-3:.1f} g")
# Paralelogramo: brazos L, servo directo en el eje
for L, a0, a1 in ((34, 10, 80), (34, -55, 55)):
    s0, s1 = math.radians(a0), math.radians(a1)
    lat = L * (1 - math.cos(s1)) if a0 < 0 else L * (math.cos(s0) - math.cos(s1))
    print(f"paralelogramo L={L} de {a0} a {a1}°: sube {L * (math.sin(s1) - math.sin(s0)):.0f} mm, se corre {lat:.0f} mm, empuje {1.2 * 98.1 / L:.1f} N, {(a1 - a0) / 600:.2f} s")
print(f"tijera de 2 pisos, brazos 40 mm, plegada a 10°: el servo empuja con {1.2 * 98.1 / 10 * math.tan(math.radians(10)) / 2:.1f} N al arrancar")

def malla(s, fino=0.08):
    p, t = s.tessellate(fino)
    return pv.PolyData([[q.X, q.Y, q.Z] for q in p], [i for f in t for i in (3, *f)])

def panel(lista, foco, cam, escala, medio=()):
    p = pv.Plotter(off_screen=True, window_size=(900, 1150))
    p.set_background("white")
    for nombre, s, col in lista:
        if nombre in medio:                  # corte por U = 0 en el sólido, para que se vea macizo
            q = s & b.Pos(-50, 0, 80) * b.Box(100, 200, 300)
            s = b.Compound(q.solids()) if q is not None and q.solids() else None
        if s is not None:
            p.add_mesh(malla(s), color=col, split_sharp_edges=True, smooth_shading=True, ambient=0.25)
    p.enable_parallel_projection()
    p.camera.focal_point, p.camera.up = foco, (0, 0, 1)
    p.camera.position = tuple(f + 200 * q for f, q in zip(foco, cam))
    p.camera.parallel_scale = escala
    im = Image.fromarray(p.screenshot(None, return_img=True))
    p.close()
    return im

una = lambda *g: [(n, s, col) for n in g for s, col in G[n]]
tela = b.Pos(0, 0, 98) * b.fillet(b.Cylinder(27, 30).edges(), 8)
corte = ("bahia", "tapa", "cubierta", "piston", "tela", "tacos")
fuera = b.Pos(0, 0, SUBE + 14)
P1 = una("bahia", "tapa", "cubierta", "tacos", "servo", "leva", "piston", "trasera", "tornillos") + [("tela", tela, MOR), ("r", resorte(3.2), modelos.METAL)]
P2 = una("bahia", "cubierta", "tacos", "servo", "leva suelta", "trasera", "tornillos") + \
    [("piston", piston(SUBE - 8), NAR), ("tapa", b.Pos(0, 0, 46) * c.tapa(), NAR), ("tela", b.Pos(0, 0, SUBE - 8) * tela, MOR), ("r", resorte(SUBE - 5), modelos.METAL)]
P3 = una("cubierta", "servo", "leva", "tornillos")
ims = [("Cerrado (corte)", panel(P1, (0, 0, 100), (1, 0, 0.0), 56, corte)), ("Expulsando (corte)", panel(P2, (0, 0, 118), (1, 0, 0.0), 76, corte)),
       ("Servo colgado de la cubierta", panel(P3, (0, 0, 66), (0.62, 0.55, -0.45), 38))]
im = Image.new("RGB", (3600, 1230), "white")
dd, ff = ImageDraw.Draw(im), ImageFont.truetype("arialbd.ttf", 38)
for i, (t, q) in enumerate(ims):
    im.paste(q, (i * 900, 80))
    dd.text((i * 900 + 450, 40), t, font=ff, fill="black", anchor="mm")
dd.text((3150, 40), "Tu paralelogramo, a escala", font=ff, fill="black", anchor="mm")
e, x0, y0 = 13.0, 3150, 1120                 # px por mm, centro y piso (W = 53,8)
xy = lambda x, w: (x0 + x * e, y0 - (w - 53.8) * e)
dd.line([xy(-31, 115), xy(-31, 53.8), xy(31, 53.8), xy(31, 115)], fill=(92, 99, 110), width=26)
L, w_eje = 34, 84.5
for a, col, t in ((-55, (120, 120, 120), "cerrado"), (0, (200, 200, 200), ""), (55, (242, 128, 30), "abierto")):
    x, z = L * math.cos(math.radians(a)), L * math.sin(math.radians(a))
    for base in (-27, -16):
        dd.line([xy(base, w_eje), xy(base + x - 0.5, w_eje + z)], fill=col, width=14)
    dd.line([xy(-29 + x, w_eje + z), xy(-29 + x + 40, w_eje + z)], fill=col, width=18)
    if t:
        dd.text(xy(-29 + x + 20, w_eje + z + 3), t, font=ff, fill=col, anchor="mm")
dd.rectangle([*xy(-30.5, w_eje + 6), *xy(-13, w_eje - 6)], outline=(30, 90, 200), width=6)
dd.text(xy(-21.7, w_eje + 9), "servo", font=ff, fill=(30, 90, 200), anchor="mm")
im.save(f"{c.AQUI}/eyector.png")
