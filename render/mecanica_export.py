"""Exporta las piezas mecánicas ENSAMBLADAS (compuerta cerrada) a render/build/mecanica_mallas.npz para mecanica.py.
Uso: venv/Scripts/python.exe render/mecanica_export.py
Cada sólido sale aparte, con grupo (colección), material y vértices soldados, en mm y ejes U, V, W.
Los tornillos e insertos salen como una malla base más una matriz por ejemplar. Comprueba cajas y el cable del servo."""
import json
import os
import sys
RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, f"{RAIZ}/mecanica")
sys.argv[1:] = ["piezas"]                     # compuerta.py solo construye
import numpy as np
import build123d as b
import carcasa as c
import exo
import modelos
import compuerta as k

TOL, ANG = 0.025, 0.15
datos, objetos, mallas = {}, [], {}

def malla(nombre, s):
    """Tesela y suelda; guarda v_<nombre> y f_<nombre>. Devuelve las aristas abiertas."""
    p, t = s.tessellate(TOL, ANG)
    v = np.array([(q.X, q.Y, q.Z) for q in p])
    _, uno, inv = np.unique(np.round(v, 3), axis=0, return_index=True, return_inverse=True)
    f = inv.ravel()[np.array(t)]
    f = f[(f[:, 0] != f[:, 1]) & (f[:, 1] != f[:, 2]) & (f[:, 2] != f[:, 0])]
    datos[f"v_{nombre}"], datos[f"f_{nombre}"] = v[uno].astype(np.float32), f.astype(np.int32)
    ar = np.sort(np.concatenate([f[:, [0, 1]], f[:, [1, 2]], f[:, [2, 0]]]), axis=1)
    return int((np.unique(ar, axis=0, return_counts=True)[1] == 1).sum())

def pieza(nombre, grupo, mat, s):
    abiertas = malla(nombre, s)
    q, v = s.bounding_box(), datos[f"v_{nombre}"]
    error = max(np.abs(v.min(0) - tuple(q.min)).max(), np.abs(v.max(0) - tuple(q.max)).max())
    objetos.append(dict(nombre=nombre, grupo=grupo, mat=mat, malla=nombre,
                        caja=[list(q.min), list(q.max)], error=float(error), abiertas=abiertas))

def repetidas(clave, base, grupo, mat, sitios):
    """Ejemplares de una misma malla: matriz 4 x 4 (mm) por sitio."""
    if clave not in mallas:
        mallas[clave] = malla(clave, base)
    for o, d in sitios:
        loc = b.Plane(origin=o, z_dir=d).location
        t = loc.wrapped.Transformation()
        m = [[t.Value(i, j) for j in (1, 2, 3, 4)] for i in (1, 2, 3)] + [[0, 0, 0, 1]]
        q = (loc * base).bounding_box()
        n = sum(x["malla"] == clave for x in objetos)
        objetos.append(dict(nombre=f"{clave}_{n:02d}", grupo=grupo, mat=mat, malla=clave, matriz=m,
                            caja=[list(q.min), list(q.max)], abiertas=mallas[clave]))

# Piezas impresas (compuerta cerrada: tal como las construye compuerta.py)
step = lambda n: b.import_step(f"{c.AQUI}/exo/{n}.step").solids()
for grupo, mat, solidos in (("cuerpo", "grafito", step("cuerpo")), ("tapa_frontal", "naranja", step("puerta")),
                            ("bahia", "grafito", [s for s, _ in k.G["bahia"]]), ("cubierta", "negro", [s for s, _ in k.G["cubierta"]]),
                            ("cuna", "negro", [s for s, _ in k.G["cuna"]]), ("puerta_giratoria", "naranja", [s for s, _ in k.G["puerta"]])):
    assert len(solidos) == 1, f"{grupo}: pieza partida"
    s = solidos[0]
    if grupo == "cuna":
        tope = k.W_TECHO                                  # el perno sobresale por encima
        canto = [a for a in s.edges() if abs(a.bounding_box().min.Z - tope) < 0.01 and a.geom_type == b.GeomType.CIRCLE and a.radius > 29]
        assert canto, "no se encontró el canto superior de la cuna"
        s = s.fillet(0.5, canto)
    pieza(grupo, grupo, mat, s)

# Servo: un sólido del modelo por objeto, clasificado por volumen y posición
cables, n_cable = ("cable_marron", "cable_rojo", "cable_naranja"), 0
partes = k.del_modelo("Pro.1_")
abs_ = [s for s in partes if s.volume > 200]
q = [s.bounding_box() for s in abs_]
cuerpo_servo = abs_[0].fuse(*abs_[1:])
cuerpo_servo -= c.caja(-27.8 + 22.7, -27.8 + 32.9, -1.55 - 3.4, -1.55 + 16.7, k.Y0 + 7.4, k.Y0 + 27.0)
pieza("servo_carcasa", "servo", "servo_abs", b.Compound(cuerpo_servo.solids()))
for i, s in enumerate(partes):
    vol, q = s.volume, s.bounding_box()
    if vol > 200:
        continue
    elif vol > 100:
        mat = "nylon"                                  # estriado de salida
    elif vol > 15:
        mat = "etiqueta_servo"                         # láminas de 0,1 mm en los costados
    elif q.min.Y < -3.5 and q.size.Z < 1.5 and q.size.Y > 2.5:
        mat, n_cable = cables[n_cable], n_cable + 1    # arranques de los tres hilos, en orden de U
    else:
        mat = "acero"                                  # tornillos de la carcasa
    pieza(f"servo_{i:02d}_{mat}", "servo", mat, s)
assert n_cable == 3, "no se reconocieron los tres hilos del servo"
pieza("palanca", "palanca", "nylon", k.HORN)
for grupo, l in (("m2_orejas", k.TORN_OREJA), ("m2_eje", k.TORN_EJE)):
    for i, s in enumerate(l):
        pieza(f"{grupo}_{i}", grupo, "niquel", s)

# Tornillos M3 e insertos, cada uno con la pieza que lo lleva
fijos, frente = exo.sitios_tornillos()
na = len(exo.TORN_BAHIA)
M3 = b.Rot(180, 0, 0) * modelos._solidos("tornillo_M3x6_cilindrico.step")[0][1]
for grupo, sitios in (("m3_bahia_cuerpo", fijos[:na]), ("m3_trasera", fijos[na:]), ("m3_frente", frente), ("m3_radiales", k.sit_rad),
                      ("m3_cuna", [((*k.en(a, k.R_TC), k.W_CUB), (0, 0, 1)) for a in k.ANG_CUNA])):
    repetidas("tornillo_M3", M3, grupo, "pavonado", sitios)
INS = b.Rot(90, 0, 0) * modelos._solidos("inserto_M3_corto.step")[0][1]
ins, nf, narr = exo.sitios_insertos(), len(fijos), len(exo.TORN_ARRIBA)
for grupo, sitios in (("cuerpo", ins[:nf] + ins[nf + narr:]), ("bahia", ins[nf:nf + narr]), ("cubierta", k.ins_rad),
                      ("cuna", [((*k.en(a, k.R_TC), k.W_SUB), (0, 0, 1)) for a in k.ANG_CUNA])):
    repetidas("inserto_M3", INS, grupo, "laton", sitios)

# Cable del servo hasta el enchufe de la trasera (envolvente "enchufe JST" de compuerta.py)
ENCHUFE = [3.6, -22.6, 57.2, 11.4, -13.6, 61.8]        # u0, v0, w0, u1, v1, w1
rutas, choques = {}, []
for n, (nombre, du) in enumerate(zip(cables, (-1.0, 0.0, 1.0))):
    u1, w = 7.5 + 2.0 * du, 59.0
    rutas[nombre] = [(du, -7.0, w), (du, -8.6, w), (1.6 + 1.6 * du, -10.6 - 0.2 * du, w + 0.3), (u1 - 0.6, -11.2 - 0.6 * du, w + 0.5),
                     (u1, -12.6, w + 0.5), (u1, -14.0, w + 0.5)]
    eje = b.Spline(*rutas[nombre])
    tubo = b.sweep(b.Plane(origin=eje @ 0, z_dir=eje % 0) * b.Circle(0.5), path=eje)
    for o in objetos:
        if o["grupo"] in ("cubierta", "bahia", "cuna", "cuerpo", "m3_radiales", "m3_cuna"):
            a, z = o["caja"]
            t = tubo.bounding_box()
            if all(tuple(t.min)[i] < z[i] and a[i] < tuple(t.max)[i] for i in range(3)) and "matriz" not in o:
                pz = dict(bahia=k.G["bahia"], cubierta=k.G["cubierta"], cuna=k.G["cuna"]).get(o["grupo"])
                x = tubo & (pz[0][0] if pz else step("cuerpo")[0])
                vol = sum(q.volume for q in x.solids()) if x is not None else 0
                if vol > 0.05:
                    choques.append((nombre, o["grupo"], round(vol, 2)))

meta = dict(objetos=objetos, servo_origen=(-27.8, -1.55, k.Y0), rutas=rutas, enchufe=ENCHUFE, choques_cable=choques,
            bateria=dict(datos=exo.BATERIA, conector=exo.CONECTOR, base=c.T_BASE))
os.makedirs(f"{RAIZ}/render/build", exist_ok=True)
np.savez(f"{RAIZ}/render/build/mecanica_mallas.npz", meta=json.dumps(meta), **datos)
peor = max(o.get("error", 0) for o in objetos)
print("objetos", len(objetos), "triángulos únicos", sum(len(v) for n, v in datos.items() if n.startswith("f_")))
print(f"error máximo caja malla/CAD {peor:.3f} mm; mallas abiertas:", {o['malla']: o['abiertas'] for o in objetos if o['abiertas']})
print("choques del cable:", choques or "ninguno")

# Texturas propias (redibujadas; no se copia ninguna foto)
from PIL import Image, ImageDraw, ImageFont
letra = lambda f, t: ImageFont.truetype(f"C:/Windows/Fonts/{f}.ttf", t)
ORO, NEGRO = (201, 178, 98), (14, 13, 12)

# Etiqueta del SG90: 17 x 13 mm a 80 px/mm, como la de Tower Pro (negro y dorado en tres franjas)
im = Image.new("RGB", (1360, 1040), NEGRO)
d = ImageDraw.Draw(im)
d.rectangle((34, 34, 1325, 1005), outline=ORO, width=14)
grande, chica = letra("timesbd", 236), letra("timesbd", 176)
trozos = (("T", grande), ("OWER ", chica), ("P", grande), ("RO", chica))
x = 680 - sum(d.textlength(t, f) for t, f in trozos) / 2
for t, f in trozos:
    d.text((x, 270), t, font=f, fill=ORO, anchor="ls")
    x += d.textlength(t, f)
d.rectangle((34, 340, 1325, 780), fill=ORO)
d.text((680, 465), "Micro Servo", font=letra("times", 168), fill=NEGRO, anchor="mm")
d.text((680, 645), "9g", font=letra("times", 160), fill=NEGRO, anchor="mm")
d.text((680, 893), "SG90", font=letra("timesbd", 170), fill=ORO, anchor="mm")
im.save(f"{RAIZ}/render/recursos/mecanica_etiqueta_servo.png")

# Impresión de la batería: tinta negra sobre fondo transparente, 20 x 30 mm (el texto corre a lo largo)
im = Image.new("RGBA", (1500, 1000), (0, 0, 0, 0))
d = ImageDraw.Draw(im)
tinta = (20, 20, 24, 235)
for t, f, y in (("802540  ·  3.7 V", letra("arialbd", 150), 230), ("800 mAh   2.96 Wh", letra("arial", 122), 450),
                ("Li-Po  1S", letra("arial", 110), 640)):
    d.text((750, y), t, font=f, fill=tinta, anchor="mm")
d.text((110, 850), "+  ROJO", font=letra("arialbd", 80), fill=tinta, anchor="lm")
d.text((1390, 850), "NEGRO  −", font=letra("arialbd", 80), fill=tinta, anchor="rm")
im.save(f"{RAIZ}/render/recursos/mecanica_etiqueta_bateria.png")
