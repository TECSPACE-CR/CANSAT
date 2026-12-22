"""Lee las 4 placas y deja en placas_datos.json lo que placas.py necesita: cobre, vías y pads (mm, origen 50,50).
Ejecutar con el Python de KiCad."""
import json, os
import pcbnew

AQUI = os.path.dirname(os.path.abspath(__file__))
T = pcbnew.ToMM
xy = lambda v: [round(T(v.x) - 50, 4), round(T(v.y) - 50, 4)]
cara = lambda capa: "F" if capa == pcbnew.F_Cu else "B"

def lazos(ps):
    return [[[xy(o.CPoint(i)) for i in range(o.PointCount())] for o in
             [ps.Outline(n)] + [ps.Hole(n, h) for h in range(ps.HoleCount(n))]] for n in range(ps.OutlineCount())]

datos = {}
for nombre in ("pds", "obcc", "sensores", "trasera"):
    b = pcbnew.LoadBoard(f"{AQUI}/../../pcb/{nombre}/{nombre}.kicad_pcb")
    d = dict(zonas=[], pistas=[], vias=[], pads=[])
    for z in b.Zones():
        if not z.GetIsRuleArea():
            capa = z.GetLayer()
            d["zonas"].append(dict(cara=cara(capa), polis=lazos(z.GetFilledPolysList(capa))))
    for t in b.GetTracks():
        if t.GetClass() == "PCB_VIA":
            d["vias"].append(xy(t.GetPosition()))
        else:
            d["pistas"].append(dict(cara=cara(t.GetLayer()), a=xy(t.GetStart()), b=xy(t.GetEnd()), w=T(t.GetWidth())))
    for f in b.GetFootprints():
        for p in f.Pads():
            s = p.GetSize()
            d["pads"].append(dict(ref=f.GetReference(), dnp=f.IsDNP(), cara="B" if f.IsFlipped() else "F",
                                  at=xy(p.GetPosition()), tam=[T(s.x), T(s.y)], giro=p.GetOrientationDegrees(),
                                  taladro=T(p.GetDrillSize().x), redondo=p.GetShape(pcbnew.F_Cu) == pcbnew.PAD_SHAPE_CIRCLE,
                                  cu=p.IsOnLayer(pcbnew.F_Cu) or p.IsOnLayer(pcbnew.B_Cu)))
    datos[nombre] = d
json.dump(datos, open(f"{AQUI}/placas_datos.json", "w"), separators=(",", ":"))
