"""Las 4 placas del CanSat, ensambladas y con materiales -> render/build/placas.blend (1 BU = 10 mm).
Antes, en este orden (ver render/recursos/placas_*.py):
  KiCad:  kicad-cli pcb export glb --subst-models -f --include-tracks --include-pads --include-zones
          --include-silkscreen --include-soldermask --user-origin 50x50mm -o render/build/placas_<placa>.glb
  KiCad python:  render/recursos/placas_datos.py        venv python:  render/recursos/placas_texturas.py
Uso: blender -b --python render/placas.py [-- --pruebas pds:F,obcc:B,...]   (--solo-pruebas reutiliza el .blend)"""
import json, math, os, re, sys
import bmesh, bpy
from mathutils import Matrix, Vector

AQUI = os.path.dirname(os.path.abspath(__file__))
BUILD, REC = AQUI + "/build", AQUI + "/recursos"
DATOS = json.load(open(REC + "/placas_datos.json"))
ARGS = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []

# colocación, igual que mecanica/ensamble_exo.py (mm)
PISO = {"pds": 16.0, "obcc": 27.6, "sensores": 39.2}
COLOCA = {n: Matrix.Translation((-22, 22.4, w)) for n, w in PISO.items()}
COLOCA["trasera"] = Matrix(((0, 1, 0, 14), (0, 0, 1, -26.2), (1, 0, 0, 6.55), (0, 0, 0, 1)))


def a_bu(m):  # matriz rígida en mm -> en unidades de Blender
    m = m.copy()
    m.translation *= 0.1
    return m


# ---------------------------------------------------------------- materiales
MATS = {}


def mat(nombre, color, rug, metal=0.0, var=0.08, escala=25, bisel=0.008, **entradas):
    """Principled con rugosidad variable (huellas y micro-rayas) y bisel de sombreado en los cantos."""
    if nombre in MATS:
        return MATS[nombre]
    m = bpy.data.materials.new("placas_" + nombre)
    m.use_nodes = True
    N, L = m.node_tree.nodes, m.node_tree.links
    p = N["Principled BSDF"]
    p.inputs["Base Color"].default_value = (*color, 1)
    p.inputs["Metallic"].default_value = metal
    for k, v in entradas.items():
        p.inputs[k.replace("_", " ")].default_value = v
    geo, ruido, rango = N.new("ShaderNodeNewGeometry"), N.new("ShaderNodeTexNoise"), N.new("ShaderNodeMapRange")
    ruido.inputs["Scale"].default_value = escala
    ruido.inputs["Detail"].default_value = 4
    rango.inputs["From Min"].default_value, rango.inputs["From Max"].default_value = 0.35, 0.65
    rango.inputs["To Min"].default_value, rango.inputs["To Max"].default_value = max(rug - var, 0.03), rug + var
    L.new(geo.outputs["Position"], ruido.inputs["Vector"])
    L.new(ruido.outputs["Fac"], rango.inputs["Value"])
    L.new(rango.outputs["Result"], p.inputs["Roughness"])
    if bisel:
        b = N.new("ShaderNodeBevel")
        b.samples, b.inputs["Radius"].default_value = 4, bisel
        L.new(b.outputs["Normal"], p.inputs["Normal"])
    MATS[nombre] = m
    return m


def imagen(archivo, color=True):
    im = bpy.data.images.load(f"{REC}/{archivo}", check_existing=True)
    if not color:
        im.colorspace_settings.name = "Non-Color"
    im.pack()
    return im


def mascara(placa, cara):
    m = mat(f"mascara_{placa}_{cara}", (0, 0, 0), 0.3, var=0.03, escala=9, bisel=0, Coat_Weight=0.2, Coat_Roughness=0.12)
    N, L = m.node_tree.nodes, m.node_tree.links
    p = N["Principled BSDF"]
    t, h, bump = N.new("ShaderNodeTexImage"), N.new("ShaderNodeTexImage"), N.new("ShaderNodeBump")
    t.image, h.image = imagen(f"placas_{placa}_{cara}.png"), imagen(f"placas_{placa}_{cara}_h.png", False)
    t.extension = h.extension = "EXTEND"
    bump.inputs["Distance"].default_value, bump.inputs["Strength"].default_value = 0.012, 0.6
    L.new(t.outputs["Color"], p.inputs["Base Color"])
    L.new(h.outputs["Color"], bump.inputs["Height"])
    L.new(bump.outputs["Normal"], p.inputs["Normal"])
    return m


estano = lambda: mat("estano", (0.62, 0.62, 0.59), 0.34, 1)
soldadura = lambda: mat("soldadura", (0.66, 0.66, 0.63), 0.2, 1, var=0.1)
enig = lambda: mat("enig", (0.83, 0.56, 0.21), 0.27, 1, bisel=0)  # pads de 35 um: el bisel los mancha
oro = lambda: mat("oro_pines", (0.95, 0.66, 0.24), 0.2, 1)
epoxi = lambda: mat("epoxi_negro", (0.012, 0.012, 0.013), 0.46, var=0.035, escala=160, bisel=0)
plastico = lambda: mat("plastico_negro", (0.016, 0.016, 0.017), 0.38, var=0.03, escala=160)
marfil = lambda: mat("plastico_marfil", (0.74, 0.69, 0.54), 0.42, Subsurface_Weight=0.0)
inox = lambda: mat("acero_inox", (0.56, 0.55, 0.53), 0.30, 1, var=0.008, escala=6, bisel=0.003)
blindaje = lambda: mat("blindaje", (0.66, 0.67, 0.68), 0.50, 1, var=0.008, escala=6)
ceramica = lambda: mat("ceramica_blanca", (0.78, 0.77, 0.72), 0.5)
mlcc = lambda c=(0.23, 0.13, 0.055): mat("mlcc_%.2f_%.2f" % c[:2], c, 0.42)
marca = lambda: mat("marca_laser", (0.22, 0.22, 0.22), 0.6, bisel=0)
serig = lambda: mat("serigrafia", (0.80, 0.80, 0.78), 0.68, var=0.1, bisel=0)


def por_color(c, ref):
    """Material según el color que trae el modelo 3D de KiCad y la referencia del componente."""
    r, g, b = c
    cerca = lambda *k: all(abs(x - y) < 0.015 for x, y in zip(c, k))
    familia = re.match(r"[A-Z]+", ref).group()
    if ref == "U1.bme" and max(c) < 0.3:
        return blindaje()
    if ref == "J2.gps":  # BE-180
        if cerca(0.03, 0.04, 0.30): return mat("pcb_negro", (0.008, 0.009, 0.010), 0.34, var=0.025, escala=160, bisel=0, Coat_Weight=0.15)
        if cerca(0.94, 0.93, 0.85): return mat("ceramica_antena", (0.82, 0.80, 0.72), 0.55)
        if cerca(0.92, 0.92, 0.90): return marfil()
        if cerca(0.91, 0.91, 0.92): return blindaje()
    if familia == "J" or familia == "SW":
        if cerca(0.71, 0.50, 0.21): return oro()
        if cerca(0.65, 0.64, 0.57): return inox()
        if max(c) < 0.15: return plastico()
    if familia == "L":
        if cerca(0.06, 0.06, 0.06): return mat("ferrita", (0.045, 0.045, 0.048), 0.7, var=0.12, escala=60)
        if r > 0.3 and g < 0.1: return mat("punto_rojo", (0.45, 0.05, 0.01), 0.5)
    if familia == "D":
        if cerca(0.09, 0.42, 0.17):
            rojo = ref == "D1"
            return mat("lente_roja" if rojo else "lente_verde", (0.7, 0.04, 0.02) if rojo else (0.08, 0.6, 0.2), 0.15,
                       Transmission_Weight=0.3, IOR=1.5)
        if cerca(0.78, 0.77, 0.63): return ceramica()
        if cerca(0.71, 0.50, 0.21): return oro()
    if ref.startswith("C1") and cerca(0.02, 0.13, 0.49): return mat("funda_azul", (0.015, 0.09, 0.42), 0.24, Coat_Weight=0.4)
    if cerca(0.65, 0.64, 0.57) or cerca(0.65, 0.67, 0.65) or cerca(0.65, 0.66, 0.67) or cerca(0.6, 0.6, 0.6): return estano()
    if cerca(0.5, 0.56, 0.6): return estano()
    if cerca(0.90, 0.78, 0.39) or cerca(0.93, 0.75, 0.32) or cerca(0.71, 0.50, 0.21): return oro()
    if cerca(0.78, 0.77, 0.62): return marfil()
    if cerca(0.78, 0.77, 0.63): return ceramica()
    if familia == "R" and max(c) < 0.015: return mat("vidriado_negro", (0.008, 0.008, 0.009), 0.24)
    if cerca(0.12, 0.06, 0.04): return mlcc()
    if cerca(0.20, 0.12, 0.07) or cerca(0.22, 0.17, 0.11): return mlcc((0.2, 0.115, 0.06))
    if cerca(0.22, 0.22, 0.22) or cerca(0.48, 0.40, 0.45) or cerca(0.55, 0.04, 0.02): return mlcc(tuple(c))
    if cerca(0.01, 0.06, 0.35): return mat("pcb_azul", (0.008, 0.045, 0.26), 0.34, var=0.025, escala=160, bisel=0, Coat_Weight=0.15)
    if cerca(0.35, 0.35, 0.35): return blindaje()
    if cerca(0.96, 0.96, 0.91) or cerca(0.92, 0.92, 0.90): return inox()
    if cerca(0.44, 0.40, 0.32): return marca()
    if min(c) > 0.98: return mat("punto_blanco", (0.8, 0.8, 0.8), 0.6)
    if max(c) < 0.3: return epoxi()
    return mat("otro_%.2f_%.2f_%.2f" % tuple(c), c, 0.45)


def color_de(m):
    if not m or not m.use_nodes:
        return (1.0, 1.0, 1.0)
    p = next(n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    return tuple(round(v, 2) for v in p.inputs["Base Color"].default_value[:3])


# ---------------------------------------------------------------- geometría auxiliar
def objeto(nombre, me, col, m=None, material=None):
    o = bpy.data.objects.new(nombre, me)
    col.objects.link(o)
    if m:
        o.matrix_world = m
    if material and not me.materials:
        me.materials.append(material)
    return o


def texto(col, t, alto, xyz, giro=0.0, cara="F", material=None, nombre="marca"):
    """Rótulo plano: alto de mayúscula en mm, centrado en xyz (mm locales de placa, y hacia arriba)."""
    cu = bpy.data.curves.new(nombre, "FONT")
    cu.body, cu.font = t, bpy.data.fonts.load("C:/Windows/Fonts/bahnschrift.ttf", check_existing=True)
    cu.size, cu.align_x, cu.align_y, cu.space_line = alto / 0.7 * 0.1, "CENTER", "CENTER", 0.85
    tmp = bpy.data.objects.new("tmp", cu)
    col.objects.link(tmp)
    me = bpy.data.meshes.new_from_object(tmp.evaluated_get(bpy.context.evaluated_depsgraph_get()))
    bpy.data.objects.remove(tmp)
    bpy.data.curves.remove(cu)
    m = Matrix.Translation(Vector(xyz) * 0.1) @ Matrix.Rotation(giro, 4, "Z")
    if cara == "B":
        m = m @ Matrix.Rotation(math.pi, 4, "X")
    return objeto(nombre, me, col, m, material or marca())


def plano(col, nombre, ancho, alto, m, material):
    me = bpy.data.meshes.new(nombre)
    w, h = ancho / 20, alto / 20
    me.from_pydata([(-w, -h, 0), (w, -h, 0), (w, h, 0), (-w, h, 0)], [], [(0, 1, 2, 3)])
    uv = me.uv_layers.new().data
    for i, q in enumerate(((0, 0), (1, 0), (1, 1), (0, 1))):
        uv[i].uv = q
    return objeto(nombre, me, col, m, material)


CACHE = {}


def menisco(w, h, alto, redondo, arriba=0.5):
    """Filete de soldadura: perfil cóncavo desde el borde del pad hacia el terminal (mm)."""
    k = ("m", round(w, 3), round(h, 3), alto, redondo, arriba)
    if k in CACHE:
        return CACHE[k]
    n, e = 20, 1.0 if redondo else 0.35
    anillo = [(math.copysign(abs(math.cos(a)) ** e, math.cos(a)), math.copysign(abs(math.sin(a)) ** e, math.sin(a)))
              for a in (2 * math.pi * i / n for i in range(n))]
    perfil = [(1.0, 0.0), (0.97, 0.12), (0.83, 0.3), (arriba + 0.14, 0.62), (arriba, 1.0), (arriba * 0.55, 1.08)]
    v = [(cx * w / 20 * s, cy * h / 20 * s, z * alto / 10) for s, z in perfil for cx, cy in anillo]
    f = [(j * n + i, j * n + (i + 1) % n, (j + 1) * n + (i + 1) % n, (j + 1) * n + i)
         for j in range(len(perfil) - 1) for i in range(n)]
    f.append(tuple(range((len(perfil) - 1) * n, len(perfil) * n)))
    me = bpy.data.meshes.new("menisco")
    me.from_pydata(v, [], f)
    me.polygons.foreach_set("use_smooth", [True] * len(me.polygons))
    me.materials.append(soldadura())
    CACHE[k] = me
    return me


def caja(objs):
    q = [o.matrix_world @ v.co for o in objs for v in o.data.vertices]
    return (Vector([min(p[i] for p in q) for i in range(3)]) * 10, Vector([max(p[i] for p in q) for i in range(3)]) * 10)


def limpia(me, canto=0.0):
    """Une vértices y caras coplanares, redondea cantos (canto en BU) y deja planas las caras planas."""
    bm = bmesh.new()
    bm.from_mesh(me)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=2e-5)
    bmesh.ops.dissolve_limit(bm, angle_limit=math.radians(0.3), verts=bm.verts, edges=bm.edges, delimit={"MATERIAL", "NORMAL"})
    if canto:
        vivos = [e for e in bm.edges if len(e.link_faces) == 2 and e.calc_face_angle(0) > math.radians(50)]
        bmesh.ops.bevel(bm, geom=vivos, offset=canto, segments=2, profile=0.5, affect="EDGES", clamp_overlap=True)
    bm.normal_update()
    areas = {f: f.calc_area() for f in bm.faces}
    for f in bm.faces:
        f.smooth = True
    for e in bm.edges:
        if len(e.link_faces) != 2:
            e.smooth = False
            continue
        a, b = e.link_faces
        ang = e.calc_face_angle(0)
        # una cara plana grande junto a otras menores (fillete, chaflán) no debe heredar su inclinación
        grande = max(areas[a], areas[b]) > 4 * min(areas[a], areas[b]) or len(a.verts) > 4 or len(b.verts) > 4
        e.smooth = ang < math.radians(1) or (ang < math.radians(35) and not grande)
    for f in bm.faces:
        if len(f.verts) > 4 or all(not e.smooth for e in f.edges):
            f.smooth = False
    bm.to_mesh(me)
    bm.free()


# ---------------------------------------------------------------- marcas de componentes
CODIGOS = {
    "pds": dict(R1="512", R2="512", R3="202", R4="102", R5="R100", R6="104", R7="5113", R8="913", R9="7323", R10="104", R11="222",
                U1="TPS\n631000", U2="1023", U3="KD", U4="A219", Q1="A19T", L1="1R0", L2="1R0"),
    "obcc": dict(R1="472", R2="472", R3="0", D1="SS14"),
    "sensores": dict(R1="472", R2="472", R3="104", R4="104", Q1="SS", Q2="SS", Q3="A19T", Q4="SS", U2="ICM\n20948", U3="2112"),
    "trasera": dict(C1="220µF\n10V"),
}


def marcas(placa, col, comps, pads):
    for ref, t in CODIGOS[placa].items():
        objs = comps.get(ref)
        if not objs:
            continue
        lo, hi = caja(objs)
        c, d = (lo + hi) / 2, hi - lo
        mios = [p for p in pads if p["ref"] == ref]
        cara = mios[0]["cara"]
        z = (hi.z + 0.006) if cara == "F" else (lo.z - 0.006)
        lineas = t.split("\n")
        largo = max(len(x) for x in lineas)
        if ref[0] == "R":
            a, b = mios[0]["at"], mios[1]["at"]
            vertical = abs(a[1] - b[1]) > abs(a[0] - b[0])
            lx = max(d.x, d.y)
            alto = min(min(d.x, d.y) * 0.55, lx * 0.55 / (largo * 0.75))
            mat_ = mat("marca_resistencia", (0.55, 0.55, 0.52), 0.6, bisel=0)
        else:
            vertical = d.y > d.x * 1.15
            cuerpo = min(d.x, d.y) * (0.75 if ref[0] in "UQD" else 0.6)
            alto = min(cuerpo / (largo * 0.8), cuerpo / (len(lineas) * 2.0), 0.9)
            mat_ = mat("marca_aluminio", (0.03, 0.03, 0.03), 0.5, bisel=0) if ref == "C1" else None
        texto(col, t, alto, (c.x, c.y, z), math.pi / 2 if vertical else 0, cara, mat_, ref + "_marca")


def quita_bote(objs, x0, x1, y0, y1, z0):
    """El modelo del BE-180 trae un cilindro metálico que el módulo real (fotos del fabricante) no lleva."""
    for o in objs:
        bm = bmesh.new()
        bm.from_mesh(o.data)
        dentro = lambda q: x0 < q.x * 10 < x1 and y0 < q.y * 10 < y1 and q.z * 10 > z0
        fuera = [f for f in bm.faces if all(dentro(o.matrix_world @ v.co) for v in f.verts)]
        bmesh.ops.delete(bm, geom=fuera, context="FACES")
        bm.to_mesh(o.data)
        bm.free()


def bloque(col, nombre, x, y, z, material, canto=0.12):
    """Prisma de cantos redondeados entre x=(x0, x1), y, z en mm."""
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1)
    lo, hi = Vector((x[0], y[0], z[0])) / 10, Vector((x[1], y[1], z[1])) / 10
    for v in bm.verts:
        v.co = [(lo[k] + hi[k]) / 2 + v.co[k] * (hi[k] - lo[k]) for k in range(3)]
    if canto:
        bmesh.ops.bevel(bm, geom=bm.edges[:], offset=canto / 10, segments=2, profile=0.6, affect="EDGES")
    me = bpy.data.meshes.new(nombre)
    bm.to_mesh(me)
    bm.free()
    return objeto(nombre, me, col, None, material)


def cable_gps(col):
    """Carcasas JST (PHR-6 en J2, SHR de 4 vías en el BE-180) y los 4 hilos de placas_cable.py."""
    nailon = mat("nailon_natural", (0.72, 0.69, 0.58), 0.45, var=0.04, bisel=0.006)
    hueco = mat("hueco_conector", (0.02, 0.017, 0.012), 0.8, bisel=0)
    d = json.load(open(REC + "/placas_cable.json"))
    # PHR-6 (catálogo JST PH): 6 vías a 2 mm, 13,8 x 4,5 x 6,35 mm; J2 pin 1 en y=-12 ... pin 6 en y=-22
    x0 = 33.95
    bloque(col, "GPS_PHR6", (x0, x0 + 3.7), (-23.9, -10.1), (1.75, 6.25), nailon, 0.18)
    for y in (-23.55, -10.45):  # nervios guía
        bloque(col, "GPS_PHR6_nervio", (x0 + 0.5, x0 + 2.2), (y - 0.25, y + 0.25), (6.2, 6.55), nailon, 0.08)
    for k in range(6):
        y = -12 - 2 * k
        bloque(col, "GPS_PHR6_cavidad", (x0 - 0.02, x0 + 0.1), (y - 0.55, y + 0.55), (3.45, 4.55), hueco, 0)
        bloque(col, "GPS_PHR6_ventana", (x0 + 0.45, x0 + 1.65), (y - 0.5, y + 0.5), (6.15, 6.262), hueco, 0)
    # SHR-04V-S (supuesto: paso 1 mm), 5,0 x 2,4 mm; asoma 1 mm del conector del módulo (cara en x=27)
    bloque(col, "GPS_SHR4", (25.6, 28.0), (-18.5, -13.5), (5.55, 7.95), nailon, 0.15)
    for k in range(4):
        y = -14.5 - k
        bloque(col, "GPS_SHR4_cavidad", (27.9, 28.02), (y - 0.3, y + 0.3), (6.4, 7.1), hueco, 0)
        bloque(col, "GPS_SHR4_ventana", (27.2, 27.75), (y - 0.25, y + 0.25), (7.85, 7.962), hueco, 0)
    colores = {"negro": (0.012, 0.012, 0.013), "verde": (0.008, 0.17, 0.035), "blanco": (0.68, 0.68, 0.66), "rojo": (0.45, 0.012, 0.01)}
    for h in d["hilos"]:
        p = [Vector(q) / 10 for q in h["puntos"]]
        p = [p[0] - Vector((0.1, 0, 0))] + p + [p[-1] + Vector((0.1, 0, 0))]  # entran en las carcasas
        cu = bpy.data.curves.new("hilo", "CURVE")
        cu.dimensions, cu.resolution_u, cu.use_fill_caps = "3D", 2, True
        cu.bevel_depth, cu.bevel_resolution = d["diametro"] / 20, 4
        sp = cu.splines.new("BEZIER")
        sp.bezier_points.add(len(p) - 1)
        for bp, co in zip(sp.bezier_points, p):
            bp.co, bp.handle_left_type, bp.handle_right_type = co, "AUTO", "AUTO"
        tmp = bpy.data.objects.new("tmp", cu)
        col.objects.link(tmp)
        me = bpy.data.meshes.new_from_object(tmp.evaluated_get(bpy.context.evaluated_depsgraph_get()))
        bpy.data.objects.remove(tmp)
        bpy.data.curves.remove(cu)
        me.materials.clear()
        me.materials.append(mat("silicona_" + h["color"], colores[h["color"]], 0.42, var=0.05, bisel=0))
        me.polygons.foreach_set("use_smooth", [True] * len(me.polygons))
        objeto("GPS_hilo_" + h["senal"], me, col)


def modulos(placa, col, comps, hijos):
    """Grabados de los módulos: XIAO, RFM95W y etiqueta del GPS."""
    if placa == "obcc":
        esc = [o for o, n in hijos if n.startswith("Shield")]
        lo, hi = caja(esc)
        # etiqueta blanca adhesiva del blindaje (placas_xiao_etiqueta.png), con el texto hacia el USB (+y)
        et = mat("etiqueta_xiao", (1, 1, 1), 0.5, var=0.08, bisel=0)
        t = et.node_tree.nodes.new("ShaderNodeTexImage")
        t.image, t.extension = imagen("placas_xiao_etiqueta.png"), "CLIP"
        for salida, entrada in (("Color", "Base Color"), ("Alpha", "Alpha")):
            et.node_tree.links.new(t.outputs[salida], et.node_tree.nodes["Principled BSDF"].inputs[entrada])
        d, pro = hi - lo, t.image.size[0] / t.image.size[1]
        ancho = min(d.x - 0.6, (d.y - 0.6) * pro)
        print("CAJA blindaje XIAO %.2f x %.2f mm, etiqueta %.2f x %.2f" % (d.x, d.y, ancho, ancho / pro))
        c = (lo + hi) / 2
        plano(col, "XIAO_etiqueta", ancho, ancho / pro, Matrix.Translation((c.x / 10, c.y / 10, (hi.z + 0.02) / 10)), et)
        qfn = [o for o, n in hijos if n.startswith("QFN")]
        lo, hi = caja(qfn)
        texto(col, "SEMTECH\nSX1276", 0.55, ((lo.x + hi.x) / 2, (lo.y + hi.y) / 2, lo.z - 0.006), 0, "B", None, "RFM_chip")
        xtal = [o for o, n in hijos if n.startswith("SMD Crystal")]
        lo, hi = caja(xtal)
        texto(col, "32.000", 0.55, ((lo.x + hi.x) / 2, (lo.y + hi.y) / 2, lo.z - 0.006), math.pi / 2 if (hi - lo).y > (hi - lo).x else 0,
              "B", mat("grabado_cristal", (0.05, 0.05, 0.05), 0.5, bisel=0), "RFM_cristal")
    if placa == "sensores":
        # modelo del BE-180: blindaje (x 9,5-21) hacia arriba con la etiqueta; antena cerámica hacia la placa
        et = mat("etiqueta_gps", (1, 1, 1), 0.34, var=0.06, bisel=0, Coat_Weight=0.2)
        N = et.node_tree.nodes
        t = N.new("ShaderNodeTexImage")
        t.image = imagen("placas_gps_etiqueta.png")
        et.node_tree.links.new(t.outputs["Color"], N["Principled BSDF"].inputs["Base Color"])
        gps = [o for o, n in hijos if n.startswith("Componente1")]
        lo, hi = caja(gps)
        c = (lo + hi) / 2
        quita_bote(comps["J2.gps"], 21.8, 26.7, -12.3, -7.4, 5.25)
        quita_bote(comps["J2.gps"], 23.7, 25.8, -24.0, -20.1, 5.31)  # pasivos sobre los pads PPS/RX/TX
        plano(col, "GPS_etiqueta", (hi - lo).y - 0.4, (hi - lo).x - 0.3,
              Matrix.Translation((c.x / 10, c.y / 10, (hi.z + 0.02) / 10)) @ Matrix.Rotation(math.pi / 2, 4, "Z"), et)
        # pads soldables y rótulos de la franja del conector, a ambos lados; el plano tapa los huecos del modelo
        plano(col, "GPS_franja", 5.95, 17.9, Matrix.Translation(((lo.x + 14.5) / 10, c.y / 10, 0.5308)),
              mat("pcb_negro", (0.008, 0.009, 0.010), 0.34, var=0.025, escala=160, bisel=0, Coat_Weight=0.15))
        z = 5.32 + 0.01
        x0, y0 = lo.x + 13.4, c.y
        pad = menisco(1.0, 1.5, 0.05, True, 0.75).copy()
        pad.materials[0] = enig()
        for dy, rot in ((-6.2, ("PPS", "RX", "TX")), (6.2, ("VCC", "GND", ""))):
            for k, t_ in enumerate(rot):
                if t_:
                    q = (x0 + 1.5 * (k if dy < 0 else k * 1.6), y0 + dy)
                    objeto("GPS_pad", pad, col, Matrix.Translation((q[0] / 10, q[1] / 10, z / 10)))
                    texto(col, t_, 0.6, (q[0], y0 + dy + (1.6 if dy > 0 else -1.6), z + 0.01), math.pi / 2, "F", serig(), "GPS_rotulo")
        cable_gps(col)


# ---------------------------------------------------------------- una placa
def placa(nombre):
    col = bpy.data.collections.new(nombre)
    bpy.context.scene.collection.children.link(col)
    eje = bpy.data.objects.new("EJE_" + nombre, None)
    col.objects.link(eje)
    antes = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=f"{BUILD}/placas_{nombre}.glb")
    nuevos = [o for o in bpy.data.objects if o not in antes]
    bpy.context.view_layer.update()
    datos = DATOS[nombre]
    dnp = {p["ref"] for p in datos["pads"] if p["dnp"]}
    W, H = (65, 28) if nombre == "trasera" else (44, 44)

    mallas, hechas = [], set()
    for o in nuevos:
        if o.type != "MESH":
            continue
        cadena = [o]
        while cadena[-1].parent:
            cadena.append(cadena[-1].parent)
        ref = re.sub(r"\.\d{3}$", "", cadena[-2].name) if len(cadena) > 2 else None
        if ref and not re.match(r"[A-Z]+\d+$", ref):
            ref = None
        nombres = [re.sub(r"\.\d{3}$", "", p.name) for p in cadena]
        if ref == "J2" and nombre == "sensores" and caja([o])[1].x < 35:
            ref = "J2.gps"
        if ref == "U1" and nombre == "sensores":
            ref = "U1.bme"  # el BME280 real lleva tapa metálica
        mallas.append((o, ref, nombres, o.matrix_world.copy()))

    comps, hijos = {}, []
    for o, ref, nombres, mundo in mallas:
        if ref and ref.split(".")[0] in dnp:  # no montados
            bpy.data.objects.remove(o)
            continue
        me = o.data
        if ref == "D1" or me.name not in hechas:
            if ref == "D1":
                me = o.data = me.copy()
            me.transform(Matrix.Scale(100, 4))  # m -> BU
            colores = [color_de(m) for m in me.materials]
            if ref is None:  # capas de la placa: kicad-cli las nombra <placa>_<capa>
                capa = re.sub(r"\.\d{3}$", "", me.name).split("_")[-1]
                z = sum(v.co.z for v in me.vertices) / len(me.vertices)
                if capa == "silkscreen":
                    me.transform(Matrix.Translation((0, 0, 0.0015 if z > 0.05 else -0.0015)))
                    me.materials[0] = serig()
                elif capa == "soldermask":
                    me.materials[0] = mascara(nombre, "F" if z > 0.05 else "B")
                    uv = me.uv_layers[0] if me.uv_layers else me.uv_layers.new()
                    for lazo in me.loops:
                        v = me.vertices[lazo.vertex_index].co
                        uv.data[lazo.index].uv = (v.x * 10 / W, 1 + v.y * 10 / H)
                elif capa == "PCB":
                    me.materials[0] = mat("fr4", (0.23, 0.22, 0.085), 0.55, escala=80, bisel=0.012)
                elif capa == "pad":
                    me.materials[0] = enig()
                else:  # pistas, planos y vías: solo quedan las paredes metalizadas; lo plano va en la textura
                    assert capa in ("copper", "via", "zone"), me.name
                    bm = bmesh.new()
                    bm.from_mesh(me)
                    fuera = [f for f in bm.faces if all(v.co.z > 0.145 for v in f.verts) or all(v.co.z < 0.005 for v in f.verts)]
                    bmesh.ops.delete(bm, geom=fuera, context="FACES")
                    bm.to_mesh(me)
                    bm.free()
                    me.materials[0] = enig()
            elif not me.materials:
                me.materials.append(mat("laton", (0.86, 0.55, 0.24), 0.27, 1, var=0.1))
            else:
                for i, c in enumerate(colores):
                    me.materials[i] = por_color(c, ref)
            limpia(me, 0.008 if ref and re.match(r"J\d+$|SW", ref) else 0.0)
            hechas.add(me.name)
        o.parent = None
        m = mundo.copy()
        m.translation *= 100
        o.matrix_world = m
        for c in o.users_collection:
            c.objects.unlink(o)
        col.objects.link(o)
        o.name = f"{nombre}_{ref or 'placa'}"
        if ref:
            comps.setdefault(ref, []).append(o)
            hijos += [(o, n) for n in nombres[:3]]
    for o in nuevos:
        try:
            if o.type == "EMPTY":
                bpy.data.objects.remove(o)
        except ReferenceError:
            pass
    bpy.context.view_layer.update()

    marcas(nombre, col, comps, datos["pads"])
    modulos(nombre, col, comps, hijos)

    # soldadura
    for p in datos["pads"]:
        ref = p["ref"]
        if ref[0] == "H" or p["dnp"] or not p["cu"] or (ref.startswith("TP") and not (nombre == "obcc" and ref == "TP1")):
            continue
        x, y = p["at"][0], -p["at"][1]
        giro = Matrix.Rotation(math.radians(p["giro"]), 4, "Z")
        for cara in "FB":
            z, m = (1.6, Matrix()) if cara == "F" else (-0.1, Matrix.Rotation(math.pi, 4, "X"))
            if p["taladro"]:
                d = min(p["tam"])
                me = menisco(d * 0.94, d * 0.94, 0.55 if cara != p["cara"] else 0.3, True, 0.36)
                r = Matrix()
            elif cara == p["cara"]:
                w, h = p["tam"]
                me = menisco(max(w - 0.05, 0.1), max(h - 0.05, 0.1), min(0.18, min(w, h) * 0.3), p["redondo"])
                r = giro
            else:
                continue
            objeto(f"{nombre}_{ref}_soldadura", me, col, Matrix.Translation((x / 10, y / 10, z / 10)) @ r @ m)

    bpy.context.view_layer.update()
    sitio = a_bu(COLOCA[nombre])
    for o in col.objects:
        if o != eje:
            o.matrix_world = sitio @ o.matrix_world
            o.parent = eje
    bpy.context.view_layer.update()
    lo, hi = caja([o for o in col.objects if o.type == "MESH"])
    print("CAJA", nombre, [round(v, 2) for v in lo], [round(v, 2) for v in hi])


# ---------------------------------------------------------------- pruebas
def pruebas(lista):
    esc = bpy.context.scene
    esc.render.engine = "CYCLES"
    esc.cycles.samples, esc.cycles.use_denoising = 40, True
    esc.view_settings.view_transform = "AgX"
    esc.view_settings.look = "AgX - Medium High Contrast"
    esc.world = esc.world or bpy.data.worlds.new("w")
    esc.world.use_nodes = True
    nodos = esc.world.node_tree.nodes
    fondo = next((n for n in nodos if n.type == "BACKGROUND"), None)
    if not fondo:
        fondo, salida = nodos.new("ShaderNodeBackground"), nodos.new("ShaderNodeOutputWorld")
        esc.world.node_tree.links.new(fondo.outputs[0], salida.inputs["Surface"])
    fondo.inputs["Color"].default_value, fondo.inputs["Strength"].default_value = (0.55, 0.58, 0.62, 1), 0.55
    cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
    cam.data.lens = 90
    esc.collection.objects.link(cam)
    esc.camera = cam
    luces = []
    for nombre, pos, e, tam in (("key", (-4, -3, 6), 420, 3), ("fill", (6, 1, 3), 130, 5), ("rim", (1, 6, 4), 200, 2)):
        l = bpy.data.objects.new(nombre, bpy.data.lights.new(nombre, "AREA"))
        l.data.energy, l.data.size = e, tam
        esc.collection.objects.link(l)
        luces.append((l, Vector(pos)))
    for item in lista:
        # placa:cara[:x:y:ancho] (cara F, B o T=cenital) con x, y, ancho en mm de la placa para acercamientos
        nombre, cara, *zona = item.split(":")
        W, H = (65, 28) if nombre == "trasera" else (44, 44)
        x, y, ancho = map(float, zona) if zona else (W / 2, H / 2, max(W, H) * 1.24)
        for c in esc.collection.children:
            c.hide_render = c.name != nombre
        s = -1 if cara == "B" else 1
        base = a_bu(COLOCA[nombre])
        R = base.to_3x3()
        foco = base @ (Vector((x, -y, 1.6 if s > 0 else -0.1)) * 0.1)
        ex, ey, ez = R @ Vector((s, 0, 0)), R @ Vector((0, 1, 0)), R @ Vector((0, 0, s))  # en pantalla: derecha, arriba, hacia la cámara
        dist = ancho * 0.1 * cam.data.lens / cam.data.sensor_width
        mira = ez if cara == "T" else (ez - ey * (0.45 if not zona else 0.75) + ex * 0.12).normalized()  # T: cara F a plomo
        cam.location = foco + mira * dist
        z_ = mira
        x_ = ey.cross(z_).normalized()
        cam.rotation_euler = Matrix((x_, z_.cross(x_), z_)).transposed().to_euler()
        for l, p in luces:
            d = ex * p.x + ey * p.y + ez * p.z
            l.location = foco + d
            l.rotation_euler = d.to_track_quat("Z", "Y").to_euler()
        esc.render.resolution_x = 900 if not zona else 700
        esc.render.resolution_y = int(esc.render.resolution_x * (0.62 if nombre == "trasera" and not zona else 0.92))
        esc.render.filepath = f"{BUILD}/prueba_placas_{item.replace(':', '_')}.png"
        bpy.ops.render.render(write_still=True)


if "--solo-pruebas" in ARGS:
    bpy.ops.wm.open_mainfile(filepath=BUILD + "/placas.blend")
else:
    bpy.ops.wm.read_factory_settings(use_empty=True)
    for n in ("pds", "obcc", "sensores", "trasera"):
        placa(n)
    for bloques in (bpy.data.meshes, bpy.data.materials):
        for d in list(bloques):
            if not d.users:
                bloques.remove(d)
    for im in bpy.data.images:
        if im.source == "FILE" and not im.packed_file:
            im.pack()
    bpy.ops.wm.save_as_mainfile(filepath=BUILD + "/placas.blend", compress=True)
    print("BLEND MB", round(os.path.getsize(BUILD + "/placas.blend") / 1e6, 1))
if "--pruebas" in ARGS:
    pruebas(ARGS[ARGS.index("--pruebas") + 1].split(","))
