"""Estructura con rack, Ø66 x 122 mm en PETG con insertos M3. El bloque de la electrónica es cerrado.
- cuerpo:  base, espaldar de la trasera, paredes con rieles en C para los bordes laterales y pared posterior maciza,
           con una ranura para medir en los puntos de prueba de la trasera.
- puerta:  tapa delantera con panal calado y ventanas USB; sus peines muerden las esquinas delanteras de cada placa.
- bahia:   compartimento cerrado del paracaídas; su piso cierra el rack por arriba.
- tapa:    la misma de carcasa.py (liga y servo).
Los módulos entran por el frente y se enchufan a la trasera. Ejes de carcasa.py; ángulos: 0 = U+, 90 = frente."""
import math
import build123d as b
import carcasa as c
from build123d import make_hull
from carcasa import caja, cil, radial, PISO, MAMP, R_EXT, INS_D, INS_L, T_BASE, W_TRAS, L_TRAS, V_TRAS, ALTO, T_TAPA
from rack import riel, U_PARED

R_IN = 30.0                                  # interior de la pared de 3 mm; las placas llegan a 29,7
R_DENTRO = 29.8                              # lo que queda por dentro de la puerta
A0, A1 = -8.0, 188.0                         # la puerta cubre este arco
JUEGO = 0.2
V_RIEL = 15.2                                # hasta aquí llegan los rieles; más adelante sujeta el peine de la puerta
W_CIMA = 58.0                                # aquí empieza el bisel que apoya la bahía sobre la puerta
W_PISO = MAMP + c.T_MAMP
# Los doce tornillos son M3 x 6 de cabeza cilíndrica (ISO 4762: Ø5,5 x 3). En la puerta la cabeza queda hundida,
# así que la pared engruesa hacia dentro hasta R_REF y el inserto empieza en R_BOCA.
LARGO, CAB_D, CAB_K = 6.0, 5.5, 3.0
R_ASIENTO, R_REF, R_BOCA = 29.8, 27.9, 27.7
CONECTOR = (14 - 25.25, V_TRAS + c.PCB, W_TRAS + 5.2)     # centro del JST PH en la trasera (J5)
BATERIA = (4.4, 1.4, 25.0, 40.0, 8.0)        # corrida a la derecha: a su izquierda va el conector de la trasera
TORN_BAHIA = [(-25.8, -8.0), (25.8, -8.0), (25.8, 7.5)]       # verticales, desde el piso de la bahía al cuerpo
TORN_ARRIBA, W_ARR = (40, 90, 140), 54.6     # radiales, puerta-bahía
TORN_ABAJO, W_ABA = (25, 155), 8.5           # radiales, puerta-cuerpo


def tubo(r1, r0, w0, w1):
    return cil(r1, w0, w1) - cil(r0, w0 - 1, w1 + 1)

def arco(a0, a1, w0, w1, r=60):
    """Sector macizo entre dos ángulos."""
    n = max(2, math.ceil((a1 - a0) / 30))
    pts = [(0, 0)] + [(r * math.cos(math.radians(a0 + (a1 - a0) * k / n)), r * math.sin(math.radians(a0 + (a1 - a0) * k / n))) for k in range(n + 1)]
    return b.extrude(b.Plane(origin=(0, 0, w0)) * b.make_face(b.Polyline(*pts, close=True)), w1 - w0)

def giro(ang, s):
    return b.Rot(0, 0, ang) * s

def agujeros_inserto(angs, w):
    h = None
    for a in angs:
        q = radial(INS_D / 2, R_BOCA - INS_L - 0.4, 32, a, w)
        h = q if h is None else h + q
    return h

def refuerzo(ang, w, juego=0.0):
    """Taco interior de la puerta bajo la cabeza del tornillo."""
    return giro(ang, caja(R_REF - juego, 30.1 + juego, -4.5 - juego, 4.5 + juego, w - 3.7 - juego, w + 3.4 + juego))

def paso_refuerzo(ang, w):
    """Hueco del taco, abierto hacia el frente para que la puerta salga recta (el taco barrido en V+)."""
    a, t = math.radians(ang), 4.5 + JUEGO
    pts = [(r * math.cos(a) - s * t * math.sin(a), r * math.sin(a) + s * t * math.cos(a)) for r in (R_BOCA, 34) for s in (-1, 1)]
    pts += [(x, y + 40) for x, y in pts]
    caras = b.make_face(make_hull([b.Edge.make_line(p, q) for p, q in zip(pts, pts[1:])]))
    return b.Pos(0, 0, w - 3.7 - JUEGO) * b.extrude(caras, 7.1 + 2 * JUEGO, dir=(0, 0, 1))

def ranura(u, w, ancho, alto, r, v0, v1):
    """Prisma de esquinas redondas a lo largo de V, visto de frente."""
    p = b.extrude(b.Plane(origin=(u, 0, w), x_dir=(1, 0, 0), z_dir=(0, -1, 0)) * b.RectangleRounded(ancho, alto, r), v1 - v0)
    return b.Pos(0, v1, 0) * p                                   # se extruye hacia V-

RANURA_TP = (0, 51.05, 19, 9.0, 3)           # U, W, ancho, alto y radio: las dos filas de puntos de prueba de la trasera

def ranura_tp():
    """Paso para las puntas del multímetro, con la boca abierta a 45°."""
    u, w, a, h, r = RANURA_TP
    p = ranura(u, w, a, h, r, -40, V_TRAS + 0.5)
    boca = b.loft([b.Plane(origin=(u, v, w), x_dir=(1, 0, 0), z_dir=(0, -1, 0)) * b.RectangleRounded(a + 2 * q, h + 2 * q, r + q) for v, q in ((-30.6, 0), (-33.6, 3))])
    return p + boca

def espaldar():
    alto = W_TRAS + L_TRAS
    s = cil(R_EXT, T_BASE, MAMP) + cil(c.R_AJ, T_BASE, alto)
    s &= caja(-17.6, 17.6, -34, V_TRAS - 0.1, 0, alto) + caja(-17.6, -14.3, -34, -22.3, 0, alto) + caja(14.3, 17.6, -34, -22.3, 0, alto)
    s -= caja(-11.5, 11.5, -28.9, -22, 15.8, W_TRAS + 57)       # hueco ciego para las patas soldadas de la trasera
    s -= caja(-12.6, -8.8, -29, -22, 8, 15)                      # y las del conector de la batería
    return s

def cuerpo():
    p = cil(R_EXT, 0, T_BASE)
    u, v, a, l, _ = BATERIA
    for su in (-1, 1):
        for sv in (-1, 1):
            cu, cv = u + su * (a / 2 + 0.4), v + sv * (l / 2 - 9)
            p += caja(min(cu, cu + su * 1.6), max(cu, cu + su * 1.6), cv - 3, cv + 3, T_BASE, T_BASE + 5)
    p += espaldar()
    # Paredes del rack
    for s in (-1, 1):
        lado = caja(min(s * U_PARED, s * 24.8), max(s * U_PARED, s * 24.8), -24, V_RIEL, T_BASE, MAMP)
        p += lado & cil(R_DENTRO, T_BASE, MAMP)
        for n in ("obcc", "sensores"):                          # aligera entre rieles
            p -= caja(min(s * 22, s * 26), max(s * 22, s * 26), -3, 5, PISO[n] - c.SEP + 3.1, PISO[n] - 2.9)
    d, i = 1, -1
    p += riel(i, PISO["pds"], -17.4, V_RIEL) + riel(d, PISO["pds"], -17.4, 4.3) + riel(d, PISO["pds"], 4.3, V_RIEL, arriba=False)
    p += riel(d, PISO["obcc"], -17.4, V_RIEL) + riel(i, PISO["obcc"], -17.4, -3) + riel(i, PISO["obcc"], -3, V_RIEL, arriba=False)
    p += riel(i, PISO["sensores"], -17.4, -3) + riel(d, PISO["sensores"], -17.4, -3)
    p += tubo(R_EXT, R_IN, T_BASE, MAMP) & arco(A1, 360 + A0, 0, 60)   # pared posterior cerrada
    # Tacos de los tornillos: abajo la puerta, arriba la bahía (con apoyo a 45°)
    for ang in TORN_ABAJO:
        p += giro(ang, caja(22.0, 34, -4.5, 4.5, T_BASE, 13)) & cil(R_DENTRO, T_BASE, 13)
    for uu, vv in TORN_BAHIA:
        s = 1 if uu > 0 else -1
        cara = b.make_face(b.Polyline(*[(s * q, vv - 4.2, w) for q, w in ((22.4, MAMP), (29.2, MAMP), (29.2, MAMP - 6), (22.4, MAMP - 12.8))], close=True))
        p += b.extrude(cara, 8.4, dir=(0, 1, 0)) & cil(R_DENTRO, 0, MAMP)
    p -= caja(-14.2, 14.2, V_TRAS - 0.1, -22.3, T_BASE, 20)     # sitio de la trasera
    # Salidas: antena (con la OBCC) e interruptor (con la PDS)
    p -= caja(-R_DENTRO, -22.1, -2.4, 33, PISO["obcc"] + 1.6, MAMP + 1)
    p -= caja(22.0, 23.0, 4.6, 33, PISO["pds"] + 1.0, PISO["pds"] + 3.6)
    p -= caja(20, 34, 4.6, 12.4, PISO["pds"] + 1.0, PISO["pds"] + 5.0)
    p -= b.Pos(26, -12.1, PISO["pds"] + 2.9) * b.Rot(0, 90, 0) * b.Cylinder(1.2, 20)  # luz del LED
    for uu, ww in c.TORN_TRAS:
        p -= b.Pos(uu, -28, ww) * b.Rot(90, 0, 0) * b.Cylinder(INS_D / 2, 6)
    p -= ranura_tp()
    for ang in TORN_ABAJO:
        p -= paso_refuerzo(ang, W_ABA)
    p -= agujeros_inserto(TORN_ABAJO, W_ABA)
    for uu, vv in TORN_BAHIA:
        p -= cil(INS_D / 2, MAMP - INS_L - 0.6, MAMP + 1, uu, vv)
    return p

def bisel(h=0.0):
    """Volumen de la bahía por delante: entra en la puerta y sale a 45° hasta el diámetro exterior."""
    r = R_DENTRO + h
    return cil(r, MAMP - 1, W_CIMA + 3.2) + b.Pos(0, 0, W_CIMA - h + (R_EXT - R_DENTRO) / 2) * b.Cone(R_DENTRO, R_EXT, R_EXT - R_DENTRO) \
        + cil(R_EXT + 1, W_CIMA + R_EXT - R_DENTRO - h, W_CIMA + 12)

# Ventanas USB: hueco para cuerpos de cable de hasta 12,4 x 6,6 mm con 0,5 de juego por lado
USB_A, USB_H, USB_R, V_PLANO = 13.4, 7.6, 1.6, 31.2
SW_V, SW_W = 8.5, PISO["pds"] + 2.6          # interruptor de la PDS

def panel_usb(p):
    """Cara plana con dos ventanas biseladas y un túnel hasta la boca de cada conector."""
    p += (caja(-11, 9.5, 28.2, 32, 10.2, 40.6) & cil(R_EXT, 0, 60))
    p -= caja(-11, 9.5, V_PLANO, 40, 10.2, 40.6)
    for u, w in c.VENTANAS.values():
        p += ranura(u, w, USB_A + 2.8, USB_H + 2.8, USB_R + 1.4, 23.2, 30)
    for u, w in c.VENTANAS.values():
        p -= ranura(u, w, USB_A, USB_H, USB_R, 20, 40)
        p -= b.loft([b.Plane(origin=(u, v, w), x_dir=(1, 0, 0), z_dir=(0, -1, 0)) * b.RectangleRounded(USB_A + 2 * q, USB_H + 2 * q, USB_R + q)
                     for v, q in ((V_PLANO + 0.2, 1.2), (V_PLANO - 1.0, 0))])
    for texto, u, w in (("CARGA", c.VENTANAS["usb_pds"][0], 12.2), ("DATOS", c.VENTANAS["usb_xiao"][0], 38.4)):
        p -= b.extrude(b.Plane(origin=(u, V_PLANO, w), x_dir=(-1, 0, 0), z_dir=(0, 1, 0)) * b.Text(texto, 3.4, font="Arial", font_style=b.FontStyle.BOLD), -0.6)
    return p

def panal(lado=4.6, nervio=1.5, hondo=1.0):
    """Hexágonos de punta hacia arriba (sin soportes). Calados en la pared libre; en bajorrelieve sobre los peines."""
    paso_w = (lado + nervio) * math.sqrt(3) / 2
    paso_a = math.degrees((lado + nervio) / R_EXT)
    m, alto = math.degrees(lado / 2 / R_EXT), lado / math.sqrt(3)
    hexa = b.Rot(0, 90, 0) * b.extrude(b.RegularPolygon(lado / 2, 6, major_radius=False, rotation=0), 8)
    r = []
    for fila in range(8):
        w = 10.6 + fila * paso_w
        for k in range(-9, 10):
            a = 90 + (k + (fila % 2) / 2) * paso_a
            u = R_EXT * math.cos(math.radians(a))
            if not A0 + 3.5 + m < a < A1 - 3.5 - m or w + alto > 49.5:
                continue
            if 45 < a < 135 and u - lado / 2 < 10.6 and u + lado / 2 > -12.1 and w - alto < 41.8:      # panel USB
                continue
            if any(abs(a - q) < 7.5 + m and w - alto < 13.8 for q in TORN_ABAJO):                      # tornillos
                continue
            if a - m < 27.5 and a + m > 3 and w - alto < SW_W + 5.2 and w + alto > SW_W - 5.2:         # interruptor
                continue
            ciego = any(abs(a - q) < 8.6 + m for q in (45, 135)) or w - alto < 13.4 or w + alto > 46.2
            r.append(giro(a, b.Pos(R_EXT - hondo if ciego else 28, 0, w) * hexa))
    return r

def puerta():
    w0, w1 = T_BASE + 0.1, W_CIMA + 3
    p = tubo(R_EXT, R_IN, w0, w1) & arco(A0 + 0.4, A1 - 0.4, 0, 80)
    p = panel_usb(p)
    # Interruptor: ranura hundida para accionarlo con una punta, no por accidente
    sw = b.Plane(origin=(26, SW_V, SW_W), x_dir=(0, 1, 0), z_dir=(1, 0, 0))
    p -= b.extrude(sw * b.RectangleRounded(9.4, 4.4, 2), 12)
    p -= b.loft([b.Plane(origin=(q, SW_V, SW_W), x_dir=(0, 1, 0), z_dir=(1, 0, 0)) * b.RectangleRounded(9.4 + 2 * e, 4.4 + 2 * e, 2 + e) for q, e in ((30.0, 0), (33.4, 2.0))])
    # Peines: ranuras que muerden las esquinas delanteras de las tres placas
    for ang in (45, 135):
        peine = giro(ang, caja(26.6, 31, -4.5, 4.5, 13.2, 46.5)) & cil(31, 0, 60)
        for w in PISO.values():
            peine -= caja(-23, 23, -5, 22.9, w - 0.2, w + c.PCB + 0.25)
        p += peine
    p -= bisel(JUEGO)
    for ang, w in [(a, W_ARR) for a in TORN_ARRIBA] + [(a, W_ABA) for a in TORN_ABAJO]:
        p += refuerzo(ang, w)
        p -= radial(1.7, 25, 36, ang, w)
        p -= radial(CAB_D / 2 + 0.25, R_ASIENTO, 36, ang, w)
    for h in panal():                        # uno por uno: el corte en bloque falla sin avisar
        antes, q = p.volume, p - h
        assert len(q.solids()) == 1 and 0 < antes - q.volume < 90, "corte del panal fallido"
        p = q
    return p

def bahia():
    p = cil(R_EXT, MAMP, ALTO - T_TAPA) & (bisel() + arco(A1, 360 + A0, MAMP, ALTO) + cil(R_EXT, W_CIMA + 4, ALTO))
    p -= cil(c.R_INT, W_CIMA + 7, ALTO)                          # bahía
    p -= cil(24.8, W_PISO, W_CIMA + 0.8) + b.Pos(0, 0, W_CIMA + 0.8 + 3.1) * b.Cone(24.8, c.R_INT, 6.2)
    p -= caja(-18, 18, -31.5, -21.9, MAMP - 1, W_TRAS + L_TRAS + 1) & cil(c.R_INT, 0, ALTO)   # trasera y espaldar
    for ang in TORN_ARRIBA:                                      # taco del inserto y sitio del refuerzo de la puerta
        p += giro(ang, caja(22.0, 26, -4.5, 4.5, MAMP, W_ARR + 4))
        p -= paso_refuerzo(ang, W_ARR)
    p -= ranura_tp()
    p -= agujeros_inserto(TORN_ARRIBA, W_ARR)
    for u, v in TORN_BAHIA:
        p -= cil(1.7, MAMP - 1, W_PISO + 1, u, v) + cil(3.4, W_PISO, W_CIMA + 12, u, v)
    for u in (-9, 9):                                            # bridas para el servo
        for v in (-9, 18.5):
            p -= caja(u - 2, u + 2, v - 1, v + 1, MAMP - 1, W_PISO + 1)
    return p

def sitios_tornillos():
    """(origen, dirección de la punta) del asiento de la cabeza: fijos y de la puerta."""
    fijos = [((u, v, W_PISO), (0, 0, -1)) for u, v in TORN_BAHIA] + [((u, V_TRAS + c.PCB, w), (0, -1, 0)) for u, w in c.TORN_TRAS]
    puerta_ = []
    for angs, w in ((TORN_ARRIBA, W_ARR), (TORN_ABAJO, W_ABA)):
        for a in angs:
            x, y = math.cos(math.radians(a)), math.sin(math.radians(a))
            puerta_.append(((R_ASIENTO * x, R_ASIENTO * y, w), (-x, -y, 0)))
    return fijos, puerta_

def envolventes(sitios):
    """Tornillo sin rosca, para los choques."""
    s = b.Pos(0, 0, -CAB_K / 2) * b.Cylinder(CAB_D / 2, CAB_K) + b.Pos(0, 0, LARGO / 2) * b.Cylinder(1.5, LARGO)
    return [(b.Plane(origin=o, z_dir=d).location * s, (0.25, 0.25, 0.25)) for o, d in sitios]

def tornilleria():
    h = envolventes(sitios_tornillos()[0])
    h += [(cil(INS_D / 2, MAMP - INS_L, MAMP, u, v), c.LATON) for u, v in TORN_BAHIA]
    for u, w in c.TORN_TRAS:
        h.append((b.Pos(u, V_TRAS - 0.15 - INS_L / 2, w) * b.Rot(90, 0, 0) * b.Cylinder(INS_D / 2, INS_L), c.LATON))
    for angs, w in ((TORN_ARRIBA, W_ARR), (TORN_ABAJO, W_ABA)):
        for a in angs:
            h.append((radial(INS_D / 2, R_BOCA - INS_L, R_BOCA, a, w), c.LATON))
    return h

def sitios_insertos():
    """Boca y dirección de cada inserto, para colocar el modelo real."""
    s = [((u, v, MAMP), (0, 0, -1)) for u, v in TORN_BAHIA] + [((u, V_TRAS - 0.1, w), (0, -1, 0)) for u, w in c.TORN_TRAS]
    for angs, w in ((TORN_ARRIBA, W_ARR), (TORN_ABAJO, W_ABA)):
        for a in angs:
            x, y = math.cos(math.radians(a)), math.sin(math.radians(a))
            s.append(((R_BOCA * x, R_BOCA * y, w), (-x, -y, 0)))
    return s

def tornillos_puerta():
    """Salen con la puerta."""
    return envolventes(sitios_tornillos()[1])

PIEZAS = {"cuerpo": cuerpo, "puerta": puerta, "bahia": bahia, "tapa": c.tapa}
GIRO = {"cuerpo": 0, "puerta": 0, "bahia": 0, "tapa": 180}

if __name__ == "__main__":
    c.exportar({n: f for n, f in PIEZAS.items() if n != "tapa"}, GIRO, "exo")
