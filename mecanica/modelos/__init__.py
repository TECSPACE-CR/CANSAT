"""Modelos 3D de piezas compradas, ya colocados en los ejes de carcasa.py. Origen de cada uno en FUENTES.md."""
import os
import build123d as b
import carcasa as c

AQUI = os.path.dirname(os.path.abspath(__file__))
LATON, AZUL, BLANCO, METAL = (0.85, 0.65, 0.22), (0.12, 0.35, 0.80), (0.93, 0.93, 0.90), (0.75, 0.76, 0.80)

def _solidos(archivo):
    def baja(x):
        if x.children:
            for h in x.children:
                yield from baja(h)
        else:
            for q in x.solids():
                yield x.label, (q.moved(x.parent.global_location) if x.parent else q)
    return list(baja(b.import_step(os.path.join(AQUI, archivo))))

def servo(piso, v=6.0):
    """SG90 de pie, eje hacia arriba, con la palanca de un solo brazo hacia U-. El archivo trae tres palancas superpuestas."""
    r = []
    for nombre, s in _solidos("servo_SG90.step"):
        if "Pro.3_" in nombre or "Pro.4_" in nombre or "Pro.5_" in nombre:
            continue                                            # otras palancas y tornillos de montaje
        k = s.bounding_box()
        blanco = "Pro.2_" in nombre or k.min.Y > 28 or k.size.Z < 0.2
        color = METAL if "Pro.6_" in nombre else BLANCO if blanco else AZUL
        r.append((b.Pos(-6.65, v + 27.8, piso - 6.2) * b.Rot(90, 0, 0) * s, color))
    return r

def insertos(sitios):
    """sitios = [(punto de la boca, dirección hacia adentro)]; el modelo mide Ø4,6 x 3 mm con el eje en Y."""
    s = _solidos("inserto_M3_corto.step")[0][1]
    s = b.Rot(90, 0, 0) * s                                     # eje a Z, de 0 a 3
    return [(b.Plane(origin=o, z_dir=d).location * s, LATON) for o, d in sitios]

def tornillos(tipo, sitios):
    """tipo = boton | avellanado (ver tornillos.py); sitios = [(origen, dirección de la punta)]."""
    s = b.Rot(180, 0, 0) * _solidos(f"tornillo_M3x6_{tipo}.step")[0][1]
    return [(b.Plane(origin=o, z_dir=d).location * s, (0.22, 0.22, 0.24)) for o, d in sitios]

def bateria():
    """LiPo 802540 modelada a su medida nominal (no hay STEP publicado): bolsa, pliegue de terminales y cables."""
    u, v, a, l, h = c.BATERIA
    w = c.T_BASE + h / 2
    bolsa = b.Pos(u, v - 1.75, w) * b.Box(a, l - 3.5, h)
    bolsa = b.fillet(bolsa.edges().filter_by(b.Axis.Y), 2.2)
    r = [(bolsa, METAL), (b.Pos(u, v + l / 2 - 1.75, w) * b.Box(a - 1, 3.5, h - 2.5), (0.95, 0.75, 0.15))]
    for du, color in ((-4, (0.80, 0.10, 0.10)), (-6.5, (0.08, 0.08, 0.08))):
        r.append((b.Pos(u + du, v + l / 2 + 2, w) * b.Rot(90, 0, 0) * b.Cylinder(0.65, 4), color))
    return r
