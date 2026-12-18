"""c05_27: the West Park (Западен парк) edge with the fountain alley.

The generic modules leave the two mapped amenity=fountain areas bare here (a
fountain prop only comes from a point, and these are areas), so this file puts
a stone fountain on each one. Then the small touches of a busy park path: a
bench and a bin by the cafe pavilion, a bin by the old hut (now the utility
kiosk), and subtle leaves under the mapped trees along the alleys.
"""
import math
import shapely
from shapely.geometry import Point, Polygon
from ks import D, ground, rng
from ks.data import surfaces

_BOX = (0, 0, 0, 0)

def _ctx(cell):
    sf = surfaces(cell)
    blds = shapely.union_all([b.poly().buffer(.4) for b in D.in_cell("buildings", cell)])
    from ks import roads as RO
    bx = box = Polygon([(D.cells[cell]["bounds"][0], D.cells[cell]["bounds"][1]),
                        (D.cells[cell]["bounds"][2], D.cells[cell]["bounds"][1]),
                        (D.cells[cell]["bounds"][2], D.cells[cell]["bounds"][3]),
                        (D.cells[cell]["bounds"][0], D.cells[cell]["bounds"][3])])
    lanes = shapely.union_all([RO.line(r).buffer(r["width"] / 2 + 1.0, cap_style=2)
                               for r in RO.drivable()
                               if not r["tunnel"] and not r["bridge"] and RO.line(r).intersects(bx)]
                              or [Point(1e9, 1e9)])
    return dict(sf=sf, blds=blds, lanes=lanes)

_BLOCK = ("building", "cut", "carriageway", "tram_bed", "water")

def _cls(ctx, x, y):
    pt = Point(x, y)
    for k in _BLOCK:
        g = ctx["sf"].get(k)
        if g is not None and shapely.covers(g, pt): return k
    for k, g in ctx["sf"].items():
        if k not in _BLOCK and g is not None and shapely.covers(g, pt): return k
    return None

def _ok(ctx, x, y):
    return _cls(ctx, x, y) not in _BLOCK

def _trees(cell):
    b0, b1, b2, b3 = D.cells[cell]["bounds"]
    out = []
    for p in D.points.get("tree", []):
        if p.get("cell") != cell: continue
        x, y = (p.get("x"), p.get("y")) if p.get("x") is not None else (p.get("at") or (0, 0))
        x, y = float(x), float(y)
        if b0 + 4 < x < b2 - 4 and b1 + 4 < y < b3 - 4: out.append((x, y))
    return out

def _disc(m, x, y, r, dz, color=None, n=14):
    b0, b1, b2, b3 = _BOX
    ring = [(x + r * math.cos(t), y + r * math.sin(t)) for t in [i * 2 * math.pi / n for i in range(n)]]
    g = Polygon(ring)
    g = g.intersection(Polygon([(b0, b1), (b2, b1), (b2, b3), (b0, b3)]))
    if g.is_empty: return
    m.drape("leaves_ground", g, dz, step=3.0, color=color)

def build(cell, m, lod):
    global _BOX
    _BOX = tuple(D.cells[cell]["bounds"])
    ctx = _ctx(cell)
    if lod > 0:
        return
    # ---- the two mapped fountain areas: a stone fountain each, on a small paving pad
    for a in D.in_cell("areas", cell):
        if a["kind"] != "amenity=fountain": continue
        poly = Polygon(a["ring"])
        c = poly.centroid
        x, y = c.x, c.y
        r = min(3.2, max(2.0, math.sqrt(poly.area) * .55))
        # paving pad slightly above the grass so nothing flickers
        ring = [(x + (r + .8) * math.cos(t), y + (r + .8) * math.sin(t)) for t in [i * math.pi / 8 for i in range(17)]]
        g = Polygon(ring)
        b0, b1, b2, b3 = _BOX
        g = g.intersection(Polygon([(b0, b1), (b2, b1), (b2, b3), (b0, b3)]))
        m.drape("paving_slab", g, .15, step=2.5)
    # ---- leaves under the mapped trees where they stand in the wood (never on the open lawn)
    r = rng(cell, "leaves")
    for x, y in _trees(cell):
        if _cls(ctx, x, y) != "wood": continue
        _disc(m, x + r.uniform(-.6, .6), y + r.uniform(-.6, .6), r.uniform(1.6, 2.8), .12, color="#7f97ab")

def place(cell):
    ctx = _ctx(cell)
    from ks import roads as RO
    out = []
    def add(name, x, y, rot, sc=1.0, dz=None):
        if not _ok(ctx, x, y) or RO.in_lane(x, y, .3): return
        q = RO.push_out(x, y, .5)
        if q is not None and math.dist(q, (x, y)) > 4: return
        if q is not None: x, y = q
        z = float(ground(x, y)) + (.16 if dz is None else dz)
        out.append((name, x, y, z, rot, sc))
    # ---- the two fountains (areas get no prop from the modules)
    for a in D.in_cell("areas", cell):
        if a["kind"] != "amenity=fountain": continue
        c = Polygon(a["ring"]).centroid
        add("furniture/fountain", c.x, c.y, 0, 1.0, .16)
    # ---- bench and bin by the cafe pavilion (front edge faces SW onto the alley)
    add("furniture/bench", -653.5, 3921.0, 235)
    add("furniture/bin_steel", -651.0, 3918.5, 0)
    # ---- bin by the old hut (now the utility kiosk)
    add("furniture/bin_steel", -738.5, 3830.0, 0)
    return iter(out)