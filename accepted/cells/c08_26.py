"""c08_26 — the school block west of the tram loop: СУ "Марин Дринов", the ПГТЕ
"Хенри Форд" grounds with its big workshop hall, ПГХВТ "Проф. д-р Георги Павлов",
a kiosk and a football pitch. The 17,500 m2 school yard read as one flat desert in
the renders.

Added here (all clipped to grass / yard by surfaces()):
  - three worn desire-lines: street -> СУ gate, hall -> college, college -> pitch
  - a small playground (sand + swing + slide) on the grass behind the college
  - benches and bins at the school gates, a bike rack, worn patches by the hall
No bench / waste_basket points exist in this cell, so nothing here duplicates the
automatic furniture (the recycling container at (-173,3640) is placed by props).
"""
import math
from shapely.geometry import Point, Polygon, LineString
from ks import rng, ground
from ks.data import D, surfaces

SOIL = "#9fb2c2"
PATH_DZ = .09
SAND_DZ = .09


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
    for cls in ("grass", "yard", "bare"):
        g = surfaces(cell).get(cls)
        if g is None or g.is_empty: continue
        cut = strip.intersection(g)
        for p in (cut.geoms if cut.geom_type.startswith("Multi") else [cut]):
            if p.geom_type == "Polygon" and p.area > .4:
                m.drape("soil", p, PATH_DZ, 6, SOIL)


def _sand(m, cell, cx, cy, rx, ry, r):
    poly = _blob(cx, cy, max(rx, ry), r, wob=.14, sq=ry / rx)
    g = surfaces(cell).get("grass")
    if g is not None and not g.is_empty: poly = poly.intersection(g)
    if not poly.is_empty:
        for p in (poly.geoms if poly.geom_type.startswith("Multi") else [poly]):
            if p.geom_type == "Polygon" and p.area > 1:
                m.drape("sand", p, SAND_DZ, 3)


def build(cell, m, lod):
    r = rng("a27", cell)
    # street (Иван Хаджиенев) -> the СУ gate on its north face
    _worn(m, cell, [(-142, 3674), (-122, 3660), (-104, 3644), (-96, 3636)], 2.6)
    # workshop hall -> the college / СУ №3 corner
    _worn(m, cell, [(-110, 3672), (-94, 3666), (-78, 3658), (-64, 3650), (-54, 3646)], 2.4)
    # college -> the little pitch by the tram
    _worn(m, cell, [(-48, 3650), (-40, 3648), (-31, 3645), (-26, 3643)], 2.0)
    # worn patches in the big yard
    for cx, cy, rr in ((-92, 3672, 3.2), (-100, 3652, 2.6), (-70, 3664, 2.4), (-58, 3648, 2.2)):
        g = surfaces(cell).get("yard")
        if g is None or g.is_empty: continue
        p = _blob(cx, cy, rr, r, wob=.35).intersection(g)
        if not p.is_empty and p.area > .4:
            for q in (p.geoms if p.geom_type.startswith("Multi") else [p]):
                if q.geom_type == "Polygon": m.drape("soil", q, PATH_DZ, 6, SOIL)
    if lod: return
    # playground on the grass behind the college
    _sand(m, cell, -52, 3736, 4.5, 3.5, r)


# ------------------------------------------------------------------ props
_OK = ("grass", "yard", "bare", "path_paved", "pavement", "path_unpaved")


def _spot(cell, x, y):
    cls = _class_at(cell, x, y)
    if cls not in _OK: return None
    dz = {"pavement": .13, "path_paved": .13, "path_unpaved": .02}.get(cls, .06)
    return x, y, ground(x, y) + dz


def place(cell):
    items = [
        ("furniture/swing", -54.2, 3735, 100),
        ("furniture/slide", -49.6, 3736.6, 260),
        # СУ "Марин Дринов" gate (north face of w315993537)
        ("furniture/bench", -98, 3637.5, 180),
        ("furniture/bin_steel", -92, 3636.5, 0),
        ("furniture/bike_rack", -101, 3631, 0),
        ("furniture/bike_rack", -100.2, 3631, 0),
        # by the hall doors and the college
        ("furniture/bin_steel", -88, 3660, 0),
        ("furniture/bench", -62, 3646.5, 90),
        ("furniture/bin_steel", -46, 3649.5, 0),
        # beside the pitch
        ("furniture/bench_iron", -28.5, 3641.5, 120),
    ]
    for name, x, y, rot in items:
        s = _spot(cell, x, y)
        if s: yield name, s[0], s[1], s[2], rot, 1.0