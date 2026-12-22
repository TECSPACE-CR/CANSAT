"""CONCEPTO (sin integrar en exo.py): compuerta giratoria de dos medios cilindros para el paracaídas.
La cuna fija (210°) guarda el paracaídas; la puerta (160°) gira por fuera, movida por un servo de pie en el eje, y se
esconde detrás de la cuna. Gira por fuera para no arrastrar la tela. Dibuja compuerta.png y comprueba choques."""
import math
import build123d as b
import pyvista as pv
from PIL import Image, ImageDraw, ImageFont
import carcasa as c
import exo
import modelos
from ensamble_hojas import hojas

GIRO = 155.0                                 # giro del servo entre cerrado y abierto
P0, P1 = 10, 170                             # la puerta cerrada (90 = frente)
C0, C1 = 165, 375                            # la cuna fija; la boca es lo que falta: 15 a 165
A_BRAZO, M_BRAZO = 20, 8                     # brazo que une el servo con la puerta, y su medio ancho en grados
R_CUNA, R_CAM = 30.4, 28.8                   # exterior e interior de la cuna
R_PTA = 30.9                                 # interior de la puerta (0,5 mm de juego)
W_SERVO = 54.0                               # base del servo, sobre el piso de la bahía
W_TECHO = 119.0                              # cara superior del techo fijo; encima va la cabeza M3, que hace de pivote
ANG_CUB, R_CUB = (95, 212, 328), 25.8

def pieza_servo():
    r = []
    for nombre, s in modelos._solidos("servo_SG90.step"):
        if not any(x in nombre for x in ("Pro.2_", "Pro.3_", "Pro.4_", "Pro.5_")):
            r.append((s, modelos.AZUL if s.volume > 200 else modelos.BLANCO))
    y0 = min(s.bounding_box().min.Y for s, _ in r)
    y1 = max(s.bounding_box().max.Y for s, _ in r)
    t = b.Pos(0, 0, W_SERVO - y0) * b.Plane(origin=(0, 0, 0), x_dir=(0, 1, 0), z_dir=(1, 0, 0)).location
    # local x -> V, local y -> W; el eje del servo está en x = 1,55 y z = 27,8
    return [(b.Pos(-27.8, -1.55, 0) * t * s, k) for s, k in r], W_SERVO + y1 - y0

SERVO, W_EJE = pieza_servo()
TROZOS = [s & c.caja(-9, 9, 18.5, 19.5, 0, 200) for s, _ in SERVO]
OREJA = max(q.bounding_box().max.Z for t in TROZOS if t is not None for q in t.solids())      # cara superior de las orejas
W_BR = W_EJE - 2.8                           # cara inferior del brazo
W_CUB = W_BR - 5.6                           # cubierta, con sitio encima para las cabezas M3
W_PISO = W_BR + 3.4                          # piso de la cámara
W_BORDE = W_BR - 0.4                         # aquí termina la pared de la bahía

def en(a, r):
    return r * math.cos(math.radians(a)), r * math.sin(math.radians(a))

def cuna():
    alto = c.cil(R_CUNA, W_PISO, W_TECHO) - c.cil(R_CAM, W_PISO + 1.8, W_TECHO - 2.4)
    p = alto & (exo.arco(C0, C1, W_PISO, W_TECHO) + c.cil(R_CUNA, W_PISO, W_PISO + 1.8))
    p += c.cil(12, W_TECHO - 2.4, W_TECHO) + c.cil(4.2, W_TECHO - 6.6, W_TECHO)      # cubo del pivote
    p -= c.cil(2.0, W_TECHO - 7, W_TECHO + 1)                                        # inserto M3
    p -= c.cil(1.6, W_TECHO - 3, W_TECHO + 1, 0, 8.6)                                # amarre del cordón, casi en el eje
    libre0, libre1 = A_BRAZO + GIRO + M_BRAZO + 5, 360 + A_BRAZO - M_BRAZO - 5       # donde nunca pasa el brazo
    p += exo.tubo(R_CUNA, R_CAM, W_CUB, W_PISO + 0.5) & exo.arco(libre0, libre1, W_CUB, W_PISO + 1)
    d = c.cil(c.R_INT - 0.3, W_CUB, W_CUB + 2)
    d -= c.caja(-6.7, 6.7, -6.6, 17.2, W_CUB - 1, W_CUB + 3)                         # paso del servo
    for v0, v1 in ((-11.8, -7.0), (17.0, 21.6)):                                     # colgantes: el servo se atornilla por sus orejas
        d += c.caja(-5, 5, v0, v1, OREJA, W_CUB + 0.5) - c.cil(0.8, OREJA - 1, W_CUB, 0, (v0 + v1) / 2)
    for a in ANG_CUB:
        d -= c.cil(1.7, W_CUB - 1, W_CUB + 3, *en(a, R_CUB))
    return p + d

def puerta():
    p = (exo.tubo(c.R_EXT, R_PTA, W_BR, W_TECHO + 2.4) + c.cil(R_PTA + 0.5, W_TECHO + 0.4, W_TECHO + 2.4)) & exo.arco(P0, P1, W_BR, 125)
    p += c.cil(5.6, W_TECHO + 0.4, W_TECHO + 2.4)
    p -= c.cil(3.0, W_TECHO, W_TECHO + 3)                                            # gira sobre la cabeza del tornillo
    brazo = c.caja(0, 31.6, -3.4, 3.4, W_BR, W_BR + 2.8) + c.cil(5.2, W_BR, W_BR + 2.8)
    return p + exo.giro(A_BRAZO, brazo) - c.cil(2.5, W_BR - 1, W_BR + 3)

def tacos():
    r = []
    for a in ANG_CUB:
        x, y = en(a, R_CUB)
        t = c.cil(3.9, W_CUB - 7, W_CUB, x, y) + exo.giro(a, c.caja(R_CUB, 32, -3.9, 3.9, W_CUB - 7, W_CUB))
        r.append((t & c.cil(c.R_INT + 0.4, 0, 200)) - c.cil(2.0, W_CUB - 4.6, W_CUB + 1, x, y))
    return r

NAR, GRIS, VERDE, MOR = (0.95, 0.5, 0.12), (0.36, 0.39, 0.43), (0.25, 0.62, 0.35), (0.55, 0.35, 0.75)
plano = b.Plane(origin=(14, c.V_TRAS, c.W_TRAS), x_dir=(0, 0, 1), z_dir=(0, 1, 0)).location
TRAS = [(s.moved(plano), k) for s, k in hojas(b.import_step(f"{c.AQUI}/pasos/trasera.step"))]
TRAS = [(s, k) for s, k in TRAS if s.bounding_box().max.Z > 52]
BAHIA = b.import_step(f"{c.AQUI}/exo/bahia.step").solids()[0] & c.cil(40, 0, W_BORDE)
abre = lambda g, s: b.Rot(0, 0, g) * s
PTA, TELA = puerta(), b.Pos(0, 0, (W_PISO + 1.8 + W_TECHO - 7) / 2) * b.fillet(b.Cylinder(26.8, W_TECHO - W_PISO - 10).edges(), 6)
G = {"servo": SERVO, "cuna": [(cuna(), VERDE)], "puerta": [(PTA, NAR)], "bahia": [(s, GRIS) for s in BAHIA.solids()], "trasera": TRAS,
     "tacos": [(t, GRIS) for t in tacos()],
     "tornillos": modelos.tornillos([((*en(a, R_CUB), W_CUB + 2), (0, 0, -1)) for a in ANG_CUB] + [((0, 0, W_TECHO), (0, 0, -1))]),
     "enchufe JST": [(c.caja(3.6, 11.4, c.V_TRAS + 1.6, -13.6, 57.0, 62.0), GRIS)],
     "tornillos bahia": exo.envolventes(exo.sitios_tornillos()[0][:3]), "tela": [(TELA, MOR)]}

def choque(l1, l2):
    peor = 0, None
    for s1, _ in l1:
        k1 = s1.bounding_box()
        for s2, _ in l2:
            k2 = s2.bounding_box()
            if all(getattr(k1.min, e) < getattr(k2.max, e) - .05 and getattr(k2.min, e) < getattr(k1.max, e) - .05 for e in "XYZ"):
                i = s1 & s2
                q = i.solids() if i is not None else []
                v = sum(x.volume for x in q)
                if v > max(0.3, peor[0]):
                    k = b.Compound(q).bounding_box()
                    peor = v, [[round(x, 1) for x in k.min], [round(x, 1) for x in k.max]]
    return peor

fallos = 0
def prueba(texto, l1, l2):
    global fallos
    v, donde = choque(l1, l2)
    if v:
        fallos += 1
        print(f"FALLA {texto}: {v:.1f} mm3 en {donde}")

for n in ("cuna", "puerta", "bahia"):
    if len(G[n]) != 1 or len(G[n][0][0].solids()) != 1 or not G[n][0][0].is_valid:
        fallos += 1
        print(f"FALLA {n}: pieza partida o inválida")
nombres = list(G)
unidos = ({"tacos", "bahia"}, {"tacos", "tornillos"}, {"enchufe JST", "trasera"}, {"cuna", "tornillos"})   # el inserto recibe la rosca
for i, g1 in enumerate(nombres):
    for g2 in nombres[i + 1:]:
        if {g1, g2} not in unidos:
            prueba(f"{g1} toca {g2}", G[g1], G[g2])
for g in range(0, int(GIRO) + 1, 31):        # recorrido completo; el eje del servo queda dentro del cubo del brazo
    for n in ("cuna", "bahia", "servo", "tornillos", "tacos", "tela"):
        prueba(f"puerta a {g}° toca {n}", [(abre(g, PTA), NAR)], G[n])
for d in (10, 30, 60):                       # abierta, el paquete sale recto hacia el frente
    for n, l in (("cuna", G["cuna"]), ("puerta", [(abre(GIRO, PTA), NAR)])):
        prueba(f"el paracaídas sale {d} mm y toca {n}", [(b.Pos(0, d, 0) * TELA, MOR)], l)
print("FALLOS:", fallos)

h = W_TECHO - 2.4 - W_PISO - 1.8
print(f"alturas: eje del servo {W_EJE:.1f}, piso de la cámara {W_PISO + 1.8:.1f}, total {W_TECHO + 3:.1f}")
print(f"cámara {h:.1f} mm de alto, {math.pi * R_CAM**2 * h / 1000:.0f} cm3; boca de {C0 + 360 - C1}°, {2 * R_CAM * math.sin(math.radians((C0 + 360 - C1) / 2)):.1f} mm de ancho")
print(f"piezas: cuna {cuna().volume * 1.27e-3:.0f} g, puerta {PTA.volume * 1.27e-3:.0f} g")
print(f"giro {GIRO:.0f}°: {GIRO / 600:.2f} s sin carga; la tela empujando la puerta con 4 N pide {0.3 * 4 * 0.031 / 0.0981:.2f} kg·cm (roce 0,3)")

def malla(s, fino=0.08):
    p, t = s.tessellate(fino)
    return pv.PolyData([[q.X, q.Y, q.Z] for q in p], [i for f in t for i in (3, *f)])

def panel(lista, foco, cam, escala, corta=()):
    p = pv.Plotter(off_screen=True, window_size=(900, 1100))
    p.set_background("white")
    for n, s, col in lista:
        if n in corta:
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
fijo = una("bahia", "cuna", "tornillos")
pta = lambda g: [("puerta", abre(g, PTA), NAR)]
cam, foco = (0.45, 0.85, 0.5), (0, 0, 88)
P = [("Cerrada", panel(fijo + pta(0) + una("tela"), foco, cam, 46)), ("A medio giro", panel(fijo + pta(80) + una("tela"), foco, cam, 46)),
     ("Abierta: el paracaídas sale", panel(fijo + pta(GIRO) + [("tela", b.Pos(0, 34, 6) * TELA, MOR)], foco, cam, 46)),
     ("Corte: servo de pie en el eje", panel(una("bahia", "tacos", "cuna", "servo", "trasera", "tornillos", "tela") + pta(0), foco, (1, 0, 0), 46,
                                              ("bahia", "tacos", "cuna", "puerta", "tela")))]
im = Image.new("RGB", (3600, 1180), "white")
dd, ff = ImageDraw.Draw(im), ImageFont.truetype("arialbd.ttf", 38)
for i, (t, q) in enumerate(P):
    im.paste(q, (i * 900, 80))
    dd.text((i * 900 + 450, 40), t, font=ff, fill="black", anchor="mm")
im.save(f"{c.AQUI}/compuerta.png")
