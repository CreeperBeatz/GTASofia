"""c09_27 — the working edge of the quarter: the restaurant and old house under the
Сливница bridge, the warehouse, the long industrial shed and the garage row at
бул. Сливница 116, with 112 trees around. Renders showed bare industrial ground and
nobody anywhere.

Added here (guarded by surfaces(): never on a road, tram bed or building):
  - worn desire-lines: restaurant frontage, warehouse court, garage yard
  - clothes lines with a few faded cloths and a low wire fence by the garage row —
    the lived-in detail these yards always have
  - bins and a bench where the pavement meets the restaurant and the transport hut
The bridge deck itself belongs to the roads module; nothing is added over the lanes.
"""
import math
from shapely.geometry import Point, Polygon, LineString
from ks import rng, ground
from ks.data import D, surfaces

SOIL = "#9fb2c2"
PATH_DZ = .09


def _blob(cx, cy, r, rr, n=11, wob=.5, sq=1.0, ang=0.0):
    a0 = rr.uniform(0, 2 * math.pi); ca, sa = math.cos(ang), math.sin(ang); pts = []
    for i in range(n):
        a = a0 + 2 * math.pi * i / n
        rad = r * (1 + wob * (rr.random() * 2 - 1))
        x, y = rad * math.cos(a), rad * math.sin(a) * sq
        pts.append((cx + x * ca - y * sa, cy + x * sa + y * ca))
    return Polygon(pts)


def _class_at(cell, x, y):
    for k, g in surfaces(cell).items():
        if g is not None and not g.is_empty and g.contains(Point(x, y)):
            return k
    return None


def _worn(m, cell, pts, width):
    strip = LineString(pts).buffer(width / 2, cap_style=2, join_style=2)
    for cls in ("grass", "yard", "industrial", "bare"):
        g = surfaces(cell).get(cls)
        if g is None or g.is_empty: continue
        cut = strip.intersection(g)
        for p in (cut.geoms if cut.geom_type.startswith("Multi") else [cut]):
            if p.geom_type == "Polygon" and p.area > .4:
                m.drape("soil", p, PATH_DZ, 6, SOIL)


def _clothesline(m, x0, y0, x1, y1, z, r):
    """Two steel posts with a sagging line and two faded cloths between them."""
    n = 6
    zs = [z + 2.15 - .18 * math.sin(math.pi * i / n) for i in range(n + 1)]
    pts = [(x0 + (x1 - x0) * i / n, y0 + (y1 - y0) * i / n, zs[i]) for i in range(n + 1)]
    for x, y in ((x0, y0), (x1, y1)):
        m.tube("metal_dark", [(x, y, z), (x, y, z + 2.25)], .035, 5, "#8a8d90")
    m.tube("metal", pts, .012, 4, "#9a9c9e")
    for t, col in ((.3, "#b8b4a6"), (.62, "#7d8894")):          # a sheet, a shirt
        i = int(t * n)
        x, y, zz = pts[i]
        wd = 1.1 if col == "#b8b4a6" else .7
        m.tri("fabric", [(x - wd / 2, y, zz - .04), (x + wd / 2, y, zz - .04), (x - wd / 2, y, zz - .85),
                         (x + wd / 2, y, zz - .85), (x + wd / 2, y, zz - .04), (x + wd / 2, y, zz - .8)],
              None, col)


def _wire_fence(m, pts, z):
    """Low wire fence: steel posts every 2.5 m, three wires."""
    line = LineString(pts)
    for a, b in zip(pts, pts[1:]):
        ln = math.dist(a, b)
        n = max(1, round(ln / 2.5))
        prev = None
        for i in range(n + 1):
            t = i / n
            x, y = a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t
            m.tube("metal_dark", [(x, y, z), (x, y, z + 1.15)], .03, 5, "#7c7f82")
            if prev:
                for h in (.45, .8, 1.1):
                    m.tube("metal", [(prev[0], prev[1], z + h), (x, y, z + h)], .008, 4, "#8f9294")
            prev = (x, y)


def build(cell, m, lod):
    r = rng("a27", cell)
    # restaurant frontage and warehouse court
    _worn(m, cell, [(14, 3810), (20, 3807), (27, 3809)], 2.2)
    _worn(m, cell, [(18, 3838), (24, 3846), (28, 3856)], 2.0)
    # through the garage yard toward the industrial shed
    _worn(m, cell, [(16, 3932), (14, 3944), (13, 3954)], 2.4)
    for cx, cy, rr in ((30, 3946, 2.8), (20, 3862, 2.4), (44, 3908, 2.6), (120, 3878, 2.4)):
        cls = _class_at(cell, cx, cy)
        if cls not in ("yard", "industrial", "grass", "bare"): continue
        g = surfaces(cell).get(cls)
        p = _blob(cx, cy, rr, r, wob=.35).intersection(g) if g is not None else None
        if p is None or p.is_empty: continue
        for q in (p.geoms if p.geom_type.startswith("Multi") else [p]):
            if q.geom_type == "Polygon" and q.area > .4:
                m.drape("soil", q, PATH_DZ, 6, SOIL)
    if lod: return
    # lived-in edge of the garage row: fence + two clothes lines on the industrial strip east of it
    if _class_at(cell, 39, 3947) in ("yard", "industrial", "grass", "bare"):
        _wire_fence(m, [(37, 3941), (44, 3947), (46, 3954)], ground(41.5, 3947.5))
        _clothesline(m, 39, 3945.5, 44, 3950, ground(41.5, 3948), r)
        _clothesline(m, 40.5, 3952.5, 45.5, 3951, ground(43, 3951.5), r)
    # a second line by the apartments at Сливница 116 east end
    if _class_at(cell, 108, 3876) in ("yard", "grass", "bare"):
        _clothesline(m, 106.5, 3874.5, 110.5, 3877, ground(108.5, 3876), r)


# ------------------------------------------------------------------ props
_OK = ("grass", "yard", "bare", "path_paved", "pavement", "path_unpaved")


def _spot(cell, x, y):
    cls = _class_at(cell, x, y)
    if cls not in _OK: return None
    dz = {"pavement": .13, "path_paved": .13, "path_unpaved": .02}.get(cls, .06)
    return x, y, ground(x, y) + dz


def place(cell):
    items = [
        ("furniture/bin_steel", 22, 3811.5, 0),          # restaurant door
        ("furniture/bench", 27, 3811, 90),               # under the tree by the frontage
        ("furniture/bin_steel", 26, 3846, 0),            # warehouse court
        ("furniture/bin_steel", 30, 3930, 0),            # garage yard gate
        ("furniture/bench", 121, 3876, 0),               # by the tiny shed / apartments
        ("furniture/bin_steel", 148, 3822, 0),           # transport hut
    ]
    for name, x, y, rot in items:
        s = _spot(cell, x, y)
        if s: yield name, s[0], s[1], s[2], rot, 1.0