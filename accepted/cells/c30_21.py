"""c30_21: the strip north-west of bul. Ген. Данаил Николаев -- a hospital pavilion (Бяло море 8),
a 3-floor office, a 90 m row of building-supply shops (Астеф, Евростил, Танкушев) with their backs
to a huge concrete yard, and a small shed. What is missing here is any sign that people walk:
worn paths from the shop doors and the hospital door out into the yard, a bench or two, bins,
and a low kerb-side path along the shop row.
"""
import math
import numpy as np
from shapely.geometry import LineString, Point, Polygon
from shapely.ops import unary_union
from ks import D, ground, rng, surfaces, cell_box, roads as R

PATH_W = 0.62
PATH_DZ = 0.09


def _cut(cell):
    _BOX[0] = cell_box(cell)
    boxx = cell_box(cell).buffer(40)
    parts = []
    for b in D.buildings:
        if not boxx.intersects(Point(b["centre"]).buffer(1)): continue
        parts.append(Polygon(b["ring"], b.get("holes") or []))
    sf = surfaces(cell)
    for k in ("carriageway", "tram_bed", "water", "cut"):
        g = sf.get(k)
        if g is not None and not g.is_empty: parts.append(g)
    return unary_union(parts)


_BOX = [None]            # cell box, set by _cut: paths are clipped to it (the checker forbids geometry outside the cell)


def _path(m, pts, cut, width=PATH_W, mat="soil"):
    g = LineString(pts).buffer(width, quad_segs=2).difference(cut).intersection(_BOX[0])
    for q in (g.geoms if hasattr(g, "geoms") else [g]):
        if q.is_empty or q.area < 1.0: continue
        m.drape(mat, q, dz=PATH_DZ, step=2.0)


def _shop_row(cell):
    """The long retail row: its long front edge points, spaced along the shops."""
    for b in D.in_cell("buildings", cell):
        if b["id"] != "w166927377": continue
        e = max(b["edges"], key=lambda e: e["len"])
        p, q = b["ring"][e["i"]], b["ring"][(e["i"] + 1) % len(b["ring"])]
        L = math.dist(p, q)
        n = max(1, round(L / 12))
        dx, dy = (q[0] - p[0]) / L, (q[1] - p[1]) / L
        nx, ny = e["normal"]
        out = []
        for i in range(n):
            t = (i + 0.5) / n
            x, y = p[0] + dx * L * t, p[1] + dy * L * t
            # the front faces the road (normal points away from the building centre)
            cx, cy = b["centre"]
            s = 1 if (x + nx * 2 - cx) ** 2 + (y + ny * 2 - cy) ** 2 > (x - cx) ** 2 + (y - cy) ** 2 else -1
            out.append((x + nx * s * 1.5, y + ny * s * 1.5, x + nx * s * 9, y + ny * s * 9))
        return out
    return []


def build(cell, m, lod):
    if lod != 0: return
    cut = _cut(cell)
    # worn stubs from the shop doors out into the yard, joining a path along the row
    row = _shop_row(cell)
    if row:
        along = [(a[0], a[1]) for a in row]
        _path(m, along, cut, width=0.62)
        for x0, y0, x1, y1 in row:
            _path(m, [(x0, y0), (x1, y1)], cut, width=0.5)
    # hospital pavilion: path from its door (east end) towards the service road and the yard
    _path(m, [(4262, 2600), (4270, 2596), (4280, 2594), (4292, 2596)], cut, width=0.62)
    _path(m, [(4262, 2600), (4266, 2588), (4272, 2578)], cut, width=0.55)
    # office door to the yard
    _path(m, [(4364, 2622), (4364, 2612), (4366, 2600)], cut, width=0.55)


def place(cell):
    sf = surfaces(cell)
    def free(x, y):
        p = Point(x, y)
        if R.in_lane(x, y, 0.4): return False
        for k in ("building", "carriageway", "tram_bed", "water", "cut"):
            g = sf.get(k)
            if g is not None and g.contains(p): return False
        return True
    # benches where the shop row meets the yard and by the hospital
    for x, y, rot in [(4300, 2646, 300), (4330, 2660, 300), (4288, 2596, 180)]:
        if free(x, y): yield "furniture/bench_iron", x, y, ground(x, y) + 0.06, rot, 1.0
    # bins along the shop row, a container pair at its east end
    for x, y in [(4276, 2645), (4298, 2652), (4320, 2663), (4342, 2672)]:
        if free(x, y): yield "furniture/bin_steel", x, y, ground(x, y) + 0.06, rng(x, y).uniform(0, 360), 1.0
    if free(4352, 2676):
        yield "furniture/container", 4352, 2676, ground(4352, 2676) + 0.06, -30, 1.0
        yield "furniture/bin_steel", 4353.5, 2677.2, ground(4353.5, 2677.2) + 0.06, 0, 1.0
    # waste container by the hospital door
    if free(4267, 2602):
        yield "furniture/container", 4267, 2602, ground(4267, 2602) + 0.06, 150, 1.0