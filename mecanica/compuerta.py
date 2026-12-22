"""CONCEPTO (sin integrar en exo.py): compuerta giratoria de dos medios cilindros para el paracaídas.
La cuna fija guarda el paracaídas; la puerta gira por fuera, movida por un servo de pie en el eje, y se esconde detrás.

Eje de rotación: abajo, un cojinete impreso de 21 mm entre la cubierta y el cubo de la puerta; arriba, un perno impreso de
10 mm sobre el techo fijo. El servo solo pone el par, con su palanca de fábrica encajada en el brazo. Ningún tornillo entra
en la cámara. Dibuja compuerta.png y comprueba choques, montaje y retención.

Uso: compuerta.py            lo hace todo, repartido en procesos paralelos"""
import math
import subprocess
import sys
import build123d as b
import pyvista as pv
from PIL import Image, ImageDraw, ImageFont
import carcasa as c
import exo
import modelos
from ensamble_hojas import hojas

PARTES = 3                                   # las comprobaciones se reparten en tres procesos y el dibujo va en otro
if len(sys.argv) == 1:
    pr = [subprocess.Popen([sys.executable, __file__, x], stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, encoding="utf-8")
          for x in [*map(str, range(PARTES)), "dibujo"]]
    sal = [q.communicate()[0] for q in pr]
    print("".join(sal), end="")
    hechas = sum(int(l.split()[1]) for t in sal for l in t.splitlines() if l.startswith("PRUEBAS "))
    mal = sum("FALLA" in l or l.endswith(": NO") for t in sal for l in t.splitlines()) + sum(q.returncode != 0 for q in pr)
    print(f"comprobaciones: {hechas}\nFALLOS: {mal}")
    sys.exit(mal > 0)
PARTE = sys.argv[1]
turno = 0
def me_toca():
    global turno
    turno += 1
    return PARTE.isdigit() and turno % PARTES == int(PARTE)

GIRO = 178.0                                 # giro del servo entre cerrado y abierto
P0, P1 = 0, 180                              # la puerta cerrada (90 = frente)
C0, C1 = 178, 362                            # la cuna fija; la boca es lo que falta: 2 a 178 (traslape de 2° por lado, 1,1 mm)
A_BRAZO, M_BRAZO = 10, 10                    # brazo que une el servo con la puerta, y su medio ancho en grados
R_CUNA, R_CAM, R_PTA = 30.4, 28.8, 30.9      # exterior e interior de la cuna, interior de la puerta
G_MONTA = 60                                 # ángulo en que la cuna entra de lado; en cualquier otro el perno la traba
Y0 = 54.0 - 6.17                             # del eje Y del modelo del servo a W: su base queda en W 54
W_CUB = 76.9                                 # cubierta de 2 mm, justo sobre el cuerpo del servo
W_SUB = W_CUB + 2
W_BR, W_BRT = 82.2, 85.9                     # brazo
W_PLT = Y0 + 36.3                            # cara inferior de la lámina de la palanca
W_PISO = 86.5                                # piso de la cámara
W_BORDE = W_BR - 0.4                         # aquí termina la pared de la bahía
W_TECHO = 119.6                              # cara superior del techo fijo
R_COJ, JUEGO = 10.6, 0.25                    # cojinete de abajo: radio del cubo y juego radial
R_PER = 5.0                                  # perno de arriba
ANG_CUB, W_RAD = (90, 210, 330), 72.3        # M3 radiales, desde afuera, que fijan la cubierta a la bahía
ANG_CUNA, R_TC = (235, 270, 305), 25.4       # M3 desde abajo de la cubierta que fijan la cuna
T_PISO = 1.8                                 # grueso del piso de la cámara
V_ARG, W_ARG = -10.0, 86.5 + T_PISO + 4.6    # argolla del cordón, sobre el M3 trasero de la cuna: centro del agujero
R_DIS, R_ANI = 8.2, 7.5                     # disco central del techo fijo, de canto redondo; anillo de la puerta, más chico para no tocar el cordón
V_OREJA, W_OREJA = (-8.78, 19.02), (Y0 + 21.97, Y0 + 24.47)

def en(a, r):
    return r * math.cos(math.radians(a)), r * math.sin(math.radians(a))

ROSA = modelos._solidos("servo_SG90.step")
EN_SITIO = b.Plane(origin=(-27.8, -1.55, Y0), x_dir=(0, 1, 0), z_dir=(1, 0, 0)).location     # x -> V, y -> W, z -> U
def del_modelo(*claves):
    return [EN_SITIO * s for n, s in ROSA if any(k in n for k in claves)]

def servo():
    r = []
    for s in del_modelo("Pro.1_"):
        r.append((s, modelos.AZUL if s.volume > 200 else modelos.BLANCO))
    return r

HORN = exo.giro(A_BRAZO + 90, del_modelo("Pro.2_")[0])           # palanca de fábrica de un brazo, hacia el brazo de la puerta
TORN_EJE = del_modelo("Pro.6_")                                  # M2 x 4
# M2 x 8 de las orejas: entran desde abajo, con la cabeza bajo la oreja
TORN_OREJA = [EN_SITIO * b.Pos(0, 46.44, 55.6) * b.Rot(180, 0, 0) * s for n, s in ROSA if "Pro.5_" in n]

def hueco_palanca():
    cara = max((HORN & c.caja(-40, 40, -40, 40, W_PLT + 0.6, W_PLT + 0.7)).solids()[0].faces().filter_by(b.Axis.Z), key=lambda f: f.area)
    silueta = b.offset(b.make_face(cara.outer_wire()), 0.15)
    z = silueta.bounding_box().min.Z
    return b.Pos(0, 0, W_PLT - 0.1 - z) * b.extrude(silueta, 6, dir=(0, 0, 1)) + c.cil(3.65, W_BR - 1, W_PLT + 1)

def cubierta():
    p = c.cil(c.R_INT - 0.3, W_CUB, W_SUB)
    p += c.cil(R_COJ + JUEGO + 2, W_SUB, W_BR - 0.2) - c.cil(R_COJ + JUEGO, W_SUB, W_BR)       # aro del cojinete
    for v in V_OREJA:                                                                         # colgantes: el servo se atornilla por sus orejas
        p += c.caja(-5, 5, v - 2.3, v + 2.4, W_OREJA[1], W_CUB)
    for a in ANG_CUB:                                                                         # bloques con el inserto
        p += exo.giro(a, c.caja(21.6, 27.7, -4.5, 4.5, W_RAD - 3.8, W_CUB))
        p -= exo.giro(a, b.Pos(24.8, 0, W_RAD) * b.Rot(0, 90, 0) * b.Cylinder(2.0, 6.4))
    p -= c.caja(-6.5, 6.5, -6.5, 8.7, W_CUB - 1, W_SUB + 1) + c.caja(-6.5, 6.5, -6.4, 16.7, 60, W_CUB)
    for v in V_OREJA:
        p -= c.cil(0.85, W_OREJA[1] - 1, W_CUB + 1.4, 0, v)
    for a in ANG_CUNA:
        p -= c.cil(1.7, W_CUB - 1, W_SUB + 1, *en(a, R_TC))
    return p

def cuna():
    alto = c.cil(R_CUNA, W_PISO, W_TECHO) - c.cil(R_CAM, W_PISO + T_PISO, W_TECHO - 2.4)
    p = alto & (exo.arco(C0, C1, W_PISO, W_TECHO) + c.cil(R_CUNA, W_PISO, W_PISO + T_PISO))
    disco = c.cil(R_DIS, W_TECHO - 2.4, W_TECHO)
    p += b.fillet(disco.edges().filter_by(b.GeomType.CIRCLE), 1.1)
    p += exo.giro(90 + G_MONTA, c.caja(-R_PER, R_PER, -3.5, 3.5, W_TECHO - 1, W_TECHO + 2.4)) & c.cil(R_PER, 0, 200)    # perno de caras planas
    eje = b.Pos(0, V_ARG, W_ARG) * b.Rot(0, 90, 0)                                            # argolla, y nervio hasta la pared del fondo
    nervio = c.caja(-2.5, 2.5, -31, V_ARG, W_PISO + 1, W_PISO + 6.3) + c.caja(-2.5, 2.5, V_ARG - 4.2, V_ARG + 4.2, W_PISO + 1, W_ARG)
    pts = [(-1.75, v, w) for v, w in ((V_ARG - 2.5, W_PISO + 1), (V_ARG - 2.5, W_ARG + 3.0), (-31, W_ARG + 17), (-31, W_PISO + 1))]
    nervio += b.extrude(b.make_face(b.Polyline(*pts, close=True)), 3.5, dir=(1, 0, 0))        # triángulo que sube por la pared
    p += (nervio & c.cil(R_CAM + 0.5, 0, 200)) + eje * b.Cylinder(4.2, 5)
    p -= eje * (b.Cylinder(1.9, 7) + b.Pos(0, 0, 2.5) * b.Cone(1.9, 3.1, 1.2) + b.Pos(0, 0, -2.5) * b.Cone(3.1, 1.9, 1.2))
    libre = exo.arco(A_BRAZO + GIRO + M_BRAZO + 5, 360 + A_BRAZO - M_BRAZO - 5, W_SUB, W_PISO + 1)    # donde nunca pasa el brazo
    p += exo.tubo(R_CUNA, R_CAM, W_SUB, W_PISO + 0.5) & libre
    for a in ANG_CUNA:
        p += exo.giro(a, c.caja(R_TC, R_CAM + 0.5, -3.9, 3.9, W_SUB, W_PISO + 0.5)) + c.cil(3.9, W_SUB, W_PISO + 0.5, *en(a, R_TC))
    for a in ANG_CUNA:
        p -= c.cil(2.0, W_SUB - 1, W_PISO, *en(a, R_TC))
    return p

def puerta():
    p = (exo.tubo(c.R_EXT, R_PTA, W_BR, W_TECHO + 2.4) + c.cil(R_PTA + 0.5, W_TECHO + 0.4, W_TECHO + 2.4)) & exo.arco(P0, P1, W_BR, 125)
    p += c.cil(R_ANI, W_TECHO + 0.4, W_TECHO + 2.4)
    p -= c.cil(R_PER + 0.2, W_TECHO, W_TECHO + 3) + c.caja(-3.7, 3.7, -11, 0, W_TECHO, W_TECHO + 3)   # gira en el perno; la ranura es la entrada
    p += exo.giro(A_BRAZO, c.caja(0, 31.6, -5, 5, W_BR, W_BRT)) + c.cil(R_COJ, W_BR, W_BRT)
    p += c.cil(R_COJ, W_SUB + 0.3, W_BR + 0.1) - c.cil(R_COJ - 1.8, W_SUB, W_BR + 0.1)               # muñón: gira dentro del aro
    return p - hueco_palanca()

def apoyos():
    """Lo que habría que sumar a la bahía: tres apoyos con el asiento de la cabeza hundido, como en la tapa frontal."""
    t = []
    for a in ANG_CUB:
        q = c.caja(27.9, 32, -4.5, 4.5, W_RAD - 3.8, W_CUB - 0.05)
        q += b.extrude(b.make_face(b.Polyline((27.9, -4.5, W_RAD - 3.8), (32, -4.5, W_RAD - 3.8), (32, -4.5, W_RAD - 7.9), close=True)), 9, dir=(0, 1, 0))
        t.append(exo.giro(a, q))
    return t

def pasos():
    return [exo.giro(a, b.Pos(30, 0, W_RAD) * b.Rot(0, 90, 0) * b.Cylinder(1.7, 8) + b.Pos(29.8 + 3, 0, W_RAD) * b.Rot(0, 90, 0) * b.Cylinder(3.1, 6)) for a in ANG_CUB]

NAR, GRIS, VERDE, CLARO = (0.95, 0.5, 0.12), (0.36, 0.39, 0.43), (0.25, 0.62, 0.35), (0.55, 0.78, 0.60)
plano = b.Plane(origin=(14, c.V_TRAS, c.W_TRAS), x_dir=(0, 0, 1), z_dir=(0, 1, 0)).location
TRAS = [(s.moved(plano), k) for s, k in hojas(b.import_step(f"{c.AQUI}/pasos/trasera.step"))]
TRAS = [(s, k) for s, k in TRAS if s.bounding_box().max.Z > 52]
BAHIA = b.import_step(f"{c.AQUI}/exo/bahia.step").solids()[0]
for q in apoyos():
    BAHIA += q & c.cil(32, 0, 200)
for q in pasos():
    BAHIA -= q
BAHIA &= c.cil(40, 0, W_BORDE)
abre = lambda g, s: b.Rot(0, 0, g) * s
PTA, CUNA, CUB = puerta(), cuna(), cubierta()
sit_rad = [((*en(a, 29.8), W_RAD), (-math.cos(math.radians(a)), -math.sin(math.radians(a)), 0)) for a in ANG_CUB]
ins_rad = [((*en(a, 27.7), W_RAD), d) for a, (_, d) in zip(ANG_CUB, sit_rad)]
G = {"servo": servo(), "cubierta": [(CUB, CLARO)], "cuna": [(CUNA, VERDE)], "puerta": [(PTA, NAR)], "palanca": [(HORN, modelos.BLANCO)],
     "bahia": [(s, GRIS) for s in BAHIA.solids()], "trasera": TRAS,
     "M3 radiales": modelos.tornillos(sit_rad), "insertos radiales": modelos.insertos(ins_rad),
     "M3 de la cuna": modelos.tornillos([((*en(a, R_TC), W_CUB), (0, 0, 1)) for a in ANG_CUNA]),
     "insertos de la cuna": modelos.insertos([((*en(a, R_TC), W_SUB), (0, 0, 1)) for a in ANG_CUNA]),
     "M2 de las orejas": [(s, modelos.METAL) for s in TORN_OREJA], "M2 del eje": [(s, modelos.METAL) for s in TORN_EJE],
     "enchufe JST": [(c.caja(3.6, 11.4, c.V_TRAS + 1.6, -13.6, 57.0, 62.0), GRIS)],
     "tornillos bahia": exo.envolventes(exo.sitios_tornillos()[0][:3])}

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

fallos = hechas = 0
def prueba(texto, l1, l2):
    global fallos, hechas
    if not me_toca():
        return
    hechas += 1
    v, donde = choque(l1, l2)
    if v:
        fallos += 1
        print(f"FALLA {texto}: {v:.1f} mm3 en {donde}")

for n in ("cuna", "cubierta", "puerta", "bahia"):
    if len(G[n]) != 1 or len(G[n][0][0].solids()) != 1 or not G[n][0][0].is_valid:
        fallos += 1
        print(f"FALLA {n}: pieza partida o inválida ({[round(q.volume) for x, _ in G[n] for q in x.solids()]})")
# Uniones donde el contacto es la función: rosca, inserto a presión y estriado
unidos = [{"enchufe JST", "trasera"}, {"insertos radiales", "cubierta"}, {"insertos radiales", "M3 radiales"}, {"insertos de la cuna", "cuna"},
          {"insertos de la cuna", "M3 de la cuna"}, {"M2 de las orejas", "cubierta"}, {"M2 de las orejas", "servo"}, {"M2 del eje", "servo"},
          {"M2 del eje", "palanca"}, {"palanca", "servo"}]
nombres = list(G)
for i, g1 in enumerate(nombres):
    for g2 in nombres[i + 1:]:
        if {g1, g2} not in unidos:
            prueba(f"{g1} toca {g2}", G[g1], G[g2])
quietos = [n for n in nombres if n not in ("puerta", "palanca", "M2 del eje")]
for g in (30, 60, 90, 120, 150, GIRO):
    for n in quietos:
        prueba(f"puerta a {g}° toca {n}", [(abre(g, PTA), NAR)], G[n])
        if n != "servo":
            prueba(f"palanca a {g}° toca {n}", [(abre(g, HORN), NAR)], G[n])
camara = [(c.cil(R_CAM - 0.05, W_PISO + T_PISO + 0.05, W_TECHO - 2.45), NAR)]
for n in nombres:                            # de la cuna solo asoman la argolla y su nervio
    prueba(f"{n} invade la cámara", [((camara[0][0] & c.cil(40, W_ARG + 4.3, 200)) - c.caja(-1.8, 1.8, -31, V_ARG, 80, W_ARG + 17.5), NAR)] if n == "cuna" else camara, G[n])
A, B = b.Vector(0, V_ARG, W_ARG), b.Vector(0, R_DIS + 1.05, W_TECHO - 2.0)                    # cordón tirante, tangente al canto redondo del disco
A1 = A + (B - A).normalized() * 5.6
CORDON = [(b.Plane(origin=(A1 + B) / 2, z_dir=B - A1).location * b.Cylinder(1.0, (B - A1).length), (0.1, 0.1, 0.1)),
          (c.cil(1.0, W_TECHO - 2.0, 140, 0, R_DIS + 1.05), (0.1, 0.1, 0.1))]
for n, l in (("puerta abierta", [(abre(GIRO, PTA), NAR)]), ("cuna", G["cuna"])):
    prueba(f"el cordón tirante toca {n}", CORDON, l)
fuera = lambda g, d, s: [(b.Pos(*en(270 + g, d), 0) * s, NAR)]
for d in (0.5, 2, 4, 8, 16, 32, 50):         # montaje: la cuna entra de lado con la puerta ya puesta en la cubierta y girada 60°
    for n, l in (("puerta", [(abre(G_MONTA, PTA), NAR)]), ("palanca", [(abre(G_MONTA, HORN), NAR)]), ("M2 del eje", G["M2 del eje"]), ("cubierta", G["cubierta"]), ("servo", G["servo"])):
        prueba(f"montaje: la cuna a {d} mm toca {n}", fuera(G_MONTA, d, CUNA), l)
fijas = [G[n][i] for n in ("cubierta", "cuna", "servo", "M3 de la cuna", "M2 de las orejas") for i in range(len(G[n]))]
for d in (1, 5, 15, 30):                     # todo armado baja a la bahía
    prueba(f"montaje: el conjunto a {d} mm toca la bahía", [(b.Pos(0, 0, d) * s, k) for s, k in fijas], G["bahia"] + G["trasera"])
prueba("destornillador del eje toca la puerta", [(c.cil(3, Y0 + 38.3, 140), GRIS)], [(PTA, NAR)])
def traba(texto, l1, l2):
    global fallos, hechas
    if not me_toca():
        return
    hechas += 1
    v = choque(l1, l2)[0]
    fallos += not v
    print(f"{texto}: {'sí' if v else 'NO'}")
for g in (0, GIRO):
    traba(f"a {g:.0f}° el perno traba la puerta", [(b.Pos(*en(90 + g, 1.5), 0) * abre(g, PTA), NAR)], G["cuna"])
traba("el cojinete recibe la carga lateral a 0,5 mm", [(b.Pos(0, 0.5, 0) * PTA, NAR)], G["cubierta"])
traba("la palanca arrastra la puerta (5° de desfase)", [(abre(5, HORN), NAR)], G["puerta"])
if PARTE.isdigit():
    print("PRUEBAS", hechas)
    sys.exit()

h = W_TECHO - 2.4 - W_PISO - T_PISO
print(f"cámara {h:.1f} mm de alto, {math.pi * R_CAM**2 * h / 1000:.0f} cm3; boca de {C0 + 360 - C1}°, {2 * R_CAM * math.sin(math.radians((C0 + 360 - C1) / 2)):.1f} mm de ancho; alto total {W_TECHO + 2.4:.1f}")
print(f"amarre: con un tirón supuesto de 50 N, el nervio trabaja a menos de {6 * 50 * (V_ARG + R_TC - 3.9) / (5 * 6.3**2):.0f} MPa; el cordón se dobla {math.degrees(math.atan2(B.Y - A.Y, B.Z - A.Z)):.0f}° en el canto del techo")
print("piezas:", ", ".join(f"{n} {G[n][0][0].volume * 1.27e-3:.0f} g" for n in ("cuna", "cubierta", "puerta")))
print(f"giro {GIRO:.0f}°: {GIRO / 600:.2f} s sin carga; la tela empujando la puerta con 4 N pide {0.3 * 4 * 0.031 / 0.0981:.2f} kg·cm (roce 0,3)")

def malla(s, fino=0.08):
    p, t = s.tessellate(fino)
    return pv.PolyData([[q.X, q.Y, q.Z] for q in p], [i for f in t for i in (3, *f)])

def panel(lista, foco, cam, escala, corta=()):
    p = pv.Plotter(off_screen=True, window_size=(900, 1100))
    p.set_background("white")
    for n, s, col in lista:
        if n in corta:
            q = s & b.Pos(-50, 0, 80) * b.Box(100, 200, 400)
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

def dibuja():
    una = lambda *g: [(n, s, col) for n in g for s, col in G[n]]
    sube = lambda d, l: [(n, b.Pos(0, 0, d) * s, k) for n, s, k in l]
    gira = lambda g, l: [(n, abre(g, s), k) for n, s, k in l]
    ver = una("bahia", "cuna", "cubierta", "M3 radiales")
    movil = una("puerta", "palanca", "M2 del eje")
    cam, foco = (0.45, 0.85, 0.5), (0, 0, 88)
    cortes = ("bahia", "cuna", "cubierta", "puerta", "palanca")
    dentro = una("bahia", "cubierta", "cuna", "servo", "palanca", "puerta", "trasera", "M3 radiales", "M3 de la cuna", "insertos radiales", "insertos de la cuna",
                 "M2 de las orejas", "M2 del eje")
    P = [("Abierta", panel(ver + gira(GIRO, movil) + [("cordón", s, k) for s, k in CORDON], foco, (0.3, 0.85, 0.75), 46)),
         ("Corte", panel(dentro, foco, (1, 0, 0), 46, cortes)), ("Corte del eje, ampliado", panel(dentro, (0, 5, 79), (1, 0, 0), 15, cortes)),
         ("Montaje, de abajo hacia arriba", panel(sube(-22, una("M2 de las orejas", "M3 de la cuna")) + una("servo") + sube(12, una("cubierta", "insertos radiales")) +
           sube(32, gira(170, una("puerta"))) + sube(32 + 9, gira(170, una("palanca"))) + sube(32 + 17, una("M2 del eje")) + [(n, b.Pos(-68, 0, 32) * s, k) for n, s, k in una("cuna", "insertos de la cuna")],
           (-34, 0, 102), (0, 0.9, 0.42), 84)),
         ("Argolla y nervio, de cerca", panel(una("cuna") + [("cordón", s, k) for s, k in CORDON], (0, 0, 104), (0.75, 0.75, 0.25), 27)),
         ("Servo atornillado, desde abajo", panel(una("cubierta", "servo", "M2 de las orejas", "M3 de la cuna", "insertos radiales"), (0, 0, 72), (0.5, 0.6, -0.8), 36))]
    im = Image.new("RGB", (2700, 2360), "white")
    dd, ff = ImageDraw.Draw(im), ImageFont.truetype("arialbd.ttf", 38)
    for i, (t, q) in enumerate(P):
        x, y = i % 3 * 900, i // 3 * 1180
        im.paste(q, (x, y + 80))
        dd.text((x + 450, y + 40), t, font=ff, fill="black", anchor="mm")
    im.save(f"{c.AQUI}/compuerta.png")

if PARTE == "dibujo":             # con "piezas" solo construye, para explosion.py
    dibuja()
