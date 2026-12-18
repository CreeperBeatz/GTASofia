"""c55_03: the commercial strip off bul. Iskarsko shose - shop pavilions, a big car park,
four metro entrances and the green wedge between the shops and the old brick building.
Details the shared modules leave empty: a worn footpath across the wedge, benches and bins
on the plaza, planters by the shop doors, bike racks at the metro."""
import math
import shapely
from shapely.geometry import Point, LineString
from ks import D, ground, rng, surfaces, cell_box
from ks import roads as R

_BLOCK = ("building", "cut", "carriageway", "tram_bed", "water")
_DZ = {"pavement": .13, "path_paved": .13, "cycleway": .13, "steps": .13,
       "path_unpaved": .02, "grass": .06, "wood": .06, "playground": .06,
       "flowerbed": .06, "yard": .06, "industrial": .02, "bare": .0, "parking": .0}


def _site(cell):
    sf = surfaces(cell)
    blocks = [b.poly() for b in D.buildings if b.cell == cell]
    lanes = [LineString([p[:2] for p in r["pts"]]).buffer(r["width"] / 2 + .2, cap_style=2)
             for r in D.in_cell("roads", cell) if r["kind"] in ("service", "secondary", "primary", "residential", "unclassified", "pedestrian")]

    def cls(x, y):
        p = Point(x, y)
        for k in _BLOCK:
            g = sf.get(k)
            if g is not None and shapely.covers(g, p): return k
        for k, g in sf.items():
            if k not in _BLOCK and g is not None and shapely.covers(g, p): return k
        return None

    def ok(x, y):
        c = cls(x, y)
        if c is None or c in _BLOCK or R.in_lane(x, y, .35): return False
        p = Point(x, y)
        return not any(shapely.covers(b, p) for b in blocks)

    def z(x, y):
        return float(ground(x, y)) + _DZ.get(cls(x, y) or "", 0.0)

    return cls, ok, z, blocks, lanes


def build(cell, m, lod):
    if lod > 1: return
    cls, ok, z, blocks, lanes = _site(cell)
    r = rng(cell, "c55")

    # ---- worn footpath across the green wedge (north of the service road, to the brick building)
    path = LineString([(9286, -832), (9302, -822), (9318, -814), (9330, -808)]).buffer(1.15, cap_style=2, join_style=2)
    for g in list(blocks) + lanes:
        path = path.difference(g)
    path = shapely.union_all([p for p in getattr(path, "geoms", [path]) if p.geom_type == "Polygon" and p.area > 2])
    m.drape("gravel", path, dz=.085, step=2.0, color="#b0a48c")

    # ---- concrete planters with shrubs along the shop front (pavement edge by the service road)
    for (px, py, rot) in ((9346, -947, 20), (9352, -941, 20), (9358, -935, 20)):
        if not ok(px, py): continue
        zg = z(px, py)
        m.box("concrete", (px, py, zg + .28), (1.6, .7, .56), rot, "#a8a49a")
        m.box("soil", (px, py, zg + .565), (1.44, .54, .02), rot, "#5d5346", bottom=False)


def place(cell):
    cls, ok, z, blocks, lanes = _site(cell)
    r = rng(cell, "prop")

    def put(name, x, y, rot, scale=1.0):
        if not ok(x, y):                       # nudge to the first free spot within 4 m
            found = None
            for rad in (1.5, 3.0, 4.5):
                for k in range(8):
                    a = math.radians(k * 45)
                    xx, yy = x + rad * math.cos(a), y + rad * math.sin(a)
                    if ok(xx, yy): found = (xx, yy); break
                if found: break
            if not found:
                q = R.push_out(x, y, .6)
                if q is None or not ok(*q): return
                found = q
            x, y = found
        yield name, x, y, z(x, y) + .02, rot, scale

    # benches: on the plaza by the shops, along the wedge path, at the car park
    for (x, y, rot) in ((9357, -936, 115), (9350, -948, 115), (9362, -991, 200), (9300, -819, 300), (9316, -811, 300), (9290, -828, 300)):
        yield from put("furniture/bench_iron", x, y, rot + r.uniform(-6, 6), .95 + .1 * r.random())

    # bins: shop doors, metro, car park
    for (x, y) in ((9353, -944), (9347, -950), (9375, -921), (9368, -992), (9303, -988), (9297, -826)):
        yield from put("furniture/bin_steel", x, y, r.uniform(0, 360))

    # bike racks at the two mapped bicycle parks and by a metro entrance
    for (x, y, rot) in ((9389, -970, 90), (9379, -921, 20), (9308, -989, 120)):
        yield from put("furniture/bike_rack", x, y, rot + r.uniform(-5, 5))

    # shrubs in the planters
    for (px, py) in ((9346, -947), (9352, -941), (9358, -935)):
        if ok(px, py):
            yield "trees/shrub", px, py, z(px, py) + .55, r.uniform(0, 360), .55 + .15 * r.random()

    # a litter bag or two by the bins - someone has just emptied them
    for (x, y) in ((9354.5, -943.4), (9369, -991)):
        yield from put("furniture/trashbag", x, y, r.uniform(0, 360), .9)