"""Colorea por capas el modelo del GPS exportado de Fusion (un solo sólido). Uso: python pcb/lib/gps_color.py"""
import os
import build123d as b

aqui = os.path.dirname(os.path.abspath(__file__))
s = b.import_step(os.path.join(aqui, "../../mecanica/fusion_step/ADS__GPS.step"))
caras = sorted({round(f.center().Z, 2) for f in s.faces() if abs(f.normal_at(f.center()).Z) > 0.99})
ancho = lambda z: (s & (b.Pos(0, 0, z) * b.Box(60, 60, 0.02))).bounding_box().size.X
medios = [(a, z, ancho((a + z) / 2)) for a, z in zip(caras, caras[1:])]
pcb0 = min(a for a, z, w in medios if w > 27)
pcb1 = max(z for a, z, w in medios if w > 27)
capa = lambda z0, z1: s & (b.Pos(0, 0, (z0 + z1) / 2) * b.Box(60, 60, z1 - z0))
bb = s.bounding_box()
partes = []
for nombre, solido, color in (("ceramica", capa(bb.min.Z, pcb0), (0.86, 0.80, 0.66)),
                              ("pcb", capa(pcb0, pcb1), (0.02, 0.36, 0.20)),
                              ("blindaje", capa(pcb1, bb.max.Z), (0.66, 0.68, 0.70)),
                              ("parche", b.Pos(0, 0, bb.min.Z - 0.02) * b.Box(17, 17, 0.04), (0.80, 0.80, 0.82))):
    p = b.Compound(solido.solids())
    p.color, p.label = b.Color(*color), nombre
    partes.append(p)
b.export_step(b.Compound(children=partes, label="GPS"), os.path.join(aqui, "3d/GPS_28x28.step"))
print("caras z", caras, "pcb", pcb0, pcb1)
