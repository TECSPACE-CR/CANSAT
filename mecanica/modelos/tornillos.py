"""Genera el tornillo M3 x 6 de cabeza cilíndrica (ISO 4762: Ø5,5 x 3, llave de 2,5) con rosca real en STEP.
Eje Z: Z = 0 es el asiento de la cabeza y la punta queda en Z = -6."""
import os
import build123d as b

AQUI = os.path.dirname(os.path.abspath(__file__))
PASO, R, R_FONDO, LARGO, LLAVE = 0.5, 1.5, 1.193, 6.0, 2.5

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

def cilindrico():
    k = 3.0
    cabeza = b.Pos(0, 0, k / 2) * b.Cylinder(2.75, k)
    cabeza = b.fillet(cabeza.edges().sort_by(b.Axis.Z)[-1], 0.3)
    return (cabeza - hueco(k, 1.3)) + rosca(-LARGO, 0.05)

if __name__ == "__main__":
    p = cilindrico()
    k = p.bounding_box()
    print("sólidos", len(p.solids()), "válido", p.is_valid, f"Ø{k.size.X:.2f} Z {k.min.Z:.2f} a {k.max.Z:.2f} volumen {p.volume:.1f} mm3")
    b.export_step(b.Compound(p.solids()), f"{AQUI}/tornillo_M3x6_cilindrico.step")
