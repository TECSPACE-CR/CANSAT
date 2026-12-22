"""Ensambla las cuatro placas, la batería y el cilindro de Ø66 x 122 mm y comprueba choques.
Antes: kicad-cli pcb export step -f --subst-models --user-origin 50x50mm -o mecanica/pasos/<placa>.step pcb/<placa>/<placa>.kicad_pcb
Ejes del ensamble: X = eje del cilindro (hacia arriba), Y-Z = sección."""
import itertools, math, os
import build123d as b
import pyvista as pv

AQUI = os.path.dirname(os.path.abspath(__file__))
# Acople medido en los STEP: boca del zócalo en ky = 45 (1 mm fuera del borde) y centro de su cuerpo en z = 3,55;
# base de la cabecera de la trasera en z = 3,6; columnas de la cabecera en u = 12 y 14.
T_W, T_U = 3.6 + 45.0, 13 - 3.55
RANURA = {"pds": 0, "obcc": 24, "sensores": 48}  # de abajo hacia arriba

def cargar(n):
    return b.import_step(f"{AQUI}/pasos/{n}.step")

def hojas(o):
    """(sólido, color) de todo el árbol, conservando colores."""
    def baja(x, color):
        color = x.color or color
        if x.children:
            for h in x.children:
                yield from baja(h, color)
        else:
            for q in x.solids():  # la posición del padre no viene aplicada en las hojas
                yield (q.moved(x.parent.global_location) if x.parent else q), color or q.color
    return list(baja(o, None))

def a_trasera(s, du):
    """Módulo -> trasera: Xb = z + T_U + du, Yb = x - 36, Zb = y + T_W (rotación propia)."""
    plano = b.Plane(origin=(T_U + du, -36, T_W), x_dir=(0, 1, 0), z_dir=(1, 0, 0))
    return s.moved(plano.location)

piezas = {"trasera": hojas(cargar("trasera"))}
for n, du in RANURA.items():
    piezas[n] = [(a_trasera(s, du), c) for s, c in hojas(cargar(n))]
# Batería 802540 (8 x 25 x 40 mm) plana bajo la PDS: x 13..38, ky 1..41 del módulo, 1,5 mm bajo la placa (libra las colas del zócalo).
bat = b.Pos(25.5, -21, -5.5) * b.Box(25, 40, 8)
piezas["bateria"] = [(a_trasera(bat, 0), b.Color(0.75, 0.76, 0.80))]

# Eje del cilindro: centro (y, z) que minimiza el radio máximo
pts = []
for g, l in piezas.items():
    for s, _ in l:
        v, _t = s.tessellate(0.2)
        pts += [(p.X, p.Y, p.Z, g) for p in v]
def radio(c):
    return max(math.hypot(p[1] - c[0], p[2] - c[1]) for p in pts)
c, paso = [-14.0, 23.0], 4.0
while paso > 0.05:
    mejor = min(([c[0] + i * paso, c[1] + j * paso] for i in (-1, 0, 1) for j in (-1, 0, 1)), key=radio)
    if mejor == c:
        paso /= 2
    c = mejor
x0, x1 = min(p[0] for p in pts), max(p[0] for p in pts)
print(f"eje en y={c[0]:.1f} z={c[1]:.1f}; radio máximo {radio(c):.1f} mm (exterior 33); largo ocupado {x1 - x0:.1f} mm de 122")
for g in piezas:
    r = max(math.hypot(p[1] - c[0], p[2] - c[1]) for p in pts if p[3] == g)
    xs = [p[0] for p in pts if p[3] == g]
    print(f"  {g:9s} radio {r:5.1f}  alto {min(xs):6.1f} a {max(xs):6.1f}")

# Choques entre grupos distintos (> 0,5 mm3)
cajas = {g: [(s, s.bounding_box()) for s, _ in l] for g, l in piezas.items()}
def tocan(a, k):
    return all(getattr(a.min, e) < getattr(k.max, e) - 0.05 and getattr(k.min, e) < getattr(a.max, e) - 0.05 for e in "XYZ")
for g1, g2 in itertools.combinations(cajas, 2):
    total, peor = 0.0, None
    for s1, k1 in cajas[g1]:
        for s2, k2 in cajas[g2]:
            if not tocan(k1, k2):
                continue
            i = s1 & s2
            vol = sum(q.volume for q in i.solids()) if i is not None else 0
            if vol > 0.5:
                total += vol
                k = b.Compound(i.solids()).bounding_box()
                if peor is None or vol > peor[0]:
                    peor = (vol, [round(v, 1) for v in k.min], [round(v, 1) for v in k.max])
    if total:
        print(f"CHOQUE {g1}-{g2}: {total:.0f} mm3, mayor en {peor[1]}..{peor[2]}")

# Imágenes
def malla(s):
    v, t = s.tessellate(0.1)
    return pv.PolyData([[p.X, p.Y, p.Z] for p in v], [i for f in t for i in (3, *f)])
cil = pv.Cylinder(center=((x0 + x1) / 2, c[0], c[1]), direction=(1, 0, 0), radius=33, height=122, resolution=90, capping=False)
def vista(nombre, con_cilindro, direccion, zoom=1.35):
    p = pv.Plotter(off_screen=True, window_size=(900, 1200))
    p.set_background("white")
    for g, l in piezas.items():
        for s, col in l:
            p.add_mesh(malla(s), color=tuple(col)[:3] if col else (0.6, 0.6, 0.6))
    if con_cilindro:
        p.add_mesh(cil, color=(0.55, 0.7, 0.9), opacity=0.18)
        p.add_mesh(cil.extract_feature_edges(), color=(0.2, 0.3, 0.5), line_width=2)
    f = ((x0 + x1) / 2, c[0], c[1])
    p.camera.focal_point = f
    p.camera.position = tuple(f[i] + 420 * direccion[i] / math.hypot(*direccion) for i in range(3))
    p.camera.up = (1, 0, 0)
    p.camera.zoom(zoom)
    p.screenshot(f"{AQUI}/{nombre}")
    p.close()
vista("v1.png", True, (0.25, 0.75, 0.62))
vista("v2.png", False, (0.2, -0.95, 0.25))
vista("v3.png", False, (0.3, 0.3, 0.9))

from PIL import Image, ImageDraw, ImageFont
im = Image.new("RGB", (2700, 1270), "white")
d = ImageDraw.Draw(im)
f = ImageFont.truetype("arialbd.ttf", 36)
for i, (n, t) in enumerate((("v1.png", "Dentro del cilindro Ø66 x 122"), ("v2.png", "Lado izquierdo"), ("v3.png", "Frente a los módulos"))):
    im.paste(Image.open(f"{AQUI}/{n}"), (i * 900, 70))
    d.text((i * 900 + 450, 35), t, font=f, fill="black", anchor="mm")
    os.remove(f"{AQUI}/{n}")
im.save(f"{AQUI}/ensamble.png")
todo = [b.Compound(children=[], label=g) for g in ()]
for g, l in piezas.items():
    hijos = []
    for s, col in l:
        h = b.Compound([s])
        if col:
            h.color = col
        hijos.append(h)
    todo.append(b.Compound(children=hijos, label=g))
b.export_step(b.Compound(children=todo, label="CanSat"), f"{AQUI}/ensamble.step")
