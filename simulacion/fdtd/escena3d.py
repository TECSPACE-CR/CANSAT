"""Placa OBCC real en Cycles: por cuadro deja color y profundidad (EXR) y la camara, para componer despues el campo.
  blender -b obcc.blend --python escena3d.py -- --salida placa --ancho 1080 --alto 960 --cuadros 0:750 --muestras 48 [--cpu] [--png]"""
import json
import math
import os
import sys
import bpy
from mathutils import Matrix, Vector

ARG = sys.argv[sys.argv.index("--") + 1:]
val = lambda k, d: ARG[ARG.index(k) + 1] if k in ARG else d
sys.path.insert(0, os.getcwd())
import tomas

N = tomas.NF


def camara(cam, i):
    p, f, le = tomas.camara(i)
    cam.location, cam.data.lens = p, le
    cam.rotation_euler = (Vector(f) - Vector(p)).to_track_quat("-Z", "Y").to_euler()
    d = (Vector(f) - Vector(p)).length
    cam.data.dof.use_dof, cam.data.dof.focus_distance = True, d
    cam.data.dof.aperture_fstop = {2: 0.35}.get(tomas.toma(i)[0], 0.8) * max(1, d / 10)      # fondo suave en el primer plano


def luz(sc, nombre, pos, mira, tam, fuerza, color):
    l = bpy.data.lights.new(nombre, "AREA")
    l.size, l.energy, l.color = tam, fuerza, color
    o = bpy.data.objects.new(nombre, l)
    o.location = pos
    o.rotation_euler = (Vector(mira) - Vector(pos)).to_track_quat("-Z", "Y").to_euler()
    sc.collection.objects.link(o)


def piezas(sc):
    """Pi completo: capacitores en R4 y R5 y bobina en R3 (los tres lugares existen en la placa; R4 y R5 vienen sin montar)."""
    bpy.context.view_layer.update()
    base = bpy.data.objects["obcc_C1"]
    esq = [base.matrix_world @ Vector(v) for v in base.bound_box]
    lo, hi = (Vector([q(v[i] for v in esq) for i in range(3)]) for q in (min, max))
    cen, tam = Vector(((lo.x + hi.x) / 2, (lo.y + hi.y) / 2, hi.z)), hi - lo      # hi.z: cara que apoya en la placa
    azul = bpy.data.materials.new("bobina")
    azul.use_nodes = True
    n = next(q for q in azul.node_tree.nodes if q.type == "BSDF_PRINCIPLED")
    n.inputs["Base Color"].default_value, n.inputs["Roughness"].default_value = (0.03, 0.10, 0.30, 1), 0.3
    r = []
    for nom, x, y, giro, alto in (("R5", 11.6, 20.22, 90, 0.8), ("R3", 9.35, 21.05, 0, 0.8), ("R4", 7.1, 20.22, 90, 0.8)):
        o = base.copy()
        o.data, o.parent, o.name = base.data.copy(), None, "pi_" + nom
        if nom == "R3":
            for k, m in enumerate(o.data.materials):
                if m and "mlcc" in m.name:
                    o.data.materials[k] = azul
        esc = Matrix.Diagonal((0.16 / tam.x, 0.08 / tam.y, alto / 10 / tam.z, 1))
        fin = Matrix.Translation(((x - 22) / 10, (22.4 - y) / 10, cen.z)) @ Matrix.Rotation(math.radians(giro), 4, "Z") @ esc @ Matrix.Translation(-cen) @ base.matrix_world
        sc.collection.objects.link(o)
        r.append((o, fin))
    return r, bpy.data.objects["obcc_R3"]


def coloca(pz, puente, i):
    """Las piezas entran durante la toma 2; antes, la placa esta como en el diseno (R3 = 0 ohm, R4 y R5 vacios)."""
    k, s, u = tomas.toma(i)
    puente.hide_render = k > 2 or (k == 2 and u > 0.18)
    for j, (o, fin) in enumerate(pz):
        a = 1.0 if k > 2 else (u - 0.16 - 0.05 * j) / 0.10 if k == 2 else -1
        o.hide_render = a <= 0
        a = min(max(a, 0), 1)
        o.matrix_world = Matrix.Translation((0, 0, -0.9 * (1 - tomas.golpe(a)))) @ fin


def main():
    sc = bpy.context.scene
    c = (0, 0, 2.9)
    luz(sc, "clave", (-7, -8, 11), c, 5, 1500, (1, 0.95, 0.88))
    luz(sc, "borde", (6, 9, 7), c, 4, 1300, (0.55, 0.7, 1))
    luz(sc, "abajo", (-8, -4, -6), c, 5, 1500, (0.85, 0.92, 1))
    luz(sc, "contra", (7, -5, -4), c, 4, 700, (0.5, 0.62, 1))
    w = sc.world = bpy.data.worlds.new("mundo")
    w.use_nodes = True
    fondo = next((n for n in w.node_tree.nodes if n.type == "BACKGROUND"), None)
    if not fondo:
        fondo, sal_ = w.node_tree.nodes.new("ShaderNodeBackground"), w.node_tree.nodes.new("ShaderNodeOutputWorld")
        w.node_tree.links.new(fondo.outputs[0], sal_.inputs[0])
    fondo.inputs[0].default_value = (0.012, 0.018, 0.034, 1)
    cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
    cam.data.sensor_width, cam.data.sensor_fit, cam.data.clip_end = 36, "HORIZONTAL", 1000
    sc.collection.objects.link(cam)
    sc.camera = cam
    r, cy = sc.render, sc.cycles
    r.engine = "CYCLES"
    r.resolution_x, r.resolution_y, r.resolution_percentage = int(val("--ancho", 1080)), int(val("--alto", 960)), 100
    r.use_persistent_data = True
    cy.samples, cy.use_adaptive_sampling, cy.adaptive_threshold, cy.use_denoising, cy.max_bounces = int(val("--muestras", 128)), True, 0.012, True, 8
    cy.denoiser, cy.denoising_input_passes, cy.denoising_prefilter = "OPENIMAGEDENOISE", "RGB_ALBEDO_NORMAL", "FAST" if "--rapido" in ARG else "ACCURATE"
    if "--cpu" not in ARG:
        p = bpy.context.preferences.addons["cycles"].preferences
        p.compute_device_type = "OPTIX"
        p.refresh_devices()
        for d in p.devices:
            d.use = d.type == "OPTIX"
        cy.device, cy.denoising_use_gpu = "GPU", True
    sc.view_layers[0].use_pass_z = True
    sal = os.path.abspath(val("--salida", "placa"))
    os.makedirs(sal, exist_ok=True)
    f = r.image_settings
    if "--png" in ARG:
        f.file_format = "PNG"
    else:
        if hasattr(f, "media_type"):
            f.media_type = "MULTI_LAYER_IMAGE"
        f.file_format, f.color_depth, f.exr_codec = "OPEN_EXR_MULTILAYER", "16", "NONE" if "--rapido" in ARG else "ZIP"
        f.color_depth = "32"                                     # la profundidad necesita 32 bits
    a = val("--cuadros", f"0:{N}")
    cuadros = range(*map(int, a.split(":"))) if ":" in a else [int(x) for x in a.split(",")]
    pz, puente = piezas(sc)
    cams, lentes = {}, {}
    for i in range(N):
        camara(cam, i)
        bpy.context.view_layer.update()
        cams[i], lentes[i] = [list(x) for x in cam.matrix_world], cam.data.lens
    json.dump(dict(matriz=cams, lente=lentes, sensor=36, ancho=r.resolution_x, alto=r.resolution_y), open(os.path.join(sal, "camara.json"), "w"))
    for i in cuadros:
        ruta = os.path.join(sal, f"p{i:04d}" + (".png" if "--png" in ARG else ".exr"))
        if os.path.exists(ruta):
            continue
        camara(cam, i)
        coloca(pz, puente, i)
        r.filepath = ruta
        bpy.ops.render.render(write_still=True)
        print("CUADRO", i, flush=True)


main()
