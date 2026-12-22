"""Composición final (PIL): identidad en las siete imágenes, rótulos del despiece y titulares para Instagram.
  venv/Scripts/python.exe render/rotulos.py [--entrada render/build/renders] [--salida render/salidas]
Lee <entrada>/{portada,despiece,explosionada,electronica,detalle,post,historia}.png y render/build/anclas.json (lo escribe escena.py)."""
import argparse
import json
import os
from PIL import Image, ImageDraw, ImageFont

RENDER = os.path.dirname(os.path.abspath(__file__))
FUENTE = "C:/Windows/Fonts/bahnschrift.ttf"
BLANCO, CLARO, GRIS, AMBAR = (244, 245, 247), (214, 218, 224), (162, 168, 178), (244, 170, 62)
TINTA = (14, 16, 20)

# (grupo, lado en explosion.py, texto): los textos de mecanica/explosion.py; el lado lo decide rotular()
ROTULOS = [
    ("cuna", "i", "Cuna fija: cámara del paracaídas, con argolla y nervio"),
    ("m2_eje", "i", "Tornillo M2 × 4: fija la palanca al eje del servo"),
    ("palanca", "d", "Palanca de fábrica del servo"),
    ("puerta_giratoria", "i", "Puerta giratoria"),
    ("cubierta", "i", "Cubierta del servo, con cojinete"),
    ("m3_cuna", "d", "3 tornillos M3 × 6: cuna a cubierta"),
    ("servo", "i", "Servo SG90"),
    ("m2_orejas", "d", "2 tornillos M2 × 8: servo a cubierta"),
    ("m3_bahia_cuerpo", "i", "3 tornillos M3 × 6: bahía a cuerpo"),
    ("bahia", "i", "Bahía del servo"),
    ("m3_radiales", "d", "3 tornillos M3 × 6: bahía a cubierta"),
    ("cuerpo", "i", "Cuerpo con rieles y ranura de puntos de prueba"),
    ("trasera", "s", "Backplane"),
    ("m3_trasera", "b", "4 tornillos M3 × 6: backplane a cuerpo"),
    ("sensores", "m", "Módulo de sensores y GPS"),
    ("obcc", "m", "Módulo OBCC: XIAO y LoRa"),
    ("pds", "m", "Módulo PDS: potencia"),
    ("bateria", "m", "Batería LiPo 802540"),
    ("tapa_frontal", "s", "Tapa frontal"),
    ("m3_frente", "b", "5 tornillos M3 × 6: tapa a cuerpo y bahía"),
]


# Textos de las piezas para Instagram (cambiar aquí; cada «\n» es un salto de línea del titular)
TITULARES = {"post": "Así se ve\nun satélite\npor dentro", "historia": "Un satélite\ndel tamaño\nde una lata"}
SUBTITULO = "CanSat: un satélite de\npráctica que cabe\nen una lata"


def letra(px, peso="Regular"):
    f = ImageFont.truetype(FUENTE, max(8, round(px)))
    f.set_variation_by_name(peso)
    return f


def espaciado(d, xy, texto, f, color, extra):
    x, y = xy
    for c in texto:
        d.text((x, y), c, font=f, fill=color, anchor="ls")
        x += f.getlength(c) + extra
    return x - extra


def identidad(u, ancho_logo=300, derecha=False, claro=False, titulo_cansat=True):
    """Bloque de identidad recortado, sobre transparente. u = unidad de tamaño; claro = para fondo claro."""
    titulo, cuerpo, suave = (TINTA, TINTA, (66, 71, 80)) if claro else (BLANCO, CLARO, GRIS)
    logo = Image.open(os.path.join(RENDER, "recursos", "logo_tecspace_blanco.png")).convert("RGBA")
    w = round(ancho_logo * u)
    logo = logo.resize((w, round(w * logo.height / logo.width)), Image.LANCZOS)     # proporción intacta
    if claro:
        negro = Image.new("RGBA", logo.size, (0, 0, 0, 255))
        negro.putalpha(logo.getchannel("A"))
        logo = negro
    ft, fb, fa, fs = letra(92 * u, "Bold"), letra(25 * u, "SemiBold"), letra(29 * u), letra(25 * u)
    capa = Image.new("RGBA", (round(900 * u), round(520 * u)))
    d = ImageDraw.Draw(capa)
    base = capa.width - 20 * u if derecha else 20 * u
    px = lambda a: base - a if derecha else base
    capa.alpha_composite(logo, (round(px(w)), round(20 * u)))
    cy = 20 * u + logo.height + 30 * u
    if titulo_cansat:
        cy += 70 * u
        d.text((px(ft.getlength("CanSat")) - 3 * u, cy), "CanSat", font=ft, fill=titulo, anchor="ls")
        cy += 22 * u
    beta, e = "VERSIÓN BETA", 2.2 * u
    bw = fb.getlength(beta) + e * (len(beta) - 1) + 28 * u
    bx = px(bw)
    d.rounded_rectangle([bx, cy, bx + bw, cy + 42 * u], radius=6 * u, fill=AMBAR)
    espaciado(d, (bx + 14 * u, cy + 30 * u), beta, fb, (22, 18, 12), e)
    cy += 74 * u
    nota = "Diseño preliminar, no definitivo"
    d.text((px(fs.getlength(nota)), cy), nota, font=fs, fill=suave, anchor="ls")
    cy += 52 * u
    for rol, quien in (("Autor: ", "Aarón Salas"), ("Coautor: ", "Claude (Anthropic)")):
        a = px(fa.getlength(rol + quien))
        d.text((a, cy), rol, font=fa, fill=suave, anchor="ls")
        d.text((a + fa.getlength(rol), cy), quien, font=fa, fill=cuerpo, anchor="ls")
        cy += 40 * u
    return capa.crop(capa.getbbox())


def titular(im, nombre):
    """Titular grande, subtítulo e identidad discreta en las zonas libres de cada composición."""
    W, H = im.size
    u = W / 2160
    d = ImageDraw.Draw(im)
    x, y = 0.06 * W, (0.11 if nombre == "post" else 0.145) * H
    grande, chica = letra(158 * u, "Bold"), letra(62 * u, "SemiBold")
    for linea in TITULARES[nombre].split("\n"):
        d.text((x, y), linea, font=grande, fill=TINTA, anchor="la")
        y += 164 * u
    y += 30 * u
    d.rectangle([x, y, x + 120 * u, y + 12 * u], fill=AMBAR)
    y += 46 * u
    for linea in SUBTITULO.split("\n"):
        d.text((x, y), linea, font=chica, fill=TINTA, anchor="la")
        y += 76 * u
    capa = identidad(u * 1.5, 330, claro=True, titulo_cansat=False)
    im.alpha_composite(capa, (round(x), round((0.48 if nombre == "post" else 0.445) * H)))


def parte(texto, f, ancho):
    r = [""]
    for w in texto.replace(" × ", "\u00a0×\u00a0").split(" "):     # «M3 × 6» no se parte
        if r[-1] and f.getlength(r[-1] + " " + w) > ancho:
            r.append("")
        r[-1] = (r[-1] + " " + w).strip()
    return r


def envolvente(p):
    """Envolvente convexa (cadena monótona)."""
    p = sorted(set(p))
    if len(p) < 3:
        return p
    def media(q):
        h = []
        for c in q:
            while len(h) > 1 and (h[-1][0] - h[-2][0]) * (c[1] - h[-2][1]) <= (h[-1][1] - h[-2][1]) * (c[0] - h[-2][0]):
                h.pop()
            h.append(c)
        return h[:-1]
    return media(p) + media(p[::-1])


def rotular(im, grupos):
    """Coloca cada rótulo donde no toque piezas ni otros rótulos, con la guía más corta."""
    W, H = im.size
    u = W / 3400
    f = letra(51 * u, "SemiBold")
    alto, E = 60 * u, 4                                              # E: escala de las máscaras
    cajas = {g: (a["caja"][0] * W, a["caja"][1] * H, a["caja"][2] * W, a["caja"][3] * H) for g, a in grupos.items()}
    pts = {g: [(p[0] * W, p[1] * H) for p in a["puntos"]] for g, a in grupos.items()}
    mascara = {}
    for g, a in grupos.items():
        m = Image.new("1", (W // E, H // E))
        d = ImageDraw.Draw(m)
        for obj in a["piezas"]:
            h = envolvente([(round(x * W / E), round(y * H / E)) for x, y in obj])
            if len(h) > 2:
                d.polygon(h, fill=1, outline=1)
        mascara[g] = m
    todo = Image.new("1", (W // E, H // E))
    for m in mascara.values():
        todo.paste(1, mask=m)
    choca = lambda a, b: a[0] < b[2] and b[0] < a[2] and a[1] < b[3] and b[1] < a[3]
    libre = lambda c: todo.crop(tuple(round(v / E) for v in c)).getbbox() is None

    # identidad: primera esquina sin piezas
    ocupado, bloque = [], None
    for u_id in (1.25, 1.1, 0.95):
        for derecha, abajo in ((False, False), (True, False), (True, True), (False, True)):
            capa = identidad(u * u_id, 360, derecha, claro=True)
            x = W - capa.width - 80 * u if derecha else 80 * u
            y = H - capa.height - 70 * u if abajo else 70 * u
            c = (x - 90 * u, y - 90 * u, x + capa.width + 90 * u, y + capa.height + 90 * u)
            if libre(c):
                bloque = (capa, round(x), round(y))
                ocupado.append(c)
                break
        if bloque:
            break
    if not bloque:
        capa = identidad(u, 360, True, claro=True)
        bloque = (capa, W - capa.width - 60, 60)
        ocupado.append((bloque[1], 60, W - 60, 60 + capa.height))
        print("AVISO la identidad toca piezas")

    columna = {"cuna": "i", "puerta_giratoria": "i", "cubierta": "i", "servo": "i", "trasera": "d", "sensores": "d",
               "obcc": "d", "pds": "d", "bateria": "d"}
    tornillo = lambda g: g.startswith(("m2_", "m3_"))
    lineas_puestas, items = [], []
    orden = sorted((r for r in ROTULOS if r[0] in cajas), key=lambda r: (r[0] not in columna, tornillo(r[0])))
    for g, _, texto in orden:
        q = 18 * u                                                   # los tornillos se rotulan junto a uno de ellos
        marcos = [(a * W - q, b * H - q, a * W + q, b * H + q) for a, b in grupos[g]["centros"]] if tornillo(g) else [cajas[g]]
        mejor = None
        for ancho in (560, 430, 760, 330):
            lineas = parte(texto, f, ancho * u)
            w, h = max(f.getlength(t) for t in lineas), alto * len(lineas)
            for (x0, y0, x1, y1), lado in ((m, l) for m in marcos for l in "idbs"):
                for sep in (45, 80, 130, 200, 290, 400, 520, 660):
                    for corr in (0, -60, 60, -130, 130, -220, 220, -340, 340, -470, 470, -620, 620):
                        s, k = sep * u, corr * u
                        if lado in "id":
                            x = x0 - s - w if lado == "i" else x1 + s
                            y = (y0 + y1) / 2 - h / 2 + k
                            ini = (x + w + 16 * u, y + h / 2) if lado == "i" else (x - 16 * u, y + h / 2)
                        else:
                            x = (x0 + x1) / 2 - w / 2 + k
                            y = y0 - s - h if lado == "s" else y1 + s
                            ini = (x + w / 2, y + h + 8 * u) if lado == "s" else (x + w / 2, y - 8 * u)
                        c = (x - 34 * u, y - 28 * u, x + w + 34 * u, y + h + 28 * u)
                        if c[0] < 20 * u or c[2] > W - 20 * u or c[1] < 20 * u or c[3] > H - 20 * u:
                            continue
                        if any(choca(c, o) for o in ocupado) or not libre(c):
                            continue
                        destinos = [(q[0] * W, q[1] * H) for q in grupos[g]["centros"]] if tornillo(g) else \
                            [min(pts[g], key=lambda q: (q[0] - ini[0]) ** 2 + (q[1] - ini[1]) ** 2)]
                        dentro = lambda m, q: 0 <= q[0] < W and 0 <= q[1] < H and m.getpixel((int(q[0] / E), int(q[1] / E)))
                        guia = lambda q: [(ini[0] + (q[0] - ini[0]) * t / 60, ini[1] + (q[1] - ini[1]) * t / 60) for t in range(61)]
                        cruces = lambda q: sum(any(dentro(m, z) for z in guia(q)) for n, m in mascara.items() if n != g)
                        largo = lambda q: ((q[0] - ini[0]) ** 2 + (q[1] - ini[1]) ** 2) ** 0.5
                        fin = min(destinos, key=lambda q: largo(q) + 500 * u * cruces(q))    # el tornillo más limpio
                        muestra, cruza = guia(fin), cruces(fin)
                        propio = sum(x - 6 * u < q[0] < x + w + 6 * u and y - 6 * u < q[1] < y + h + 6 * u for q in muestra)
                        tapa = sum(any(o[0] < q[0] < o[2] and o[1] < q[1] < o[3] for q in muestra) for o in ocupado)
                        cortes = sum(any((q[0] - p[0]) ** 2 + (q[1] - p[1]) ** 2 < (14 * u) ** 2 for q in muestra for p in l)
                                     for l in lineas_puestas)
                        nota = largo(fin) / u + abs(corr) * 0.6 \
                            + (0 if lado == columna.get(g, lado) else 160) + 500 * cruza + 5000 * (tapa + (propio > 0)) + 250 * cortes \
                            + (len(lineas) - 1) * 40 + (60 if lado in "bs" else 0)
                        if mejor is None or nota < mejor[0]:
                            mejor = (nota, g, lado, lineas, x, y, w, ini, fin, c, muestra, cruza)
        if mejor is None:
            print("AVISO sin sitio para el rótulo de", g)
            continue
        ocupado.append(mejor[9])
        lineas_puestas.append(mejor[10])
        items.append(mejor)
        if mejor[11]:
            print(f"AVISO la guía de {g} cruza {mejor[11]} pieza(s)")

    esc = 2                                                          # líneas con suavizado
    capa = Image.new("RGBA", (W * esc, H * esc))
    d = ImageDraw.Draw(capa)
    for *_, ini, fin, _c, _m, _x in items:
        d.line([(ini[0] * esc, ini[1] * esc), (fin[0] * esc, fin[1] * esc)], fill=(48, 53, 62, 255), width=round(3.2 * u * esc))
        q = 8 * u
        d.ellipse([(fin[0] - q) * esc, (fin[1] - q) * esc, (fin[0] + q) * esc, (fin[1] + q) * esc], fill=(*TINTA, 255),
                  outline=(255, 255, 255, 255), width=round(3 * u * esc))
    im.alpha_composite(capa.resize((W, H), Image.LANCZOS))
    d = ImageDraw.Draw(im)
    for _, g, lado, lineas, x, y, w, *_resto in items:
        ax, ancla = {"i": (x + w, "ra"), "d": (x, "la")}.get(lado, (x + w / 2, "ma"))
        for i, t in enumerate(lineas):
            d.text((ax, y + i * alto), t, font=f, fill=TINTA, anchor=ancla)
    im.alpha_composite(bloque[0], bloque[1:])


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--entrada", default=os.path.join(RENDER, "build", "renders"))
    p.add_argument("--salida", default=os.path.join(RENDER, "salidas"))
    p.add_argument("--anclas", default=os.path.join(RENDER, "build", "anclas.json"))
    o = p.parse_args()
    os.makedirs(o.salida, exist_ok=True)
    with open(o.anclas, encoding="utf-8") as fh:
        anclas = json.load(fh)
    for n in ("portada", "despiece", "explosionada", "electronica", "detalle", "post", "historia"):
        ruta = os.path.join(o.entrada, n + ".png")
        if not os.path.exists(ruta):
            print("falta", ruta)
            continue
        im = Image.open(ruta).convert("RGBA")
        W, H = im.size
        if n == "portada":
            im.alpha_composite(identidad(W / 2400 * 1.3, 330), (round(W * 0.065), round(W * 0.055)))
        elif n == "electronica":
            im.alpha_composite(identidad(W / 3000 * 1.15), (round(W * 0.04), round(W * 0.028)))
        elif n in TITULARES:
            titular(im, n)
        elif n == "detalle":
            im.alpha_composite(identidad(W / 3000), (round(W * 0.03), round(W * 0.02)))
        elif n == "explosionada":
            capa = identidad(W / 2600 * 1.5, claro=True, derecha=True)
            im.alpha_composite(capa, (W - capa.width - round(W * 0.05), round(W * 0.05)))
        else:
            rotular(im, anclas[n])
        destino = os.path.join(o.salida, n + ".png")
        im.convert("RGB").save(destino)
        print("guardado", destino)


if __name__ == "__main__":
    main()
