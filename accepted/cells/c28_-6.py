"""c28_-6 - бул. Симеоновско шосе east side: Sport Box, the big 2010s flat block,
two small construction sites in bare yards.

What this file adds on top of the archetypes:
  - benches on the boulevard pavement and by the footway to the east
  - a line of bollards separating the Sport Box parking from the pavement
  - a steel bin at the Sport Box entrance
  - construction hoarding around the two landuse=construction sites

Nothing here imports from other cell files.
"""
import math
import shapely
from shapely.geometry import Point, Polygon, LineString, box
from ks import D, ground, rng, roads

CELL = "c28_-6"

# ---- the two construction sites (landuse=construction) ------------------------------
SITES = [
    ("w1326338933", [[3957.9, -2639.3], [3949.7, -2655.6], [3978.7, -2670.2], [3987.0, -2653.9]]),
    ("w1460256758", [[3802.8, -2749.2], [3785.6, -2783.8], [3818.0, -2797.2], [3832.3, -2761.7]]),
]


def _hoard(m, ring, lod, seed, inset=2.0, panel=True):
    """Construction hoarding: metal posts every ~2.6 m with a top rail and, at lod 0,
    sheet panels between them. Points in a traffic lane or inside a building are
    skipped; the ring is clipped to the cell (with 2 m tolerance)."""
    poly = Polygon(ring).intersection(box(*D.cells[CELL]["bounds"]).buffer(2))
    if poly.is_empty:
        return
    inner = poly.buffer(-inset)
    if inner.is_empty:
        return
    near = box(*D.cells[CELL]["bounds"]).buffer(30)
    lane = shapely.union_all([roads.line(r).buffer(r["width"] / 2 + 0.9, cap_style=2)
                              for r in roads.drivable() if not r["tunnel"] and not r["bridge"] and roads.line(r).intersects(near)])
    hs = shapely.union_all([b.poly().buffer(0.5) for b in D.buildings if b.poly().intersects(near)])
    r = rng(seed, "hoard")
    step = 2.6 if lod == 0 else 8.0
    geoms = list(inner.geoms) if inner.geom_type == "MultiPolygon" else [inner]
    for gi, g in enumerate(geoms):
        ext = g.exterior
        n = max(4, int(ext.length / step))
        run = []          # consecutive kept points [(x, y, z)]
        last = None

        def flush():
            if len(run) < 2:
                run.clear()
                return
            m.tube("metal_dark", [(x, y, z + 1.85) for x, y, z in run], 0.028, sides=4)
            if panel and lod == 0:
                for i in range(len(run) - 1):
                    ax, ay, az = run[i]
                    bx, by, bz = run[i + 1]
                    dx, dy = bx - ax, by - ay
                    L = math.hypot(dx, dy)
                    if L < 0.3 or L > 4.5:
                        continue
                    nx, ny = -dy / L * 0.03, dx / L * 0.03
                    col = "#8f979c" if (i + gi) % 2 else "#a9aeb0"
                    for sgn in (1.0, -1.0):
                        ox, oy = nx * sgn, ny * sgn
                        m.quad("flat", (ax + ox, ay + oy, az + 0.12), (bx + ox, by + oy, bz + 0.12),
                               (bx + ox, by + oy, bz + 1.70), (ax + ox, ay + oy, az + 1.70), color=col)
            run.clear()

        for i in range(n):
            p = ext.interpolate(i / n, normalized=True)
            x, y = p.x, p.y
            if roads.in_lane(x, y, 1.0) or hs.contains(Point(x, y)):
                flush()
                last = None
                continue
            if last is not None and math.hypot(x - last[0], y - last[1]) > step * 2.2:
                flush()
            z = float(ground(x, y))
            m.tube("metal_dark", [(x, y, z - 0.05), (x, y, z + 1.95 + r.uniform(-0.03, 0.05))], 0.035, sides=6, color="#6f7276")
            run.append((x, y, z))
            last = (x, y)
        flush()


def _path(m, pts, w):
    """A worn dirt path: gravel draped 10 cm above the ground."""
    g = LineString(pts).buffer(w / 2).intersection(box(*D.cells[CELL]["bounds"]))
    if g.is_empty:
        return
    m.drape("gravel", g, dz=0.10, step=3.0, color="#9a9077")


def build(cell, m, lod):
    # worn shortcut across the lawn between the boulevard crossing and the
    # footway that leads to the 21 век flats
    _path(m, [(3899.0, -2733.0), (3904.0, -2732.7), (3909.0, -2732.5)], 1.2)
    for seed, ring in SITES:
        _hoard(m, ring, lod, seed)


def place(cell):
    r = rng(CELL, "place")
    zg = lambda x, y, dz: float(ground(x, y)) + dz
    # benches: one on the boulevard pavement facing the road, one by the footway
    # that crosses to the 21 век flats
    yield "furniture/bench", 3899.0, -2772.0, zg(3899, -2772, 0.13), 185 + r.uniform(-6, 6), 0.95 + 0.1 * r.random()
    yield "furniture/bench_iron", 3905.0, -2731.0, zg(3905, -2731, 0.06), 265 + r.uniform(-6, 6), 0.95 + 0.1 * r.random()
    # bollards: the Sport Box parking meets the pavement along here
    for i, (x, y) in enumerate([(3897.0, -2775.0), (3897.0, -2780.0), (3898.0, -2787.0)]):
        yield "furniture/bollard", x, y, zg(x, y, 0.06), 0.0, 1.0
    # steel bin at the Sport Box entrance
    yield "furniture/bin_steel", 3900.5, -2772.0, zg(3900.5, -2772, 0.06), r.uniform(0, 360), 1.0