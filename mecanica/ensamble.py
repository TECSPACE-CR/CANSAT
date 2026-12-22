"""Ensambla placas, batería, tornillería y carcasa; comprueba choques, envolvente y paso de los cables USB; genera vistas.
Antes: kicad-cli pcb export step -f --subst-models --user-origin 50x50mm -o mecanica/pasos/<placa>.step pcb/<placa>/<placa>.kicad_pcb
Ejes de carcasa.py (W = eje del cilindro)."""
import itertools, math, os, sys
import build123d as b
import pyvista as pv
from PIL import Image, ImageDraw, ImageFont
import carcasa as c

RACK = "--rack" in sys.argv  # variante con rieles (rack.py)
if RACK:
    import rack
    c.PIEZAS, c.tornilleria = rack.PIEZAS, rack.tornilleria
SALIDA = "ensamble_rack" if RACK else "ensamble"

AQUI = c.AQUI

def hojas(o):
    """(sólido, color) de todo el árbol; la posición del padre no viene aplicada en las hojas."""
    def baja(x, color):
        color = x.color or color
        if x.children:
            for h in x.children:
                yield from baja(h, color)
        else:
            for q in x.solids():
                col = color or q.color
                yield (q.moved(x.parent.global_location) if x.parent else q), tuple(col)[:3] if col else (0.6, 0.6, 0.6)
    return list(baja(o, None))

lee = lambda n: hojas(b.import_step(f"{AQUI}/pasos/{n}.step"))
G = {}
for n, w in c.PISO.items():
    G[n] = [(b.Pos(-22, 22.4, w) * s, k) for s, k in lee(n)]
# Trasera: x -> W, y -> U, z -> V
plano = b.Plane(origin=(14, c.V_TRAS, c.W_TRAS), x_dir=(0, 0, 1), z_dir=(0, 1, 0)).location
G["trasera"] = [(s.moved(plano), k) for s, k in lee("trasera")]
u, v, a, l, h = c.BATERIA
G["bateria"] = [(c.caja(u - a / 2, u + a / 2, v - l / 2, v + l / 2, c.T_BASE, c.T_BASE + h), (0.75, 0.76, 0.8))]
G["tornillos"] = c.tornilleria()
if RACK:
    G["tuerca"] = [(rack.tuerca_frente(), (0.6, 0.6, 0.6))]
W2 = c.MAMP + c.T_MAMP
G["servo"] = [(c.caja(-16, 16, 0, 12, W2, W2 + 23), (0.2, 0.35, 0.75))]  # SG90 acostado, envolvente supuesta
TONO = {"base": (0.95, 0.55, 0.15), "tubo": (0.55, 0.7, 0.9), "mampara": (0.95, 0.55, 0.15), "tapa": (0.95, 0.55, 0.15), "jaula": (0.95, 0.55, 0.15), "frente": (0.85, 0.3, 0.2)}
for n, f in c.PIEZAS.items():
    G[n] = [(f(), TONO[n])]

def malla(s):
    p, t = s.tessellate(0.1)
    return pv.PolyData([[q.X, q.Y, q.Z] for q in p], [i for f in t for i in (3, *f)])
M = {g: [(malla(s), k) for s, k in l] for g, l in G.items()}

fallos = 0
print("grupo      radio   alto (W)")
for g, l in M.items():
    p = [q for m, _ in l for q in m.points]
    r = max(math.hypot(q[0], q[1]) for q in p)
    lim = c.R_EXT if g in ("tubo", "tapa", "base", "jaula") else c.R_INT
    mal = r > lim + 0.01 or min(q[2] for q in p) < -0.01 or max(q[2] for q in p) > c.ALTO + 0.01
    fallos += mal
    print(f"  {g:9s} {r:5.1f}  {min(q[2] for q in p):6.1f} a {max(q[2] for q in p):6.1f}{'  FUERA' if mal else ''}")

# Choques > 0,5 mm3. Lo que cabe en R_INT no toca el tubo, así que este solo se cruza con base, tapa y mampara.
def cruza(l1, l2):
    total, peor = 0, None
    for s1, k1 in l1:
        for s2, k2 in l2:
            if all(getattr(k1.min, e) < getattr(k2.max, e) - 0.05 and getattr(k2.min, e) < getattr(k1.max, e) - 0.05 for e in "XYZ"):
                i = s1 & s2
                sol = i.solids() if i is not None else []
                vol = sum(q.volume for q in sol)
                if vol > 0.5:
                    total += vol
                    k = b.Compound(sol).bounding_box()
                    if peor is None or vol > peor[0]:
                        peor = (vol, [round(x, 1) for x in k.min], [round(x, 1) for x in k.max])
    return total, peor
C = {g: [(s, s.bounding_box()) for s, _ in l] for g, l in G.items()}
for g1, g2 in itertools.combinations(C, 2):
    if "tubo" in (g1, g2) and not {g1, g2} <= {"tubo", "base", "jaula", "tapa", "mampara", "frente"}:
        continue
    t, peor = cruza(C[g1], C[g2])
    if t:
        fallos += 1
        print(f"CHOQUE {g1}-{g2}: {t:.1f} mm3, mayor en {peor[1]}..{peor[2]}")
# Cuerpo de un cable USB-C (12,4 x 6,6 mm, supuesto) enchufado a fondo: no debe tocar carcasa ni placas vecinas
for n, (uu, ww) in c.VENTANAS.items():
    s = c.caja(uu - 6.2, uu + 6.2, 23.6, 45, ww - 3.3, ww + 3.3)
    for g in C:
        t, peor = cruza([(s, s.bounding_box())], C[g])
        if t:
            fallos += 1
            print(f"CABLE {n} toca {g}: {t:.1f} mm3 en {peor[1]}..{peor[2]}")

# Rack: cada módulo debe poder salir por el frente con la jaula, la trasera y los demás módulos puestos
if RACK:
    for n in c.PISO:
        for dv in (4, 8, 12, 16, 20, 25, 30, 36, 42, 48):
            mov = [(q, q.bounding_box()) for q in (b.Pos(0, dv, 0) * s for s, _ in G[n])]
            for g in ("jaula", "mampara", "trasera", "bateria", "tornillos", *(x for x in c.PISO if x != n)):
                t, peor = cruza(mov, C[g])
                if t:
                    fallos += 1
                    print(f"NO DESLIZA {n} a {dv} mm: toca {g}, {t:.1f} mm3 en {peor[1]}..{peor[2]}")

if RACK:  # el marco frontal también debe salir hacia adelante, sin su tornillo
    for dv in (1, 2, 4, 8, 14):
        mov = [(q, q.bounding_box()) for q in (b.Pos(0, dv, 0) * s for s, _ in G["frente"] + G["tuerca"])]
        for g in ("jaula", "mampara"):
            t, peor = cruza(mov, C[g])
            if t:
                fallos += 1
                print(f"NO SALE frente a {dv} mm: toca {g}, {t:.1f} mm3 en {peor[1]}..{peor[2]}")

# Masa: carcasa calculada (PETG macizo); el resto son los supuestos de docs/arquitectura.md
imp = sum(s.volume for n in c.PIEZAS for s, _ in G[n]) * 1.27e-3
laton = sum(s.volume - math.pi * 1.25 ** 2 * (k.max.Z - k.min.Z) for (s, k), (_, col) in zip(C["tornillos"], G["tornillos"]) if col == (0.80, 0.65, 0.30)) * 8.5e-3
otros = dict(pcb=22, componentes=32, bateria=17, gps=15, conectores=12, servo=9, paracaidas=10, tornillos=10)
print(f"masa: carcasa {imp:.0f} g + separadores {laton:.0f} g + resto supuesto {sum(otros.values())} g = {imp + laton + sum(otros.values()):.0f} g (límite 350)")
print("FALLOS:", fallos)

def vista(nombre, direccion, grupos=None, quita=(), corte=False, explota=None, foco=60, dist=330, tam=(900, 1200), traslucido=()):
    p = pv.Plotter(off_screen=True, window_size=tam)
    p.set_background("white")
    for g, l in M.items():
        if g in quita:
            continue
        for m, k in l:
            m = m.copy()
            if corte and g in c.PIEZAS:
                m = m.clip(normal=(1, 0, 0), origin=(0, 0, 0), invert=True)
            if explota:
                m.translate((0, 0, explota.get(g, 0)), inplace=True)
            if m.n_points:
                p.add_mesh(m, color=k, opacity=0.25 if g in traslucido else 1, split_sharp_edges=True, smooth_shading=True)
    p.camera.focal_point = (0, 0, foco)
    n = math.hypot(*direccion)
    p.camera.position = tuple((0, 0, foco)[i] + dist * direccion[i] / n for i in range(3))
    p.camera.up = (0, 0, 1)
    p.screenshot(f"{AQUI}/{nombre}")
    p.close()

vista("v1.png", (0.55, 0.85, 0.3))
vista("v2.png", (0.75, 0.65, 0.3), quita=("tubo", "tapa"), dist=260, foco=38)
if RACK:  # módulos a medio sacar
    for n, dv in (("pds", 42), ("obcc", 30), ("sensores", 18)):
        for m, _ in M[n]:
            m.translate((0, dv, 0), inplace=True)
    vista("v5.png", (0.75, 0.65, 0.3), quita=("tubo", "tapa", "frente", "servo"), dist=300, foco=35)
    for n, dv in (("pds", 42), ("obcc", 30), ("sensores", 18)):
        for m, _ in M[n]:
            m.translate((0, -dv, 0), inplace=True)
vista("v3.png", (1, 0.12, 0.12), corte=True)
vista("v4.png", (0.6, 0.8, 0.25), dist=620, foco=100, explota=dict(tapa=130, tubo=85, servo=45, mampara=38, sensores=24, obcc=12, base=-30, bateria=-14, trasera=0))
if RACK:
    os.replace(f"{AQUI}/v5.png", f"{AQUI}/v4.png")
im = Image.new("RGB", (3600, 1270), "white")
d, f = ImageDraw.Draw(im), ImageFont.truetype("arialbd.ttf", 36)
for i, t in enumerate(("Cerrado (Ø66 x 122 mm)", "Sin tubo ni tapa", "Corte", "Módulos saliendo" if RACK else "Explosionada")):
    n = f"{AQUI}/v{i + 1}.png"
    im.paste(Image.open(n), (i * 900, 70))
    d.text((i * 900 + 450, 35), t, font=f, fill="black", anchor="mm")
    os.remove(n)
im.save(f"{AQUI}/{SALIDA}.png")
if "--step" in sys.argv:
    grupos = []
    for g, l in G.items():
        hijos = []
        for s, k in l:
            q = b.Compound([s])
            q.color = b.Color(*k)
            hijos.append(q)
        grupos.append(b.Compound(children=hijos, label=g))
    b.export_step(b.Compound(children=grupos, label="CanSat"), f"{AQUI}/{SALIDA}.step")
