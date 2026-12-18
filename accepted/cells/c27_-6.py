"""c27_-6 - Могилата / Чавдар Мутафов, west of бул. Симеоновско шосе.

Low brick blocks along Могилата, a village strip of one-storey houses with
gardens to the north-east, a big construction site to the south behind
Екатерина Ненчева. What this file adds on top of the archetypes:
  - three worn dirt footpaths across the yards and the village grass
    (gravel drape 10 cm above the ground, under the pavement level)
  - a clothesline in the village garden (four poles, two lines, cloth)
  - construction hoarding along the fenced site to the south

Nothing here imports from other cell files.
"""
import math
import shapely
from shapely.geometry import Point, Polygon, LineString, box
from ks import D, ground, rng, roads

CELL = "c27_-6"

# ---- worn footpaths: [points], width ------------------------------------------------
PATHS = [
    # from the bus stops on Чавдар Мутафов, down the strip between the road and
    # the brick blocks, out onto the grass south of them
    ([(3660.0, -2700.0), (3659.2, -2712.0), (3659.2, -2738.0), (3660.5, -2748.0), (3662.0, -2756.0)], 1.0),
    # west across the yard towards the Могилата shops
    ([(3652.0, -2668.0), (3646.0, -2664.0), (3640.0, -2662.0)], 1.2),
    # through the village garden between the houses
    ([(3697.0, -2646.0), (3701.0, -2649.0), (3706.0, -2647.0), (3710.0, -2652.0), (3714.0, -2650.0)], 1.0),
]

# ---- the construction site to the south (landuse=construction, w1460256554) --------
SITE = [[3707.9, -2768.5], [3696.2, -2811.1], [3795.0, -2835.6], [3806.0, -2803.8]]

# ---- clothesline in the village garden ---------------------------------------------
LINE_POLES = [(3703.0, -2650.0), (3708.0, -2651.0), (3708.0, -2654.0), (3703.0, -2653.0)]
CLOTH = [(0.22, "#b7c0c6"), (0.50, "#c8bfae"), (0.78, "#a9b2ba")]   # t along span A-B, colour
CLOTH2 = [(0.60, "#bfc7cd")]                                        # t along span D-C


def _path(m, pts, w):
    """A worn dirt path: gravel draped 10 cm above the ground (2 cm rule: grass is
    at 6 cm, pavement at 13 cm - the path hides under the pavement where it meets it)."""
    g = LineString(pts).buffer(w / 2).intersection(box(*D.cells[CELL]["bounds"]))
    if g.is_empty:
        return
    m.drape("gravel", g, dz=0.10, step=3.0, color="#9a9077")


def _clothesline(m):
    r = rng(CELL, "clothesline")
    p = [(x, y, float(ground(x, y))) for x, y in LINE_POLES]
    for x, y, z in p:
        m.tube("wood", [(x, y, z - 0.05), (x, y, z + 2.25 + r.uniform(-0.04, 0.04))], 0.05, sides=6, color="#7d6a52")
    za, zb = p[0], p[1]          # span A-B
    zc, zd = p[3], p[2]          # span D-C
    m.tube("metal_dark", [(za[0], za[1], za[2] + 2.2), (zb[0], zb[1], zb[2] + 2.2)], 0.012, sides=4)
    m.tube("metal_dark", [(zd[0], zd[1], zd[2] + 2.2), (zc[0], zc[1], zc[2] + 2.2)], 0.012, sides=4)

    def cloth(a, b, t, col):
        dx, dy = b[0] - a[0], b[1] - a[1]
        L = math.hypot(dx, dy)
        ux, uy = dx / L, dy / L
        nx, ny = -uy, ux
        za = a[2] + 2.18
        zb = b[2] + 2.18
        s0, s1 = t * L - 0.25, t * L + 0.25
        for sgn in (0.015, -0.015):                       # two sheets, 3 cm apart
            ax, ay = a[0] + ux * s0 + nx * sgn, a[1] + uy * s0 + ny * sgn
            bx, by = a[0] + ux * s1 + nx * sgn, a[1] + uy * s1 + ny * sgn
            z0 = za + (zb - za) * s0 / L
            z1 = za + (zb - za) * s1 / L
            m.quad("fabric", (ax, ay, z0 - 0.02), (bx, by, z1 - 0.02), (bx, by, z1 - 0.85), (ax, ay, z0 - 0.85), color=col)

    for t, col in CLOTH:
        cloth(za, zb, t, col)
    for t, col in CLOTH2:
        cloth(zd, zc, t, col)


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
    for pts, w in PATHS:
        _path(m, pts, w)
    _clothesline(m)
    _hoard(m, SITE, lod, "w1460256554")


def place(cell):
    r = rng(CELL, "place")
    z = lambda x, y, dz=0.06: float(ground(x, y)) + dz
    # benches: one at the footpath by the bus stops, one on the Могилата yard,
    # one on the grass where the path leaves the brick blocks
    yield "furniture/bench", 3660.0, -2700.0, z(3660, -2700), 200 + r.uniform(-6, 6), 0.95 + 0.1 * r.random()
    yield "furniture/bench_iron", 3652.0, -2668.0, z(3652, -2668), 205 + r.uniform(-6, 6), 0.95 + 0.1 * r.random()
    yield "furniture/bench", 3657.0, -2745.0, z(3657, -2745), 320 + r.uniform(-6, 6), 0.95 + 0.1 * r.random()