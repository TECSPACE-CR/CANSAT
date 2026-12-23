"""Genera un proyecto KiCad (esquemático + PCB) desde una lista de componentes.
Ejecutar con el Python de KiCad. Autorrutea con Freerouting y agrega planos de GND."""
import hashlib, json, math, os, re, shutil, subprocess, uuid
import pcbnew

KI = r"C:\Program Files\KiCad\10.0\share\kicad"
os.environ.setdefault("KICAD10_FOOTPRINT_DIR", KI + r"\footprints")
PROPIAS = os.path.join(os.path.dirname(os.path.abspath(__file__)), "lib")  # huellas fuera de KiCad
LOGO = os.path.join(os.path.dirname(PROPIAS), "..", "render", "recursos", "placas_logo.json")
TIPO = "Bahnschrift"  # sans técnica de Windows (DIN 1451); en negrita el trazo pasa de 0,15 mm a 1 mm de alto
FREE = os.path.expandvars(r"%LOCALAPPDATA%\freerouting\freerouting.exe")
mm = pcbnew.FromMM
uid = lambda *k: str(uuid.uuid5(uuid.NAMESPACE_URL, "/".join(map(str, k))))


def block(text, start):
    depth, i, quoted = 0, start, False
    while True:
        ch = text[i]
        if quoted:
            if ch == "\\":
                i += 1
            elif ch == '"':
                quoted = False
        elif ch == '"':
            quoted = True
        elif ch == "(":
            depth += 1
        elif ch == ")":
            depth -= 1
            if not depth:
                return text[start:i + 1]
        i += 1


def symbol(lib_id):
    lib, name = lib_id.split(":")
    propio = os.path.join(PROPIAS, lib + ".kicad_sym")
    text = open(propio if os.path.exists(propio) else f"{KI}/symbols/{lib}.kicad_sym", encoding="utf-8").read()
    s = block(text, text.index(f'(symbol "{name}"'))
    parent = re.search(r'\(extends "([^"]+)"\)', s)
    if parent:  # aplana el símbolo derivado sobre su base
        p = parent.group(1)
        s = block(text, text.index(f'(symbol "{p}"')).replace(f'(symbol "{p}_', f'(symbol "{name}_')
        s = s.replace(f'(symbol "{p}"', f'(symbol "{name}"', 1)
    pins, names = {}, {}
    for m in re.finditer(r"\(pin\s+\w+\s+\w+", s):
        p = block(s, m.start())
        x, y, a = map(float, re.search(r"\(at ([-\d.]+) ([-\d.]+) ([-\d.]+)\)", p).groups())
        num = re.search(r'\(number "([^"]+)"', p).group(1)
        pins[num] = (x, y, int(a))
        names[num] = re.search(r'\(name "([^"]*)"', p).group(1)
    return s.replace(f'(symbol "{name}"', f'(symbol "{lib_id}"', 1), pins, names


def schematic(path, name, parts, hoja=None):
    """hoja = dict(titulo, pos={ref: (x, y)}, bloques=[(texto, x, y)]): distribución legible en A3."""
    root = uid(name, "root")
    libs, body = {}, []
    for i, c in enumerate(parts):
        libs.setdefault(c["sym"], symbol(c["sym"]))
        ref = c["ref"]
        sx, sy = 40.64 + 50.8 * (i % 5), 40.64 + 30.48 * (i // 5)
        dy_ref, dy_val = -12.7, 12.7
        if hoja:  # a la rejilla de 1,27 mm
            sx, sy = (round(round(v / 1.27) * 1.27, 2) for v in hoja["pos"][ref])
            pins = libs[c["sym"]][1].values()
            margen = 12 if any(p[2] in (90, 270) for p in pins) else 5
            dy_ref = -max((p[1] for p in pins), default=0) - margen
            dy_val = -min((p[1] for p in pins), default=0) + margen
        prop = lambda k, v, dy, hide: (
            f'(property "{k}" "{v}" (at {sx} {sy + dy:.2f} 0){" (hide yes)" if hide else ""} '
            f'(effects (font (size 1.27 1.27))))')
        body.append(
            f'(symbol (lib_id "{c["sym"]}") (at {sx} {sy} 0) (unit 1) (in_bom {"no" if c["ref"].startswith(("TP", "H")) else "yes"}) (on_board yes) (dnp {"yes" if c.get("dnp") else "no"})'
            f' (uuid "{uid(name, ref)}")' + prop("Reference", ref, dy_ref, False) + prop("Value", c["value"], dy_val, False)
            + prop("Footprint", c["fp"], 0, True)
            + f'(instances (project "{name}" (path "/{root}" (reference "{ref}") (unit 1)))))')
        for num, (px, py, a) in libs[c["sym"]][1].items():
            x, y = round(sx + px, 2), round(sy - py, 2)
            net = c["nets"].get(num)
            if net is None:
                body.append(f'(no_connect (at {x} {y}) (uuid "{uid(name, ref, num)}"))')
            else:
                ang = {0: 180, 180: 0, 90: 270, 270: 90}[a]
                just = "right" if ang in (180, 270) else "left"
                body.append(f'(global_label "{net}" (shape passive) (at {x} {y} {ang})'
                            f' (effects (font (size 1.27 1.27)) (justify {just})) (uuid "{uid(name, ref, num)}"))')
    cabecera = '(paper "A4")'
    if hoja:
        cabecera = f'(paper "A3") (title_block (title "{hoja["titulo"]}") (rev "A") (company "TECSPACE"))'
        body += [f'(text "{t}" (at {x} {y} 0) (effects (font (size 2.54 2.54) (bold yes)) (justify left bottom))'
                 f' (uuid "{uid(name, "bloque", t)}"))' for t, x, y in hoja["bloques"]]
    open(path, "w", encoding="utf-8", newline="\n").write(
        f'(kicad_sch (version 20250114) (generator "eeschema") (uuid "{root}") {cabecera}\n'
        f'(lib_symbols {" ".join(s for s, *_ in libs.values())})\n' + "\n".join(body)
        + '\n(sheet_instances (path "/" (page "1"))))\n')
    return libs


def netclasses(pro, power, pista=0.25, aislamiento=0.22, ancho=1.0):
    d = json.load(open(pro, encoding="utf-8"))
    base = d["net_settings"]["classes"][0]
    base.update(track_width=pista, clearance=aislamiento, via_diameter=0.6, via_drill=0.3)
    d["net_settings"]["classes"] = [base, {**base, "name": "Potencia", "track_width": ancho, "priority": 0}]
    d["net_settings"]["netclass_patterns"] = [{"netclass": "Potencia", "pattern": p} for p in power]
    json.dump(d, open(pro, "w", encoding="utf-8"), indent=2)


def m3(puntos):
    """Agujeros pasantes M3 (3,2 mm) para tornillo o separador."""
    return [dict(ref=f"H{i}", value="M3", sym="Mechanical:MountingHole", fp="MountingHole:MountingHole_3.2mm_M3", at=at, nets={})
            for i, at in enumerate(puntos, 1)]


ESQUINAS = [(4, 4), (40, 4), (4, 40), (40, 40)]  # iguales en los tres módulos: se apilan con separadores


def poligono(board, ps, cara):
    s = pcbnew.PCB_SHAPE(board, pcbnew.SHAPE_T_POLY)
    s.SetPolyShape(ps)
    s.SetFilled(True)
    s.SetWidth(0)
    s.SetLayer(pcbnew.B_SilkS if cara == "B" else pcbnew.F_SilkS)
    board.Add(s)


def serigrafia(board, P, txt, x, y, cara="F", alto=1.0, calado=False):
    """Rótulo en TIPO convertido a polígonos: la fuente es variable, sus contornos se solapan y el DRC
    de KiCad da falsos «trazo insuficiente» sobre el texto TrueType. Fuste de 0,19 mm a 1 mm de alto."""
    t = pcbnew.PCB_TEXT(board)
    t.SetText(txt)
    t.SetPosition(P(x, y))
    t.SetLayer(pcbnew.B_SilkS if cara == "B" else pcbnew.F_SilkS)
    t.SetMirrored(cara == "B")
    t.SetTextSize(pcbnew.VECTOR2I(mm(alto), mm(alto)))
    t.SetTextThickness(mm(0.15))
    t.SetUnresolvedFontName(TIPO)
    t.ResolveFont(None)
    t.SetBold(True)
    ps = pcbnew.SHAPE_POLY_SET()
    t.TransformTextToPolySet(ps, 0, mm(0.002), pcbnew.ERROR_INSIDE)
    ps.Simplify()
    if calado:  # letras huecas sobre un rectángulo de tinta
        k = ps.BBox()
        k.Inflate(mm(0.22))
        fondo = pcbnew.SHAPE_POLY_SET()
        fondo.NewOutline()
        for px, py in ((k.GetLeft(), k.GetTop()), (k.GetRight(), k.GetTop()), (k.GetRight(), k.GetBottom()), (k.GetLeft(), k.GetBottom())):
            fondo.Append(px, py)
        fondo.BooleanSubtract(ps)
        ps = fondo
    ps.Fracture()
    for i in range(ps.OutlineCount()):
        una = pcbnew.SHAPE_POLY_SET()
        una.AddOutline(ps.Outline(i))
        poligono(board, una, cara)


def logo(board, P, x, y, ancho, cara="F"):
    """Logo TECSPACE como polígonos de serigrafía, centrado en (x, y)."""
    signo = -1 if cara == "B" else 1
    for poli in json.load(open(LOGO)):
        ps = pcbnew.SHAPE_POLY_SET()
        ps.NewOutline()
        for u, v in poli["borde"]:
            q = P(x + signo * u * ancho, y + v * ancho)
            ps.Append(q.x, q.y)
        for hueco in poli["huecos"]:
            h = ps.NewHole()
            for u, v in hueco:
                q = P(x + signo * u * ancho, y + v * ancho)
                ps.Append(q.x, q.y, 0, h)
        ps.Fracture()
        poligono(board, ps, cara)


def build(folder, name, size, parts, texts, power, radio=0, sin_cobre=(), vias=(), pista=0.25, aislamiento=0.22, hoja=None, rutear=True, pistas=(), ancho=1.0, sin_relleno=(), marca=None):
    rutear = rutear and not os.environ.get("SIN_RUTEAR")
    shutil.copy(os.path.join(os.path.dirname(folder), "pcbway.kicad_dru"), os.path.join(folder, name + ".kicad_dru"))
    base = os.path.join(folder, name)
    libs = schematic(base + ".kicad_sch", name, parts, hoja)
    for table, key, items, ext in (("sym-lib-table", "sym_lib_table", {c["sym"].split(":")[0] for c in parts}, ("symbols", ".kicad_sym")),
                                   ("fp-lib-table", "fp_lib_table", {c["fp"].split(":")[0] for c in parts if c["fp"]}, ("footprints", ".pretty"))):
        rows = "".join(f'(lib (name "{n}")(type "KiCad")(uri "${{KICAD10_{ext[0][:-1].upper()}_DIR}}/{n}{ext[1]}")(options "")(descr ""))' for n in sorted(items))
        for n in items:
            if table == "sym-lib-table" and os.path.exists(os.path.join(PROPIAS, n + ".kicad_sym")):
                rows = rows.replace(f"${{KICAD10_SYMBOL_DIR}}/{n}.kicad_sym", f"${{KIPRJMOD}}/../lib/{n}.kicad_sym")
            if table == "fp-lib-table" and os.path.isdir(os.path.join(PROPIAS, n + ".pretty")):
                rows = rows.replace(f"${{KICAD10_FOOTPRINT_DIR}}/{n}.pretty", f"${{KIPRJMOD}}/../lib/{n}.pretty")
        open(os.path.join(folder, table), "w", encoding="utf-8").write(f"({key} (version 7){rows})\n")
    W, H = size
    X0, Y0 = 50, 50
    P = lambda x, y: pcbnew.VECTOR2I(mm(X0 + x), mm(Y0 + y))
    board = pcbnew.NewBoard(base + ".kicad_pcb")
    nets = {}

    def net(n):
        if n not in nets:
            nets[n] = pcbnew.NETINFO_ITEM(board, n)
            board.Add(nets[n])
        return nets[n]

    for c in (c for c in parts if c["fp"]):
        lib, fpn = c["fp"].split(":")
        propia = os.path.join(PROPIAS, lib + ".pretty")
        fp = pcbnew.FootprintLoad(propia if os.path.isdir(propia) else f"{KI}/footprints/{lib}.pretty", fpn)
        fp.SetFPID(pcbnew.LIB_ID(lib, fpn))
        fp.SetReference(c["ref"])
        fp.SetValue(c["value"])
        if c.get("dnp"):
            fp.SetDNP(True)
        if "modelo" in c:  # (archivo en lib/3d, desplazamiento, giro)
            archivo, off, rot = c["modelo"]
            m = pcbnew.FP_3DMODEL()
            m.m_Filename = "${KIPRJMOD}/../lib/3d/" + archivo
            m.m_Offset = pcbnew.VECTOR3D(*off)
            m.m_Rotation = pcbnew.VECTOR3D(*rot)
            fp.Models().clear()
            fp.Models().push_back(m)
        for archivo, off, rot in c.get("modelos_extra", ()):  # piezas montadas encima (solo 3D)
            m = pcbnew.FP_3DMODEL()
            m.m_Filename = "${KIPRJMOD}/../lib/3d/" + archivo
            m.m_Offset = pcbnew.VECTOR3D(*off)
            m.m_Rotation = pcbnew.VECTOR3D(*rot)
            fp.Models().push_back(m)
        fp.SetPath(pcbnew.KIID_PATH("/" + uid(name, c["ref"])))
        fp.Reference().SetVisible(False)
        board.Add(fp)
        fp.SetPosition(P(*c["at"]))
        fp.SetOrientationDegrees(c.get("rot", 0))
        if c.get("atras"):
            fp.Flip(P(*c["at"]), pcbnew.FLIP_DIRECTION_LEFT_RIGHT)
        for pad in fp.Pads():
            num = pad.GetNumber()
            if pad.GetAttribute() == pcbnew.PAD_ATTRIB_PTH:
                d, sz = pad.GetDrillSize(), pad.GetSize()
                pad.SetSize(pcbnew.VECTOR2I(max(sz.x, d.x + mm(0.52)), max(sz.y, d.y + mm(0.52))))
            if num in c.get("recortar", ()):  # pads casi tocando un agujero: 0,04 mm menos por ese extremo
                sz, q = pad.GetSize(), pad.GetPosition()
                pad.SetSize(pcbnew.VECTOR2I(sz.x, sz.y - mm(0.04)))
                pad.SetPosition(pcbnew.VECTOR2I(q.x, q.y + mm(0.02)))
            if num in c.get("sin_plano", ()):  # ya va unido por pista
                pad.SetLocalZoneConnection(pcbnew.ZONE_CONNECTION_NONE)
            if num in c["nets"]:
                pad.SetNet(net(c["nets"][num]))
            elif num in libs[c["sym"]][1]:
                pname = libs[c["sym"]][2][num]
                pname = f"Pin_{num}" if pname in ("", "~") or pname.startswith("Pin_") else pname
                pad.SetNet(net(f"unconnected-({c['ref']}-{pname}-Pad{num})"))
    corners = [(0, 0), (W, 0), (W, H), (0, H)]  # contorno de las zonas; KiCad las recorta al borde
    r, k = radio, radio * (1 - 0.5 ** 0.5)

    def edge(*pts):
        e = pcbnew.PCB_SHAPE(board, pcbnew.SHAPE_T_ARC if len(pts) == 3 else pcbnew.SHAPE_T_SEGMENT)
        if len(pts) == 3:
            e.SetArcGeometry(*(P(*p) for p in pts))
        else:
            e.SetStart(P(*pts[0]))
            e.SetEnd(P(*pts[1]))
        e.SetLayer(pcbnew.Edge_Cuts)
        e.SetWidth(mm(0.1))
        board.Add(e)

    edge((r, 0), (W - r, 0))
    edge((W, r), (W, H - r))
    edge((W - r, H), (r, H))
    edge((0, H - r), (0, r))
    if r:
        edge((W - r, 0), (W - k, k), (W, r))
        edge((W, H - r), (W - k, H - k), (W - r, H))
        edge((r, H), (k, H - k), (0, H - r))
        edge((0, r), (k, k), (r, 0))
    for txt, x, y, *cara in texts:  # cara = "B" para la serigrafía posterior
        serigrafia(board, P, txt, x, y, *cara)
    if marca:  # dict(logo=(x, y, ancho), autor=(x, y), beta=(x, y)), todo en la cara F
        logo(board, P, *marca["logo"])
        serigrafia(board, P, "Aarón Salas · Claude", *marca["autor"], alto=1.1)
        serigrafia(board, P, "BETA", *marca["beta"], calado=True)
    # (polígono, pistas prohibidas, relleno prohibido): sin_cobre = nada; sin_relleno = pistas sí, plano y vías no;
    # alrededor de cada M3 pasa el plano pero no pistas ni vías, porque la cabeza del tornillo pisa la máscara.
    rect = lambda x0, y0, x1, y1: [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]
    vedas = [(rect(*z), True, True) for z in sin_cobre] + [(rect(*z), False, True) for z in sin_relleno]
    vedas += [([(c["at"][0] + 3.6 * math.cos(math.pi * k / 8), c["at"][1] + 3.6 * math.sin(math.pi * k / 8)) for k in range(16)], True, False)
              for c in parts if c["fp"].endswith("_M3")]
    for poligono, sin_pistas, sin_plano in vedas:
        k0 = pcbnew.ZONE(board)
        k0.SetIsRuleArea(True)
        capas = pcbnew.LSET()
        capas.AddLayer(pcbnew.F_Cu)
        capas.AddLayer(pcbnew.B_Cu)
        k0.SetLayerSet(capas)
        k0.SetDoNotAllowTracks(sin_pistas)
        k0.SetDoNotAllowVias(True)
        k0.SetDoNotAllowZoneFills(sin_plano)
        k0.SetDoNotAllowPads(False)
        k0.SetDoNotAllowFootprints(False)
        o = k0.Outline()
        o.NewOutline()
        for q in poligono:
            o.Append(P(*q))
        board.Add(k0)
    def fijos(tabla):
        """Pistas de potencia (net, ancho, capa, puntos) y vías (x, y[, net]) trazadas a mano y bloqueadas."""
        clave_de = lambda t: (t.GetClass(), t.GetStart().x, t.GetStart().y, t.GetEnd().x, t.GetEnd().y, t.GetLayer())
        hay = {clave_de(t) for t in tabla.GetTracks()}
        nuevos = []
        for red, w, capa, puntos in pistas:
            for a, b in zip(puntos, puntos[1:]):
                t = pcbnew.PCB_TRACK(tabla)
                t.SetStart(P(*a))
                t.SetEnd(P(*b))
                t.SetWidth(mm(w))
                t.SetLayer(pcbnew.F_Cu if capa == "F" else pcbnew.B_Cu)
                t.SetNet(tabla.FindNet(red))
                nuevos.append(t)
        for x, y, *red in vias:
            v = pcbnew.PCB_VIA(tabla)
            v.SetPosition(P(x, y))
            v.SetDrill(mm(0.3))
            v.SetWidth(mm(0.6))
            v.SetNet(tabla.FindNet(red[0] if red else "GND"))
            nuevos.append(v)
        for t in nuevos:
            if clave_de(t) not in hay:
                t.SetLocked(True)
                tabla.Add(t)

    fijos(board)
    pcbnew.SaveBoard(base + ".kicad_pcb", board)
    netclasses(base + ".kicad_pro", power, pista, aislamiento, ancho)
    if not rutear:  # solo esquemático y colocación
        return

    board = pcbnew.LoadBoard(base + ".kicad_pcb")
    dsn, ses = base + ".dsn", base + ".ses"
    clave = hashlib.sha256(json.dumps([size, parts, power, sin_cobre] + ([] if pista == 0.25 else [pista, aislamiento]) + ([] if not pistas else [pistas, vias, ancho]) + ([] if not sin_relleno else [sin_relleno, vias]), sort_keys=True).encode()).hexdigest()
    previa = open(ses + ".clave").read() if os.path.exists(ses + ".clave") else ""
    assert pcbnew.ExportSpecctraDSN(board, dsn)
    if pista != 0.25:  # pcbnew conserva en memoria la regla anterior: se fija en el DSN
        texto = open(dsn, encoding="utf-8").read()
        texto = re.sub(r"\(width [\d.]+\)", f"(width {round(pista * 1000)})", texto)
        texto = re.sub(r"\(clearance [\d.]+\)", f"(clearance {round(aislamiento * 1000)})", texto)
        open(dsn, "w", encoding="utf-8").write(texto)
    if clave != previa or not os.path.exists(ses):  # solo rerutea si la placa cambió
        subprocess.run([FREE, "-de", dsn, "-do", ses, "--gui.enabled=false", "--router.automatic_neckdown=false",
                        "-mp", "30"], check=True, capture_output=True, timeout=300)
        open(ses + ".clave", "w").write(clave)
    os.remove(dsn)
    assert pcbnew.ImportSpecctraSES(board, base + ".ses")
    for t in board.GetTracks():  # Freerouting estrecha tramos junto a pads
        if t.GetClass() == "PCB_TRACK" and not t.IsLocked() and t.GetWidth() < mm(min(pista, 0.2)):
            t.SetWidth(mm(min(pista, 0.2)))
    if pistas:  # el ruteador deja a veces un trozo colgando junto a una pista fija
        board.BuildConnectivity()
        for t in [t for t in board.GetTracks() if t.GetClass() == "PCB_TRACK" and not t.IsLocked()
                  and t.GetLength() < mm(1.0) and board.GetConnectivity().TestTrackEndpointDangling(t, False)]:
            board.Remove(t)
    gnd = board.FindNet("GND")
    for layer in (pcbnew.F_Cu, pcbnew.B_Cu):
        z = pcbnew.ZONE(board)
        z.SetLayer(layer)
        z.SetNet(gnd)
        z.SetMinThickness(mm(0.2))
        z.SetThermalReliefGap(mm(0.2))
        z.SetThermalReliefSpokeWidth(mm(0.4))
        o = z.Outline()
        o.NewOutline()
        for c in corners:
            o.Append(P(*c))
        board.Add(z)
    fijos(board)  # el import del SES borra lo que no venga en la sesión
    pcbnew.ZONE_FILLER(board).Fill(board.Zones())
    # vías de costura donde ambas capas tienen cobre de GND con margen
    zones = [z for z in board.Zones() if not z.GetIsRuleArea()]
    ring = [(0, 0)] + [(dx * 0.6, dy * 0.6) for dx in (-1, 0, 1) for dy in (-1, 0, 1) if dx or dy]
    holes = [(p.GetPosition(), mm(4) if p.GetDrillSize().x > mm(3) else mm(2.2)) for f in board.GetFootprints() for p in f.Pads()]
    y = 1.5
    while y < H - 1:
        x = 1.5
        while x < W - 1:
            if all(z.HitTestFilledArea(z.GetLayer(), P(x + dx, y + dy), 0) for z in zones for dx, dy in ring) \
                    and all((P(x, y) - h).EuclideanNorm() > d for h, d in holes) \
                    and not any(t.HitTest(P(x, y), mm(0.7)) for t in board.GetTracks()):
                v = pcbnew.PCB_VIA(board)
                v.SetPosition(P(x, y))
                v.SetDrill(mm(0.3))
                v.SetWidth(mm(0.6))
                v.SetNet(gnd)
                board.Add(v)
            x += 3
        y += 3
    pcbnew.ZONE_FILLER(board).Fill(board.Zones())
    pcbnew.SaveBoard(base + ".kicad_pcb", board)
    netclasses(base + ".kicad_pro", power, pista, aislamiento, ancho)
