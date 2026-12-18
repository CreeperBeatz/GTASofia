"""c31_02 (Иzgrev, Самоков / Трепетлика): street and courtyard detail.

The cell is a quartet of tower blocks around a parking yard, a row of small shops
on Никола Габровски, old garages and a big bare construction site ("Зафир и
Емералда") in the south-west corner, and the edge of a park with a mapped
playground point and an asphalt pitch in the north-east.

build(): worn dirt desire-lines across the tower yard, a sand pad under the
mapped playground, and the galvanised mesh fence that closes the construction
site along its east and north map edges (the west side is a road, the south
side the cell line; sheds built against the line stand in for the fence).
place(): the playground set at the mapped point, a bench or two in the yard.
Nothing here touches the map: positions come from D.points / D.areas only.
"""
import math

import shapely
from ks import D, ground, rng
from ks import roads as RO

SOIL = "#b4a68c"          # worn dirt: dry, dusty, a shade above the grass
SAND = "#d8d5ce"          # pale cool playground sand, like areas.py tints
FENCE = ("#82888b", "#797f82", "#8b9093", "#747a7d")     # weathered galvanised
POST = "#5f6568"


# ---- helpers (copied into every cell file; they must stand alone) ----
def _path(m, pts, w=1.5, dz=.09, color=SOIL, mat="soil"):
    """Worn desire-line: a dirt ribbon draped on the terrain, a hair above grass.
    step=2 cuts on the terrain's own posts so the worn edge is fine, not jagged."""
    g = shapely.LineString(pts).buffer(w / 2, cap_style=2, join_style=2)
    m.drape(mat, g, dz, 2, color)


def _fence(m, pts, r, avoid=None):
    """Galvanised mesh site fence: one post per 2.5 m bay, panel + top rail.
    Panels stop 7 cm short of each post so no two surfaces sit closer than 2 cm.
    `avoid`: geometry (buildings buffer -0.3) where a shed stands instead."""
    seen = set()
    for p, q in zip(pts, pts[1:]):
        L = math.dist(p, q)
        if L < 1.2:
            continue
        n = max(1, round(L / 2.5))
        dx, dy = (q[0] - p[0]) / L, (q[1] - p[1]) / L
        ang = math.degrees(math.atan2(dy, dx))
        for i in range(n + 1):
            u = i * L / n
            x, y = p[0] + dx * u, p[1] + dy * u
            key = (round(x, 1), round(y, 1))
            if key in seen or (avoid is not None and avoid.contains(shapely.Point(x, y))):
                continue
            seen.add(key)
            m.box("metal_dark", (x, y, ground(x, y) + .95), (.07, .07, 1.9),
                  rot=ang, color=POST, bottom=False)
        for i in range(n):
            u0, u1 = i * L / n, (i + 1) * L / n
            cx, cy = p[0] + dx * (u0 + u1) / 2, p[1] + dy * (u0 + u1) / 2
            if avoid is not None and avoid.contains(shapely.Point(cx, cy)):
                continue
            z = ground(cx, cy)
            m.box("metal", (cx, cy, z + .92), (L / n - .14, .04, 1.76),
                  rot=ang, color=r.choice(FENCE), bottom=False)
            m.box("metal", (cx, cy, z + 1.86), (L / n - .14, .05, .07),
                  rot=ang, color=r.choice(FENCE), bottom=False)


def _in_carriageway(p, q, bands):
    """True if the segment p->q lies within a drivable road's carriageway:
    sample it and test against each road's full-width buffer plus a margin."""
    n = max(2, int(math.dist(p, q)))
    for band in bands:
        hit = sum(band.contains(shapely.Point(p[0] + (q[0] - p[0]) * k / n,
                                             p[1] + (q[1] - p[1]) * k / n))
                  for k in range(n + 1))
        if hit > n * .3:
            return True
    return False


def build(cell, m, lod):
    if lod:
        return                                      # far view: the ground modules carry it
    r = rng(cell, "streets")

    # worn dirt across the tower yard: parking/service road -> tower doors
    _path(m, [(4566, -1060), (4549, -1053), (4537, -1051)], w=1.7)
    _path(m, [(4566, -1042), (4556, -1022), (4552, -1005)], w=1.7)
    _path(m, [(4537, -1051), (4540, -1030), (4552, -1005)], w=1.7)
    # and out to the playground, right up to the sand pad
    _path(m, [(4567, -1046), (4580, -1045.5), (4594.0, -1044.2)], w=1.5)

    # sand pad under the mapped playground point (no area polygon in the data)
    pad = shapely.Point(4596.5, -1043.8).buffer(3.4, resolution=12)
    m.drape("sand", pad, .085, 4, SAND)

    # the construction site's map edge, fenced where it is not a road and not
    # the cell line (that side stays open towards the next cell); sheds built
    # against the line replace the fence there
    site = next(a for a in D.areas if a.get("id") == "w1255932350")
    poly = shapely.Polygon(site["ring"]).intersection(shapely.box(*D.cells[cell]["bounds"]))
    bands = [RO.line(rd).buffer(rd["width"] / 2 + .5, cap_style=2)
             for rd in RO.drivable()
             if not rd["tunnel"] and not rd["bridge"]
             and RO.line(rd).intersects(shapely.box(*D.cells[cell]["bounds"]).buffer(30))]
    for q in getattr(poly, "geoms", [poly]):
        if q.geom_type != "Polygon" or q.area < 1:
            continue
        y0 = q.bounds[1]
        avoid = shapely.union_all([b.poly() for b in D.buildings
                                   if b.poly().intersects(q)]).buffer(-.3)
        ring = [(round(x, 1), round(y, 1)) for x, y in q.exterior.coords][:-1]
        n = len(ring)
        open_i = next((i for i in range(n)
                       if ring[i][1] < y0 + .5 and ring[(i + 1) % n][1] < y0 + .5), None)
        seq = ring if open_i is None else [ring[(open_i + 1 + k) % n] for k in range(n + 1)]
        run = []
        for i in range(n):
            p, s = seq[i], seq[i + 1]
            on_line = p[1] < y0 + .5 and s[1] < y0 + .5
            if on_line or _in_carriageway(p, s, bands):
                if run:
                    _fence(m, run, r, avoid)
                    run = []
                continue
            if not run:
                run = [p]
            run.append(s)
        if run:
            _fence(m, run, r, avoid)


def place(cell):
    r = rng(cell, "props")
    g = ground
    pad_z = g(4596.5, -1043.8) + .085                  # stand on the sand pad
    # the mapped playground point gets its set; nothing is in a lane or a building here
    yield "furniture/swing", 4595.6, -1043.2, pad_z, 160, 1.0
    yield "furniture/slide", 4597.1, -1044.9, pad_z, 205, 1.0
    yield "furniture/spring_rider", 4595.0, -1045.5, pad_z, 95, 1.0
    yield "furniture/bench", 4593.9, -1041.7, pad_z, 35, 1.0
    yield "furniture/bin_steel", 4598.7, -1041.3, pad_z, r.uniform(0, 360), 1.0
    # yard benches: one by the 12-floor tower's east side, one at the 18-floor south door
    yield "furniture/bench_iron", 4547.5, -1051.0, g(4547.5, -1051.0) + .06, 90, 1.0
    yield "furniture/bin_steel", 4549.6, -1050.2, g(4549.6, -1050.2) + .06, r.uniform(0, 360), 1.0
    yield "furniture/bench_iron", 4551.0, -1001.6, g(4551.0, -1001.6) + .06, 0, 1.0