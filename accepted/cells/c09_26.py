"""c09_26 — the Zaharna fabrika tram quarter: two 21-floor towers (blk 298/299), panel
blocks 301/304, the school of СУ "Al. Stefanov" ... and the empty lawn courtyard between
the towers. What the pictures lacked: any sign of life on the grass.

Added here (all on grass / yard, verified against surfaces() at run time):
  - worn desire-lines (soil drapes, dz .09) from the pedestrian plaza to the tower
    entrances, the little playground and the tram stop "гара Захарна фабрика"
  - a small playground (sand ellipse + swing / slide / seesaw) on the grass SW of blk 299
  - benches and steel bins where people actually stand (plaza, tram stop, school gate)
  - a bike rack by the school yard entrance
No furniture is placed where a data point already puts one (no bench / waste_basket
points exist in this cell; the tram shelters come from props/furniture automatically).
"""
import math
from shapely.geometry import Point, Polygon, LineString
from ks import rng, ground
from ks.data import D, surfaces

SOIL = "#9fb2c2"        # light cool tint over the soil texture (areas.py uses the same)
PATH_DZ = .09           # above grass (.06) and yard, never on a road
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


def _worn(m, cell, pts, width, r):
    """A desire-line of bare soil along a polyline, clipped to grass / yard only."""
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
    # desire-lines out of the pedestrian plaza between the towers
    _worn(m, cell, [(85, 3666), (80, 3653), (73, 3645)], 2.6, r)          # plaza -> playground
    _worn(m, cell, [(76, 3652), (66, 3652), (58, 3655)], 2.2, r)          # playground -> blk 299 front
    _worn(m, cell, [(90, 3668), (100, 3664), (110, 3668), (118, 3672)], 2.2, r)   # plaza -> blk 298
    _worn(m, cell, [(80, 3672), (66, 3688), (56, 3710), (51, 3736)], 2.4, r)      # -> tram stop 0621
    _worn(m, cell, [(84, 3690), (92, 3712), (98, 3730)], 2.0, r)          # -> north park edge
    # worn patches where the plaza meets grass
    for cx, cy, rr in ((88, 3662, 2.6), (96, 3657, 2.2), (70, 3660, 2.4)):
        g = surfaces(cell).get("grass")
        if g is None or g.is_empty: continue
        p = _blob(cx, cy, rr, r, wob=.35).intersection(g)
        if not p.is_empty and p.area > .4:
            for q in (p.geoms if p.geom_type.startswith("Multi") else [p]):
                if q.geom_type == "Polygon": m.drape("soil", q, PATH_DZ, 6, SOIL)
    if lod: return
    # the little playground on the grass SW of blk 299 (clear of w539500849 to the east)
    _sand(m, cell, 69, 3640, 5, 4, r)


# ------------------------------------------------------------------ props
_OK = ("grass", "yard", "bare", "path_paved", "pavement", "path_unpaved")


def _spot(cell, x, y):
    cls = _class_at(cell, x, y)
    if cls not in _OK: return None
    dz = {"pavement": .13, "path_paved": .13, "path_unpaved": .02}.get(cls, .06)
    return x, y, ground(x, y) + dz


def place(cell):
    items = [   # name, x, y, rot_deg — the swing/slide/seesaw stand in the sand
        ("furniture/swing", 66.5, 3638.5, 25),
        ("furniture/slide", 72.0, 3640.5, 200),
        ("furniture/seesaw", 67.5, 3643.8, 65),
        # benches where people wait: blk 299 front, plaza, tram stops
        ("furniture/bench", 60, 3655, 180),
        ("furniture/bench_iron", 95, 3658, 90),
        ("furniture/bench_iron", 40, 3788, 0),
        ("furniture/bin_steel", 90, 3662.5, 0),
        ("furniture/bin_steel", 86, 3667, 0),
        ("furniture/bin_steel", 44, 3751, 0),
        ("furniture/bin_steel", 52, 3754.5, 0),
        ("furniture/info_board", 46, 3786, 150),
        # bike racks by the school yard gate (school w30916559, east side)
        ("furniture/bike_rack", 30, 3742, 0),
        ("furniture/bike_rack", 30.8, 3742, 0),
    ]
    for name, x, y, rot in items:
        s = _spot(cell, x, y)
        if s: yield name, s[0], s[1], s[2], rot, 1.0