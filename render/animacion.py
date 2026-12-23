"""Reel de la misión: una escena de Blender por toma -> render/build/reel.blend. Todo es geometría 3D; sin personas ni manos.
  blender -b --python-exit-code 1 --python render/animacion.py -- [--render t01,t02|todas] [--paso 2] [--alto 960] [--cuadros 30,60]
Borrador en Workbench (la toma de la onda, en EEVEE). 1 unidad = 10 mm, 24 cuadros/s."""
import math
import os
import random
import sys
import bpy
import numpy as np
from mathutils import Euler, Matrix, Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from escena import BUILD, MECANICA, PLACAS, RAIZ, cargar, grupo   # noqa: E402

FPS, CZ = 24, 6.1                                   # CZ: mitad de la altura del CanSat (0 a 12,2)
FUENTE = "C:/Windows/Fonts/bahnschrift.ttf"
NARANJA, ROJO, AZUL, VERDE, BLANCO = (1.0, 0.36, 0.06), (1.0, 0.07, 0.05), (0.06, 0.25, 1.0), (0.1, 0.75, 0.25), (0.9, 0.92, 0.95)
CIELO, NOCHE = (0.36, 0.60, 0.86), (0.012, 0.016, 0.026)
FUENTES = {}
random.seed(4)


# ---------------------------------------------------------------- utilidades
def mat(nombre, color, luz=0.0, alfa=1.0, rugoso=0.5):
    m = bpy.data.materials.get(nombre)
    if m:
        return m
    m = bpy.data.materials.new(nombre)
    m.use_nodes = True
    p = m.node_tree.nodes["Principled BSDF"]
    p.inputs["Base Color"].default_value = (*color, 1)
    p.inputs["Roughness"].default_value = rugoso
    p.inputs["Alpha"].default_value = alfa
    p.inputs["Emission Color"].default_value = (*color, 1)
    p.inputs["Emission Strength"].default_value = min(luz, 0.9)             # más quema el color
    m.diffuse_color = (*color, alfa)
    return m


def color_vista():
    """Workbench usa diffuse_color: se copia el color base real y, si viene de una textura, uno representativo."""
    for m in bpy.data.materials:
        p = m.node_tree and next((n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED"), None)
        if not p or tuple(m.diffuse_color)[:3] != tuple(bpy.types.Material.bl_rna.properties["diffuse_color"].default_array)[:3]:
            continue
        e, n = p.inputs["Base Color"], m.name.lower()
        if not e.is_linked:
            m.diffuse_color = (*e.default_value[:3], 1)
        elif "placa" in n or "pcb" in n:
            m.diffuse_color = (0.02, 0.22, 0.07, 1)
        elif "petg" in n:
            m.diffuse_color = (*(NARANJA if "naranja" in n else (0.05, 0.055, 0.065)), 1)
        else:
            m.diffuse_color = (0.6, 0.6, 0.62, 1)


def toma(nombre, segundos, fondo, lente=35):
    sc = bpy.data.scenes.new(nombre)
    r = sc.render
    r.resolution_x, r.resolution_y, r.fps = 1080, 1920, FPS
    sc.frame_start, sc.frame_end = 1, round(segundos * FPS)
    sc.world = bpy.data.worlds.new(nombre)
    sc.world.color = fondo
    sc.world.use_nodes = True
    nt = sc.world.node_tree                                                # la cámara ve el fondo; las piezas reciben una luz de relleno neutra
    rayo, mezcla, luz = nt.nodes.new("ShaderNodeLightPath"), nt.nodes.new("ShaderNodeMix"), nt.nodes["Background"]
    mezcla.data_type = "RGBA"
    dia, zoc = fondo == CIELO, {i.identifier: i for i in mezcla.inputs}
    nt.links.new(rayo.outputs["Is Camera Ray"], zoc["Factor_Float"])
    zoc["A_Color"].default_value = (0.30, 0.38, 0.50, 1) if dia else (0.42, 0.45, 0.52, 1)
    zoc["B_Color"].default_value = (*fondo, 1)
    nt.links.new(next(o for o in mezcla.outputs if o.identifier == "Result_Color"), luz.inputs["Color"])
    r.engine = "BLENDER_WORKBENCH"
    s = sc.display.shading
    s.light, s.color_type, s.background_type = "STUDIO", "MATERIAL", "WORLD"
    s.show_shadows, s.shadow_intensity, s.show_cavity = True, 0.35, True
    sc.display.render_aa = "8"
    sc.view_settings.view_transform = "Standard"
    cam = bpy.data.objects.new(f"camara.{nombre}", bpy.data.cameras.new(nombre))
    cam.data.lens, cam.data.clip_start, cam.data.clip_end = lente, 0.05, 20000
    foco = pon(sc, bpy.data.objects.new(f"foco.{nombre}", None))
    c = cam.constraints.new("TRACK_TO")
    c.target, c.track_axis, c.up_axis = foco, "TRACK_NEGATIVE_Z", "UP_Y"
    pon(sc, cam)
    sc.camera = cam
    sol = pon(sc, bpy.data.objects.new(f"sol.{nombre}", bpy.data.lights.new(nombre, "SUN")))
    sol.data.energy, sol.rotation_euler, sol.data.angle = 2.0 if dia else 1.2, (math.radians(-38), math.radians(18), 0), 0.05
    if not dia:                                                             # luz de estudio desde la cámara
        frente = pon(sc, bpy.data.objects.new(f"frente.{nombre}", bpy.data.lights.new(nombre + "f", "SUN")), cam)
        frente.data.energy, frente.data.angle, frente.rotation_euler = 1.6, 0.6, (math.radians(-28), math.radians(-24), 0)
    return sc, cam, foco


def pon(sc, o, padre=None):
    sc.collection.objects.link(o)
    if padre:
        o.parent = padre
    return o


def clave(o, campo, t, valor, i=-1):
    if i >= 0:
        getattr(o, campo)[i] = valor
    else:
        setattr(o, campo, valor)
    o.keyframe_insert(campo, index=i, frame=1 + t * FPS)


def visible(o, desde, hasta=None):
    clave(o, "hide_render", 0, desde > 0)
    if desde > 0:
        clave(o, "hide_render", desde, False)
    if hasta:
        clave(o, "hide_render", hasta, True)


def malla(sc, nombre, v, c, m, padre=None, suave=False):
    me = bpy.data.meshes.new(nombre)
    me.from_pydata([tuple(p) for p in v], [], c)
    me.materials.append(m)
    if suave:
        me.polygons.foreach_set("use_smooth", [True] * len(me.polygons))
        if suave == "arista":
            me.set_sharp_from_angle(angle=math.radians(35))
    return pon(sc, bpy.data.objects.new(nombre, me), padre)


def caja(sc, centro, lados, m, padre=None):
    v = [(centro[0] + a * lados[0] / 2, centro[1] + b * lados[1] / 2, centro[2] + c * lados[2] / 2) for a in (-1, 1) for b in (-1, 1) for c in (-1, 1)]
    return malla(sc, "caja", v, [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)], m, padre)


def tubo(sc, a, b, r, m, padre=None, r2=None, n=20):
    a, b = Vector(a), Vector(b)
    q = (b - a).to_track_quat("Z", "Y")
    v = [p + q @ Vector((k * math.cos(2 * math.pi * i / n), k * math.sin(2 * math.pi * i / n), 0)) for p, k in ((a, r), (b, r if r2 is None else r2)) for i in range(n)]
    return malla(sc, "tubo", v, [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)] + [tuple(range(n))[::-1], tuple(range(n, 2 * n))], m, padre, "arista")


def bola(sc, r, m, padre=None, n=24, abajo=None):
    v = [(r * math.sin(math.pi * i / n) * math.cos(2 * math.pi * j / n), r * math.sin(math.pi * i / n) * math.sin(2 * math.pi * j / n), r * math.cos(math.pi * i / n)) for i in range(n + 1) for j in range(n)]
    o = malla(sc, "bola", v, [(i * n + j, (i + 1) * n + j, (i + 1) * n + (j + 1) % n, i * n + (j + 1) % n) for i in range(n) for j in range(n)], m, padre, True)
    if abajo:
        o.data.materials.append(abajo)
        for k, p in enumerate(o.data.polygons):
            p.material_index = int(k // n >= n // 2)
    return o


def linea(sc, puntos, r, m, padre=None):
    c = bpy.data.curves.new("linea", "CURVE")
    c.dimensions, c.bevel_depth, c.bevel_resolution = "3D", r, 3
    s = c.splines.new("POLY")
    s.points.add(len(puntos) - 1)
    for p, q in zip(s.points, puntos):
        p.co = (*q, 1)
    c.materials.append(m)
    return pon(sc, bpy.data.objects.new("linea", c), padre)


def dibuja(o, t0, t1):
    clave(o.data, "bevel_factor_end", t0, 0.0)
    clave(o.data, "bevel_factor_end", t1, 1.0)


def rotulo(sc, cam, texto, x, y, alto, m, prof=1.0):
    """Texto 3D fijo a la cámara; x, y en -1..1 de la imagen, alto como fracción de la altura."""
    c = bpy.data.curves.new("texto", "FONT")
    c.body, c.font, c.align_x, c.align_y = texto, bpy.data.fonts.load(FUENTE, check_existing=True), "CENTER", "CENTER"
    c.materials.append(m)
    o = pon(sc, bpy.data.objects.new("texto", c), cam)
    mh = prof * 18 / cam.data.lens
    o.location, o.scale = (x * mh * 9 / 16, y * mh, -prof), (alto * 2 * mh,) * 3
    return o


def anclado(cam, o, x, y, tam, prof=1.0):
    """Fija un objeto a la cámara; tam = escala en fracción de la media altura."""
    mh = prof * 18 / cam.data.lens
    o.parent, o.location, o.scale = cam, (x * mh * 9 / 16, y * mh, -prof), (tam * mh,) * 3
    return o


# ---------------------------------------------------------------- actores
def cansat(sc, sin=()):
    raiz = pon(sc, bpy.data.objects.new(f"cansat.{sc.name}", None))
    G = {}
    for g in PLACAS + MECANICA:
        if g not in sin:
            eje, objs = grupo(sc, FUENTES, g)
            eje.parent, eje.location.z = raiz, -CZ
            G[g] = (eje, objs)
    return raiz, G


def dron(sc):
    raiz = pon(sc, bpy.data.objects.new("dron", None))
    osc, nar, gir = mat("dron", (0.09, 0.10, 0.12)), mat("dron_acento", NARANJA), mat("disco", (0.7, 0.75, 0.8), alfa=0.22)
    caja(sc, (0, 0, 0), (13, 9, 3.4), osc, raiz)
    caja(sc, (0, 0, 2.1), (8, 6, 1), nar, raiz)
    for sx in (-1, 1):
        for sy in (-1, 1):
            q = (14 * sx, 13 * sy, 1.5)
            tubo(sc, (4 * sx, 3 * sy, 0.5), q, 0.7, osc, raiz)
            tubo(sc, (q[0], q[1], 0.4), (q[0], q[1], 3.2), 1.3, nar, raiz)
            tubo(sc, (q[0], q[1], 3.5), (q[0], q[1], 3.55), 8.6, gir, raiz, n=40)
            h = pon(sc, bpy.data.objects.new("helice", None), raiz)
            h.location = (q[0], q[1], 3.5)
            caja(sc, (0, 0, 0), (16.6, 1.1, 0.16), osc, h)
            for k in range(0, sc.frame_end + 1, 2):
                clave(h, "rotation_euler", k / FPS, (0, 0, sx * sy * 1.25 * k))
        pinza = pon(sc, bpy.data.objects.new(f"pinza{sx}", None), raiz)
        caja(sc, (3.7 * sx, 0, -4.0), (0.5, 2.6, 5.2), nar, pinza)
    return raiz


def terreno(sc, z=0.0, plano=350):
    n, L = 60, 9000
    rng = np.random.default_rng(3)
    g = np.linspace(-1, 1, n)
    g = np.sign(g) * np.abs(g) ** 1.8 * L
    v = [(x + rng.uniform(-.2, .2) * abs(x) * .05, y, z + max(0, math.hypot(x, y) - plano * 2) * rng.uniform(0.0, 0.035)) for x in g for y in g]
    c = [(i * n + j, (i + 1) * n + j, (i + 1) * n + j + 1, i * n + j + 1) for i in range(n - 1) for j in range(n - 1)]
    o = malla(sc, "terreno", v, c, mat("pasto", (0.16, 0.33, 0.12)))
    o.data.materials.append(mat("pasto2", (0.21, 0.38, 0.14)))
    for p in o.data.polygons:
        p.material_index = int(rng.random() < 0.4)
    hoja, tronco = mat("hoja", (0.05, 0.20, 0.09)), mat("tronco", (0.18, 0.10, 0.05))
    for _ in range(90):
        a, d = rng.uniform(0, 2 * math.pi), rng.uniform(plano * 1.7, 3200)
        x, y, h = d * math.cos(a), d * math.sin(a), rng.uniform(180, 420)
        tubo(sc, (x, y, z - 20), (x, y, z + h * .3), h * .03, tronco, n=6)
        tubo(sc, (x, y, z + h * .2), (x, y, z + h), h * .22, hoja, r2=0.5, n=7)


def estacion(sc, loc, giro=0.0):
    """Estación en tierra: maleta con pantalla y antena Yagi sobre trípode. Devuelve (raíz, soporte de la pantalla)."""
    raiz = pon(sc, bpy.data.objects.new("estacion", None))
    raiz.location, raiz.rotation_euler = loc, (0, 0, giro)
    osc, met, nar = mat("equipo", (0.06, 0.07, 0.09)), mat("aluminio", (0.6, 0.63, 0.67)), mat("dron_acento", NARANJA)
    for a in (90, 210, 330):
        tubo(sc, (0, 0, 70), (34 * math.cos(math.radians(a)), 34 * math.sin(math.radians(a)), 0), 1.2, osc, raiz)
    tubo(sc, (0, 0, 60), (0, 0, 125), 1.4, met, raiz)
    yagi = pon(sc, bpy.data.objects.new("yagi", None), raiz)
    yagi.location, yagi.rotation_euler = (0, 0, 125), (0, math.radians(-38), 0)
    tubo(sc, (-14, 0, 0), (52, 0, 0), 0.9, nar, yagi)
    for i, x in enumerate((-12, -2, 9, 21, 34, 48)):
        tubo(sc, (x, -8.4 + i * .35, 0), (x, 8.4 - i * .35, 0), 0.45, met, yagi)
    caja(sc, (44, -8, 17), (52, 36, 34), osc, raiz)
    caja(sc, (44, -8, 34.5), (53, 37, 1.6), nar, raiz)
    pan = pon(sc, bpy.data.objects.new("pantalla", None), raiz)
    pan.location, pan.rotation_euler = (44, 4, 36), (math.radians(78), 0, 0)        # x derecha, y arriba, z hacia quien mira
    caja(sc, (0, 16, -0.9), (50, 32, 1.6), osc, pan)
    caja(sc, (0, 16, 0), (46, 28, 0.2), mat("pantalla_fondo", (0.01, 0.03, 0.06), 0.3), pan)
    return raiz, pan


def datos_pantalla(sc, pan, t0):
    """Filas de datos que aparecen en la pantalla desde t0."""
    ver = mat("dato", (0.2, 1.0, 0.5), 2)
    for i in range(4):
        o = linea(sc, [(-20 + k * 0.8, 25 - i * 6 + 1.6 * math.sin(k * (.35 + .13 * i) + i), 0.5) for k in range(50)], 0.35, ver, pan)
        dibuja(o, t0 + 0.25 * i, t0 + 0.25 * i + 1.4)


def viento(sc, t0, t1, radio=14, alto=60, n=46, vel=95, centro=(0, 0, 0)):
    """Rayas que suben: dan velocidad a la caída."""
    m = mat("raya", (0.95, 0.97, 1.0), 0.6, 0.5)
    for _ in range(n):
        a, d, f = random.uniform(0, 6.28), random.uniform(radio * .55, radio * 1.6), random.random()
        o = tubo(sc, (0, 0, 0), (0, 0, random.uniform(3, 8)), 0.035, m, n=5)
        o.location = (centro[0] + d * math.cos(a), centro[1] + d * math.sin(a), 0)
        for k in range(int(t0 * FPS), int(t1 * FPS) + 1):
            z = (f * alto + vel * k / FPS) % alto - alto / 2
            clave(o, "location", k / FPS, centro[2] + z, 2)
        visible(o, t0, t1)


N_T, N_S, GAJOS = 48, 10, 8
# z del borde, desplazamiento en y, radio, altura de la copa, arrugas, confluencia de cordones, guía de la cinta (y, z)
VUELO = {"plegado": (8.9, 0.2, 1.7, 2.3, 0.25, (0.2, 8.9), (0.0, 9.0)), "fuera": (13.6, 5.0, 1.8, 4.5, 0.35, (3.6, 12.6), (1.2, 12.0)),
         "estirado": (39, 0.6, 1.5, 13, 0.30, (0.6, 18.5), (0.5, 12.5)), "medio": (40, 0.3, 4.5, 11, 0.25, (0.3, 18.5), (0.5, 12.5)),
         "rebote": (37, 0.0, 12.0, 5.0, 0.05, (0.0, 18.5), (0.5, 12.5)), "abierto": (38.5, 0.0, 10.5, 7.6, 0.05, (0.0, 18.5), (0.5, 12.5)),
         "caido": (0.5, 25.0, 11.0, 2.2, 0.5, (9.0, 5.0), (3.4, 11.5))}


def forma(e):
    """Vértices de la tela y de los cordones (ejes del CanSat, z desde su base) para un estado."""
    zb, dy, R, H, arr, (cy, cz), (gy, gz) = VUELO[e]
    v = []
    for i in range(N_S + 1):
        f = i / N_S * math.pi / 2
        for j in range(N_T):
            a = 2 * math.pi * j / N_T
            gajo = abs(math.sin(a * GAJOS / 2))
            r = R * math.sin(f) * (1 + 0.07 * gajo + arr * math.sin(5 * a + 7 * f) * 0.8 * math.sin(f))
            v.append((r * math.cos(a), dy + r * math.sin(a), zb + H * math.cos(f) + arr * 0.9 * math.sin(3 * a + 9 * f) - 0.05 * R * gajo * (f > 1.5)))
    borde = v[-N_T:]
    caminos = [[(0, -1.0, 9.3), (0, gy, gz), (0, cy, cz)]] + [[(0, cy, cz), borde[k * N_T // GAJOS]] for k in range(GAJOS)]
    for c in caminos:
        for i, p in enumerate(c):
            d = (Vector(c[min(i + 1, len(c) - 1)]) - Vector(c[max(i - 1, 0)])).normalized()
            q = d.to_track_quat("Z", "Y")
            g = 0.13 if len(c) == 3 else 0.05
            v += [Vector(p) + q @ Vector((g * math.cos(k * math.pi / 3), g * math.sin(k * math.pi / 3), 0)) for k in range(6)]
    return v, [len(c) for c in caminos]


def paracaidas(sc, raiz, momentos):
    """Paracaídas con formas clave. momentos = [(segundo, estado)]."""
    v, tramos = forma(momentos[0][1])
    c = [(i * N_T + j, i * N_T + (j + 1) % N_T, (i + 1) * N_T + (j + 1) % N_T, (i + 1) * N_T + j) for i in range(N_S) for j in range(N_T)]
    b, tela = (N_S + 1) * N_T, len(c)
    for n in tramos:
        c += [(b + i * 6 + k, b + i * 6 + (k + 1) % 6, b + (i + 1) * 6 + (k + 1) % 6, b + (i + 1) * 6 + k) for i in range(n - 1) for k in range(6)]
        b += 6 * n
    o = malla(sc, "paracaidas", v, c, mat("tela_naranja", (1.0, 0.30, 0.04), rugoso=0.8), raiz, True)
    o.location.z = -CZ
    o.data.materials.append(mat("tela_blanca", (0.92, 0.92, 0.9), rugoso=0.8))
    o.data.materials.append(mat("cordon", (0.85, 0.85, 0.8)))
    for k, p in enumerate(o.data.polygons):
        p.material_index = 2 if k >= tela else (k % N_T) * GAJOS // N_T % 2
    o.shape_key_add(name="base")
    for e in dict.fromkeys(e for _, e in momentos):
        k = o.shape_key_add(name=e)
        k.data.foreach_set("co", np.array([tuple(p) for p in forma(e)[0]], "f4").ravel())
        for t, x in momentos:
            clave(k, "value", t, float(x == e))
    return o


# ---------------------------------------------------------------- tomas
def t01():                                                                  # gancho: el dron suelta el CanSat
    sc, cam, foco = toma("t01", 5, CIELO, 30)
    terreno(sc, -3000)
    d, (c, _) = dron(sc), cansat(sc)
    c.location.z = -8.6
    for k in range(int(5 * FPS) + 1):
        t = max(0, k / FPS - 1.7)
        clave(c, "location", k / FPS, (0, 0, -8.6 - 26 * t * t))            # caída frenada a cámara lenta
        clave(c, "rotation_euler", k / FPS, (0.10 * t * t, 0.16 * t * t, 0.5 * t))
        clave(d, "location", k / FPS, (0.5 * math.sin(k / 17), 0.3 * math.sin(k / 11), 0.4 * math.sin(k / 13) + 1.5 * t))
    for o in sc.objects:
        if o.name.startswith("pinza"):
            s = 1 if "-" not in o.name else -1
            clave(o, "location", 1.4, (0, 0, 0))
            clave(o, "location", 1.7, (2.2 * s, 0, 0))
    clave(cam, "location", 0, (30, 58, -30))
    clave(cam, "location", 2, (26, 50, -34))
    clave(cam, "location", 5, (20, 42, -150))
    clave(foco, "location", 0, (0, 0, -3))
    clave(foco, "location", 1.9, (0, 0, -8))
    clave(foco, "location", 5, (0, 0, -215))


def t02():                                                                  # qué es: junto a una lata genérica
    sc, cam, foco = toma("t02", 7, (0.05, 0.06, 0.08), 50)
    c, _ = cansat(sc)
    c.location = (-4.6, 0, CZ)
    tubo(sc, (0, 0, -1.6), (0, 0, 0), 13, mat("pedestal", (0.20, 0.22, 0.26)), n=80)
    al, tapa = mat("lata", (0.10, 0.35, 0.60)), mat("aluminio", (0.6, 0.63, 0.67))
    x = 4.8
    tubo(sc, (x, 0, 0), (x, 0, 0.7), 2.5, tapa, r2=3.3, n=64)
    tubo(sc, (x, 0, 0.7), (x, 0, 11.0), 3.3, al, n=64)
    tubo(sc, (x, 0, 11.0), (x, 0, 11.9), 3.3, tapa, r2=2.65, n=64)
    tubo(sc, (x, 0, 11.9), (x, 0, 12.2), 2.75, tapa, n=64)
    clave(c, "rotation_euler", 0, (0, 0, -0.5))
    clave(c, "rotation_euler", 7, (0, 0, 0.9))
    foco.location = (0, 0, 6)
    clave(cam, "location", 0, (-16, 58, 22))
    clave(cam, "location", 7, (12, 50, 13))


def t03():                                                                  # potencia: tapa fuera y corriente en dos caminos
    sc, cam, foco = toma("t03", 11, NOCHE, 50)
    c, G = cansat(sc, ("puerta_giratoria", "palanca", "m2_eje"))
    for g in ("tapa_frontal", "m3_frente"):
        e = G[g][0]
        clave(e, "location", 0.4, (0, 0, -CZ))
        clave(e, "location", 1.8, (9, 9, -CZ))
        visible_grupo(G[g][1], 0, 2.0)
    for g in ("cuerpo", "bahia", "cuna", "cubierta"):                       # se vuelven translúcidas
        fantasma(G[g][1], 1.6)
    v33, v5, bat = mat("v33", (0.1, 0.55, 1.0), 4), mat("v5", (1.0, 0.45, 0.05), 4), mat("vbat", (1.0, 0.9, 0.25), 4)
    z = lambda w: w - CZ
    rutas = [([(0.6, 1.9, z(0.8)), (1.5, 2.6, z(0.8)), (1.5, 2.6, z(1.9)), (0.9, 1.2, z(1.95))], bat, 2.2),
             ([(0.9, 1.2, z(1.95)), (-1.2, 2.6, z(1.95)), (-1.2, 2.6, z(2.75)), (0, 1.6, z(3.0))], v33, 4.4),
             ([(-1.2, 2.6, z(2.75)), (-1.2, 2.6, z(4.3)), (0, 1.4, z(4.35))], v33, 5.0),
             ([(0.9, 1.2, z(1.95)), (1.8, 2.6, z(1.95)), (1.8, 2.6, z(6.4)), (0.5, 2.0, z(6.7))], v5, 5.6)]
    for p, m, t in rutas:
        dibuja(linea(sc, p, 0.09, m, c), t, t + 1.0)
        largo = [0.0]
        for a, b in zip(p, p[1:]):
            largo.append(largo[-1] + (Vector(b) - Vector(a)).length)
        for q in range(4):
            b = bola(sc, 0.17, m, c, 10)
            for k in range(int((t + 1) * FPS), sc.frame_end + 1):
                s = ((k / FPS) * 0.45 + q / 4) % 1 * largo[-1]
                i = min(max(1, np.searchsorted(largo, s)), len(p) - 1)
                f = (s - largo[i - 1]) / (largo[i] - largo[i - 1])
                clave(b, "location", k / FPS, Vector(p[i - 1]).lerp(Vector(p[i]), f))
            visible(b, t + 1)
    for texto, x, y, m, t in (("3,3 V: pensar", -0.46, 0.70, v33, 4.6), ("5 V: mover", 0.50, 0.70, v5, 5.8), ("Consumo", 0, -0.62, mat("claro", BLANCO, 2), 7.6)):
        visible(rotulo(sc, cam, texto, x, y, 0.036, m), t)
    for i in range(14):                                                    # barra de consumo del INA219
        b = caja(sc, (0, 0, 0), (0.075, 0.07, 0.01), mat("barra_ok", VERDE, 2) if i < 9 else mat("v5", NARANJA, 2))
        anclado(cam, b, -0.52 + i * 0.08, -0.70, 0.62)
        t = 7.8 + 0.07 * i
        visible(b, t, None if i < 6 else t + 0.7 + 0.4 * (i % 3))
    foco.location = (0, 0, -0.9)
    clave(cam, "location", 0, (10, 52, 12))
    clave(cam, "location", 3, (7, 27, 5))
    clave(cam, "location", 11, (-7, 26, 5))


def visible_grupo(objs, desde, hasta):
    for o in objs:
        if o.type in ("MESH", "CURVE"):
            visible(o, desde, hasta)


def fantasma(objs, t):
    """Cambia la pieza maciza por una copia translúcida desde t."""
    m = mat("fantasma", (0.45, 0.55, 0.70), alfa=0.10)
    for o in list(objs):
        if o.type == "MESH":
            f = o.copy()
            f.data = o.data.copy()
            f.data.materials.clear()
            f.data.materials.append(m)
            f.data.polygons.foreach_set("material_index", [0] * len(f.data.polygons))
            o.users_collection[0].objects.link(f)
            visible(o, 0, t)
            visible(f, t)


def t04():                                                                  # el dron sube; la estación espera
    sc, cam, foco = toma("t04", 6, CIELO, 24)
    terreno(sc)
    estacion(sc, (0, 0, 0), math.radians(180))
    d, (c, _) = dron(sc), cansat(sc)
    c.parent, c.location = d, (0, 0, -8.6)
    d.scale = (1.6,) * 3
    for k in range(6 * FPS + 1):
        t = k / FPS
        clave(d, "location", t, (-60 + 6 * math.sin(t), -190 - 12 * t, 45 + 13 * t * t))
        clave(d, "rotation_euler", t, (0.05 * math.sin(2 * t), 0.04 * math.sin(1.7 * t), 0.3 + 0.06 * t))
    clave(cam, "location", 0, (70, 230, 62))
    clave(cam, "location", 6, (50, 250, 34))
    clave(foco, "location", 0, (-28, 0, 95))
    clave(foco, "location", 6, (-40, -60, 240))


def giro(t):
    """Inclinación del CanSat en la caída (rad): cabeceo, alabeo y guiñada."""
    return Euler((0.55 * math.sin(1.5 * t), 0.42 * math.sin(1.05 * t + 0.8), 0.7 * t))


def t05():                                                                  # inclinación: ejes y horizonte copian el mismo giro
    sc, cam, foco = toma("t05", 11, CIELO, 40)
    terreno(sc, -5200)
    c, _ = cansat(sc)
    h = bola(sc, 1, mat("h_cielo", (0.12, 0.45, 0.95), 0.4), None, 32, mat("h_tierra", (0.42, 0.22, 0.08), 0.3))
    aro = tubo(sc, (0, 0, -0.025), (0, 0, 0.025), 1.015, mat("claro", BLANCO, 2), h, n=64)
    for i, col in enumerate((ROJO, VERDE, AZUL)):
        for padre, l, r in ((c, (5.6, 5.6, 9.5)[i], 0.14), (h, 1.45, 0.035)):
            e = Vector([float(i == j) for j in range(3)])
            m = mat(f"eje{i}", col, 1.5)
            for o in (tubo(sc, e * 0, e * l, r, m, padre), tubo(sc, e * l, e * l * 1.16, r * 2.8, m, padre, r2=0.01)):
                visible(o, 2.6)
    anclado(cam, h, 0, -0.60, 0.17)
    for k in range(11 * FPS + 1):
        clave(c, "rotation_euler", k / FPS, giro(k / FPS))
    # el horizonte se dibuja en ejes de la cámara: mismo giro, visto desde ella
    clave(cam, "location", 0, (9, 47, 13))
    clave(cam, "location", 11, (-9, 44, 8))
    foco.location = (0, 0, -3.5)
    h.parent = None
    h.location = (0, 0, 0)
    ancla = anclado(cam, pon(sc, bpy.data.objects.new("ancla", None)), 0, -0.60, 0.17)
    p = h.constraints.new("COPY_LOCATION")
    p.target = ancla
    q = h.constraints.new("COPY_ROTATION")
    q.target = c
    h.scale = (0.17 * 18 / 40,) * 3
    for o in (h, aro):
        visible(o, 2.6)
    viento(sc, 0, 11)


def t06():                                                                  # temperatura y presión: aire sobre el BME280
    sc, cam, foco = toma("t06", 8, NOCHE, 60)
    eje, objs = grupo(sc, FUENTES, "sensores")
    sc.view_layers[0].update()
    p = np.array([o.matrix_world @ Vector(v) for o in objs if o.type == "MESH" and o.name.split(".")[0] == "sensores_U1" for v in o.bound_box])
    s = Vector(((p.min(0) + p.max(0)) / 2).tolist())
    lado = 1 if s.z > 4.08 else -1
    print("BME280 en", [round(x, 2) for x in s], "lado", lado)
    foco.location = s + Vector((0, -0.05, -0.25 * lado))
    clave(cam, "location", 0, s + Vector((-1.6, 3.6, 3.8 * lado)))
    clave(cam, "location", 8, s + Vector((0.8, 1.9, 2.0 * lado)))
    if lado < 0:
        cam.constraints[0].up_axis = "UP_Y"
    aire = [mat(f"aire{i}", tuple(np.array(AZUL) * (1 - i / 4) + np.array((1.0, 0.25, 0.05)) * i / 4), 2) for i in range(5)]
    for n in range(60):
        y, z, f, v = random.uniform(-0.5, 0.5), random.uniform(0.10, 0.7), random.random(), random.uniform(0.35, 0.6)
        o = bola(sc, 0.022, aire[n % 5], None, 8)
        for k in range(8 * FPS + 1):
            x = (f + v * k / FPS) % 1 * 4 - 2
            clave(o, "location", k / FPS, s + Vector((x, y + 0.06 * math.sin(4 * x + n), lado * (z + 0.12 * math.exp(-(x * 3) ** 2)))))
    for nombre, y, col, fn in (("Temperatura", 0.60, (1.0, 0.3, 0.08), lambda u: 0.5 * u + 0.05 * math.sin(14 * u)), ("Presión", -0.66, (0.15, 0.6, 1.0), lambda u: 0.6 * u * u + 0.03 * math.sin(20 * u))):
        m = mat(f"curva_{nombre}", col, 3)
        rotulo(sc, cam, nombre, 0, y + 0.15, 0.042, m)
        o = linea(sc, [(-1 + 2 * k / 60, fn(k / 60) - 0.3, 0) for k in range(61)], 0.03, m)
        anclado(cam, o, 0, y, 0.36)
        dibuja(o, 1.0, 7.2)
        rotulo(sc, cam, "datos de ejemplo", 0, y - 0.15, 0.020, mat("claro", BLANCO, 2))


def t07():                                                                  # la onda calculada, como volumen (EEVEE)
    sc, cam, foco = toma("t07", 6.5, NOCHE, 35)
    sc.render.engine = "BLENDER_EEVEE"
    sc.eevee.taa_render_samples = 16
    sc.eevee.volumetric_tile_size = "8"
    sc.eevee.volumetric_samples = 96
    sc.eevee.use_volume_custom_range = True
    sc.eevee.volumetric_start, sc.eevee.volumetric_end = 60, 330
    cansat(sc)[0].location.z = CZ - 2.76                                    # el centro del cálculo es la placa OBCC, W = 27,6 mm
    for signo, col in (("pos", ROJO), ("neg", AZUL)):
        v = bpy.data.volumes.new(signo)
        v.filepath = os.path.join(BUILD, "vdb", f"{signo}_001.vdb")
        v.is_sequence, v.frame_duration, v.frame_start, v.sequence_mode = True, 24, 1, "REPEAT"
        m = bpy.data.materials.new("onda_" + signo)
        m.use_nodes = True
        nt = m.node_tree
        nt.nodes.clear()
        p, s, a = nt.nodes.new("ShaderNodeVolumePrincipled"), nt.nodes.new("ShaderNodeOutputMaterial"), nt.nodes.new("ShaderNodeAttribute")
        a.attribute_name = "density"
        e, d = nt.nodes.new("ShaderNodeMath"), nt.nodes.new("ShaderNodeMath")
        e.operation = d.operation = "MULTIPLY"
        e.inputs[1].default_value, d.inputs[1].default_value = 0.028, 0.035
        nt.links.new(a.outputs["Fac"], e.inputs[0])
        nt.links.new(a.outputs["Fac"], d.inputs[0])
        p.inputs["Color"].default_value = (0, 0, 0, 1)
        p.inputs["Density Attribute"].default_value = ""
        nt.links.new(d.outputs[0], p.inputs["Density"])
        p.inputs["Emission Color"].default_value = (*col, 1)
        nt.links.new(e.outputs[0], p.inputs["Emission Strength"])
        nt.links.new(p.outputs[0], s.inputs["Volume"])
        v.materials.append(m)
        pon(sc, bpy.data.objects.new("onda_" + signo, v))
    foco.location = (0, 0, 0)
    for k in range(0, int(6.5 * FPS) + 1, 6):
        a = 1.1 + 0.13 * k / FPS
        clave(cam, "location", k / FPS, (168 * math.cos(a), 168 * math.sin(a), 54))
    clave(cam.data, "lens", 0, 70)
    clave(cam.data, "lens", 2.5, 35)


def t08():                                                                  # la señal llega a tierra
    sc, cam, foco = toma("t08", 5.5, CIELO, 28)
    terreno(sc)
    e, pan = estacion(sc, (0, 0, 0), math.radians(180))
    c, _ = cansat(sc)
    c.scale = (2.2,) * 3                                                    # agrandado para que se lea
    pos = Vector((-190, -260, 430))
    for k in range(int(5.5 * FPS) + 1):
        clave(c, "location", k / FPS, pos - Vector((0, 0, 5 * k / FPS)))
        clave(c, "rotation_euler", k / FPS, giro(k / FPS + 6))
    n = 7
    for i in range(n):                                                      # frentes de onda esféricos que se apagan
        m = mat(f"frente{i}", ROJO if i % 2 else AZUL, 0.5, 0.06)
        o = bola(sc, 1, m, None, 40)
        o.location = pos
        t = 0.25 + i * 0.45
        clave(o, "scale", t, (5,) * 3)
        clave(o, "scale", t + 2.2, (640,) * 3)
        visible(o, t, t + 2.2)
    datos_pantalla(sc, pan, 2.3)
    clave(cam, "location", 0, (120, 420, 90))
    clave(cam, "location", 5.5, (-20, 200, 80))
    clave(foco, "location", 0, (-90, -80, 230))
    clave(foco, "location", 2.0, (-80, -60, 200))
    clave(foco, "location", 5.5, (-38, 0, 72))


def t09():                                                                  # paracaídas: puerta, tela, tirón, inflado
    sc, cam, foco = toma("t09", 11, CIELO, 40)
    terreno(sc, -5200)
    c, G = cansat(sc)
    for g in ("puerta_giratoria", "palanca", "m2_eje"):
        clave(G[g][0], "rotation_euler", 1.6, (0, 0, 0))
        clave(G[g][0], "rotation_euler", 3.6, (0, 0, math.radians(178)))
    paracaidas(sc, c, [(0, "plegado"), (3.7, "plegado"), (4.6, "fuera"), (5.7, "estirado"), (6.4, "medio"), (7.3, "rebote"), (8.1, "abierto")])
    for k in range(11 * FPS + 1):
        t = k / FPS
        a = 0.10 * math.exp(-max(0, t - 5.7) * 0.5)
        clave(c, "rotation_euler", t, (a * math.sin(1.7 * t), a * math.cos(1.3 * t), 0.25))
        clave(c, "location", t, (0, 0, 5 * math.exp(-((t - 6.9) / 0.5) ** 2)))      # tirón
    clave(cam, "location", 0, (8, 27, 17))
    clave(cam, "location", 3.7, (6, 25, 16))
    clave(cam, "location", 6.2, (22, 96, 26))
    clave(cam, "location", 11, (-18, 104, 6))
    clave(foco, "location", 0, (0, 0, 3))
    clave(foco, "location", 3.7, (0, 0, 4))
    clave(foco, "location", 6.2, (0, 0, 18))
    clave(foco, "location", 11, (0, 0, 17))
    viento(sc, 0, 6.6, 11, 90, 60, 110)
    viento(sc, 6.6, 11, 22, 90, 40, 34)


def t10():                                                                  # baja y toca tierra junto a la estación
    sc, cam, foco = toma("t10", 5, CIELO, 28)
    terreno(sc)
    e, pan = estacion(sc, (60, -60, 0), math.radians(180))
    datos_pantalla(sc, pan, 0.0)
    c, G = cansat(sc)
    for g in ("puerta_giratoria", "palanca", "m2_eje"):
        G[g][0].rotation_euler.z = math.radians(178)
    paracaidas(sc, c, [(0, "abierto"), (3.05, "abierto"), (4.3, "caido")])
    for k in range(5 * FPS + 1):
        t = k / FPS
        q = max(0, 3 - t)
        clave(c, "location", t, (-28, 40, CZ + 190 * q))
        clave(c, "rotation_euler", t, (0.10 * math.sin(2.2 * t) * min(1, q), 0.09 * math.cos(1.8 * t) * min(1, q), 2.6))
    clave(cam, "location", 0, (10, 330, 34))
    clave(cam, "location", 5, (0, 190, 30))
    clave(foco, "location", 0, (-20, 0, 330))
    clave(foco, "location", 1.4, (-20, 0, 210))
    clave(foco, "location", 3.0, (-6, 0, 42))
    clave(foco, "location", 5, (-6, 0, 30))


def t11():                                                                  # cierre: se separa en partes; el logo va encima
    sc, cam, foco = toma("t11", 4, (0.05, 0.06, 0.08), 50)
    c, G = cansat(sc)
    sube = dict(cuna=9, puerta_giratoria=9, palanca=5, m2_eje=7, m3_cuna=7, cubierta=5, m2_orejas=3.5, servo=3, bahia=0.5, m3_radiales=0.5,
                m3_bahia_cuerpo=-1, cuerpo=-4, m3_trasera=-4, trasera=-4, tapa_frontal=-4, m3_frente=-4, pds=-4, obcc=-4, sensores=-4, bateria=-4)
    frente = dict(tapa_frontal=7, m3_frente=8.5, puerta_giratoria=6, trasera=-6, m3_trasera=-7)
    lado = dict(pds=8, obcc=8, sensores=8, bateria=8)
    for g, (e, _) in G.items():
        clave(e, "location", 0.2, (lado.get(g, 0) * 1.0, frente.get(g, 0), sube[g] - CZ))
        clave(e, "location", 2.2, (0, 0, -CZ))
    clave(c, "rotation_euler", 0, (0, 0, -0.9))
    clave(c, "rotation_euler", 4, (0, 0, 0.3))
    foco.location = (0, 0, 1.5)
    clave(cam, "location", 0, (0, 70, 14))
    clave(cam, "location", 4, (0, 46, 8))


TOMAS = [t01, t02, t03, t04, t05, t06, t07, t08, t09, t10, t11]


def main():
    arg = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    val = lambda k, d: arg[arg.index(k) + 1] if k in arg else d
    ped = val("--render", "todas")
    ped = [f.__name__ for f in TOMAS] if ped == "todas" else ped.split(",")
    bpy.ops.wm.read_factory_settings(use_empty=True)
    FUENTES.update(cargar())
    bpy.context.preferences.edit.keyframe_new_interpolation_type = "BEZIER"
    for f in TOMAS:
        if f.__name__ in ped:
            f()
    color_vista()
    if "--guardar" in arg:
        bpy.data.orphans_purge(do_recursive=True)
        for x in [i for i in bpy.data.images if i.source == "FILE" and not i.packed_file] + [f for f in bpy.data.fonts if f.filepath != "<builtin>" and not f.packed_file]:
            x.pack()                                                       # los .vdb van aparte
        bpy.ops.wm.save_as_mainfile(filepath=os.path.join(BUILD, "reel.blend"), compress=True)
        for v in bpy.data.volumes:
            v.filepath = f"//vdb/{v.name}_001.vdb"
        bpy.ops.wm.save_mainfile(compress=True)
    cuadros = [int(x) for x in val("--cuadros", "").split(",") if x]
    for n in ped:
        sc = bpy.context.window.scene = bpy.data.scenes[n]                  # solo la escena activa se anima
        sc.render.resolution_percentage = round(int(val("--alto", 960)) / 19.2)
        for k in cuadros or range(1, sc.frame_end + 1, int(val("--paso", 2))):
            if k > sc.frame_end:
                continue
            sc.frame_set(k)
            sc.render.filepath = os.path.join(BUILD, "reel", f"{n}_{k:04d}.png")
            bpy.ops.render.render(write_still=True, scene=n)
        print("listo", n, flush=True)


if __name__ == "__main__":
    main()
