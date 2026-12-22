"""Arma render/build/mecanica.blend: piezas impresas, tornillería, servo, palanca, cables y batería con materiales físicos.
Uso: blender -b --python render/mecanica.py [-- --pruebas [conjunto capas servo ...]]
Antes: venv/Scripts/python.exe render/mecanica_export.py. 1 unidad = 10 mm, ejes (U, V, W)."""
import json
import math
import os
import sys
import bpy
import numpy as np
from mathutils import Matrix, Vector, noise

AQUI = os.path.dirname(os.path.abspath(__file__))
Z = np.load(f"{AQUI}/build/mecanica_mallas.npz")
META = json.loads(str(Z["meta"]))
E = 0.1                                        # mm -> unidades
GRUPOS = ("cuerpo", "bahia", "tapa_frontal", "cubierta", "cuna", "puerta_giratoria", "servo", "palanca", "bateria",
          "m3_bahia_cuerpo", "m3_trasera", "m3_frente", "m3_radiales", "m3_cuna", "m2_orejas", "m2_eje")
# Colores del PETG (lineales). La cuna y la cubierta van en negro: son la espalda visible de la parte alta.
PETG = {"grafito": (0.045, 0.051, 0.060), "naranja": (0.74, 0.19, 0.016), "negro": (0.017, 0.018, 0.021)}
COSTURA = math.radians(-112)                   # ángulo de la costura de capa: atrás

bpy.ops.wm.read_factory_settings(use_empty=True)
escena = bpy.context.scene
COL, EJE = {}, {}
for g in GRUPOS:
    COL[g] = bpy.data.collections.new(g)
    escena.collection.children.link(COL[g])
    EJE[g] = bpy.data.objects.new(f"EJE_{g}", None)
    COL[g].objects.link(EJE[g])


# ---------- materiales ----------
def nuevo(nombre, **entradas):
    m = bpy.data.materials.new(nombre)
    m.use_nodes = True
    p = m.node_tree.nodes["Principled BSDF"]
    for k, v in entradas.items():
        p.inputs[k.replace("_", " ")].default_value = (*v, 1) if isinstance(v, tuple) else v
    return m, m.node_tree, p

def nodo(t, tipo, **props):
    n = t.nodes.new(tipo)
    for k, v in props.items():
        setattr(n, k, v)
    return n

def une(t, valor, entrada):
    if isinstance(valor, bpy.types.NodeSocket):
        t.links.new(valor, entrada)
    else:
        entrada.default_value = valor

def op(t, operacion, a, b=0.0, c=None):
    n = nodo(t, "ShaderNodeMath", operation=operacion)
    une(t, a, n.inputs[0])
    une(t, b, n.inputs[1])
    if c is not None:
        une(t, c, n.inputs[2])
    return n.outputs[0]

def rampa(t, x, a, b, c=0.0, d=1.0):
    """Transición suave de c a d cuando x va de a a b."""
    n = nodo(t, "ShaderNodeMapRange", interpolation_type="SMOOTHSTEP")
    for i, v in enumerate((x, a, b, c, d)):
        une(t, v, n.inputs[i])
    return n.outputs[0]

def ruido(t, vector, escala, detalle=2.0):
    n = nodo(t, "ShaderNodeTexNoise")
    une(t, vector, n.inputs["Vector"])
    n.inputs["Scale"].default_value = escala
    n.inputs["Detail"].default_value = detalle
    return n.outputs["Fac"]

def relieve(t, p, altura, distancia, fuerza=1.0, sobre=None):
    n = nodo(t, "ShaderNodeBump")
    n.inputs["Distance"].default_value = distancia
    n.inputs["Strength"].default_value = fuerza
    une(t, altura, n.inputs["Height"])
    if sobre is not None:
        une(t, sobre, n.inputs["Normal"])
    une(t, n.outputs[0], p.inputs["Normal"])
    return n.outputs[0]

def petg(nombre, color):
    """FDM: cordones de 0,2 mm a lo largo de W, trama a 45° en las caras horizontales, costura y brillo satinado."""
    m, t, p = nuevo(f"petg_{nombre}", IOR=1.57, Anisotropic=0.55, Coat_Weight=0.12, Coat_Roughness=0.18,
                    Subsurface_Weight=0.25 if max(color[:3]) > 0.3 else 0.0, Subsurface_Scale=0.06)  # el pigmento oscuro no es translúcido
    co = nodo(t, "ShaderNodeTexCoord").outputs["Object"]
    s = nodo(t, "ShaderNodeSeparateXYZ")
    une(t, co, s.inputs[0])
    x, y, z = s.outputs
    nz = nodo(t, "ShaderNodeSeparateXYZ")
    une(t, nodo(t, "ShaderNodeNewGeometry").outputs["True Normal"], nz.inputs[0])
    plana = rampa(t, op(t, "ABSOLUTE", nz.outputs[2]), 0.90, 0.97)          # 1 en caras de arriba y de abajo

    # capas: perfil redondeado, cada capa con su propio grueso y una leve ondulación
    fase = op(t, "ADD", op(t, "DIVIDE", z, 0.02), op(t, "MULTIPLY", ruido(t, co, 2.5), 0.22))
    capa = op(t, "FLOOR", fase)
    azar = nodo(t, "ShaderNodeTexWhiteNoise", noise_dimensions="1D")
    une(t, capa, azar.inputs["W"])
    azar = azar.outputs["Value"]
    def cordon(fase_):
        f = op(t, "SUBTRACT", op(t, "MULTIPLY", op(t, "FRACT", fase_), 2), 1)
        return op(t, "POWER", op(t, "MAXIMUM", op(t, "SUBTRACT", 1, op(t, "MULTIPLY", f, f)), 0), 0.55)
    perfil = cordon(fase)
    lado = op(t, "MULTIPLY", perfil, op(t, "ADD", 0.8, op(t, "MULTIPLY", azar, 0.4)))
    # costura: un cordón apenas saliente en un ángulo fijo
    ang = op(t, "SUBTRACT", op(t, "ARCTAN2", y, x), COSTURA)
    dist = op(t, "DIVIDE", op(t, "MULTIPLY", ang, 3.2), 0.035)
    costura = op(t, "EXPONENT", op(t, "MULTIPLY", op(t, "MULTIPLY", dist, dist), -1))
    lado = op(t, "ADD", lado, op(t, "MULTIPLY", costura, 0.9))
    # trama de relleno a 45° (paso 0,42 mm)
    trama = cordon(op(t, "ADD", op(t, "DIVIDE", op(t, "ADD", x, y), 0.042 * math.sqrt(2)), op(t, "MULTIPLY", ruido(t, co, 4), 0.25)))
    radio = op(t, "POWER", op(t, "ADD", op(t, "MULTIPLY", x, x), op(t, "MULTIPLY", y, y)), 0.5)
    borde = rampa(t, radio, 2.93, 2.96)                                       # perímetros alrededor del relleno
    trama = op(t, "ADD", op(t, "MULTIPLY", trama, op(t, "SUBTRACT", 1, borde)),
               op(t, "MULTIPLY", cordon(op(t, "DIVIDE", radio, 0.042)), op(t, "MULTIPLY", borde, 0.45)))
    trama = op(t, "MULTIPLY", trama, 0.8)
    altura = op(t, "ADD", op(t, "MULTIPLY", lado, op(t, "SUBTRACT", 1, plana)), op(t, "MULTIPLY", trama, plana))
    altura = op(t, "ADD", altura, op(t, "MULTIPLY", ruido(t, co, 60), 0.12))           # grano del extruido
    relieve(t, p, altura, 0.0042, 0.9)

    # color y rugosidad: cada capa refleja un poco distinto y el valle queda más mate
    tono = op(t, "ADD", 0.90, op(t, "ADD", op(t, "MULTIPLY", azar, 0.08), op(t, "MULTIPLY", perfil, 0.07)))
    mez = nodo(t, "ShaderNodeVectorMath", operation="SCALE")
    mez.inputs[0].default_value = color
    une(t, tono, mez.inputs["Scale"])
    une(t, mez.outputs[0], p.inputs["Base Color"])
    rug = op(t, "ADD", 0.40, op(t, "ADD", op(t, "MULTIPLY", perfil, -0.11), op(t, "MULTIPLY", azar, 0.06)))
    une(t, rug, p.inputs["Roughness"])
    une(t, nodo(t, "ShaderNodeTangent", direction_type="RADIAL", axis="Z").outputs[0], p.inputs["Tangent"])
    return m

def granulado(m_t_p, escala, distancia, fuerza=0.5):
    m, t, p = m_t_p
    relieve(t, p, ruido(t, nodo(t, "ShaderNodeTexCoord").outputs["Object"], escala), distancia, fuerza)
    return m

MAT = {k: petg(k, v) for k, v in PETG.items()}
MAT.update(
    pavonado=granulado(nuevo("acero_pavonado", Base_Color=(0.035, 0.035, 0.038), Metallic=1.0, Roughness=0.36), 90, 0.001),
    niquel=granulado(nuevo("acero_niquelado", Base_Color=(0.62, 0.58, 0.52), Metallic=1.0, Roughness=0.24), 80, 0.0008),
    acero=granulado(nuevo("acero", Base_Color=(0.32, 0.32, 0.33), Metallic=1.0, Roughness=0.3), 80, 0.0008),
    laton=granulado(nuevo("laton", Base_Color=(0.78, 0.55, 0.20), Metallic=1.0, Roughness=0.28), 70, 0.0012),
    nylon=granulado(nuevo("nylon_blanco", Base_Color=(0.80, 0.79, 0.74), Roughness=0.38, IOR=1.53,
                          Subsurface_Weight=0.5, Subsurface_Scale=0.07), 70, 0.0007, 0.3),
    cable_marron=nuevo("cable_marron", Base_Color=(0.095, 0.030, 0.012), Roughness=0.42)[0],
    cable_rojo=nuevo("cable_rojo", Base_Color=(0.50, 0.012, 0.008), Roughness=0.38)[0],
    cable_naranja=nuevo("cable_naranja", Base_Color=(0.85, 0.24, 0.004), Roughness=0.40)[0],
    cable_negro=nuevo("cable_negro", Base_Color=(0.008, 0.008, 0.009), Roughness=0.40)[0],
    pa_negro=granulado(nuevo("conector_negro", Base_Color=(0.010, 0.010, 0.011), Roughness=0.34), 100, 0.0006),
    pa_blanco=granulado(nuevo("conector_blanco", Base_Color=(0.74, 0.72, 0.64), Roughness=0.40, Subsurface_Weight=0.3, Subsurface_Scale=0.05), 100, 0.0006),
    pcb_bateria=nuevo("pcb_bateria", Base_Color=(0.015, 0.21, 0.075), Roughness=0.35)[0],
    motor=nuevo("motor", Base_Color=(0.20, 0.20, 0.21), Metallic=1.0, Roughness=0.38)[0],
    engranaje=nuevo("engranaje", Base_Color=(0.55, 0.54, 0.49), Roughness=0.45)[0],
)

def por_sombra(m, t, p, tinte):
    """Los rayos de sombra atraviesan teñidos, para que el interior y lo de abajo reciban luz."""
    mez, tr = nodo(t, "ShaderNodeMixShader"), nodo(t, "ShaderNodeBsdfTransparent")
    tr.inputs["Color"].default_value = (*tinte, 1)
    une(t, nodo(t, "ShaderNodeLightPath").outputs["Is Shadow Ray"], mez.inputs[0])
    une(t, p.outputs[0], mez.inputs[1])
    une(t, tr.outputs[0], mez.inputs[2])
    une(t, mez.outputs[0], t.nodes["Material Output"].inputs["Surface"])
    return m

m, t, p = nuevo("abs_azul_translucido", Base_Color=(0.16, 0.40, 0.93), Roughness=0.07, IOR=1.49, Transmission_Weight=1.0,
                Coat_Weight=0.25, Coat_Roughness=0.08)
bisel = nodo(t, "ShaderNodeBevel", samples=8)
bisel.inputs["Radius"].default_value = 0.045
une(t, bisel.outputs[0], p.inputs["Normal"])
MAT["servo_abs"] = por_sombra(m, t, p, (0.45, 0.65, 0.97))

# kapton: película ámbar que deja ver lo de abajo (se ven dos caras, así que cada una tiñe la mitad)
m, t, p = nuevo("kapton")
tr, gl, mez = nodo(t, "ShaderNodeBsdfTransparent"), nodo(t, "ShaderNodeBsdfGlossy"), nodo(t, "ShaderNodeMixShader")
tr.inputs["Color"].default_value = (0.98, 0.80, 0.36, 1)
gl.inputs["Color"].default_value, gl.inputs["Roughness"].default_value = (1.0, 0.82, 0.45, 1), 0.12
une(t, op(t, "ADD", op(t, "MULTIPLY", nodo(t, "ShaderNodeFresnel").outputs[0], 0.55), 0.012), mez.inputs[0])
relieve(t, gl, ruido(t, nodo(t, "ShaderNodeTexCoord").outputs["Object"], 14), 0.006, 0.5)
une(t, tr.outputs[0], mez.inputs[1])
une(t, gl.outputs[0], mez.inputs[2])
une(t, mez.outputs[0], t.nodes["Material Output"].inputs["Surface"])
MAT["kapton"] = m

def imagen(t, archivo, **props):
    n = nodo(t, "ShaderNodeTexImage", image=bpy.data.images.load(f"{AQUI}/recursos/{archivo}"), **props)
    n.image.pack()
    return n

m, t, p = nuevo("etiqueta_servo", Roughness=0.27, Coat_Weight=0.25)
une(t, imagen(t, "mecanica_etiqueta_servo.png", extension="EXTEND").outputs["Color"], p.inputs["Base Color"])
MAT["etiqueta_servo"] = m

# bolsa de la batería: laminado de aluminio con la impresión encima
m, t, p = nuevo("bolsa_aluminio", Roughness=0.34)
tinta = imagen(t, "mecanica_etiqueta_bateria.png", extension="CLIP")
alfa = tinta.outputs["Alpha"]
mez = nodo(t, "ShaderNodeMix", data_type="RGBA")
une(t, alfa, mez.inputs[0])
mez.inputs[6].default_value = (0.60, 0.61, 0.63, 1)
une(t, tinta.outputs["Color"], mez.inputs[7])
une(t, mez.outputs[2], p.inputs["Base Color"])
une(t, op(t, "SUBTRACT", 1, alfa), p.inputs["Metallic"])
co = nodo(t, "ShaderNodeTexCoord").outputs["Object"]
relieve(t, p, ruido(t, co, 9, 3), 0.012, 0.35)
MAT["bolsa"] = m


# ---------- mallas ----------
def objeto(nombre, grupo, verts, caras, mat, angulo=35, uv=None):
    me = bpy.data.meshes.new(nombre)
    me.from_pydata(verts, [], caras)
    me.update()
    me.materials.append(MAT[mat])
    for poli in me.polygons:
        poli.use_smooth = True
    me.set_sharp_from_angle(angle=math.radians(angulo))
    if uv:
        capa = me.uv_layers.new()
        for lazo in me.loops:
            capa.data[lazo.index].uv = uv(Vector(me.vertices[lazo.vertex_index].co))
    o = bpy.data.objects.new(nombre, me)
    COL[grupo].objects.link(o)
    o.parent = EJE[grupo]
    return o

def normales_por_area(o):
    """Evita que los triángulos largos de la teselación manchen las caras planas."""
    mod = o.modifiers.new("n", "WEIGHTED_NORMAL")
    mod.keep_sharp, mod.weight = True, 50
    bpy.context.view_layer.objects.active = o
    bpy.ops.object.modifier_apply(modifier=mod.name)

compartidas = {}
for d in META["objetos"]:
    n, g = d["malla"], d["grupo"]
    if "matriz" in d:                                   # tornillos e insertos: una malla, muchos objetos
        clave = (n, d["mat"])
        if clave not in compartidas:
            o = objeto(d["nombre"], g, (Z[f"v_{n}"] * E).tolist(), Z[f"f_{n}"].tolist(), d["mat"])
            normales_por_area(o)
            o.data.name = n
            compartidas[clave] = o.data
        else:
            o = bpy.data.objects.new(d["nombre"], compartidas[clave])
            COL[g].objects.link(o)
            o.parent = EJE[g]
        mm = Matrix(d["matriz"])
        mm.translation *= E
        o.matrix_basis = mm
        continue
    v = (Z[f"v_{n}"] * E).tolist()
    uv = None
    if d["mat"] == "etiqueta_servo":                    # proyección plana; se lee al derecho desde cada lado
        (u0, v0, w0), (u1, v1, w1) = d["caja"]
        signo = 1 if u0 + u1 > 0 else -1
        uv = lambda p, v0=v0, v1=v1, w0=w0, w1=w1, s=signo: (
            (p.y / E - v0) / (v1 - v0) if s > 0 else (v1 - p.y / E) / (v1 - v0), (p.z / E - w0) / (w1 - w0))
    normales_por_area(objeto(d["nombre"], g, v, Z[f"f_{n}"].tolist(), d["mat"], uv=uv))


# ---------- cables, conectores y batería ----------
def catmull(pts, n=16):
    p = [Vector(q) for q in pts]
    p = [2 * p[0] - p[1], *p, 2 * p[-1] - p[-2]]
    r = []
    for a, b, c, d in zip(p, p[1:], p[2:], p[3:]):
        for i in range(n):
            s = i / n
            r.append(0.5 * (2 * b + (c - a) * s + (2 * a - 5 * b + 4 * c - d) * s * s + (3 * b - a - 3 * c + d) * s ** 3))
    return r + [p[-2]]

def cable(nombre, grupo, pts, radio, mat, lados=16):
    c = catmull(pts)
    v, f, eje = [], [], None
    for i, q in enumerate(c):
        tan = (c[min(i + 1, len(c) - 1)] - c[max(i - 1, 0)]).normalized()
        eje = tan.orthogonal() if eje is None else eje - tan * eje.dot(tan)
        eje.normalize()
        otro = tan.cross(eje)
        for k in range(lados):
            a = 2 * math.pi * k / lados
            v.append((q + (eje * math.cos(a) + otro * math.sin(a)) * radio) * E)
    for i in range(len(c) - 1):
        for k in range(lados):
            a, b = i * lados + k, i * lados + (k + 1) % lados
            f.append((a, b, b + lados, a + lados))
    f += [tuple(range(lados))[::-1], tuple(range(len(v) - lados, len(v)))]
    objeto(nombre, grupo, v, f, mat, 50)

def caja(nombre, grupo, u0, v0, w0, u1, v1, w1, mat, bisel=0.25):
    v = [(x * E, y * E, z * E) for x in (u0, u1) for y in (v0, v1) for z in (w0, w1)]
    f = [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)]
    o = objeto(nombre, grupo, v, f, mat)
    if bisel:
        mod = o.modifiers.new("b", "BEVEL")
        mod.width, mod.segments, mod.harden_normals = bisel * E, 3, True
        bpy.context.view_layer.objects.active = o
        bpy.ops.object.modifier_apply(modifier=mod.name)
    return o

# Servo: tres hilos y enchufe negro de tres vías en la trasera
for nombre, ruta in META["rutas"].items():
    cable(nombre, "servo", ruta, 0.5, nombre)
u0, v0, w0, u1, v1, w1 = META["enchufe"]
caja("enchufe_servo", "servo", u0, v0, w0, u1, v1, w1, "pa_negro", 0.4)
for i in range(3):                                      # ventanas con el terminal a la vista
    u = 5.5 + 2.0 * i
    caja(f"ventana_{i}", "servo", u - 0.55, -18.4, w1 - 0.05, u + 0.55, -16.0, w1 + 0.02, "niquel", 0)

# Interior del servo, en volúmenes simples: placa, potenciómetro, motor y tren de engranajes
ou, ov, ow = META["servo_origen"]
def cilindro(nombre, x, y0_, y1_, r, mat, dientes=0):
    """Eje vertical; x e y en las coordenadas del modelo del SG90 (x hacia V, y hacia W)."""
    n = max(48, dientes * 4)
    v = []
    for y in (y0_, y1_):
        for i in range(n):
            a = 2 * math.pi * i / n
            rr = r - (0.35 if dientes and i % 4 > 1 else 0)
            v.append(((ou + 27.8 + rr * math.cos(a)) * E, (ov + x + rr * math.sin(a)) * E, (ow + y) * E))
    f = [(i, (i + 1) % n, (i + 1) % n + n, i + n) for i in range(n)] + [tuple(range(n))[::-1], tuple(range(n, 2 * n))]
    objeto(nombre, "servo", v, f, mat)

caja("servo_placa", "servo", ou + 23.2, ov - 3.0, ow + 9.0, ou + 32.4, ov + 16.0, ow + 10.0, "pcb_bateria", 0.1)
caja("servo_potenciometro", "servo", ou + 24.8, ov - 1.6, ow + 13.5, ou + 30.8, ov + 4.6, ow + 20.0, "pa_negro", 0.5)
caja("servo_chip", "servo", ou + 25.5, ov + 3.0, ow + 10.0, ou + 30.0, ov + 6.0, ow + 11.0, "pa_negro", 0.1)
cilindro("servo_motor", 11.2, 10.5, 22.0, 4.4, "motor")
cilindro("servo_motor_tapa", 11.2, 22.0, 23.0, 3.0, "laton")
cilindro("servo_pinon", 11.2, 23.0, 26.8, 1.3, "laton", 9)
cilindro("servo_eje_pot", 1.5, 20.0, 29.0, 1.0, "motor")
cilindro("servo_engranaje_1", 7.4, 23.2, 24.8, 3.6, "engranaje", 30)
cilindro("servo_engranaje_2", 1.5, 24.8, 26.8, 4.4, "engranaje", 36)

# Batería 802540: mismas envolventes que modelos.bateria
bat = META["bateria"]
bu, bv, ancho, largo, alto = bat["datos"]
w_c, y0, y1 = bat["base"] + alto / 2, bv - largo / 2 + 3.5, bv + largo / 2

def bolsa(nu=96, nv=130):
    v, f = [], []
    for j in range(nv + 1):
        s = (1 - math.cos(math.pi * j / nv)) / 2       # más anillos en los extremos
        y = y0 + (y1 - y0) * s
        borde = min(y - y0, y1 - y)
        fin = 0.22 + 0.78 * min(borde / 2.6, 1) ** 0.45  # los sellos de los extremos son delgados
        for i in range(nu):
            a = 2 * math.pi * i / nu
            cx, cz = math.cos(a), math.sin(a)
            x = math.copysign(abs(cx) ** 0.36, cx) * ancho / 2
            z = math.copysign(abs(cz) ** 0.62, cz) * (alto / 2 - 0.12) * fin          # 0,12 de margen para la cinta
            r = abs(x) / (ancho / 2)
            z *= 1 - 0.07 * math.exp(-((r - 0.87) / 0.025) ** 2)          # doblez lateral
            # pliegues suaves: solo cerca de los bordes y siempre hacia dentro
            cerca = max(math.exp(-borde / 3.0), max(0.0, r - 0.8) * 4)
            arruga = abs(noise.noise(Vector((x * 0.75, y * 0.3 if r > 0.8 else y * 0.8, z * 0.2))))
            z *= 1 - min(cerca, 1) * arruga * 0.28
            v.append(((bu + x) * E, y * E, (w_c + z) * E))
    for j in range(nv):
        for i in range(nu):
            a, b = j * nu + i, j * nu + (i + 1) % nu
            f.append((a, a + nu, b + nu, b))
    f += [tuple(range(nu)), tuple(range(len(v) - nu, len(v)))[::-1]]
    return v, f

yc = (y0 + y1) / 2
objeto("bolsa", "bateria", *bolsa(), "bolsa", 50,
       uv=lambda p: ((p.y / E - yc) / 30 + 0.5, (bu - p.x / E) / 20 + 0.5 if p.z / E > w_c else -1.0))
def media_bolsa(x, y):
    """Semialtura de la bolsa en (x desde su centro, y), sin contar las arrugas."""
    borde = y - y0
    if borde < 0:
        return 0.0
    fin = 0.22 + 0.78 * min(borde / 2.6, 1) ** 0.45
    r = min(abs(x) / (ancho / 2), 1)
    return (alto / 2 - 0.12) * fin * (1 - r ** 5.6) ** 0.31 * (1 - 0.07 * math.exp(-((r - 0.87) / 0.025) ** 2))

# circuito de protección y lengüetas, visibles bajo la cinta
ini = bv - largo / 2
caja("placa_proteccion", "bateria", bu - ancho / 2 + 1.6, ini + 0.4, w_c - 0.5, bu + ancho / 2 - 1.6, y0 - 0.5, w_c + 0.5, "pcb_bateria", 0.15)
for i, (dx, lx, ly) in enumerate(((-6.0, 2.8, 1.7), (-1.5, 1.6, 1.2), (3.5, 3.0, 2.0), (7.6, 1.0, 0.6))):
    caja(f"chip_bateria_{i}", "bateria", bu + dx - lx / 2, ini + 1.0, w_c + 0.5, bu + dx + lx / 2, ini + 1.0 + ly, w_c + 1.15, "pa_negro", 0.1)
for i, dx in enumerate((-8.6, -4.0, 0.3, 1.5, 5.8, 6.8, 9.2)):      # soldaduras
    caja(f"pad_bateria_{i}", "bateria", bu + dx - 0.4, ini + 2.1, w_c + 0.5, bu + dx + 0.4, ini + 2.9, w_c + 0.62, "niquel", 0.05)
for dx in (-7.0, 7.0):
    caja(f"lengueta{dx:.0f}", "bateria", bu + dx - 2, y0 - 1.6, w_c + 0.45, bu + dx + 2, y0 + 0.3, w_c + 0.65, "niquel", 0.05)

def cinta(nx=90, semi=10.4):
    """Película de 0,06 mm: sube a la bolsa, cruza la placa, dobla por el extremo y vuelve por debajo."""
    def perfil(x):
        onda = 0.22 * noise.noise(Vector((x * 0.55, 3.1, 0)))           # borde de corte, no del todo recto
        ys = [y0 + 3.2 + onda - (3.2 + onda) * i / 24 for i in range(25)]
        ys += [y0 - (y0 - ini - 0.4) * i / 14 for i in range(1, 15)]
        arriba = [(y, max(media_bolsa(x, y), 1.28) + 0.06) for y in ys]
        r = arriba[-1][1]
        doblez = [(ini + 0.4 - 0.3 * math.sin(math.pi * i / 10), r * math.cos(math.pi * i / 10)) for i in range(1, 10)]
        return arriba + doblez + [(y, -z) for y, z in reversed(arriba)]
    v, f = [], []
    for j in range(nx + 1):
        x = -semi + 2 * semi * j / nx
        for y, z in perfil(x):
            pliegue = 0.04 * abs(noise.noise(Vector((x * 0.9, y * 0.45, 7.0))))
            v.append(((bu + x) * E, y * E, (w_c + z + math.copysign(pliegue, z)) * E))
    n = len(v) // (nx + 1)
    for j in range(nx):
        for i in range(n - 1):
            a = j * n + i
            f.append((a, a + n, a + n + 1, a + 1))
    return v, f

objeto("kapton", "bateria", *cinta(), "kapton", 50)
o = bpy.data.objects["kapton"]
mod = o.modifiers.new("s", "SOLIDIFY")
mod.thickness, mod.offset = 0.06 * E, 0
bpy.context.view_layer.objects.active = o
bpy.ops.object.modifier_apply(modifier=mod.name)
cu, cv, cw = bat["conector"]
atras = bv - largo / 2
for dw, du, mat in ((-1, -7.4, "cable_rojo"), (1, -5.6, "cable_negro")):
    cable(mat, "bateria", [(bu + du, atras + 0.9, w_c - 0.5), (bu + du - 0.5, atras - 0.7, w_c - 1.4), (bu + du - 2.2, atras - 1.6, 5.4),
                           (cu - 1.5, atras + 1, 5.4), (cu, cv + 11.5, cw + dw - 1.5), (cu, cv + 7.8, cw + dw)], 0.6, mat)
caja("jst_bateria", "bateria", cu - 2.25, cv + 6.0, cw - 2.9, cu + 2.25, cv + 8.0, cw + 2.9, "pa_blanco", 0.3)
for dw in (-1, 1):
    caja(f"jst_via{dw}", "bateria", cu - 0.9, cv + 7.9, cw + dw - 0.75, cu + 0.9, cv + 8.02, cw + dw + 0.75, "pa_negro", 0)


# ---------- comprobación y guardado ----------
bpy.context.view_layer.update()
def limites(obs):
    p = np.array([o.matrix_world @ v.co for o in obs for v in o.data.vertices]) / E
    return p.min(0), p.max(0)

peor = 0
for d in META["objetos"]:
    a, b = limites([bpy.data.objects[d["nombre"]]])
    peor = max(peor, np.abs(a - d["caja"][0]).max(), np.abs(b - d["caja"][1]).max())
print(f"CAJAS: desviación máxima respecto al CAD {peor:.3f} mm")
a, b = limites([o for o in COL["bateria"].objects if o.name in ("bolsa", "kapton")])
print("BATERIA (CAD: U", bu - ancho / 2, bu + ancho / 2, "V", atras, y1, "W", bat["base"], bat["base"] + alto, ") malla", a.round(2), b.round(2))
a, b = limites([o for c in COL.values() for o in c.objects if o.type == "MESH"])
print("CONJUNTO", a.round(2), b.round(2), "objetos", len([o for o in bpy.data.objects if o.type == "MESH"]))
bpy.ops.wm.save_as_mainfile(filepath=f"{AQUI}/build/mecanica.blend", compress=True)
print(f"BLEND {os.path.getsize(f'{AQUI}/build/mecanica.blend') / 1e6:.1f} MB")


# ---------- imágenes de prueba (no se guardan en el .blend) ----------
def pruebas(cuales):
    escena.render.engine = "CYCLES"
    escena.cycles.samples, escena.cycles.use_denoising = 48, True
    escena.view_settings.view_transform = "AgX"
    escena.view_settings.look = "AgX - Medium High Contrast"
    mundo = escena.world = bpy.data.worlds.new("m")
    mundo.use_nodes = True
    fondo = mundo.node_tree.nodes["Background"]
    fondo.inputs[0].default_value, fondo.inputs[1].default_value = (0.55, 0.57, 0.60, 1), 0.55
    def luz(pos, foco, energia, tam):
        l = bpy.data.lights.new("l", "AREA")
        l.energy, l.size = energia, tam
        o = bpy.data.objects.new("l", l)
        escena.collection.objects.link(o)
        o.location = pos
        o.rotation_euler = (Vector(foco) - o.location).to_track_quat("-Z", "Y").to_euler()
        return o
    cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
    escena.collection.objects.link(cam)
    escena.camera = cam
    bpy.ops.mesh.primitive_plane_add(size=200, location=(0, 0, -0.01))
    piso = bpy.context.object
    m, t, p = nuevo("piso", Base_Color=(0.35, 0.36, 0.38), Roughness=0.55)
    piso.data.materials.append(m)

    def foto(nombre, pos, foco, lente, res):
        cam.location = pos
        cam.rotation_euler = (Vector(foco) - cam.location).to_track_quat("-Z", "Y").to_euler()
        cam.data.lens, cam.data.clip_start = lente, 0.1
        escena.render.resolution_x, escena.render.resolution_y = res
        escena.render.filepath = f"{AQUI}/build/prueba_mecanica_{nombre}.png"
        bpy.ops.render.render(write_still=True)

    def visibles(*g):
        for k, c in COL.items():
            c.hide_render = bool(g) and k not in g

    f = (0, 0, 6)
    luces = [luz((14, 22, 20), f, 5500, 8), luz((-22, 8, 10), f, 2200, 12), luz((6, -24, 16), f, 3500, 6)]
    if "conjunto" in cuales:
        visibles()
        foto("conjunto", (19, 31, 17), (0, 0, 6.0), 75, (700, 900))
    if "capas" in cuales:
        visibles()
        rasante = luz((-9, 9, 5.5), (0, 3, 2.5), 350, 2)
        foto("capas", (3.6, 13.5, 4.6), (0, 2.9, 2.55), 90, (900, 700))
        bpy.data.objects.remove(rasante)
    piso.hide_render = True
    fondo.inputs[1].default_value = 0.9
    if "servo" in cuales:                                # servo, palanca, cables y batería, sin la carcasa
        visibles("servo", "palanca", "bateria", "m2_orejas", "m2_eje")
        # la batería se acerca al servo solo para la foto
        EJE["bateria"].location = (-0.3, 0.6, 2.7)
        for o in luces:
            o.data.energy *= 0.8
        foto("servo_bateria", (15, 9, 15), (0.1, -0.2, 5.3), 70, (900, 850))
        EJE["bateria"].location = (0, 0, 0)
    if "kapton" in cuales:
        visibles("bateria")
        foto("kapton", (-0.9, -6.2, 4.6), (0.3, -1.45, 0.85), 85, (700, 500))
    if "costado" in cuales:
        visibles("servo", "palanca")
        foto("costado", (-13, 4, 8), (0, 0, 6.6), 85, (600, 600))
    if "cuna" in cuales:
        visibles("cuna", "puerta_giratoria", "bahia", "cuerpo")
        foto("cuna", (-5, -10, 15.5), (0, -1.6, 11.6), 100, (900, 650))
    if "tornillos" in cuales:
        visibles("cubierta", "servo", "palanca", "m2_orejas", "m3_radiales", "m3_cuna", "m2_eje")
        foto("tornillos", (7, 8, 2.0), (0, 0, 7.4), 75, (900, 700))
    if "arriba" in cuales:
        visibles("cuna", "puerta_giratoria", "bahia", "cuerpo")
        foto("arriba", (-12, -20, 26), (0, 0, 9), 90, (800, 800))

if "--pruebas" in sys.argv:
    pruebas(sys.argv[sys.argv.index("--pruebas") + 1:] or ["conjunto", "capas", "servo"])
