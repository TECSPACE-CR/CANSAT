"""Arma render/build/cansat.blend: escenas `portada`, `despiece`, `explosionada` (axial), `electronica`, `detalle`, `post` (4:5) e `historia` (9:16).
Usa las colecciones de placas.blend y mecanica.blend; lo que falte se sustituye por STL o cajas.
  blender -b --python render/escena.py -- [--prueba portada,despiece,explosionada,electronica,detalle,post,historia] [--ancho 900] [--muestras 32]
1 unidad = 10 mm. Guarda render/build/anclas.json (posiciones relativas en la imagen) para rotulos.py."""
import json
import math
import os
import sys
import bpy
import numpy as np
from bpy_extras.object_utils import world_to_camera_view
from mathutils import Matrix, Vector

RENDER = os.path.dirname(os.path.abspath(__file__))
RAIZ, BUILD = os.path.dirname(RENDER), os.path.join(RENDER, "build")
PLACAS = ["pds", "obcc", "sensores", "trasera"]
MECANICA = ["cuerpo", "bahia", "tapa_frontal", "cubierta", "cuna", "puerta_giratoria", "servo", "palanca", "bateria",
            "m3_bahia_cuerpo", "m3_trasera", "m3_frente", "m3_radiales", "m3_cuna", "m2_orejas", "m2_eje"]

# Despiece: columnas en el plano de la imagen, de arriba abajo en orden de montaje
COLUMNAS = [["cuna", "m2_eje", "palanca", "puerta_giratoria", "cubierta", "servo"],
            ["bahia", "m3_bahia_cuerpo", "cuerpo", "tapa_frontal"],
            ["trasera", "sensores", "obcc", "pds", "bateria"]]
AL_LADO = {"m3_cuna": ("cubierta", -4), "m2_orejas": ("servo", -6)}                   # (pieza a cuya derecha van, altura relativa en mm)
# Tornillos que siguen a su pieza: separación en mm sobre los ejes del CanSat, y radial
SIGUEN = {"m3_radiales": ("bahia", (0, 0, 0)), "m3_frente": ("tapa_frontal", (0, 10, 0)), "m3_trasera": ("trasera", (0, 20, 0))}
RADIAL = {"m3_radiales": 13, "m3_frente": 11}
ABIERTA = ("puerta_giratoria", "palanca", "m2_eje")     # van giradas 120° (compuerta abierta)


# ---------------------------------------------------------------- materiales y mallas
def material(nombre, color, rugoso=0.45, metal=0.0, **extra):
    m = bpy.data.materials.get(nombre)
    if m:
        return m
    m = bpy.data.materials.new(nombre)
    m.use_nodes = True
    p = m.node_tree.nodes["Principled BSDF"]
    p.inputs["Base Color"].default_value = (*color, 1)
    p.inputs["Roughness"].default_value = rugoso
    p.inputs["Metallic"].default_value = metal
    for k, v in extra.items():
        p.inputs[k.replace("_", " ")].default_value = v
    return m


def suaviza(me):
    me.polygons.foreach_set("use_smooth", [True] * len(me.polygons))
    me.set_sharp_from_angle(angle=math.radians(35))


def objeto(nombre, verts, caras, mat):
    me = bpy.data.meshes.new(nombre)
    me.from_pydata(verts, [], caras)
    me.materials.append(mat)
    me.update()
    return bpy.data.objects.new(nombre, me)


def caja(nombre, mat, u0, u1, v0, v1, w0, w1):
    """Caja dada en mm."""
    v = [(x / 10, y / 10, z / 10) for z in (w0, w1) for y in (v0, v1) for x in (u0, u1)]
    c = [(0, 2, 3, 1), (4, 5, 7, 6), (0, 1, 5, 4), (2, 6, 7, 3), (0, 4, 6, 2), (1, 3, 7, 5)]
    return objeto(nombre, v, c, mat)


def cilindro(nombre, mat, r, w0, w1, u=0, v=0, a0=0, a1=360, r_int=0.0, n=96):
    """Cilindro, tubo o sector de tubo (mm)."""
    if a1 - a0 >= 360 and not r_int:
        r_int = 0.01
    k = max(8, int(n * (a1 - a0) / 360))
    verts, caras = [], []
    for i in range(k + 1):
        a = math.radians(a0 + (a1 - a0) * i / k)
        for rad, w in ((r, w0), (r, w1), (max(r_int, 0.01), w1), (max(r_int, 0.01), w0)):
            verts.append(((u + rad * math.cos(a)) / 10, (v + rad * math.sin(a)) / 10, w / 10))
    for i in range(k):
        for j in range(4):
            a, b = 4 * i + j, 4 * i + (j + 1) % 4
            caras.append((a, a + 4, b + 4, b))
    caras += [(0, 1, 2, 3), (4 * k + 3, 4 * k + 2, 4 * k + 1, 4 * k)]
    o = objeto(nombre, verts, caras, mat)
    suaviza(o.data)
    return o


def stl(nombre, ruta, mat, subir=0.0):
    bpy.ops.wm.stl_import(filepath=ruta)
    o = bpy.context.selected_objects[0]
    o.data.transform(Matrix.Translation((0, 0, subir / 10)) @ Matrix.Scale(0.1, 4))
    o.matrix_world = Matrix()
    o.data.materials.clear()
    o.data.materials.append(mat)
    suaviza(o.data)
    for c in list(o.users_collection):
        c.objects.unlink(o)
    o.name = nombre
    return o


# ---------------------------------------------------------------- sustitutos
def sustituto(g):
    petg = material("s_petg", (0.035, 0.038, 0.045), 0.42)
    nar = material("s_naranja", (0.8, 0.17, 0.008), 0.38)
    verde = material("s_verde", (0.035, 0.24, 0.08), 0.4)
    claro = material("s_claro", (0.22, 0.48, 0.28), 0.4)
    negro = material("s_negro", (0.015, 0.015, 0.017), 0.35, 0.8)
    acero = material("s_acero", (0.55, 0.55, 0.57), 0.28, 1.0)
    pcb = material("s_pcb", (0.008, 0.11, 0.04), 0.3)
    chip = material("s_chip", (0.02, 0.02, 0.022), 0.5)
    oro = material("s_oro", (0.83, 0.6, 0.22), 0.25, 1.0)
    exo = os.path.join(RAIZ, "mecanica", "exo")
    piso = {"pds": 16.0, "obcc": 27.6, "sensores": 39.2}
    if g in piso:
        w = piso[g]
        o = [caja("placa", pcb, -22, 22, -22.6, 22.4, w, w + 1.6)]
        o += [caja(f"chip{i}", chip if i % 3 else acero, x, x + 7, y, y + 6, w + 1.6, w + 3.4)
              for i, (x, y) in enumerate((x, y) for x in (-17, -4, 9) for y in (-13, 2))]
        o += [caja(f"pad{i}", oro, -19 + i * 4, -17 + i * 4, -22, -19, w + 1.6, w + 1.9) for i in range(10)]
        if g == "obcc":
            o.append(caja("lora", acero, -10, 6, -8, 8, w - 2.1, w))
        if g == "sensores":
            o.append(caja("gps", material("s_blanco", (0.7, 0.7, 0.68), 0.5), -13, 5, -3, 15, w + 1.6, w + 8))
        return o
    if g == "trasera":
        return [caja("trasera", pcb, -14, 14, -26.2, -24.6, 6.55, 71.55)] + \
               [caja(f"j{i}", chip, -8, 8, -24.6, -18, w, w + 5) for i, w in enumerate((18, 29.6, 41.2))]
    if g == "cuerpo":
        return [stl("cuerpo", os.path.join(exo, "cuerpo.stl"), petg)]
    if g == "tapa_frontal":
        return [stl("tapa_frontal", os.path.join(exo, "puerta.stl"), nar, 4.1)]
    if g == "bahia":
        o = stl("bahia", os.path.join(exo, "bahia.stl"), petg, 50.8)
        import bmesh
        bm = bmesh.new()
        bm.from_mesh(o.data)
        r = bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], plane_co=(0, 0, 8.18),
                                   plane_no=(0, 0, 1), clear_outer=True)
        bmesh.ops.holes_fill(bm, edges=[e for e in r["geom_cut"] if isinstance(e, bmesh.types.BMEdge) and e.is_boundary])
        bm.to_mesh(o.data)
        bm.free()
        return [o]
    if g == "cubierta":
        return [cilindro("cubierta", claro, 30.7, 76.9, 82), ]
    if g == "cuna":
        return [cilindro("cuna", verde, 30.4, 86.5, 119.6, r_int=28.8, a0=178, a1=362),
                cilindro("piso", verde, 30.4, 86.5, 88.3), cilindro("techo", verde, 8.2, 117.2, 122)]
    if g == "puerta_giratoria":
        return [cilindro("puerta", nar, 33, 82.2, 122, r_int=30.9, a0=0, a1=180),
                cilindro("tapa", nar, 31.4, 120, 122, a0=0, a1=180), cilindro("cubo", nar, 10.6, 82.2, 85.9)]
    if g == "servo":
        azul = material("s_azul", (0.008, 0.07, 0.45), 0.25)
        return [caja("servo", azul, -6, 6, -6, 16, 54, 77), caja("orejas", azul, -6, 6, -11, 21, 70, 72.5)]
    if g == "palanca":
        return [caja("palanca", material("s_blanco", (0.7, 0.7, 0.68), 0.5), -3, 3, -3, 18, 90, 91.6)]
    if g == "bateria":
        return [caja("bateria", material("s_lipo", (0.45, 0.47, 0.5), 0.32, 0.9), -8.1, 16.9, -18.6, 21.4, 4, 12)]
    pos = {"m3_bahia_cuerpo": [(-25.8, -8, 54), (25.8, -8, 54), (25.8, 7.5, 54)],
           "m3_trasera": [(u, -24.6, w) for u in (-5, 5) for w in (10.5, 67.5)],
           "m3_frente": [(29.8 * math.cos(math.radians(a)), 29.8 * math.sin(math.radians(a)), w)
                         for a, w in ((40, 54.6), (90, 54.6), (140, 54.6), (25, 8.5), (155, 8.5))],
           "m3_radiales": [(29.8 * math.cos(math.radians(a)), 29.8 * math.sin(math.radians(a)), 72.3) for a in (90, 210, 330)],
           "m3_cuna": [(25.4 * math.cos(math.radians(a)), 25.4 * math.sin(math.radians(a)), 79) for a in (235, 270, 305)],
           "m2_orejas": [(0, -8.8, 70), (0, 19, 70)], "m2_eje": [(0, 0, 92)]}[g]
    o = []
    for i, (u, v, w) in enumerate(pos):
        m = acero if g.startswith("m2") else negro
        r = 1.8 if g.startswith("m2") else 2.75
        c = cilindro(f"{g}{i}", m, r, -1.5, 1.5)
        e = cilindro(f"{g}{i}c", m, r * 0.55, -7.5, -1.5)
        if g in ("m3_frente", "m3_radiales", "m3_trasera"):   # eje horizontal, punta hacia dentro
            d = Vector((u, v, 0)).normalized() if g != "m3_trasera" else Vector((0, 1, 0))
            rot = d.to_track_quat("Z", "Y").to_matrix().to_4x4()
        else:
            rot = Matrix.Rotation(math.pi, 4, "X") if g in ("m3_cuna", "m2_orejas") else Matrix()
        for q in (c, e):
            q.data.transform(Matrix.Translation((u / 10, v / 10, w / 10)) @ rot)
        o += [c, e]
    return o


def cargar():
    """Devuelve {grupo: [objetos originales]} desde los .blend reales o, si faltan, sustitutos."""
    fuentes, origen = {}, {}
    for archivo, grupos in (("placas", PLACAS), ("mecanica", MECANICA)):
        ruta = os.path.join(BUILD, archivo + ".blend")
        if os.path.exists(ruta):
            with bpy.data.libraries.load(ruta, link=False) as (hay, pide):
                pide.collections = [g for g in grupos if g in hay.collections]
                nombres = list(pide.collections)
            for n, col in zip(nombres, pide.collections):
                if col and col.all_objects:
                    fuentes[n], origen[n] = list(col.all_objects), archivo
        for g in grupos:
            if g not in fuentes:
                fuentes[g], origen[g] = sustituto(g), "sustituto"
    for g, o in origen.items():
        print(f"  {g:17s} {o:9s} {len(fuentes[g])} objetos")
    return fuentes


# ---------------------------------------------------------------- instancias por escena
def grupo(sc, fuentes, g, sufijo=""):
    """Copia los objetos del grupo (mallas compartidas) bajo un Empty propio de la escena."""
    col = bpy.data.collections.new(f"{sc.name}.{g}{sufijo}")
    sc.collection.children.link(col)
    eje = bpy.data.objects.new(f"EJE_{g}{sufijo}.{sc.name}", None)
    eje.empty_display_size = 0.3
    col.objects.link(eje)
    copias = {o: o.copy() for o in fuentes[g] if not (o.type == "EMPTY" and o.name.startswith("EJE_"))}
    for o, c in copias.items():
        col.objects.link(c)
        if o.parent in copias:
            c.parent = copias[o.parent]
        else:                                    # hijo directo del EJE_ original (en el origen)
            c.parent = eje
            c.matrix_parent_inverse = Matrix()
            c.matrix_basis = o.matrix_parent_inverse @ o.matrix_basis
    return eje, list(copias.values())


def puntos(objs, por_objeto=400):
    """Muestra de vértices en el mundo (N x 3)."""
    res = []

    def agrega(o, m):
        if o.type == "MESH" and len(o.data.vertices):
            a = np.empty(len(o.data.vertices) * 3, np.float32)
            o.data.vertices.foreach_get("co", a)
            a = a.reshape(-1, 3)
            ext = np.unique(np.concatenate([a.argmin(0), a.argmax(0)]))
            a = np.concatenate([a[::max(1, len(a) // por_objeto)], a[ext]])
            m = np.array(m, np.float32)
            res.append(a @ m[:3, :3].T + m[:3, 3])
        elif o.instance_type == "COLLECTION" and o.instance_collection:
            for h in o.instance_collection.all_objects:
                agrega(h, m @ h.matrix_world)

    for o in objs:
        agrega(o, o.matrix_world)
    return np.concatenate(res) if res else np.zeros((1, 3))


# ---------------------------------------------------------------- estudio
def direccion(az, el):
    """az desde el frente (+V) hacia +U; el sobre el horizonte. Grados."""
    a, e = math.radians(az), math.radians(el)
    return Vector((math.sin(a) * math.cos(e), math.cos(a) * math.cos(e), math.sin(e)))


def camara(sc, pts, az, el, lente, margen, foco=None, diametro=0.0):
    """Encaja los puntos con márgenes (izq, der, arriba, abajo) como fracción de la imagen."""
    W, H = sc.render.resolution_x, sc.render.resolution_y
    d = direccion(az, el)
    rot = d.to_track_quat("Z", "Y")
    der, arr = rot @ Vector((1, 0, 0)), rot @ Vector((0, 1, 0))
    t = 18.0 / lente                             # tangente de medio ángulo en el lado largo (sensor 36 mm)
    tx, ty = (t, t * H / W) if W >= H else (t * W / H, t)
    x, y, z = pts @ np.array(der), pts @ np.array(arr), pts @ np.array(d)

    def eje(u, tan, m0, m1):
        a, b = tan * (1 - 2 * m1), tan * (1 - 2 * m0)    # semiángulos útiles hacia + y hacia -
        lim = lambda D: (np.max(u - a * (D - z)), np.min(u + b * (D - z)))
        D = (np.max(u + a * z) - np.min(u - b * z)) / (a + b)
        return D, lim
    Dx, limx = eje(x, tx, margen[0], margen[1])
    Dy, limy = eje(y, ty, margen[3], margen[2])
    D = max(Dx, Dy)
    cx, cy = sum(limx(D)) / 2, sum(limy(D)) / 2
    cam = bpy.data.cameras.new("cam_" + sc.name)
    cam.lens, cam.sensor_width, cam.sensor_fit = lente, 36, "AUTO"
    cam.clip_start, cam.clip_end = 0.5, 5000
    o = bpy.data.objects.new("cam_" + sc.name, cam)
    o.location = der * float(cx) + arr * float(cy) + d * float(D)
    o.rotation_mode, o.rotation_quaternion = "QUATERNION", rot
    sc.collection.objects.link(o)
    sc.camera = o
    if diametro:
        cam.dof.use_dof = True
        cam.dof.focus_distance = (o.location - Vector(foco)).dot(d)
        cam.dof.aperture_fstop = (lente / 1000) / diametro
        cam.dof.aperture_blades = 9
    return o


def mundo():
    w = bpy.data.worlds.new("estudio")
    w.use_nodes = True
    n, l = w.node_tree.nodes, w.node_tree.links
    tc = n.new("ShaderNodeTexCoord")
    sep = n.new("ShaderNodeSeparateXYZ")
    r = n.new("ShaderNodeValToRGB")
    l.new(tc.outputs["Generated"], sep.inputs[0])
    l.new(sep.outputs["Z"], r.inputs[0])
    e = r.color_ramp.elements
    e[0].position, e[0].color = 0.0, (0.012, 0.012, 0.013, 1)
    e[1].position, e[1].color = 0.9, (0.09, 0.095, 0.105, 1)
    l.new(r.outputs[0], n["Background"].inputs["Color"])
    return w


def mundo_claro():
    """Fondo de estudio gris claro en coordenadas de imagen; para la luz, un entorno gris suave."""
    w = bpy.data.worlds.new("estudio_claro")
    w.use_nodes = True
    n, l = w.node_tree.nodes, w.node_tree.links
    tc, sep, largo = n.new("ShaderNodeTexCoord"), n.new("ShaderNodeSeparateXYZ"), n.new("ShaderNodeVectorMath")
    resta = n.new("ShaderNodeVectorMath")
    resta.operation, largo.operation = "SUBTRACT", "LENGTH"
    resta.inputs[1].default_value = (0.5, 0.62, 0)
    l.new(tc.outputs["Window"], resta.inputs[0])
    l.new(resta.outputs[0], largo.inputs[0])

    def rampa(entrada, a, b, pa, pb):
        r = n.new("ShaderNodeValToRGB")
        r.color_ramp.interpolation = "EASE"
        e = r.color_ramp.elements
        e[0].position, e[0].color, e[1].position, e[1].color = pa, a, pb, b
        l.new(entrada, r.inputs[0])
        return r.outputs[0]

    fondo, ambiente = n["Background"], n.new("ShaderNodeBackground")
    l.new(rampa(largo.outputs["Value"], (1.25, 1.27, 1.3, 1), (0.42, 0.44, 0.47, 1), 0.05, 0.8), fondo.inputs["Color"])
    l.new(tc.outputs["Generated"], sep.inputs[0])
    l.new(rampa(sep.outputs["Z"], (0.12, 0.12, 0.13, 1), (0.55, 0.57, 0.6, 1), 0.0, 0.9), ambiente.inputs["Color"])
    camino, mezcla = n.new("ShaderNodeLightPath"), n.new("ShaderNodeMixShader")
    l.new(camino.outputs["Is Camera Ray"], mezcla.inputs[0])
    l.new(ambiente.outputs[0], mezcla.inputs[1])
    l.new(fondo.outputs[0], mezcla.inputs[2])
    l.new(mezcla.outputs[0], n["World Output"].inputs["Surface"])
    return w


def ciclorama(sc, az, z, fondo, ancho):
    """Suelo que se curva en pared detrás del objeto."""
    R = fondo * 0.8
    perfil = [(-ancho * 3, 0)] + [(fondo + R * math.sin(a), R - R * math.cos(a)) for a in np.linspace(0, math.pi / 2, 24)]
    perfil.append((fondo + R, ancho * 4))
    n = len(perfil)
    verts = [(x, y, h) for x in (-ancho * 3, ancho * 3) for y, h in perfil]
    mat = material("ciclorama", (0.016, 0.017, 0.019), 0.36, Specular_IOR_Level=0.35)
    o = objeto("ciclorama." + sc.name, verts, [(i, i + 1, i + n + 1, i + n) for i in range(n - 1)], mat)
    suaviza(o.data)
    degradado(mat)
    o.location.z = z
    o.rotation_euler.z = math.pi - math.radians(az)        # +Y local = alejándose de la cámara
    sc.collection.objects.link(o)


def degradado(mat):
    """Halo de estudio en coordenadas de la imagen: carbón detrás del objeto, casi negro en los bordes."""
    n, l = mat.node_tree.nodes, mat.node_tree.links
    p = n["Principled BSDF"]
    if p.inputs["Emission Color"].is_linked:
        return
    tc, resta, escala, largo = (n.new(t) for t in ("ShaderNodeTexCoord", "ShaderNodeVectorMath", "ShaderNodeVectorMath",
                                                   "ShaderNodeVectorMath"))
    resta.operation, escala.operation, largo.operation = "SUBTRACT", "MULTIPLY", "LENGTH"
    resta.inputs[1].default_value = (0.5, 0.62, 0)
    escala.inputs[1].default_value = (1.5, 1.35, 0)
    rampa = n.new("ShaderNodeValToRGB")
    rampa.color_ramp.interpolation = "EASE"
    e = rampa.color_ramp.elements
    e[0].position, e[0].color = 0.0, (0.026, 0.029, 0.036, 1)
    e[1].position, e[1].color = 0.95, (0, 0, 0, 1)
    l.new(tc.outputs["Window"], resta.inputs[0])
    l.new(resta.outputs[0], escala.inputs[0])
    l.new(escala.outputs[0], largo.inputs[0])
    l.new(largo.outputs["Value"], rampa.inputs[0])
    l.new(rampa.outputs[0], p.inputs["Emission Color"])
    p.inputs["Emission Strength"].default_value = 1.0


def luces(sc, az, centro, S, grupos, fuerza=1.0, areas=(), paneles=(), principal=(-42, 42, 6.5)):
    """Áreas y paneles invisibles a cámara, relativos al azimut de la cámara. S = radio de la escena."""
    D = S * 3.2
    solo = bpy.data.collections.new("receptores." + sc.name)     # sin el suelo: ahí no dejan manchas
    for _, objs in grupos.values():
        for o in objs:
            solo.objects.link(o)

    def area(nombre, a, el, E, sx, sy, color=(1, 1, 1), suelo=False):
        d = direccion(az + a, el)
        l = bpy.data.lights.new(nombre, "AREA")
        l.shape, l.size, l.size_y, l.color = "RECTANGLE", sx * S, sy * S, color
        l.energy = E * fuerza * D * D
        o = bpy.data.objects.new(f"{nombre}.{sc.name}", l)
        o.location = centro + d * D
        o.rotation_mode, o.rotation_quaternion = "QUATERNION", d.to_track_quat("Z", "Y")
        o.visible_camera = False
        if not suelo:
            o.light_linking.receiver_collection = solo
        sc.collection.objects.link(o)

    area("principal", *principal, 2.0, 2.0, (1.0, 0.96, 0.92), suelo=True)
    area("contra_der", 140, 30, 9.0, 0.35, 2.6, (0.86, 0.91, 1.0))
    area("contra_izq", -132, 22, 5.0, 0.35, 2.6)
    area("relleno", 58, 14, 0.9, 2.2, 2.2, (0.9, 0.93, 1.0), suelo=True)
    area("cenital", 10, 80, 2.0, 2.4, 1.2, suelo=True)
    for i, q in enumerate(areas):
        area(f"extra{i}", *q)

    def panel(a, el, fuerza_e, ancho, alto):
        m = bpy.data.materials.new("panel")
        m.use_nodes = True
        nt = m.node_tree
        e = nt.nodes.new("ShaderNodeEmission")
        e.inputs["Strength"].default_value = fuerza_e
        nt.links.new(e.outputs[0], nt.nodes["Material Output"].inputs["Surface"])
        d = direccion(az + a, el)
        sx, sy = ancho * S / 2, alto * S / 2
        o = objeto("panel." + sc.name, [(-sx, -sy, 0), (sx, -sy, 0), (sx, sy, 0), (-sx, sy, 0)], [(0, 1, 2, 3)], m)
        o.location = centro + d * D * 1.1
        o.rotation_mode, o.rotation_quaternion = "QUATERNION", d.to_track_quat("Z", "Y")
        o.visible_camera = o.visible_shadow = o.visible_diffuse = False
        o.light_linking.receiver_collection = solo
        sc.collection.objects.link(o)

    panel(-75, 15, 0.7, 0.8, 2.5)
    panel(80, 25, 0.45, 0.6, 2.5)
    panel(15, 62, 0.35, 2.5, 0.8)
    for q in paneles:
        panel(*q)


def nueva(nombre, ancho, alto, w):
    sc = bpy.data.scenes.new(nombre)
    sc.render.engine = "CYCLES"
    sc.render.resolution_x, sc.render.resolution_y = ancho, alto
    sc.render.image_settings.file_format = "PNG"
    sc.render.image_settings.color_depth = "16"
    sc.cycles.samples, sc.cycles.use_adaptive_sampling, sc.cycles.adaptive_threshold = 768, True, 0.015
    sc.cycles.use_denoising = True
    sc.cycles.denoiser = "OPENIMAGEDENOISE"
    sc.cycles.denoising_input_passes = "RGB_ALBEDO_NORMAL"
    sc.cycles.max_bounces = 8
    sc.cycles.sample_clamp_indirect = 8
    sc.view_settings.view_transform = "AgX"
    sc.view_settings.look = "AgX - Medium High Contrast"
    sc.world = w
    return sc


def anclas(sc, grupos):
    """Caja, vértices de muestra y centro de cada objeto, en coordenadas de imagen 0..1 (origen arriba-izquierda)."""
    def proy(p):
        q = world_to_camera_view(sc, sc.camera, Vector(p))
        return [round(q.x, 5), round(1 - q.y, 5)]
    res = {}
    for g, (_, objs) in grupos.items():
        p = puntos(objs, 200)
        p2 = np.array([proy(v) for v in p[::max(1, len(p) // 3000)]])
        res[g] = {"caja": [*p2.min(0).tolist(), *p2.max(0).tolist()], "puntos": p2[::max(1, len(p2) // 1200)].tolist(),
                  "centros": [proy(puntos([o], 30).mean(0)) for o in objs if o.type == "MESH"]}
        if sc.name == "despiece":
            res[g]["piezas"] = [[proy(v) for v in puntos([o], 500)] for o in objs if o.type == "MESH"]
    return res


# ---------------------------------------------------------------- las tres escenas
def portada(fuentes, w):
    sc = nueva("portada", 2400, 3000, w)
    sc.view_settings.exposure = 0.3
    G = {g: grupo(sc, fuentes, g) for g in PLACAS + MECANICA}
    sc.view_layers[0].update()
    p = np.concatenate([puntos(o) for _, o in G.values()])
    az = 34
    camara(sc, p, az, 15, 135, (0.13, 0.13, 0.17, 0.06), foco=direccion(az, 0) * 2.6 + Vector((0, 0, 5)), diametro=0.9)
    c = Vector(((p.min(0) + p.max(0)) / 2).tolist())
    ciclorama(sc, az, float(p[:, 2].min()) - 0.004, 24, 40)
    suelo = sc.collection.objects["ciclorama.portada"].data       # material propio: sin el reflejo rojizo del naranja
    suelo.materials[0] = suelo.materials[0].copy()
    pr = suelo.materials[0].node_tree.nodes["Principled BSDF"]
    pr.inputs["Specular IOR Level"].default_value, pr.inputs["Roughness"].default_value = 0.08, 0.6
    pr.inputs["Specular Tint"].default_value = (0.35, 0.55, 1.0, 1)
    luces(sc, az, c, 9, G, 0.8, principal=(-58, 32, 11.0),
          areas=((-112, 12, 9.0, 0.12, 2.8), (112, 14, 5.0, 0.12, 2.8, (0.85, 0.91, 1.0)),
                                              (-16, 6, 1.1, 0.35, 0.5)),     # último: brillo dentro de las ventanas USB
          paneles=((-68, 6, 3.5, 0.5, 2.2), (32, 6, 2.0, 0.5, 2.2)))
    return sc, G


def piezas_sueltas(sc, fuentes):
    """Todos los grupos, con los tornillos radiales separados del eje y la compuerta girada 120°."""
    G = {g: grupo(sc, fuentes, g) for g in PLACAS + MECANICA}
    sc.view_layers[0].update()
    for g, (eje, objs) in G.items():
        if g in RADIAL:                          # cada tornillo se aleja del eje del cilindro
            for o in objs:
                if o.parent == eje and o.type == "MESH":
                    c = puntos([o]).mean(0)
                    d = Vector((float(c[0]), float(c[1]), 0)).normalized() * RADIAL[g] / 10
                    o.matrix_basis = Matrix.Translation(d) @ o.matrix_basis
        eje.rotation_euler.z = math.radians(120) if g in ABIERTA else 0
    sc.view_layers[0].update()
    return G


def luz_clara(sc, az, p, G, S):
    c = Vector(((p.min(0) + p.max(0)) / 2).tolist())
    luces(sc, az, c, S, G, 0.75, principal=(-45, 40, 6.5),
          areas=((-125, 30, 7.0, 0.3, 2.6), (125, 35, 7.0, 0.3, 2.6)))


def despiece(fuentes, w):
    sc = nueva("despiece", 4080, 3560, mundo_claro())
    G = piezas_sueltas(sc, fuentes)
    az, el = 40, 21
    d = direccion(az, el)
    rot = d.to_track_quat("Z", "Y")
    base = [rot @ Vector((1, 0, 0)), rot @ Vector((0, 1, 0)), d]
    B = np.array(base)

    def caja_vista(g):                           # mínimos y máximos en (derecha, arriba, hacia cámara), en mm
        q = puntos(G[g][1]) @ B.T * 10
        return q.min(0), q.max(0)

    def mueve(g, delta):
        G[g][0].location += sum((e * float(v) / 10 for e, v in zip(base, delta)), Vector())
        sc.view_layers[0].update()

    def coloca(g, x, y):
        a, b = caja_vista(g)
        mueve(g, (x - (a[0] + b[0]) / 2, y - (a[1] + b[1]) / 2, -(a[2] + b[2]) / 2))

    cajas = {g: caja_vista(g) for c in COLUMNAS for g in c}
    ancho = [max(cajas[g][1][0] - cajas[g][0][0] for g in c) for c in COLUMNAS]
    alto = [sum(cajas[g][1][1] - cajas[g][0][1] for g in c) for c in COLUMNAS]
    total = max(a + 6 * (len(c) - 1) for a, c in zip(alto, COLUMNAS))
    x = 0
    for i, col in enumerate(COLUMNAS):
        x += ancho[i] / 2
        hueco = min(20, (total - alto[i]) / (len(col) - 1))
        y = total / 2 - (total - alto[i] - hueco * (len(col) - 1)) / 2
        for g in col:
            h = cajas[g][1][1] - cajas[g][0][1]
            coloca(g, x, y - h / 2)
            y -= h + hueco
        x += ancho[i] / 2 + (32, 17, 0)[i]
    for g, (padre, dy) in AL_LADO.items():
        (a, b), (ga, gb) = caja_vista(padre), caja_vista(g)
        coloca(g, b[0] + (gb[0] - ga[0]) / 2 - 2, (a[1] + b[1]) / 2 + dy)
    for g, (padre, sep) in SIGUEN.items():       # conservan su posición de montaje respecto a la pieza
        G[g][0].location = G[padre][0].location + Vector(sep) / 10
    sc.view_layers[0].update()
    p = np.concatenate([puntos(o) for _, o in G.values()])
    camara(sc, p, az, el, 200, (0.11, 0.1, 0.02, 0.068))
    luz_clara(sc, az, p, G, 20)
    return sc, G


# Columna sobre el eje W, de abajo arriba en orden de montaje; los módulos salen hacia el frente (V+)
PILA = ["cuerpo", "bahia", "m3_bahia_cuerpo", "m2_orejas", "servo", "m3_cuna", "cubierta", "palanca", "m2_eje",
        "puerta_giratoria", "cuna"]
FRENTE = ["bateria", "pds", "obcc", "sensores"]


def explosionada(fuentes, w):
    sc = nueva("explosionada", 2600, 4000, mundo_claro())
    G = piezas_sueltas(sc, fuentes)
    az, el = 62, 17
    d = direccion(az, el)
    rot = d.to_track_quat("Z", "Y")
    der, arr = np.array(rot @ Vector((1, 0, 0))), np.array(rot @ Vector((0, 1, 0)))

    def lim(g, eje):                             # extremos en la imagen (mm)
        q = puntos(G[g][1]) @ eje * 10
        return q.min(), q.max()

    def mueve(g, v=0.0, w_=0.0):                 # solo a lo largo de V y de W (mm)
        G[g][0].location += Vector((0, v / 10, w_ / 10))
        sc.view_layers[0].update()

    def apila(grupos, desde, hueco):
        for g in grupos:
            a, b = lim(g, arr)
            mueve(g, w_=(desde - a) / arr[2])
            desde += b - a + hueco

    apila(PILA[1:], lim("cuerpo", arr)[1] + 7, 7)
    medio = sum(lim("cuerpo", arr)) / 2
    for g in FRENTE:
        mueve(g, v=(lim("cuerpo", der)[1] + 10 - lim(g, der)[0]) / der[1])
    alto = sum(b - a for a, b in (lim(g, arr) for g in FRENTE)) + 5 * (len(FRENTE) - 1)
    apila(FRENTE, medio - alto / 2 + 4, 5)
    v_tapa = (max(lim(g, der)[1] for g in FRENTE) + 9 - lim("tapa_frontal", der)[0]) / der[1]
    mueve("tapa_frontal", v=v_tapa)
    v_tras = (lim("cuerpo", der)[0] - 9 - lim("trasera", der)[1]) / der[1]
    mueve("trasera", v=v_tras)
    # tornillos: en línea con su agujero, un poco más afuera que su pieza
    G["m3_frente"][0].location = G["tapa_frontal"][0].location + Vector((0, 1.0, 0))
    G["m3_trasera"][0].location = G["trasera"][0].location + Vector((0, -1.6, 0))
    G["m3_radiales"][0].location = G["bahia"][0].location.copy()
    sc.view_layers[0].update()
    p = np.concatenate([puntos(o) for _, o in G.values()])
    camara(sc, p, az, el, 200, (0.05, 0.05, 0.04, 0.035))
    # eje de montaje: detrás de las piezas (retirado de la cámara, se ve en la misma línea de la imagen)
    atras = -direccion(az, 0) * 5.5
    sube = 5.5 * math.tan(math.radians(el))
    tope = float(puntos(G["cuna"][1])[:, 2].max())
    mat = material("eje", (0.05, 0.055, 0.065), 0.8, Specular_IOR_Level=0.0)
    o = cilindro("guia", mat, 0.35, 10, (tope - 1) * 10, n=8)
    o.location = atras + Vector((0, 0, -sube))
    o.visible_shadow = False
    sc.collection.objects.link(o)
    luz_clara(sc, az, p, G, 20)
    return sc, G


def detalle(fuentes, w):
    """Macro de la OBCC (XIAO, TECSPACE) y del módulo de sensores (etiqueta del GPS)."""
    sc = nueva("detalle", 3000, 2000, w)
    G = {g: grupo(sc, fuentes, g, "_macro") for g in ("obcc", "sensores")}
    sc.view_layers[0].update()
    Z = lambda a: Matrix.Rotation(math.radians(a), 4, "Z")
    for g, giro, x, y in (("obcc", Z(8), 0.0, 0.0), ("sensores", Z(-80), -4.9, 0.7)):
        posa(G[g], giro, x, y)
    sc.view_layers[0].update()
    az, el = 180 + 9, 40
    # encuadre: la franja central de las dos placas; los bordes pueden quedar fuera
    zona = np.array([(x, y, z) for x in (-5.9, 1.5) for y in (-1.6, 1.5) for z in (0.0, 0.7)])
    camara(sc, zona, az, el, 110, (0.02, 0.02, 0.06, 0.02), foco=(-0.3, -0.3, 0.5), diametro=0.55)
    ciclorama(sc, az, -0.004, 22, 40)
    luces(sc, az, Vector((-2, 0, 0.5)), 6, G, 0.85,
          areas=((-95, 13, 4.0, 0.25, 1.4), (112, 18, 2.5, 0.25, 1.4), (-15, 68, 1.5, 1.6, 1.6, (1, 1, 1), True)))
    return sc, G


# Composiciones para redes: posiciones como fracción del cuadro (x desde la izquierda, y desde arriba).
# ancho/alto: tamaño del cuadro en mm en el plano de las piezas; columna y pila se reparten en su tramo vertical.
REDES = {
    "post": dict(px=(2160, 2700), mm=(285, 356), x=0.52, tramo=(0.02, 0.975),
                 columna=["cuna", "cubierta", "m3_cuna", "servo", "m2_orejas", "bahia", "m3_bahia_cuerpo", "cuerpo"],
                 x_mod=0.775, tramo_mod=(0.25, 0.73), escala_mod=1.3, trasera=0.17,
                 sueltas={"puerta_giratoria": (0.845, 0.12), "palanca": (0.69, 0.185), "m2_eje": (0.69, 0.135),
                          "tapa_frontal": (0.83, 0.855)}),
    "historia": dict(px=(2160, 3840), mm=(272, 483), x=0.55, tramo=(0.147, 0.80),
                     columna=["cuna", "cubierta", "m3_cuna", "servo", "m2_orejas", "bahia", "m3_bahia_cuerpo", "cuerpo"],
                     x_mod=0.81, tramo_mod=(0.375, 0.68), escala_mod=1.2, trasera=0.19,
                     sueltas={"puerta_giratoria": (0.83, 0.265), "palanca": (0.71, 0.335), "m2_eje": (0.71, 0.31),
                              "tapa_frontal": (0.825, 0.745)}),
}


def compacta(nombre, fuentes, w):
    """Explosión en dos ejes para Instagram: columna sobre W y electrónica (ampliada) hacia la derecha."""
    r = REDES[nombre]
    sc = nueva(nombre, *r["px"], mundo_claro())
    G = piezas_sueltas(sc, fuentes)
    W, H = r["mm"]
    az, el = 40, 18
    d = direccion(az, el)
    rot = d.to_track_quat("Z", "Y")
    base = [rot @ Vector((1, 0, 0)), rot @ Vector((0, 1, 0)), d]
    B = np.array(base)
    en = lambda x, y, z=0: (base[0] * ((x - 0.5) * W) + base[1] * ((0.5 - y) * H) + d * z) / 10   # fracción -> mundo

    def caja_vista(g):
        q = puntos(G[g][1]) @ B.T * 10
        return q.min(0), q.max(0)

    def coloca(g, x, y):
        a, b = caja_vista(g)
        delta = ((x - 0.5) * W - (a[0] + b[0]) / 2, (0.5 - y) * H - (a[1] + b[1]) / 2, -(a[2] + b[2]) / 2)
        G[g][0].location += sum((e * float(v) / 10 for e, v in zip(base, delta)), Vector())
        sc.view_layers[0].update()

    def reparte(grupos, x, tramo):
        alto = [(caja_vista(g)[1][1] - caja_vista(g)[0][1]) / H for g in grupos]
        hueco = (tramo[1] - tramo[0] - sum(alto)) / (len(grupos) - 1)
        print(f"  {nombre}: hueco {hueco * H:.1f} mm en {grupos[0]}…")
        y, centros = tramo[0], {}
        for g, h in zip(grupos, alto):
            coloca(g, x, y + h / 2)
            centros[g] = (x, y + h / 2)
            y += h + hueco
        return centros

    modulos = ["sensores", "obcc", "pds", "bateria"]
    for g in modulos:
        G[g][0].scale = (r["escala_mod"],) * 3   # ampliados para que se lean en el teléfono
    sc.view_layers[0].update()
    pos = reparte(r["columna"], r["x"], r["tramo"])
    pos.update(reparte(modulos, r["x_mod"], r["tramo_mod"]))
    for g, xy in r["sueltas"].items():
        coloca(g, *xy)
        pos[g] = xy
    pos["trasera"] = (r["trasera"], pos["cuerpo"][1])
    coloca("trasera", *pos["trasera"])
    # tornillos junto a su agujero
    G["m3_frente"][0].location = G["tapa_frontal"][0].location + Vector((0, 1.0, 0))
    G["m3_trasera"][0].location = G["trasera"][0].location + Vector((0, -1.6, 0))
    G["m3_radiales"][0].location = G["bahia"][0].location.copy()
    sc.view_layers[0].update()
    p = np.concatenate([puntos(o) for _, o in G.values()])
    zona = np.array([en(x, y) for x in (0, 1) for y in (0, 1)])
    cam = camara(sc, zona, az, el, 200, (0, 0, 0, 0))

    # guías finas de dónde sale cada grupo, por detrás de las piezas
    mat = material("guia_redes", (0.07, 0.08, 0.1), 0.8, Specular_IOR_Level=0.0)
    dist = cam.location.dot(d)

    def guia(a, b):
        a, b = (cam.location + (en(*q) - cam.location) * ((dist + 9) / dist) for q in (a, b))
        o = cilindro("guia", mat, 0.4, 0, (b - a).length * 10, n=8)
        o.location, o.rotation_mode, o.rotation_quaternion = a, "QUATERNION", (b - a).to_track_quat("Z", "Y")
        o.visible_shadow = False
        sc.collection.objects.link(o)

    guia(pos["cuna"], pos["cuerpo"])
    tronco = (r["x"] + r["x_mod"]) / 2 - 0.012               # los módulos cuelgan de un solo tronco
    alturas = [pos[g][1] for g in modulos] + [pos["cuerpo"][1]]
    guia((tronco, min(alturas)), (tronco, max(alturas)))
    guia(pos["cuerpo"], (tronco, pos["cuerpo"][1]))
    for g in modulos:
        guia((tronco, pos[g][1]), pos[g])
    guia(pos["cuerpo"], pos["trasera"])
    guia((tronco, pos["cuerpo"][1]), pos["tapa_frontal"])
    guia(pos["cuna"], (r["x_mod"], pos["cuna"][1]))              # la puerta sale de la cuna
    guia((r["x_mod"], pos["cuna"][1]), pos["puerta_giratoria"])
    guia((r["x"], pos["palanca"][1]), pos["palanca"])
    luz_clara(sc, az, p, G, 20)
    return sc, G


def post(fuentes, w):
    return compacta("post", fuentes, w)


def historia(fuentes, w):
    return compacta("historia", fuentes, w)


def posa(grupo_, giro, x, y):
    """Gira un módulo sobre su centro y lo apoya en el suelo en (x, y)."""
    eje, objs = grupo_
    p = puntos(objs, 2000)
    centro = Vector(((p.min(0) + p.max(0)) / 2).tolist())
    m = giro @ Matrix.Translation(-centro)
    q = p @ np.array(m)[:3, :3].T + np.array(m)[:3, 3]
    medio = (q.min(0) + q.max(0)) / 2
    eje.matrix_world = Matrix.Translation((x - medio[0], y - medio[1], -q[:, 2].min())) @ m


def electronica(fuentes, w):
    sc = nueva("electronica", 3000, 2000, w)
    G = {g: grupo(sc, fuentes, g) for g in PLACAS}
    G["obcc_dorso"] = grupo(sc, fuentes, "obcc", "_dorso")      # segunda OBCC, para ver la cara del LoRa
    sc.view_layers[0].update()
    X, Y, Z = (lambda a, e=e: Matrix.Rotation(math.radians(a), 4, e) for e in "XYZ")
    # (giro, posición del centro sobre el suelo en unidades). Sensores girado para leer la etiqueta del GPS
    plano = {"sensores": (Z(-78), (-5.2, 1.8)), "pds": (Z(-12), (5.9, 6.7)), "trasera": (Z(-4) @ Z(90) @ X(90), (-1.2, 5.7)),
             "obcc": (Z(9), (-0.7, -0.9)), "obcc_dorso": (Z(-17) @ X(52) @ Y(180), (4.2, -0.4))}
    for g, (giro, (x, y)) in plano.items():
        posa(G[g], giro, x, y)
    sc.view_layers[0].update()
    p = np.concatenate([puntos(o, 1500) for _, o in G.values()])
    foco = puntos(G["obcc"][1])
    az = 180 + 7                                 # desde V-, para que la serigrafía se lea derecha
    medio = (foco.min(0) + foco.max(0)) / 2
    camara(sc, p, az, 46, 100, (0.025, 0.025, 0.11, 0.025), foco=(medio[0] + 0.6, medio[1] + 1.6, 0.4), diametro=0.3)
    ciclorama(sc, az, -0.004, 22, 40)
    luces(sc, az, Vector((0, 2.5, 0.5)), 9, G, 0.85,
          areas=((-96, 11, 4.5, 0.25, 1.4), (115, 16, 2.0, 0.25, 1.4),     # rasantes: pistas y vías en relieve
                 (-25, 62, 3.0, 1.3, 1.3, (1, 1, 1), True)))              # suave desde arriba: sombra de contacto
    return sc, G


def main():
    arg = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    val = lambda k, d: arg[arg.index(k) + 1] if k in arg else d
    os.makedirs(BUILD, exist_ok=True)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    inicial = bpy.context.scene
    fuentes = cargar()
    w = mundo()
    escenas = [f(fuentes, w) for f in (portada, despiece, explosionada, electronica, detalle, post, historia)]
    datos = {}
    for sc, G in escenas:
        sc.view_layers[0].update()
        datos[sc.name] = anclas(sc, G)
    with open(os.path.join(BUILD, "anclas.json"), "w", encoding="utf-8") as f:
        json.dump(datos, f)
    # fuera los originales: quedan las copias, que comparten sus mallas
    bpy.data.batch_remove({o for l in fuentes.values() for o in l})
    bpy.data.batch_remove([c for c in bpy.data.collections if c.name in PLACAS + MECANICA])
    bpy.context.window.scene = escenas[0][0]
    bpy.data.scenes.remove(inicial)
    bpy.data.orphans_purge(do_recursive=True)
    bpy.ops.file.pack_all()
    ruta = os.path.join(BUILD, "cansat.blend")
    bpy.ops.wm.save_as_mainfile(filepath=ruta, compress=True)
    print(f"guardado {ruta}: {os.path.getsize(ruta) / 1e6:.1f} MB")
    for n in [x for x in val("--prueba", "").split(",") if x]:
        sc = bpy.data.scenes[n]
        r = sc.render
        r.resolution_percentage = max(1, round(100 * int(val("--ancho", 900)) / max(r.resolution_x, r.resolution_y)))
        sc.cycles.samples, sc.cycles.adaptive_threshold = int(val("--muestras", 32)), 0.05
        r.image_settings.color_depth = "8"
        r.filepath = os.path.join(BUILD, "prueba", n + ".png")
        bpy.ops.render.render(write_still=True, scene=n)
        print("prueba", r.filepath)


if __name__ == "__main__":
    main()
