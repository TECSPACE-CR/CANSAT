"""Exporta el cobre real de la OBCC (poligonos rellenos, pads, pistas y vias) a JSON, en mm. Correr con el Python de KiCad."""
import json, sys, pcbnew as k
b = k.LoadBoard(sys.argv[1]); mm = lambda v: round(v / 1e6 - 50, 4)
def pol(ps):
    r = []
    for i in range(ps.OutlineCount()):
        f = lambda c: [[mm(c.CPoint(j).x), mm(c.CPoint(j).y)] for j in range(c.PointCount())]
        r.append({"ext": f(ps.Outline(i)), "huecos": [f(ps.Hole(i, h)) for h in range(ps.HoleCount(i))]})
    return r
sal = {"capas": {}, "vias": [], "pads": []}
for nom, l in (("F", k.F_Cu), ("B", k.B_Cu)):
    c = []
    for z in b.Zones():
        if not z.GetIsRuleArea() and z.IsOnLayer(l): c += [{"red": z.GetNetname(), **p} for p in pol(z.GetFilledPolysList(l))]
    for o in list(b.GetTracks()) + [p for f in b.GetFootprints() for p in f.Pads() if p.GetAttribute() != k.PAD_ATTRIB_NPTH]:
        if o.IsOnLayer(l):
            s = k.SHAPE_POLY_SET(); o.TransformShapeToPolygon(s, l, 0, 5000, k.ERROR_INSIDE)
            c += [{"red": o.GetNetname(), **p} for p in pol(s)]
    sal["capas"][nom] = c
for t in b.GetTracks():
    if t.GetClass() == "PCB_VIA": sal["vias"].append([mm(t.GetPosition().x), mm(t.GetPosition().y), t.GetDrillValue() / 1e6, t.GetNetname()])
for f in b.GetFootprints():
    for p in f.Pads():
        q = p.GetPosition(); sal["pads"].append([f.GetReference(), p.GetNumber(), p.GetNetname(), mm(q.x), mm(q.y), p.GetDrillSize().x / 1e6, p.IsOnLayer(k.F_Cu), p.IsOnLayer(k.B_Cu)])
s = k.SHAPE_POLY_SET(); b.GetBoardPolygonOutlines(s, True) if True else 0
sal["borde"], sal["espesor"] = pol(s), b.GetDesignSettings().GetBoardThickness() / 1e6
json.dump(sal, open(sys.argv[2], "w"), separators=(",", ":"))
print("espesor", sal["espesor"], {n: len(c) for n, c in sal["capas"].items()}, "vias", len(sal["vias"]), "borde", len(sal["borde"]), len(sal["borde"][0]["ext"]))
print([p for p in sal["pads"] if p[0] in ("TP1", "R3", "R4", "R5") or (p[0] == "U1" and p[1] in ("8", "9", "10"))])
