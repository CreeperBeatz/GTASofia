"""Cell c15_32 - Triagalnika-Nadezhda, former village inside the ring road.

Mostly 1920s-1960s one-storey lime-washed houses along Чепеларе / Дечко Узунов /
Панега, a few brick co-op blocks, the private German school "Веда" at Иван
Мърквичка with its lawn and old trees, garage sheds and deep gardens.

The house module already gives the village its look. What this cell adds is
the ground people actually walk on: a worn footpath from every front door to
the pavement or kerb (bent so it weaves around old trees), the school's wide
paved entry path across its lawn, and a handful of street props - benches
under the school's trees, bins by the shop and the school, waste containers
by the garage sheds.
"""

import math

from shapely.geometry import Point, LineString

from ks import D, ground, rng, surfaces
import ks.mesh as M

MARCH_STEP = 0.4          # resolution of the door-to-street march, m
MARCH_MAX = 34.0          # no front path longer than this, m
MIN_RUN = 0.9             # shorter than this and there is nothing to pave
BLOCKS = ("building", "cut", "water", "tram_bed")     # a march dies here
PAVE_END = ("pavement",)                    # path lands on the pavement
ROAD_END = ("carriageway",)                 # path lands at the kerb
PATH_W = (0.85, 1.15)     # worn front path width range, m
PATH_DZ = 0.11            # worn surface above the terrain: over the grass (+.06) and
                          # 2 cm under the pavement (+.13), so the landing hides the seam
TINTS = {                 # darkening tints so nothing glows (vertex colour can only darken)
    "paving_slab": ("#d8d6d0", "#cccac4", "#c2c0ba"),
    "concrete": ("#d6d4cc", "#cccbc3"),
    "gravel": ("#dcdad4", "#d2d0ca"),
    "soil": ("#a8c0d4", "#9cb4c8", "#90a8bc"),      # cool greys kill the russet soil
}


def _cls(sf, x, y):
    """Surface class at a point, or None."""
    pt = Point(x, y)
    for k, g in sf.items():
        if g is not None and g.contains(pt):
            return k
    return None


def _door(b, arch):
    """(point, outward unit normal) of the front door as the archetype draws it,
    or None when the archetype puts no door on the street wall.

    house: middle bay of the main edge (n >= 3 bays), as arch/house.py does.
    retail / public: middle of the main edge wall.
    brick / modern: doors only come from mapped entrances, which this cell has none of.
    """
    if arch in ("brick", "modern", "utility"):
        return None
    e = b.main_edge() or {}
    i = e.get("i")
    if i is None:
        return None
    ring = b.ring
    p, q = ring[i], ring[(i + 1) % len(ring)]
    L = math.dist(p, q)
    if L < 1.2:
        return None
    if arch == "house":
        n = max(1, round(L / (3.4 + .8 * min(1, max(0, (b.area - 160) / 120)))))
        if n < 3:
            return None                          # no door bay on this wall
        du = (n // 2 + .5) * L / n
    else:
        du = L / 2
    dx = (q[0] - p[0]) / L
    dy = (q[1] - p[1]) / L
    return (p[0] + dx * du, p[1] + dy * du), (dy, -dx)      # CCW ring: outward normal


def _trees_near(cell, a, c, rad=1.2):
    """Tree trunks close to the straight line a->c; the path must weave around them."""
    ln = LineString([a, c])
    out = []
    for p in D.points.get("tree", []):
        if p.get("cell") != cell:
            continue
        t = Point(p["x"], p["y"])
        if ln.distance(t) < rad:
            out.append(t)
    return out


def _strip(m, r, a, c, w0, w1, dz, mat, trees, spacing):
    """One worn path: quadratic bend a -> (control) -> c, width w0 tapering to w1,
    edges jittered, draped on the terrain at dz above it. Bends away from any trunk
    standing on the line."""
    dx, dy = c[0] - a[0], c[1] - a[1]
    run = math.hypot(dx, dy)
    if run < MIN_RUN:
        return
    ux, uy = dx / run, dy / run
    nx, ny = -uy, ux                             # left of walking direction
    bend = r.uniform(-0.9, 0.9) * min(1.0, run / 9.0)
    for t in trees:                              # curve apex sits at bend/2 off the chord
        side = (t.x - a[0]) * nx + (t.y - a[1]) * ny
        if abs(side) > 0.95:
            continue                             # far enough to the side, no weave needed
        need = 2 * (abs(side) + 0.85)
        if bend * side > 0 or abs(bend) < need:
            bend = -need if side >= 0 else need
    bend = max(-2.4, min(2.4, bend))             # no hairpins on short front paths
    cx, cy = (a[0] + c[0]) / 2 + nx * bend, (a[1] + c[1]) / 2 + ny * bend
    n = max(2, min(14, round(run / spacing)))
    left, right = [], []
    for k in range(n + 1):
        t = k / n
        x = (1 - t) * (1 - t) * a[0] + 2 * (1 - t) * t * cx + t * t * c[0]
        y = (1 - t) * (1 - t) * a[1] + 2 * (1 - t) * t * cy + t * t * c[1]
        tx = 2 * (1 - t) * (cx - a[0]) + 2 * t * (c[0] - cx)
        ty = 2 * (1 - t) * (cy - a[1]) + 2 * t * (c[1] - cy)
        l = math.hypot(tx, ty) or 1.0
        w = (w0 + (w1 - w0) * t) * .5 * (1 + r.uniform(-0.12, 0.12))
        left.append((x - ty / l * w, y + tx / l * w))
        right.append((x + ty / l * w, y - tx / l * w))
    ring = [(x, y) for x, y in left] + [(x, y) for x, y in reversed(right)]
    tint = r.choice(TINTS[mat]) if mat in TINTS else None
    m.polygon(mat, ring, lambda xs, ys: ground(xs, ys) + dz, color=tint)


def _march(sf, a, u, max_run):
    """Walk from the door along u until pavement, carriageway or a wall.
    Returns (point, end class) or None."""
    for k in range(1, int(max_run / MARCH_STEP) + 1):
        x, y = a[0] + u[0] * k * MARCH_STEP, a[1] + u[1] * k * MARCH_STEP
        c = _cls(sf, x, y)
        if c in BLOCKS:
            return None
        if c in PAVE_END or c in ROAD_END:
            return (x, y), c
    return None


def build(cell, m, lod):
    import ks.build as B
    sf = surfaces(cell)
    spacing = (1.0, 2.6, 5.0)[min(lod, 2)]
    paths = M.Mesh()
    for b in D.in_cell("buildings", cell):
        arch = B.arch_of(b)
        if arch == "public":
            continue                             # the school gets its own wide path below
        got = _door(b, arch)
        if not got:
            continue
        (ax, ay), (ux, uy) = got
        hit = _march(sf, (ax, ay), (ux, uy), MARCH_MAX)
        if not hit:
            continue
        (hx, hy), kind = hit
        if math.hypot(hx - ax, hy - ay) < MIN_RUN:
            continue
        r = rng(b.id, "path")
        trees = _trees_near(cell, (ax, ay), (hx, hy))
        w = r.uniform(*PATH_W)
        mat = r.choice(["paving_slab", "paving_slab", "concrete", "gravel", "soil"])
        _strip(paths, r, (ax, ay), (hx, hy), w, w, PATH_DZ, mat, trees, spacing)

    # ---- the school "Веда": one wide paved entry path from its door across the
    # lawn to Иван Мърквичка (no pavement on that side, so it lands at the kerb)
    for b in D.in_cell("buildings", cell):
        if B.arch_of(b) != "public":
            continue
        got = _door(b, "public")
        if not got:
            continue
        (ax, ay), (ux, uy) = got
        hit = _march(sf, (ax, ay), (ux, uy), 24.0)
        if not hit:
            continue
        (hx, hy), kind = hit
        r = rng(b.id, "schoolpath")
        trees = _trees_near(cell, (ax, ay), (hx, hy), rad=1.5)
        _strip(paths, r, (ax, ay), (hx, hy), 2.6, 1.3, PATH_DZ, "paving_slab", trees, spacing)
    if paths.b:
        m.add(paths)


def place(cell):
    """Street furniture for a cell that has no mapped benches, bins or containers."""
    out = []
    # benches under the old trees of the school yard, backs to the trunks
    for x, y, rot in ((1381.5, 4854.5, 95), (1389.5, 4850.0, 250), (1366.0, 4853.5, 150)):
        out.append(("furniture/bench_iron", x, y, ground(x, y) + 0.06, rot, 1.0))
    # litter bins: at the shop corner, and where the school lane meets the path
    out.append(("furniture/bin_steel", 1227.0, 4883.5, ground(1227.0, 4883.5) + 0.13, 205, 1.0))
    out.append(("furniture/bin_steel", 1351.0, 4870.5, ground(1351.0, 4870.5) + 0.13, 130, 1.0))
    # waste containers beside the garage sheds south of the school
    out.append(("furniture/container", 1346.5, 4851.0, ground(1346.5, 4851.0) + 0.06, 90, 1.0))
    out.append(("furniture/container_green", 1352.0, 4842.5, ground(1352.0, 4842.5) + 0.06, 5, 1.0))
    # two bollards keeping cars off the school lawn at the path head
    for x, y in ((1373.7, 4929.2), (1370.7, 4928.2)):
        out.append(("furniture/bollard", x, y, ground(x, y) + 0.06, 0, 1.0))
    return out