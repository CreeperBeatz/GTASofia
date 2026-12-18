"""c56_14 - the cargo / customs yard east of Terminal 1.

Ground detail only: concrete apron slabs around the customs and cargo sheds, worn
truck tracks along the service roads, and bollard rows protecting the entrances.
Cell box 9400..9600 / 1200..1400.
"""
import math
import shapely
from ks import ground, rng, surfaces

X0, X1 = 9400.0, 9600.0
Y0, Y1 = 1200.0, 1400.0

SHEDS = [(9463.1, 1237.9), (9519.0, 1229.6), (9471.6, 1217.0), (9545.6, 1283.9), (9479.1, 1292.9)]
BOLLARDS = [(9451.6, 1215.7),
            (9481.4, 1206.0), (9519.0, 1206.0), (9540.0, 1206.0), (9556.5, 1206.0)]


def _clip(g):
    return g.intersection(shapely.box(X0 + 2, Y0 + 2, X1 - 2, Y1 - 2))


def _slab(m, g, dz, color, step=6.0):
    g = _clip(g)
    if g.is_empty: return
    for p in (g.geoms if hasattr(g, "geoms") else [g]):
        if p.area > 2: m.drape("concrete", p, dz, step, color)


def _apron(m, cx, cy, rx, ry, dz, color, rot=0.0):
    r = rng(cx, cy, "apron")
    pts = []
    n = 14
    for i in range(n):
        a = 2 * math.pi * i / n
        j = 1.0 + r.uniform(-0.15, 0.2)
        u, v = math.cos(a) * rx * j, math.sin(a) * ry * j
        ca, sa = math.cos(math.radians(rot)), math.sin(math.radians(rot))
        pts.append((cx + u * ca - v * sa, cy + u * sa + v * ca))
    _slab(m, shapely.Polygon(pts), dz, color, 5.0)


def build(cell, m, lod):
    S = surfaces(cell)
    keep = shapely.union_all([S.get("carriageway") or shapely.GeometryCollection(),
                              S.get("parking") or shapely.GeometryCollection(),
                              S.get("building") or shapely.GeometryCollection()])

    # ---- concrete aprons in front of the customs hall and the cargo sheds
    for i, (cx, cy) in enumerate(SHEDS):
        r = rng(cx, cy, "yard")
        _apron(m, cx + r.uniform(-2, 2), cy - 8, 15 + 5 * r.random(), 7 + 2 * r.random(),
               0.07, "#a29e95" if i % 2 else "#98948a", rot=r.uniform(-12, 12))

    # ---- worn truck tracks: darker strips along the two service roads
    for line, wd in (([(9412, 1244), (9440, 1252), (9470, 1256), (9500, 1256), (9530, 1252), (9560, 1250), (9585, 1256)], 3.6),
                     ([(9505, 1310), (9505, 1290), (9502, 1270), (9498, 1256)], 3.2),
                     ([(9478, 1290), (9478, 1270), (9476, 1256)], 3.2)):
        g = _clip(shapely.LineString(line).buffer(wd / 2, cap_style=2).difference(keep))
        if g.is_empty: continue
        for p in (g.geoms if hasattr(g, "geoms") else [g]):
            if p.area > 2: m.drape("asphalt_old", p, 0.085, 4, "#6f6c66")

    if lod >= 1: return


def place(cell):
    for x, y in BOLLARDS:
        yield "furniture/bollard", x, y, ground(x, y) + 0.13, 0.0, 1.0