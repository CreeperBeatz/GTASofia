"""c29_-6 - the north end of buf. Симеоновско шосе /kv. 21 век: the playground by the
new flats, the big "Оркид хилс" housing complex to the south and two large bare
construction sites filling the north-east.

What this file adds on top of the archetypes:
  - benches: two by the playground, two and a picnic table in the complex yard
  - waste containers (one galvanised, one green) at the edge of the big site
  - a steel bin on the pavement by the complex
  - construction hoarding around both landuse=construction sites (the playground
    equipment itself is placed automatically by props/furniture)

Nothing here imports from other cell files.
"""
import math
import shapely
from shapely.geometry import Point, Polygon, LineString, box
from ks import D, ground, rng, roads

CELL = "c29_-6"

# ---- the two construction sites (landuse=construction); they share one edge --------
SITES = [
    ("w1326338932", [[4076.6, -2644.4], [4054.6, -2683.6], [4114.8, -2712.2], [4124.9, -2691.4], [4136.7, -2670.4]]),
    ("w1472735896", [[4030.8, -2723.4], [4128.8, -2777.2], [4151.5, -2729.0], [4114.8, -2712.2], [4054.6, -2683.6]]),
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


def build(cell, m, lod):
    for seed, ring in SITES:
        _hoard(m, ring, lod, seed)


def place(cell):
    r = rng(CELL, "place")
    zg = lambda x, y, dz: float(ground(x, y)) + dz
    # benches by the playground: one on the yard south of it, one on the footway
    yield "furniture/bench", 4026.0, -2674.0, zg(4026, -2674, 0.06), 75 + r.uniform(-8, 8), 0.95 + 0.1 * r.random()
    yield "furniture/bench_iron", 4022.0, -2673.0, zg(4022, -2673, 0.13), 60 + r.uniform(-8, 8), 0.95 + 0.1 * r.random()
    # the complex yard to the south: picnic table, bench, bin
    yield "furniture/picnic_table", 4027.0, -2740.0, zg(4027, -2740, 0.06), 25 + r.uniform(-10, 10), 1.0
    yield "furniture/bench", 4025.0, -2741.0, zg(4025, -2741, 0.06), 120 + r.uniform(-8, 8), 0.95 + 0.1 * r.random()
    yield "furniture/bin_steel", 4034.0, -2736.0, zg(4034, -2736, 0.13), r.uniform(0, 360), 1.0
    # waste containers at the edge of the big construction site
    yield "furniture/container", 4045.0, -2770.0, zg(4045, -2770, 0.06), 40 + r.uniform(-10, 10), 1.0
    yield "furniture/container_green", 4056.0, -2774.0, zg(4056, -2774, 0.06), -15 + r.uniform(-10, 10), 1.0