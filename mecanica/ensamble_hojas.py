"""Recorre un STEP importado y da (sólido, color) de cada hoja, ya en su posición."""

def hojas(o):
    def baja(x, color):
        color = x.color or color
        if x.children:
            for h in x.children:
                yield from baja(h, color)
        else:
            for q in x.solids():
                col = color or q.color
                yield (q.moved(x.parent.global_location) if x.parent else q), tuple(col)[:3] if col else (0.6, 0.6, 0.6)
    return list(baja(o, None))
