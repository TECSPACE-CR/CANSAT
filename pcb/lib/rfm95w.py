"""Modelo 3D SIMPLIFICADO del RFM95W (16 x 16 mm). Alturas supuestas; no sirve para verificar tolerancias."""
import os
from build123d import Box, Color, Compound, Pos, export_step

pcb = Pos(0, 0, 0.5) * Box(16, 16, 1.0)
pcb.color = Color(0.05, 0.25, 0.55)
chip = Pos(1, 1, 1.45) * Box(6, 6, 0.9)
chip.color = Color(0.1, 0.1, 0.1)
xtal = Pos(-3.5, -4, 1.4) * Box(3.2, 2.5, 0.8)
xtal.color = Color(0.75, 0.75, 0.75)
pads = [Pos(x, -7 + 2 * i, 0.5) * Box(1, 1.2, 1.02) for x in (-7.5, 7.5) for i in range(8)]
for p in pads:
    p.color = Color(0.85, 0.7, 0.2)
export_step(Compound(children=[pcb, chip, xtal, *pads]), os.path.join(os.path.dirname(os.path.abspath(__file__)), "3d", "RFM95W.step"))
