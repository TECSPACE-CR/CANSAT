"""Placa OBCC real en Cycles: por cuadro deja color y profundidad (EXR) y la camara, para componer despues el campo.
  blender -b obcc.blend --python escena3d.py -- --salida placa --ancho 1080 --alto 960 --cuadros 0:300 --muestras 48 [--cpu] [--png]"""
import json
import math
import os
import sys
import bpy
from mathutils import Vector

ARG = sys.argv[sys.argv.index("--") + 1:]
val = lambda k, d: ARG[ARG.index(k) + 1] if k in ARG else d
N = int(val("--total", 300))
suave = lambda t: t * t * t * (t * (6 * t - 15) + 10)


def mezcla(claves, t):
    for (a, x), (b, y) in zip(claves, claves[1:]):
        if t <= b:
            s = suave((t - a) / (b - a))
            return [p + (q - p) * s for p, q in zip(x, y)]
    return list(claves[-1][1])


# fraccion del video: (acimut, elevacion, distancia, foco x, y, z) en BU (10 mm); el radio y la pista estan en la cara de abajo
CAMARA = [(0.0, (205, -58, 9.5, -0.75, 0.5, 2.7)), (0.32, (212, -30, 9.0, -1.6, 0.25, 3.0)), (0.62, (222, 14, 10.5, -1.75, 0.13, 3.55)), (1.0, (262, 22, 11.5, -1.75, 0.13, 3.6))]


def camara(cam, i):
    az, el, d, *f = mezcla(CAMARA, i / (N - 1))
    az, el, f = math.radians(az), math.radians(el), Vector(f)
    cam.location = f + d * Vector((math.cos(el) * math.cos(az), math.cos(el) * math.sin(az), math.sin(el)))
    cam.rotation_euler = (f - cam.location).to_track_quat("-Z", "Y").to_euler()


def luz(sc, nombre, pos, mira, tam, fuerza, color):
    l = bpy.data.lights.new(nombre, "AREA")
    l.size, l.energy, l.color = tam, fuerza, color
    o = bpy.data.objects.new(nombre, l)
    o.location = pos
    o.rotation_euler = (Vector(mira) - Vector(pos)).to_track_quat("-Z", "Y").to_euler()
    sc.collection.objects.link(o)


def main():
    sc = bpy.context.scene
    c = (0, 0, 2.9)
    luz(sc, "clave", (-7, -8, 11), c, 5, 520, (1, 0.95, 0.88))
    luz(sc, "borde", (6, 9, 7), c, 4, 420, (0.55, 0.7, 1))
    luz(sc, "abajo", (-8, -4, -6), c, 5, 420, (0.85, 0.92, 1))
    luz(sc, "contra", (7, -5, -4), c, 4, 160, (0.5, 0.62, 1))
    w = sc.world = bpy.data.worlds.new("mundo")
    w.use_nodes = True
    fondo = next((n for n in w.node_tree.nodes if n.type == "BACKGROUND"), None)
    if not fondo:
        fondo, sal_ = w.node_tree.nodes.new("ShaderNodeBackground"), w.node_tree.nodes.new("ShaderNodeOutputWorld")
        w.node_tree.links.new(fondo.outputs[0], sal_.inputs[0])
    fondo.inputs[0].default_value = (0.004, 0.006, 0.012, 1)
    cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
    cam.data.lens, cam.data.sensor_width, cam.data.sensor_fit = 50, 36, "HORIZONTAL"
    sc.collection.objects.link(cam)
    sc.camera = cam
    r, cy = sc.render, sc.cycles
    r.engine = "CYCLES"
    r.resolution_x, r.resolution_y, r.resolution_percentage = int(val("--ancho", 1080)), int(val("--alto", 960)), 100
    r.use_persistent_data = True
    cy.samples, cy.use_adaptive_sampling, cy.adaptive_threshold, cy.use_denoising, cy.max_bounces = int(val("--muestras", 48)), True, 0.03, True, 5
    cy.denoiser = "OPENIMAGEDENOISE"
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
        f.file_format, f.color_depth, f.exr_codec = "OPEN_EXR_MULTILAYER", "16", "ZIP"
        f.color_depth = "32"                                     # la profundidad necesita 32 bits
    a = val("--cuadros", f"0:{N}")
    cuadros = range(*map(int, a.split(":"))) if ":" in a else [int(x) for x in a.split(",")]
    cams = {}
    for i in range(N):
        camara(cam, i)
        bpy.context.view_layer.update()
        cams[i] = [list(x) for x in cam.matrix_world]
    json.dump(dict(matriz=cams, lente=50, sensor=36, ancho=r.resolution_x, alto=r.resolution_y), open(os.path.join(sal, "camara.json"), "w"))
    for i in cuadros:
        ruta = os.path.join(sal, f"p{i:04d}" + (".png" if "--png" in ARG else ".exr"))
        if os.path.exists(ruta):
            continue
        camara(cam, i)
        r.filepath = ruta
        bpy.ops.render.render(write_still=True)
        print("CUADRO", i, flush=True)


main()
