"""Commercial strip north of the park (Филип Кутев / Сребърна): panel block, three shop boxes
and an office. The mapped ground between pavement and shop doors is bare yard or grass, so the
strip reads as buildings dropped on a lawn. What is added: paved forecourts hugging every shop
front, a paved link across the yard, and a couple of bike racks by the trade shop."""
import shapely
from ks import D, ground, rng, surfaces

FORE_Z = .12         # paving slab over yard/grass: the mapped pavement sits at .13


def _open(cell):
    s = surfaces(cell)
    g = shapely.Point(1e9, 1e9)
    for k in ("yard", "grass", "bare", "industrial"):
        if k in s: g = shapely.union_all([g, s[k]])
    return g


def build(cell, m, lod):
    if lod > 1: return
    step = 5 if lod == 0 else 10
    open_g = _open(cell)
    shops = [b for b in D.in_cell("buildings", cell) if b.poly().area > 60 and b.get("kind") != "apartments"]
    r = rng(cell, "fore")
    for b in shops:
        p = b.poly()
        pad = p.buffer(r.uniform(3.2, 4.2), join_style=2).intersection(open_g).difference(p.buffer(-.2))
        if pad.is_empty or pad.area < 10: continue
        m.drape("paving_slab", pad, FORE_Z, step)
    # a paved strip tying the trade shop to the panel block entrance across the yard
    a, c = D.by_id["w231914508"].poly(), D.by_id["w903461596"].poly()
    link = shapely.LineString([a.representative_point(), c.representative_point()]).buffer(2.2, cap_style=2).intersection(open_g)
    if not link.is_empty: m.drape("paving_slab", link, FORE_Z, step)


def place(cell):
    r = rng(cell, "racks")
    for x, y in ((3302.0, -2303.0), (3305.5, -2303.0)):
        yield "furniture/bike_rack", x + r.uniform(-.3, .3), y + r.uniform(-.2, .2), ground(x, y), 90.0 + r.uniform(-6, 6), 1.0