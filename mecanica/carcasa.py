"""Carcasa Ø66 x 122 mm en PETG: base con espaldar, tubo, mampara (GPS y servo) y tapa.
Ejes: U, V = sección (V+ = frente, donde salen los USB; V- = placa trasera), W = eje del cilindro hacia arriba.
Módulo -> carcasa es una traslación: U = x - 22, V = 22,4 - ky, W = z + PISO[módulo]."""
import math, os
import build123d as b

AQUI = os.path.dirname(os.path.abspath(__file__))
R_EXT, PARED, ALTO = 33.0, 2.0, 122.0
R_INT, HOLGURA = R_EXT - PARED, 0.3
R_AJ = R_INT - HOLGURA                        # lo que entra en el tubo
T_BASE, T_TAPA, T_MAMP, PCB = 4.0, 3.0, 3.0, 1.6
SEP_BAT, SEP = 12.0, 10.0                     # separadores M3: bajo la PDS y entre módulos
PISO = {"pds": T_BASE + SEP_BAT}
PISO["obcc"] = PISO["pds"] + PCB + SEP
PISO["sensores"] = PISO["obcc"] + PCB + SEP
MAMP = PISO["sensores"] + PCB + SEP           # cara inferior de la mampara
M3 = [(-18, 18.4), (18, 18.4), (-18, -17.6), (18, -17.6)]
W_TRAS = PISO["pds"] - 9.45                   # borde inferior de la trasera
V_TRAS, L_TRAS = -26.2, 65.0                  # cara posterior y largo de la trasera
TORN_TRAS = [(u, W_TRAS + x) for u in (-5, 5) for x in (4, 61)]
BATERIA = (1.7, 1.4, 25.0, 40.0, 8.0)         # centro U, V y medidas (802540, supuesta)
# Insertos térmicos M3 (medidas supuestas: cuerpo de 4,6 mm; ajustar INS_D al inserto comprado)
INS_D, INS_L, INS_L_TRAS = 4.0, 4.0, 3.0       # agujero, largo y largo de los cuatro de la trasera
LATON = (0.85, 0.68, 0.25)
W_FIJ, ANG_FIJ = 9.0, (0, 90, 180)            # tornillos radiales tubo-base


def caja(u0, u1, v0, v1, w0, w1):
    return b.Pos((u0 + u1) / 2, (v0 + v1) / 2, (w0 + w1) / 2) * b.Box(u1 - u0, v1 - v0, w1 - w0)

def cil(r, w0, w1, u=0, v=0):
    return b.Pos(u, v, (w0 + w1) / 2) * b.Cylinder(r, w1 - w0)

def radial(r, d0, d1, ang, w):
    """Cilindro de radio r a lo largo del radio, de d0 a d1."""
    return b.Rot(0, 0, ang) * b.Pos((d0 + d1) / 2, 0, w) * b.Rot(0, 90, 0) * b.Cylinder(r, d1 - d0)

def insertos_radiales():
    """Agujeros de los tornillos tubo-base: el inserto entra desde fuera y el tubo lo tapa."""
    h = None
    for ang in ANG_FIJ:
        q = radial(INS_D / 2, R_AJ - INS_L - 0.6, 32, ang, W_FIJ) + radial(1.7, 25.2, 32, ang, W_FIJ)
        h = q if h is None else h + q
    return h

def base(tornillos=M3):
    p = cil(R_EXT, 0, T_BASE)
    p += cil(R_AJ, T_BASE, T_BASE + 3) - cil(29.2, T_BASE, T_BASE + 3)
    # Marco de la batería: solo las esquinas, para que respire y salga el cable
    u, v, a, l, _ = BATERIA
    for su in (-1, 1):
        for sv in (-1, 1):
            cu, cv = u + su * (a / 2 + 0.4), v + sv * (l / 2 - 9)
            p += caja(min(cu, cu + su * 1.6), max(cu, cu + su * 1.6), cv - 3, cv + 3, T_BASE, T_BASE + 5)
    # Tacos de los tornillos radiales, con inserto M3
    for ang in ANG_FIJ:
        d0 = 24.6 if ang == 90 else 22.8
        p += b.Rot(0, 0, ang) * caja(d0, 32, -4.5, 4.5, T_BASE, 13) & cil(R_AJ, 0, 20) + cil(R_EXT, 0, T_BASE)
    # Espaldar: abraza los lados de la trasera y recibe sus tornillos
    alto = W_TRAS + L_TRAS
    esp = cil(R_AJ, T_BASE, alto) & (caja(-17.6, 17.6, -33, V_TRAS - 0.1, 0, alto) + caja(-17.6, -14.3, -33, -22.3, 0, alto) + caja(14.3, 17.6, -33, -22.3, 0, alto))
    esp -= caja(-11.5, 11.5, -33, -22, 15.8, W_TRAS + 57)      # deja libres las patas soldadas
    p += esp
    p -= caja(-14.2, 14.2, V_TRAS - 0.1, -22.3, T_BASE, 20)    # sitio de la trasera
    for uu, ww in TORN_TRAS:
        p -= b.Pos(uu, -29, ww) * b.Rot(90, 0, 0) * b.Cylinder(INS_D / 2, 12)  # la placa tapa el inserto
    p -= insertos_radiales()
    for uu, vv in tornillos:
        p -= cil(1.7, -1, 10, uu, vv)
        p -= cil(3.2, -1, 2.4, uu, vv)
    return p

VENTANAS = {"usb_pds": (-2, PISO["pds"] + 2.75), "usb_xiao": (0, PISO["obcc"] + 4.0)}

def tubo():
    p = cil(R_EXT, T_BASE, ALTO - T_TAPA) - cil(R_INT, T_BASE, ALTO - T_TAPA)
    for u, w in VENTANAS.values():
        p -= caja(u - 7, u + 7, 20, 40, w - 4.5, w + 4.5)
    w = PISO["pds"] + 2.1
    p -= caja(20, 40, 8.9 - 6, 8.9 + 6, w - 3.5, w + 3.5)       # interruptor
    p -= b.Pos(30, -12.1, w) * b.Rot(0, 90, 0) * b.Cylinder(2, 14)  # LED de encendido
    for ang in (40, 55, 70, 112, 126, 140):                     # aire para el BME280
        p -= radial(2, 28, 36, ang, PISO["sensores"] - 3.7)
    for ang in ANG_FIJ:                                         # M3 avellanado: la cabeza no sobresale
        p -= radial(1.7, 28, 36, ang, W_FIJ)
        p -= b.Rot(0, 0, ang) * b.Pos(R_EXT - 0.75, 0, W_FIJ) * b.Rot(0, 90, 0) * b.Cone(1.7, 3.2, 1.7)
    return p

def mampara(tornillos=M3):
    p = cil(R_AJ, MAMP, MAMP + T_MAMP) - caja(-18, 18, -33, -21.9, MAMP, MAMP + T_MAMP)
    # Marco del BE-180 (18 x 18 mm); entre GPS y mampara va espuma de unos 3 mm
    u0, u1, v0, v1 = -13.3, 5.3, -2.9, 15.7
    w0 = PISO["sensores"] + 4
    p += caja(u0 - 1.2, u1 + 1.2, v0 - 1.2, v1 + 1.2, w0, MAMP) - caja(u0, u1, v0, v1, w0, MAMP)
    p -= caja(u1 - 1, u1 + 2, 2.0, 11.0, w0, MAMP)              # salida del cable
    for u, v in tornillos:
        p -= cil(1.7, MAMP - 1, MAMP + 4, u, v)
    for u in (-9, 9):                                           # bridas para el servo acostado
        for v in (-9, 18.5):
            p -= caja(u - 2, u + 2, v - 1, v + 1, MAMP - 1, MAMP + 4)
    return p

def tapa():
    w = ALTO - T_TAPA
    p = cil(R_EXT, w, ALTO) + (cil(R_AJ - 0.1, w - 4, w) - cil(28.6, w - 4, w))
    p -= caja(-26, 26, -2.75, 2.75, ALTO - 1.5, ALTO)           # canal de la liga
    for s in (-1, 1):
        p -= caja(min(s * 22, s * 26), max(s * 22, s * 26), -2.75, 2.75, w - 1, ALTO)
    p -= cil(1.6, w - 1, ALTO, 0, 14)                           # cordón para no perder la tapa
    return p

def fijaciones():
    """Tornillos de la trasera e insertos comunes a las dos variantes."""
    h = [(radial(INS_D / 2, R_AJ - INS_L, R_AJ, ang, W_FIJ), LATON) for ang in ANG_FIJ]
    for u, w in TORN_TRAS:
        h.append((b.Pos(u, V_TRAS + 1.6 + 1.1, w) * b.Rot(90, 0, 0) * b.Cylinder(2.9, 2.2), (0.3, 0.3, 0.3)))
        h.append((b.Pos(u, V_TRAS - 0.15 - INS_L_TRAS / 2, w) * b.Rot(90, 0, 0) * b.Cylinder(INS_D / 2, INS_L_TRAS), LATON))
    return h

def tornilleria():
    """Separadores hexagonales M3 y cabezas (envolventes)."""
    h = fijaciones()
    hexa = lambda u, v, w0, w1: b.extrude(b.Plane(origin=(u, v, w0)) * b.RegularPolygon(5.5 / math.sqrt(3), 6), w1 - w0)
    for u, v in M3:
        niveles = [(T_BASE, PISO["pds"])] + [(PISO[n] + PCB, PISO[n] + PCB + SEP) for n in PISO]
        color = (0.95, 0.95, 0.92) if u < 0 else (0.80, 0.65, 0.30)   # nailon junto a la antena, latón al otro lado
        h += [(hexa(u, v, *n), color) for n in niveles]
        h += [(cil(2.9, 0.2, 2.4, u, v), (0.3, 0.3, 0.3)), (cil(2.9, MAMP + T_MAMP, MAMP + T_MAMP + 2.2, u, v), (0.3, 0.3, 0.3))]
    return h

PIEZAS = {"base": base, "tubo": tubo, "mampara": mampara, "tapa": tapa}
# Giro para imprimir sin soportes: base y tubo de pie; mampara y tapa con la cara exterior abajo
GIRO = {"base": 0, "tubo": 0, "mampara": 180, "tapa": 180}

def exportar(piezas, giro, carpeta):
    os.makedirs(f"{AQUI}/{carpeta}", exist_ok=True)
    for n, f in piezas.items():
        s = f()
        assert len(s.solids()) == 1 and s.is_valid, f"{n}: {len(s.solids())} sólidos; la geometría salió rota"
        k = s.bounding_box()
        print(f"{n:8s} sólidos {len(s.solids())} válido {s.is_valid} volumen {s.volume / 1000:5.1f} cm3  PETG macizo {s.volume * 1.27e-3:5.1f} g  W {k.min.Z:.1f} a {k.max.Z:.1f}")
        b.export_step(s, f"{AQUI}/{carpeta}/{n}.step")
        g = b.Rot(giro[n], 0, 0) * s
        b.export_stl(b.Pos(0, 0, -g.bounding_box().min.Z) * g, f"{AQUI}/{carpeta}/{n}.stl", tolerance=0.05)

if __name__ == "__main__":
    exportar(PIEZAS, GIRO, "carcasa")
