"""c57_04: the big production hall of Poruchik Nedelcho Bonchev 3 and its paved yard.
Details: worn paths from the gate to the halls and the service building, bins and a bench
by the gate house, containers at the hall doors, a small fenced bed at the old house."""
import math
import shapely
from shapely.geometry import Point, LineString, box as sbox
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


def _path(m, pts, blocks, lanes, w=1.2):
    g = LineString(pts).buffer(w, cap_style=2, join_style=2)
    for b in list(blocks) + lanes:
        g = g.difference(b)
    parts = [p for p in getattr(g, "geoms", [g]) if p.geom_type == "Polygon" and p.area > 2]
    if parts:
        m.drape("gravel", shapely.union_all(parts), dz=.085, step=2.0, color="#b0a48c")


def build(cell, m, lod):
    if lod > 1: return
    cls, ok, z, blocks, lanes = _site(cell)
    r = rng(cell, "c57")

    # ---- worn paths: gate -> service building; gate house -> hall door side of the big hall
    _path(m, [(9750, -641), (9738, -645), (9726, -638), (9717, -636)], blocks, lanes)
    _path(m, [(9690, -652), (9687, -668), (9689, -686), (9692, -698)], blocks, lanes)
    _path(m, [(9737, -645), (9737, -652)], blocks, lanes, w=.9)      # from the path to the little house

    # ---- low kerbed flower bed at the old house (9733..9740, -641..-635), south side
    bed = sbox(9734.0, -646.5, 9739.5, -644.7)
    zb = z(9736, -645)
    m.prism("kerb", list(bed.exterior.coords)[:-1], zb, zb + .28, [], color="#a9a49a")
    m.drape("soil", bed, dz=.30, step=1.0, color="#5d5346")

    # ---- a second bed by the service building door
    bed2 = sbox(9712.0, -637.5, 9717.0, -635.9)
    zb2 = z(9714, -636)
    m.prism("kerb", list(bed2.exterior.coords)[:-1], zb2, zb2 + .28, [], color="#a9a49a")
    m.drape("soil", bed2, dz=.30, step=1.0, color="#5d5346")


def place(cell):
    cls, ok, z, blocks, lanes = _site(cell)
    r = rng(cell, "prop")

    def put(name, x, y, rot, scale=1.0):
        if not ok(x, y):
            found = None
            for rad in (1.5, 3.0, 4.5):
                for k in range(8):
                    a = math.radians(k * 45)
                    xx, yy = x + rad * math.cos(a), y + rad * math.sin(a)
                    if ok(xx, yy): found = (xx, yy); break
                if found: break
            if not found: return
            x, y = found
        yield name, x, y, z(x, y) + .02, rot, scale

    # bins and a bench by the gate / service building
    for (x, y) in ((9741, -641), (9719, -634)):
        yield from put("furniture/bin_steel", x, y, r.uniform(0, 360))
    yield from put("furniture/bench_iron", 9743, -639, 250 + r.uniform(-6, 6), .97)

    # waste containers at the big hall's east door and the Bonchev 3 workshop
    for (x, y, rot) in ((9688, -676, 90), (9688, -680, 90), (9784, -695, 0), (9787.5, -695, 0)):
        yield from put("furniture/container", x, y, rot + r.uniform(-3, 3))
    yield from put("furniture/container_green", 9781, -695, r.uniform(-3, 3))

    # shrubs in the beds and loose by the houses
    for (x, y, s) in ((9735.5, -645.6, .75), (9738, -645.6, .85), (9713.5, -636.7, .7), (9715.5, -636.7, .8),
                      (9682, -714, .9), (9690, -722, .8), (9730, -640, .7)):
        yield from put("trees/shrub", x, y, r.uniform(0, 360), s)

    yield from put("furniture/trashbag", 9742.2, -640.4, r.uniform(0, 360), .9)