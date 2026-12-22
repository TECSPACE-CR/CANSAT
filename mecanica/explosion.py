"""Vista explosionada de todo el CanSat, con la compuerta giratoria (concepto) en lugar de la tapa de exo.py.
Las piezas son las de exo.py, compuerta.py y pcb; solo cambia su separación. Dibuja explosion.png."""
import math
import sys
sys.argv[1:] = ["piezas"]
import build123d as b
import pyvista as pv
from PIL import Image, ImageDraw, ImageFont
import carcasa as c
import exo
import modelos
import compuerta as k
from ensamble_hojas import hojas

GRIS, NAR = (0.36, 0.39, 0.43), (0.95, 0.5, 0.12)
lee = lambda n: hojas(b.import_step(f"{c.AQUI}/pasos/{n}.step"))
stl = lambda n, col: [(s, col) for s in b.import_step(f"{c.AQUI}/exo/{n}.step").solids()]
placa = {n: [(b.Pos(-22, 22.4, w) * s, q) for s, q in lee(n)] for n, w in c.PISO.items()}
trasera = [(s.moved(k.plano), q) for s, q in lee("trasera")]
fijos, frente = exo.sitios_tornillos()
ins = modelos.insertos(exo.sitios_insertos())
na, nf = len(exo.TORN_BAHIA), len(fijos)                   # orden: bahía, trasera, tapa arriba, tapa abajo
narr = len(exo.TORN_ARRIBA)
gira = lambda g, l: [(b.Rot(0, 0, g) * s, q) for s, q in l]
def radial(l, d):                                          # aleja cada pieza del eje
    r = []
    for s, q in l:
        p = s.bounding_box().center()
        n = math.hypot(p.X, p.Y)
        r.append((b.Pos(p.X / n * d, p.Y / n * d, 0) * s, q))
    return r
G = k.G
# (texto, piezas, desplazamiento, lado de la etiqueta)
P = [("Cuna fija: cámara del paracaídas, con argolla y nervio", G["cuna"] + G["insertos de la cuna"], (0, 0, 244), "i"),
     ("Tornillo M2 × 4: fija la palanca al eje del servo", G["M2 del eje"], (0, 0, 204), "i"),
     ("Palanca de fábrica del servo", G["palanca"], (0, 0, 193), "d"),
     ("Puerta giratoria", G["puerta"], (0, 0, 178), "i"),
     ("Cubierta del servo, con cojinete", G["cubierta"] + G["insertos radiales"], (0, 0, 160), "i"),
     ("3 tornillos M3 × 6: cuna a cubierta", G["M3 de la cuna"], (0, 0, 127), "d"),
     ("Servo SG90", G["servo"], (0, 0, 127), "i"),
     ("2 tornillos M2 × 8: servo a cubierta", G["M2 de las orejas"], (0, 0, 98), "d"),
     ("3 tornillos M3 × 6: bahía a cuerpo", modelos.tornillos(fijos[:na]), (0, 0, 86), "i"),
     ("Bahía del servo", G["bahia"] + ins[nf:nf + narr], (0, 0, 52), "i"),
     ("3 tornillos M3 × 6: bahía a cubierta", radial(G["M3 radiales"], 16), (0, 0, 52), "d"),
     ("Cuerpo con rieles y ranura de puntos de prueba", stl("cuerpo", GRIS) + ins[:nf] + ins[nf + narr:], (0, 0, 0), "i"),
     ("Backplane", trasera, (0, 62, 0), "s"),
     ("4 tornillos M3 × 6: backplane a cuerpo", modelos.tornillos(fijos[na:]), (0, 80, 0), "b"),
     ("Módulo de sensores y GPS", placa["sensores"], (0, 128, 34), "m"),
     ("Módulo OBCC: XIAO y LoRa", placa["obcc"], (0, 128, 12), "m"),
     ("Módulo PDS: potencia", placa["pds"], (0, 128, -10), "m"),
     ("Batería LiPo 802540", modelos.bateria(exo.BATERIA, exo.CONECTOR), (0, 128, -34), "m"),
     ("Tapa frontal", stl("puerta", NAR), (0, 262, 0), "s"),
     (f"{len(frente)} tornillos M3 × 6: tapa a cuerpo y bahía", radial(modelos.tornillos(frente), 14), (0, 270, 0), "b")]
P = [(t, gira(120, l) if t.startswith(("Puerta g", "Palanca", "Tornillo M2")) else l, m, lado) for t, l, m, lado in P]

def malla(s):
    p, t = s.tessellate(0.1)
    return pv.PolyData([[q.X, q.Y, q.Z] for q in p], [i for f in t for i in (3, *f)])

AN, AL, ESC = 3400, 2900, 224.0                            # px y media altura visible en mm
foco, cam = (0, 118, 163), (0.86, 0.50, 0.34)
n = math.sqrt(sum(x * x for x in cam))
d = [x / n for x in cam]
h = math.hypot(d[0], d[1])
der, arr = (-d[1] / h, d[0] / h, 0), (-d[2] * d[0] / h, -d[2] * d[1] / h, h)
def px(p):
    q = [a - f for a, f in zip(p, foco)]
    e = AL / 2 / ESC
    return AN / 2 + e * sum(a * v for a, v in zip(q, der)), AL / 2 - e * sum(a * v for a, v in zip(q, arr))

v = pv.Plotter(off_screen=True, window_size=(AN, AL))
v.set_background("white")
cajas, centros = [], []
for t, l, m, _ in P:
    pts = []
    centros.append([px([a + x for a, x in zip(tuple(s.bounding_box().center()), m)]) for s, _ in l])
    for s, col in l:
        q = malla(s)
        q.translate(m, inplace=True)
        v.add_mesh(q, color=col, split_sharp_edges=True, smooth_shading=True, ambient=0.25)
        pts += [px(x) for x in q.points[::max(1, len(q.points) // 60)]]
    cajas.append((min(x for x, _ in pts), min(y for _, y in pts), max(x for x, _ in pts), max(y for _, y in pts)))
for a, z in (((0, 0, 60), (0, 0, 366)), ((0, -20, 40), (0, 300, 40))):      # ejes de montaje
    v.add_mesh(pv.Line(a, z), color=(0.6, 0.6, 0.6), line_width=2)
v.enable_parallel_projection()
v.camera.focal_point, v.camera.up = foco, (0, 0, 1)
v.camera.position = tuple(f + 600 * x for f, x in zip(foco, d))
v.camera.parallel_scale = ESC
v.camera.clipping_range = (50, 1300)
im = Image.fromarray(v.screenshot(None, return_img=True))
v.close()

dd = ImageDraw.Draw(im)
f, ft = ImageFont.truetype("arial.ttf", 34), ImageFont.truetype("arialbd.ttf", 54)
dd.text((AN - 60, 50), "CanSat: vista explosionada", font=ft, fill="black", anchor="ra")
def parte(t, ancho=24):
    r = [""]
    for w in t.split():
        if len(r[-1]) + len(w) > ancho:
            r.append("")
        r[-1] = (r[-1] + " " + w).strip()
    return "\n".join(r)
xd = max(q[2] for q, _ in zip(cajas, P[:11])) + 90
tinta = dict(fill=(90, 90, 90), width=3)
def etiqueta(t, x, y, ancla, alinea, desde, q, cs):
    """Los tornillos se señalan en el más cercano a la etiqueta; las piezas, en su borde."""
    dd.multiline_text((x, y), parte(t), font=f, fill="black", anchor=ancla, align=alinea, spacing=6)
    if "ornillo" in t:
        fin = min(cs, key=lambda c_: math.dist(c_, desde))
    elif ancla in ("rm", "lm"):
        fin = (q[0] - 4 if ancla == "rm" else q[2] + 4, (q[1] + q[3]) / 2)
    else:
        fin = ((q[0] + q[2]) / 2, q[1] + 60 if "Tapa" in t else q[1] - 4)
    dd.line([desde, fin], **tinta)
for g in "idmsb":
    ult = -1e9
    fila = [(q, cs, t) for (t, _, _, l), q, cs in zip(P, cajas, centros) if l == g]
    for q, cs, t in sorted(fila, key=lambda x: x[0][1] + x[0][3]):
        if g == "m" and "Módulo" in t:                       # la altura de la placa, sin contar la antena
            q = (q[0], q[3] - 136, q[2], q[3])
        y = max((q[1] + q[3]) / 2, ult + 21 * (parte(t).count("\n") + 1))
        if g in "idm":
            ult = y + 21 * (parte(t).count("\n") + 1) + 14
            x = {"i": 470, "d": xd, "m": q[2] + 70}[g]
            etiqueta(t, x, y, "rm" if g == "i" else "lm", "right" if g == "i" else "left", (x + 14, y) if g == "i" else (x - 14, y), q, cs)
        else:
            x, y = (q[0] + q[2]) / 2, q[1] - 90 if g == "s" else q[3] + 90
            etiqueta(t, x, y, "md" if g == "s" else "ma", "center", (x, y + 12) if g == "s" else (x, y - 12), q, cs)
im.save(f"{c.AQUI}/explosion.png")
print("piezas:", len(P))
