"""Genera los tornillos M3 x 6 con rosca real (paso 0,5) en STEP. Eje Z: la punta queda hacia Z-.
- boton:      ISO 7380, cabeza Ø5,7 x 1,65; Z = 0 es el asiento bajo la cabeza.
- avellanado: ISO 10642, cono de 90° hasta Ø6; Z = 0 es la cara de la cabeza (el largo la incluye)."""
import os
import build123d as b

AQUI = os.path.dirname(os.path.abspath(__file__))
PASO, R, R_FONDO, LARGO, LLAVE = 0.5, 1.5, 1.193, 6.0, 2.0

def rosca(z0, z1):
    """Núcleo y filete de perfil ISO de z0 a z1, con la punta achaflanada."""
    alto = z1 - z0 + 2 * PASO
    h = b.Helix(PASO, alto, R_FONDO)
    r0, r1 = R_FONDO - 0.05, R
    perfil = b.Plane.XZ * b.make_face(b.Polyline((r0, -0.235), (r1, -0.032), (r1, 0.032), (r0, 0.235), close=True))
    filete = b.Pos(0, 0, z0 - PASO) * b.sweep(perfil, path=h, frame=b.SweepFrame.FRENET)
    limite = b.Pos(0, 0, (z0 + z1) / 2) * b.Cylinder(R + 0.01, z1 - z0)
    limite = b.chamfer(limite.edges().sort_by(b.Axis.Z)[0], 0.35)
    nucleo = (b.Pos(0, 0, (z0 + z1) / 2) * b.Cylinder(R_FONDO, z1 - z0)) & limite
    return nucleo + (filete & limite)

def hueco(z, hondo):
    return b.extrude(b.Plane(origin=(0, 0, z)) * b.RegularPolygon(LLAVE / 2, 6, major_radius=False), -hondo)

def boton():
    k = 1.65
    cabeza = b.Pos(0, 0, k / 2) * b.Cylinder(2.85, k)
    cabeza = b.fillet(cabeza.edges().sort_by(b.Axis.Z)[-1], 1.25)
    return (cabeza - hueco(k, 1.04)) + rosca(-LARGO, 0.05)

def avellanado():
    cabeza = b.Pos(0, 0, -0.9) * b.Cone(1.2, 3.0, 1.8)
    return (cabeza - hueco(0, 1.1)) + rosca(-LARGO, -1.4)

if __name__ == "__main__":
    for f in (boton, avellanado):
        p = f()
        k = p.bounding_box()
        print(f.__name__, "sólidos", len(p.solids()), "válido", p.is_valid, f"Ø{k.size.X:.2f} Z {k.min.Z:.2f} a {k.max.Z:.2f} volumen {p.volume:.1f} mm3")
        b.export_step(b.Compound(p.solids()), f"{AQUI}/tornillo_M3x6_{f.__name__}.step")
