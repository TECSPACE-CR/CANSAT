"""Antena de resorte de 915 MHz montada en vertical por fuera del borde (medidas supuestas: Ø5,4 x 17 mm, hilo de 0,7 mm)."""
import os
import build123d as b
H, R, X, Z, L = 0.35, 2.35, -6.6, 1.5, 17
hel = b.Pos(X, 0, Z) * b.Helix(pitch=1.4, height=L, radius=R)
esp = b.sweep(sections=b.Plane(origin=hel @ 0, z_dir=hel % 0) * b.Circle(H), path=hel)
pie = b.Pos(0, 0, (Z - 2.2) / 2) * b.Cylinder(H, Z + 2.2)
largo = -(X + R)
brazo = b.Pos(-largo / 2, 0, Z) * b.Rot(0, 90, 0) * b.Cylinder(H, largo)
b.export_step(b.Compound([*esp.solids(), pie, brazo]), os.path.join(os.path.dirname(os.path.abspath(__file__)), "3d", "antena_vertical.step"))
