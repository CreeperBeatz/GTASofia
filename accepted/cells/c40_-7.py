"""Streets and courtyards of c40_-7 (ЖК Дървеница bl. 36/38/48, the little shop row and
the warehouse behind it, and the last old houses on Plovdivsko pole): the worn dirt paths
from every stairwell door to the nearest pavement, gravel aprons round the warehouse and
the service shop, a concrete forecourt for the shop row, and hedge-and-clothesline yards
for the village houses."""
import math
import shapely
from shapely.geometry import Point, LineString, Polygon, box
from shapely.ops import unary_union
from ks import D, ground, rng, surfaces, cell_box
from ks import roads as R

# ---- levels above the terrain ------------------------------------------------
DIRT_Z = 0.075         # worn earth path over grass/yard (grass itself sits at .06)
GRAVEL_Z = 0.085
SLAB_Z = 0.13          # same as the mapped paving
DIRT = ("#a99a80", "#a09177", "#b0a189")
SLAB = ("#d8d4cc", "#c8c4bc", "#bcb8b0")
GRAVEL = ("#c2bbaa", "#b8b1a0", "#cbc4b4")
HEDGE = ("#5f7247", "#57693f")
WOOD_C = "#6b4a33"

BX = cell_box("c40_-7")
CELL = box(*BX.bounds)
_S = surfaces("c40_-7")
# everything already built on the ground: never drape over the same plane again
TAKEN = unary_union([_S[k] for k in ("pavement", "path_paved", "path_unpaved", "steps", "carriageway") if k in _S])
_B = {b.id: Polygon(b.ring) for b in D.in_cell("buildings", "c40_-7")}
BLD = unary_union(list(_B.values()))
FREE = TAKEN.union(BLD)

WAREHOUSE = _B.get("w439789375")     # the big garage/warehouse box
SERVICE = _B.get("w362862635")       # little service shop by bl. 36
SHOPS = _B.get("w439789369")         # the retail row with the five shop doors
HOUSES = ("w389291913", "w389291915", "w389291919")


def _inb(x, y, k=0.6):
    return BX.bounds[0] + k < x < BX.bounds[2] - k and BX.bounds[1] + k < y < BX.bounds[3] - k


def _cut(g):
    """Clip to the cell and off everything that already exists."""
    if g is None or g.is_empty:
        return None
    g = g.intersection(CELL).difference(FREE)
    return None if g.is_empty else g


def _path(m, pts, w, mat, dz, tints, r, lod):
    """A worn path: a slightly crooked line, buffered, draped in tinted patches."""
    line = LineString(pts)
    if line.length < 2:
        return
    a, b = pts[0], pts[-1]
    mx, my = (a[0] + b[0]) / 2, (a[1] + b[1]) / 2
    dx, dy = b[0] - a[0], b[1] - a[1]
    L = math.hypot(dx, dy) or 1
    off = r.uniform(-0.12, 0.12) * L
    mid = (mx - dy / L * off, my + dx / L * off)
    line = LineString([a, mid, b] if len(pts) == 2 else pts)
    g = _cut(line.buffer(w / 2, cap_style=2, join_style=1))
    if g is None:
        return
    if lod == 0 and g.area > 30:                       # worn unevenly: a couple of darker patches
        m.drape(mat, g, dz, 4.0, r.choice(tints))
        for _ in range(2):
            p = g.representative_point()
            q = g.intersection(Point(p.x + r.uniform(-6, 6), p.y + r.uniform(-6, 6)).buffer(r.uniform(1.5, 3.0)))
            if q is not None and not q.is_empty and q.area > 3:
                m.drape(mat, q, dz + 0.012, 3.0, r.choice(tints))
    else:
        m.drape(mat, g, dz, 6.0 if lod else 3.0, r.choice(tints))


def _apron(m, poly, buf, mat, dz, tints, r, lod):
    """A worked apron hugging a small building: ring around it, on free ground only."""
    g = _cut(poly.buffer(buf, join_style=2).difference(poly))
    if g is None:
        return
    if lod == 0 and g.area > 25:
        m.drape(mat, g, dz, 4.0, r.choice(tints))
        p = g.representative_point()
        q = g.intersection(Point(p.x + r.uniform(-4, 4), p.y + r.uniform(-4, 4)).buffer(r.uniform(1.2, 2.4)))
        if q is not None and not q.is_empty and q.area > 3:
            m.drape(mat, q, dz + 0.012, 3.0, r.choice(tints))
    else:
        m.drape(mat, g, dz, 5.0, r.choice(tints))


def _yard(m, poly, r, lod):
    """Old house yard: a corner of low hedge towards the path and a clothesline."""
    c = poly.centroid
    b = poly.bounds
    if lod >= 2:
        return

    def clear(x0, y0, x1, y1):
        """A hedge run must not touch any building (the lots here nearly touch)."""
        ln = LineString([(x0, y0), (x1, y1)]).buffer(0.35)
        return not any(q.intersects(ln) for q in _B.values())

    # hedge: two low runs forming an L on the south-east corner (towards the lane)
    hx, hy = b[2] + 1.5, b[1] - 1.5
    for (x0, y0, x1, y1) in ((b[0] + 1.0, hy, hx, hy), (hx, b[1] + 1.0, hx, hy)):
        L = math.hypot(x1 - x0, y1 - y0)
        if L < 1.5 or not clear(x0, y0, x1, y1):
            continue
        zg = min(float(ground(x0, y0)), float(ground(x1, y1)))
        m.box("hedge", ((x0 + x1) / 2, (y0 + y1) / 2, zg + 0.38),
              (L, 0.45, 1.0), rot=math.degrees(math.atan2(y1 - y0, x1 - x0)), color=r.choice(HEDGE))
    # clothesline: two posts and a sagging line with a couple of cloths
    if lod == 0:
        px, py = b[0] - 1.6, b[3] + 1.8
        qx, qy = px + 5.5, py - 1.2
        zp, zq = float(ground(px, py)), float(ground(qx, qy))
        for (x, y, z) in ((px, py, zp), (qx, qy, zq)):
            m.box("wood", (x, y, z + 0.85), (.08, .08, 1.9), color=WOOD_C)
        m.tube("metal_dark", [(px, py, zp + 1.72), (qx, qy, zq + 1.72)], .012, 4, "#8a857c")
        for t, col in ((0.3, "#c9c2b4"), (0.62, "#aebdc4")):
            x = px + (qx - px) * t
            y = py + (qy - py) * t
            z = zp + (zq - zp) * t + 1.72
            m.box("fabric", (x, y, z - 0.36), (.5, .03, .66), rot=112, color=col)


def build(cell, m, lod):
    if lod >= 2:
        return
    r = rng(cell, "court")

    # ---- worn paths: stairwell doors to the mapped pavements ------------------
    links = [
        # bl. 48 (the long plate), four doors on this side of the cell
        ((6221.5, -2987.7), (6206.8, -2998.8), .95),
        ((6223.7, -2965.6), (6244.1, -2967.8), .95),
        ((6228.8, -2941.6), (6245.7, -2953.3), .95),
        ((6206.4, -2939.3), (6208.8, -2915.9), .95),
        # bl. 38
        ((6261.1, -2894.4), (6259.0, -2911.9), .95),
        ((6259.7, -2875.7), (6235.8, -2877.4), .95),
        ((6259.5, -2850.6), (6259.5, -2831.9), .95),
        # bl. 36 (its north doors belong to the cell above; only the stub here)
        ((6282.8, -2819.1), (6274.6, -2819.0), .95),
        ((6281.0, -2799.0), (6269.7, -2813.5), .9),
        # the last houses on Plovdivsko pole and their lane
        ((6301.8, -2933.6), (6286.6, -2915.3), .8),
        ((6296.6, -2940.0), (6278.4, -2928.6), .8),
        ((6325.6, -2874.0), (6306.9, -2863.7), .8),
        ((6299.6, -2936.2), (6302.2, -2931.4), .7),
    ]
    for spec in links:
        pts, w = spec[:-1], spec[-1]
        _path(m, list(pts), w, "gravel", DIRT_Z, DIRT, r, lod)

    # ---- worked aprons round the warehouse, the service shop, the shop row ----
    if WAREHOUSE is not None:
        _apron(m, WAREHOUSE, 3.5, "gravel", GRAVEL_Z, GRAVEL, r, lod)
    if SERVICE is not None:
        _apron(m, SERVICE, 3.5, "gravel", GRAVEL_Z, GRAVEL, r, lod)
    if SHOPS is not None and lod == 0:
        _apron(m, SHOPS, 4.0, "paving_slab", SLAB_Z, SLAB, r, lod)

    # ---- village-house yards ---------------------------------------------------
    for hid in HOUSES:
        p = _B.get(hid)
        if p is not None:
            _yard(m, p, r, lod)


def place(cell):
    out = []
    r = rng(cell, "place")
    blds = list(_B.values())

    def ok(x, y, margin=0.4):
        if not _inb(x, y, 1.0) or R.in_lane(x, y, 0.5):
            return False
        p = Point(x, y)
        return not any(b.buffer(margin).covers(p) for b in blds)

    def zof(x, y):
        s = _S.get("pavement")
        t = _S.get("path_paved")
        on = (s is not None and s.distance(Point(x, y)) < .01) or (t is not None and t.distance(Point(x, y)) < .01)
        return float(ground(x, y)) + (0.13 if on else 0.0)

    # benches: by the bl. 38 and bl. 48 doors, on the paths they stand on
    for x, y, rot in ((6257.6, -2896.6, 255), (6243.6, -2965.6, 95), (6272.8, -2817.2, 185),
                      (6236.6, -2879.0, 170)):
        if ok(x, y):
            out.append(("furniture/bench_iron", x, y, zof(x, y), rot + r.uniform(-5, 5), 1.0))
    # bins by the shop court and the busiest bl. 48 door
    for x, y in ((6222.6, -2895.6), (6226.2, -2964.2), (6257.0, -2833.0)):
        if ok(x, y, .3):
            out.append(("furniture/bin_steel", x, y, zof(x, y), r.uniform(0, 360), 1.0))
    return out