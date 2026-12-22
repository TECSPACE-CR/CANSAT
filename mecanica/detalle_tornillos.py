"""Dibuja los tornillos M3 x 6 y tres uniones del exoesqueleto cortadas por el eje del tornillo (tornillos_M3.png)."""
import os
import build123d as b
import pyvista as pv
from PIL import Image, ImageDraw, ImageFont
import carcasa as c
import exo
import modelos

GRIS, OSCURO, NARANJA, VERDE, ACERO = (0.62, 0.65, 0.69), (0.42, 0.45, 0.50), (0.95, 0.55, 0.18), (0.20, 0.55, 0.35), (0.30, 0.31, 0.34)
P = {n: b.import_step(f"{c.AQUI}/exo/{n}.step").solids()[0] for n in ("cuerpo", "puerta", "bahia")}
P["trasera"] = c.caja(-14, 14, c.V_TRAS, c.V_TRAS + c.PCB, c.W_TRAS, c.W_TRAS + c.L_TRAS)
for u, w in c.TORN_TRAS:
    P["trasera"] -= b.Pos(u, c.V_TRAS, w) * b.Rot(90, 0, 0) * b.Cylinder(1.6, 6)
COLOR = dict(cuerpo=OSCURO, puerta=NARANJA, bahia=GRIS, trasera=VERDE)
BOTON, AVELL = exo.sitios_tornillos()
BOCAS = exo.sitios_insertos()
cerca = lambda q, l: min(l, key=lambda s: sum((x - y) ** 2 for x, y in zip(s[0], q)))

def malla(s, fino=0.02):
    p, t = s.tessellate(fino)
    return pv.PolyData([[q.X, q.Y, q.Z] for q in p], [i for f in t for i in (3, *f)])

def panel(solidos, foco, cam, dist):
    p = pv.Plotter(off_screen=True, window_size=(800, 800))
    p.set_background("white")
    for s, k in solidos:
        p.add_mesh(malla(s), color=k, split_sharp_edges=True, smooth_shading=True, ambient=0.25)
    p.enable_parallel_projection()
    p.camera.focal_point, p.camera.up = foco, (0, 0, 1)
    p.camera.position = tuple(f + 60 * q for f, q in zip(foco, cam))
    p.camera.parallel_scale = dist
    im = Image.fromarray(p.screenshot(None, return_img=True))
    p.close()
    return im

def corte(piezas, tornillo, tipo, eje, cam):
    """Quita la mitad que mira a la cámara (salvo el tornillo). eje: 0 = corta en U, 1 = corta en V."""
    o, d = tornillo
    foco = tuple(x + 2.5 * y for x, y in zip(o, d))
    lado = 1 if cam[eje] > 0 else -1
    centro = list(foco)
    centro[eje] = o[eje] - lado * 6
    lados = [16, 16, 16]
    lados[eje] = 12
    mitad = b.Pos(*centro) * b.Box(*lados)
    s = [(q, COLOR[n]) for n in piezas for q in (P[n] & mitad).solids()]
    ins = modelos.insertos([cerca(foco, BOCAS)])[0]
    s += [(q, ins[1]) for q in (ins[0] & mitad).solids()] + [(modelos.tornillos(tipo, [tornillo])[0][0], ACERO)]
    return panel(s, foco, cam, 7.5)

sueltos = [(modelos.tornillos(t, [((x, 0, z), (0, 0, -1))])[0][0], (0.55, 0.56, 0.6)) for t, x, z in (("boton", -4, 0), ("avellanado", 4, 1.65))]
paneles = [("M3 x 6: botón (7) y avellanado (5)", panel(sueltos, (0, 0, -2), (0, -0.87, 0.5), 7.5)),
           ("Puerta con bahía", corte(("puerta", "bahia"), cerca((0, 33, 55), AVELL), "avellanado", 0, (-1, 0, 0))),
           ("Bahía con cuerpo", corte(("bahia", "cuerpo"), BOTON[1], "boton", 1, (0, 1, 0))),
           ("Trasera con cuerpo", corte(("trasera", "cuerpo"), BOTON[3], "boton", 0, (1, 0, 0)))]
im = Image.new("RGB", (1600, 1740), "white")
d, f = ImageDraw.Draw(im), ImageFont.truetype("arialbd.ttf", 34)
for i, (t, q) in enumerate(paneles):
    x, y = i % 2 * 800, i // 2 * 870
    im.paste(q, (x, y + 70))
    d.text((x + 400, y + 35), t, font=f, fill="black", anchor="mm")
im.save(f"{c.AQUI}/tornillos_M3.png")
