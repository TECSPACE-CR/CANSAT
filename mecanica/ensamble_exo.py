"""Ensambla el exoesqueleto (exo.py) con las placas y comprueba envolvente, choques, cables USB, extracción y masa.
Antes: python mecanica/exo.py, y las placas exportadas en mecanica/pasos (ver ensamble.py). Con --step exporta el conjunto."""
import itertools, math, os, subprocess, sys
import build123d as b
import pyvista as pv
from PIL import Image, ImageDraw, ImageFont
import carcasa as c
import exo
import modelos

AQUI = c.AQUI
# Las pruebas van en procesos aparte: --prueba choques | accesos | puerta | pds | obcc | sensores
PRUEBA = sys.argv[sys.argv.index("--prueba") + 1] if "--prueba" in sys.argv else None
NARANJA, GRIS = (0.95, 0.5, 0.12), (0.30, 0.32, 0.35)

def hojas(o):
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
G = {n: [(b.Pos(-22, 22.4, w) * s, k) for s, k in lee(n)] for n, w in c.PISO.items()}
plano = b.Plane(origin=(14, c.V_TRAS, c.W_TRAS), x_dir=(0, 0, 1), z_dir=(0, 1, 0)).location
G["trasera"] = [(s.moved(plano), k) for s, k in lee("trasera")]
G["bateria"] = modelos.bateria(exo.BATERIA, exo.CONECTOR)
if PRUEBA in (None, "choques", "accesos"):
    G["servo"] = modelos.servo(exo.W_PISO)
G["fijos"] = exo.tornilleria()
G["cabezas"] = exo.tornillos_puerta()
for n, col in (("cuerpo", GRIS), ("puerta", NARANJA), ("bahia", GRIS)):
    G[n] = [(q, col) for q in b.import_step(f"{AQUI}/exo/{n}.step").solids()]
G["tapa"] = [(c.tapa(), NARANJA)]
assert all(len(G[n]) == 1 for n in ("cuerpo", "puerta", "bahia")), "pieza impresa rota"
EXO = ("cuerpo", "puerta", "bahia", "tapa")

def malla(s, fino=0.1):
    p, t = s.tessellate(fino)
    return pv.PolyData([[q.X, q.Y, q.Z] for q in p], [i for f in t for i in (3, *f)])
M = {} if PRUEBA else {g: [(malla(s), k) for s, k in l] for g, l in G.items()}
fallos = 0
def falla(texto):
    global fallos
    fallos += 1
    print("FALLA", texto)

# (sólido, caja, malla) por grupo; `lejos` descarta por geometría lo que no puede tocar cada pieza impresa
C = {g: [(s, s.bounding_box(), None) for s, _ in G[g]] for g in G}
def lejos(g, k, dv=0):
    if g == "puerta":
        return max(math.hypot(x, y + dv) for x in (k.min.X, k.max.X) for y in (k.min.Y, k.max.Y)) < 26.5
    if g == "bahia":
        return k.max.Z < c.MAMP
    if g == "cuerpo":
        return k.min.Z > 13.1 and k.min.Y + dv > -21.8 and max(abs(k.min.X), abs(k.max.X)) < 20.7 and k.max.Z < c.MAMP
    return False

def cruza(l1, g2, dv=0):
    total, peor = 0, None
    for s1, k1, _ in l1:
        if lejos(g2, k1, dv):
            continue
        q = None
        for s2, k2, _ in C[g2]:
            if k1.min.X < k2.max.X - .05 and k2.min.X < k1.max.X - .05 and k1.min.Z < k2.max.Z - .05 and k2.min.Z < k1.max.Z - .05 \
                    and k1.min.Y + dv < k2.max.Y - .05 and k2.min.Y < k1.max.Y + dv - .05:
                q = q or (b.Pos(0, dv, 0) * s1 if dv else s1)
                i = q & s2
                sol = i.solids() if i is not None else []
                vol = sum(x.volume for x in sol)
                if vol > 0.5:
                    total += vol
                    k = b.Compound(sol).bounding_box()
                    if peor is None or vol > peor[0]:
                        peor = (vol, [round(x, 1) for x in k.min], [round(x, 1) for x in k.max])
    return total, peor

def prueba(texto, l1, g2, dv=0):
    t, peor = cruza(l1, g2, dv)
    if t:
        falla(f"{texto} toca {g2}: {t:.1f} mm3, mayor en {peor[1]}..{peor[2]}")

if PRUEBA == "puerta":
    for dv in (1, 3, 6, 10, 18, 30):              # la puerta sale de frente, sin sus cinco tornillos
        for g in ("cuerpo", "bahia", "pds", "obcc", "sensores", "fijos"):
            for s, k, m in C[g]:                  # equivale a mover el grupo al revés contra la puerta
                if k.max.Y - dv > -6:
                    prueba(f"puerta a {dv} mm, {g}", [(s, k, m)], "puerta", -dv)
elif PRUEBA == "choques":
    for g1, g2 in itertools.combinations(C, 2):
        if (g1, g2) != ("fijos", "cabezas"):      # la rosca va dentro del inserto
            prueba(g1, C[g1], g2)
elif PRUEBA == "accesos":
    for n, (uu, ww) in c.VENTANAS.items():        # cuerpo de cable 12,4 x 6,6 mm, supuesto
        s = c.caja(uu - 6.2, uu + 6.2, 23.6, 45, ww - 3.3, ww + 3.3)
        for g in C:
            prueba(f"cable {n}", [(s, s.bounding_box(), None)], g)
    for k in range(9):                            # puntas de multímetro (Ø2,4) hasta cada punto de prueba de la trasera
        x, y = (42.4, 7 + 3.5 * k) if k < 5 else (46.6, 8.75 + 3.5 * (k - 5))
        s = b.Pos(14 - y, -33.3, c.W_TRAS + x) * b.Rot(90, 0, 0) * b.Cylinder(1.2, 14)
        for g in ("cuerpo", "bahia"):
            prueba(f"punta en TP{k + 1}", [(s, s.bounding_box(), None)], g)
    s = c.caja(23.2, 40, 6.4, 11.4, c.PISO["pds"] + 1.2, c.PISO["pds"] + 4)   # punta para mover el interruptor
    for g in ("cuerpo", "puerta"):
        prueba("acceso al interruptor", [(s, s.bounding_box(), None)], g)
elif PRUEBA:
    for n in (PRUEBA,):                              # cada módulo sale con todo lo demás montado, menos la puerta
        for dv in (3, 8, 13, 18, 24, 30, 38, 46):
            for g in ("cuerpo", "bahia", "trasera", "bateria", "fijos", *(x for x in c.PISO if x != n)):
                prueba(f"{n} a {dv} mm", C[n], g, dv)
if PRUEBA:
    print("FALLOS", PRUEBA, fallos)
    sys.exit()
hijos = [subprocess.Popen([sys.executable, __file__, "--prueba", x], stdout=subprocess.PIPE, text=True, encoding="utf-8",
                          env={**os.environ, "PYTHONIOENCODING": "utf-8"}) for x in ("choques", "accesos", "puerta", *c.PISO)]
for g, l in M.items():
    p = [q for m, _ in l for q in m.points]
    r = max(math.hypot(q[0], q[1]) for q in p)
    print(f"  {g:9s} radio {r:5.1f}  alto {min(q[2] for q in p):6.1f} a {max(q[2] for q in p):6.1f}")
    if r > 33.02 or min(q[2] for q in p) < -0.02 or max(q[2] for q in p) > c.ALTO + 0.02:
        falla(f"{g} fuera de la envolvente")

vol = {n: sum(s.volume for s, _ in G[n]) for n in EXO}
imp, otros = sum(vol.values()) * 1.27e-3, dict(pcb=22, componentes=32, bateria=17, gps=15, conectores=12, servo=9, paracaidas=10, tornillos_e_insertos=12)
print("piezas (PETG macizo):", ", ".join(f"{n} {x * 1.27e-3:.0f} g" for n, x in vol.items()))
print(f"masa: impreso {imp:.0f} g + resto supuesto {sum(otros.values())} g = {imp + sum(otros.values()):.0f} g (límite 350)")

# En las vistas y el STEP van el inserto y la rosca reales; en los choques, su agujero (el moleteado se clava en el plástico a propósito)
FIJOS, PUERTA = exo.sitios_tornillos()
G["fijos"], G["cabezas"] = modelos.tornillos(FIJOS), modelos.tornillos(PUERTA)
G["insertos"] = modelos.insertos(exo.sitios_insertos())
for g in ("fijos", "cabezas", "insertos"):
    M[g] = [(malla(s, 0.03), k) for s, k in G[g]]

def vista(nombre, direccion, quita=(), mueve=None, corte=False, foco=60, dist=330):
    p = pv.Plotter(off_screen=True, window_size=(900, 1200))
    p.set_background("white")
    for g, l in M.items():
        if g in quita:
            continue
        for m, k in l:
            m = m.copy()
            if corte and g in EXO:
                m = m.clip(normal=(1, 0, 0), origin=(0, 0, 0), invert=True)
            m.translate((mueve or {}).get(g, (0, 0, 0)), inplace=True)
            if m.n_points:
                p.add_mesh(m, color=k, split_sharp_edges=True, smooth_shading=True)
    n = math.hypot(*direccion)
    p.camera.focal_point = (0, 0, foco)
    p.camera.position = tuple((0, 0, foco)[i] + dist * direccion[i] / n for i in range(3))
    p.camera.up = (0, 0, 1)
    p.screenshot(f"{AQUI}/{nombre}")
    p.close()

vista("e1.png", (0.35, 0.9, 0.22))
vista("e2.png", (-0.3, -0.95, 0.12))
vista("e3.png", (1, 0.42, 0.12))
vista("e4.png", (0.55, 0.85, 0.35), quita=("puerta", "cabezas", "tapa", "bahia", "servo"), foco=36, dist=235,
      mueve=dict(pds=(0, 34, 0), obcc=(0, 22, 0), sensores=(0, 10, 0)))
vista("e5.png", (0.6, 0.8, 0.28), foco=88, dist=560, mueve=dict(tapa=(0, 0, 75), bahia=(0, 0, 45), servo=(0, 0, 45), puerta=(0, 62, 0), cabezas=(0, 80, 0)))
vista("e6.png", (0.12, 0.8, 0.62), quita=("puerta", "cabezas", "tapa", "bahia", "servo", "pds", "obcc", "sensores"), foco=30, dist=215)
im = Image.new("RGB", (2700, 2540), "white")
d, f = ImageDraw.Draw(im), ImageFont.truetype("arialbd.ttf", 36)
for i, t in enumerate(("Tapa frontal y USB", "Ranura de puntos de prueba", "Interruptor", "Módulos saliendo", "Despiece", "Rieles y batería en la trasera")):
    x, y, n = i % 3 * 900, i // 3 * 1270, f"{AQUI}/e{i + 1}.png"
    im.paste(Image.open(n), (x, y + 70))
    d.text((x + 450, y + 35), t, font=f, fill="black", anchor="mm")
    os.remove(n)
im.save(f"{AQUI}/ensamble_exo.png")
if "--step" in sys.argv:
    def grupo(g):
        hijos = []
        for s, k in G[g]:
            q = b.Compound([s])
            q.color = b.Color(*k)
            hijos.append(q)
        return b.Compound(children=hijos, label=g)
    b.export_step(b.Compound(children=[grupo(g) for g in G], label="CanSat"), f"{AQUI}/ensamble_exo.step")

for q in hijos:
    salida = q.communicate()[0]
    print(salida.strip())
    if q.returncode or not salida.strip().endswith(" 0"):
        fallos += 1
print("FALLOS:", fallos)
