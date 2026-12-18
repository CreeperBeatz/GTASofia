"""c55_13 - the airport-service block west of Terminal 1, along бул. Брюксел.

Ground detail only: worn gravel/concrete aprons in front of the Bulgaria Air and
ALFA Catering sheds, dirt service paths from the boulevard into the yard, three
mapped flagpoles with flags, and street furniture on the boulevard pavement.
Cell box 9200..9400 / 1000..1200.
"""
import math
import shapely
from ks import ground, rng, surfaces

X0, X1 = 9200.0, 9400.0
Y0, Y1 = 1000.0, 1200.0

# the airline sheds (centres from the map) and the catering hall
SHEDS = [(9328.5, 1043.1), (9338.8, 1079.5), (9360.8, 1017.0), (9360.7, 1099.0)]
FLAGS = [(9275.1, 1138.8), (9277.4, 1140.8), (9279.2, 1142.7)]
FLAG_H = 12.0
BENCHES = [(9324.0, 1188.0, 268.0), (9336.0, 1194.0, 272.0), (9348.0, 1191.0, 266.0), (9360.0, 1188.0, 271.0)]
BINS = [(9330.0, 1197.0), (9354.0, 1191.0)]


def _clip(g):
    return g.intersection(shapely.box(X0 + 2, Y0 + 2, X1 - 2, Y1 - 2))


def _aprone(m, cx, cy, rx, ry, mat, dz, color, rot=0.0, step=5.0):
    """One worn apron patch: an ellipse jittered so it never reads as a circle."""
    r = rng(cx, cy, "apron")
    pts = []
    n = 14
    for i in range(n):
        a = 2 * math.pi * i / n
        j = 1.0 + r.uniform(-0.18, 0.22)
        u, v = math.cos(a) * rx * j, math.sin(a) * ry * j
        ca, sa = math.cos(math.radians(rot)), math.sin(math.radians(rot))
        pts.append((cx + u * ca - v * sa, cy + u * sa + v * ca))
    g = _clip(shapely.Polygon(pts))
    if g.is_empty or g.area < 2: return
    for p in (g.geoms if hasattr(g, "geoms") else [g]):
        if p.area > 2: m.drape(mat, p, dz, step, color)


def _flagpole(m, x, y, h, stripes, rot):
    g = ground(x, y)
    m.tube("metal", [(x, y, g - 0.2), (x, y, g + h)], 0.08, 8, "#b9bcbe")
    m.tube("metal", [(x, y, g + h - 0.1), (x, y, g + h + 0.3)], 0.12, 8, "#8d9094")
    a = math.radians(rot)
    dx, dy = math.cos(a), math.sin(a)
    fw, fh = 2.8, 0.6
    z0 = g + h - 0.6
    for i, col in enumerate(stripes):
        zb = z0 - i * fh
        za = zb - fh
        m.quad("fabric", (x + dx * 0.12, y + dy * 0.12, zb), (x + dx * fw, y + dy * fw, zb - 0.12),
               (x + dx * fw, y + dy * fw, za - 0.12), (x + dx * 0.12, y + dy * 0.12, za), color=col)


def build(cell, m, lod):
    S = surfaces(cell)
    keep = shapely.union_all([S.get("carriageway") or shapely.GeometryCollection(),
                              S.get("parking") or shapely.GeometryCollection(),
                              S.get("building") or shapely.GeometryCollection(),
                              S.get("wood") or shapely.GeometryCollection()])

    # ---- worn aprons in front of the sheds: concrete slabs, dusty
    for i, (cx, cy) in enumerate(SHEDS):
        r = rng(cx, cy, "yard")
        _aprone(m, cx + r.uniform(-2, 2), cy - 9, 16 + 4 * r.random(), 8 + 2 * r.random(),
                "concrete", 0.09, "#a5a199" if i % 2 else "#9b968c", rot=r.uniform(-15, 15))
    # gravel apron around the catering hall loading side
    _aprone(m, 9360.7, 1092.0, 20, 7, "gravel", 0.085, "#948d80", rot=8)

    # ---- hard apron in front of the airline-office row: the garage door and the
    #      entrance face the parking, so the strip between them is paved, not lawn
    hard = shapely.union_all([S.get("building") or shapely.GeometryCollection(),
                              S.get("wood") or shapely.GeometryCollection()])
    for g, mat, dz, col in (
            (shapely.box(9310, 1023, 9352, 1034), "concrete", 0.09, "#a09c94"),
            (shapely.box(9313, 1034, 9321, 1092), "gravel", 0.085, "#948d80"),
            (shapely.box(9350, 1005, 9372, 1023), "concrete", 0.09, "#9b968c")):
        g = _clip(g.difference(hard))
        if g.is_empty or g.area < 2: continue
        for p in (g.geoms if hasattr(g, "geoms") else [g]):
            if p.area > 2: m.drape(mat, p, dz, 5, col)

    # ---- dirt service paths: boulevard -> gates -> sheds
    for line in ([(9283, 1120), (9300, 1112), (9318, 1104), (9334, 1100)],
                 [(9313, 1052), (9326, 1046), (9340, 1042), (9356, 1040)],
                 [(9337, 1160), (9338, 1140), (9340, 1120), (9344, 1102)],
                 [(9362, 1160), (9362, 1140), (9361, 1120), (9360, 1104)]):
        g = _clip(shapely.LineString(line).buffer(1.4, cap_style=1).difference(keep))
        if g.is_empty: continue
        for p in (g.geoms if hasattr(g, "geoms") else [g]):
            if p.area > 2: m.drape("soil", p, 0.05, 4, "#8d8578")

    if lod >= 1: return
    for (x, y), rot in zip(FLAGS, (196.0, 200.0, 204.0)):
        _flagpole(m, x, y, FLAG_H, ("#f4f2ec", "#2f7d4e", "#d0342c"), rot)


def place(cell):
    for x, y, rot in BENCHES:
        yield "furniture/bench_iron", x, y, ground(x, y) + 0.13, rot, 1.0
    for x, y in BINS:
        yield "furniture/bin_steel", x, y, ground(x, y) + 0.13, 0.0, 1.0