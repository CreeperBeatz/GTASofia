"""Cell c16_25 (Banishora west): paving along the hospital's south and west
faces with benches, shrubs and a bike rack; a worn path and bench bin under the
tower block by the gate; safety surfacing under the mapped playground; a concrete
apron in front of the workshop doors; one clothes line in the court between the
two small houses.  Nothing tall near a carriageway, nothing inside a footprint."""
import math
import shapely
from shapely.geometry import LineString, box as sbox
from ks import D, ground, rng, surfaces

PAVE_Z = 0.13        # path surface above terrain, same as ground/paths
SAND_Z = 0.15        # safety surfacing: the playground sits in a mapped
                     # path_paved court at 0.13, so the sand sits 2 cm above
APRON_Z = 0.155      # garage apron: 2 cm clear of any paving below it

KEEP = ("building", "carriageway", "tram_bed", "water", "steps", "cycleway",
        "pavement", "path_paved", "path_unpaved", "parking", "pitch",
        "playground", "flowerbed")

# worn ribbons: polyline, width, tint
PATHS = [
    # hospital south face, west of the service drive that crosses at x~1485
    ([(1457, 3465), (1468, 3464), (1479, 3463)], 2.2, "#c8c4ba"),
    # hospital west face, garden side
    ([(1449, 3472), (1449, 3486), (1450, 3500)], 1.8, "#c9c5bb"),
    # tower block court: gate side -> south face, joining the old paving at (1567,3530)
    ([(1560, 3551), (1568, 3549), (1568, 3542), (1567, 3536)], 2.0, "#c7c3b9"),
]
# the garage row w439064726 opens straight onto road w23610680 and the shop
# w439064673 fills the east end of the hospital frontage: no verge there to pave

SANDS = [((1575, 3522, 1587, 3532), "#d8ccae")]        # playground point (1581,3527)

# apron in front of the workshop doors south of the hospital (w1245308424 side)
APRONS = [
    ((1549.5, 3454.5, 1556.5, 3458.5),),
]

CLOTHESLINES = [((1545.0, 3440.0), (1554.0, 3440.0))]  # court between w439064735 and w439064722

FABRIC = ("#c9c2b4", "#aeb6bd", "#c4b8a8", "#9aa7a0", "#b9a8a0", "#d3cec2")
PATCH_DARK = ("#b2aea4", "#a8a49a", "#9d998f")
PATCH_LIGHT = ("#d6d2c8", "#dedad0")


def _free(cell):
    """Cell ground where new paving may go: no existing surface, no building."""
    x0, y0, x1, y1 = D.cells[cell]["bounds"]
    g = sbox(x0, y0, x1, y1)
    sf = surfaces(cell)
    for k in KEEP:
        v = sf.get(k)
        if v is not None and not v.is_empty:
            g = g.difference(v)
    return g


def _ribbon(m, pts, w, tint, dz, step, r, patches, free, mat="paving_slab"):
    line = LineString(pts)
    g = line.buffer(w / 2, cap_style=1, join_style=1).intersection(free)
    if g.is_empty:
        return
    m.drape(mat, g, dz, step, tint)
    if not patches:
        return
    for _ in range(max(2, int(line.length / 14))):
        p = line.interpolate(r.random() * line.length)
        s = r.uniform(0.9, 2.2)
        a = r.uniform(0, math.pi)
        ca, sa = math.cos(a), math.sin(a)
        q = [(p.x + s * (dx * ca - dy * sa), p.y + s * (dx * sa + dy * ca))
             for dx, dy in ((-0.5, -0.4), (0.5, -0.5), (0.5, 0.45), (-0.45, 0.5))]
        poly = shapely.Polygon(q).intersection(g)
        if poly.is_empty or poly.area < 0.4:
            continue
        m.drape(mat, poly, dz + 0.02, 2, r.choice(PATCH_DARK + PATCH_LIGHT))


def _clothesline(m, p0, p1, r):
    (x0, y0), (x1, y1) = p0, p1
    L = math.hypot(x1 - x0, y1 - y0)
    if L < 1.5:
        return
    nx, ny = -(y1 - y0) / L, (x1 - x0) / L
    g0, g1 = ground(x0, y0), ground(x1, y1)
    for (x, y, gz) in ((x0, y0, g0), (x1, y1, g1)):
        m.tube("wood", [(x, y, gz - 0.05), (x, y, gz + 1.9)], 0.05, 6, "#8d7d64")
    pts, n = [], 6
    for i in range(n + 1):
        t = i / n
        x, y = x0 + (x1 - x0) * t, y0 + (y1 - y0) * t
        z = g0 + (g1 - g0) * t + 1.86 - 0.24 * math.sin(math.pi * t)
        pts.append((x, y, z))
    m.tube("metal_dark", pts, 0.012, 4, "#71695f")
    for t in sorted(r.uniform(0.28, 0.72) for _ in range(2)):
        i = min(n - 1, max(0, int(t * n)))
        a, b = pts[i], pts[i + 1]
        f = t * n - i
        top0 = tuple(a[k] + (b[k] - a[k]) * f for k in range(3))
        top1 = tuple(top0[k] + (b[k] - a[k]) * 0.55 for k in range(3))
        drop = r.uniform(0.9, 1.15)
        sway = r.uniform(-0.15, 0.15)
        bot0 = (top0[0] + nx * sway, top0[1] + ny * sway, top0[2] - drop)
        bot1 = (top1[0] + nx * sway, top1[1] + ny * sway, top1[2] - drop + r.uniform(-0.06, 0.06))
        col = r.choice(FABRIC)
        for off in (0.015, -0.015):
            ox, oy = nx * off, ny * off
            m.quad("fabric",
                   (top0[0] + ox, top0[1] + oy, top0[2]),
                   (top1[0] + ox, top1[1] + oy, top1[2]),
                   (bot1[0] + ox, bot1[1] + oy, bot1[2]),
                   (bot0[0] + ox, bot0[1] + oy, bot0[2]), col)


def build(cell, m, lod):
    if lod > 1:
        return
    r = rng(cell, "court")
    step = 4 if lod == 0 else 16
    fine = lod == 0
    free = _free(cell)
    for pts, w, tint in PATHS:
        _ribbon(m, pts, w, tint, PAVE_Z, step, r, fine, free)
    for (x0, y0, x1, y1), tint in SANDS:
        m.drape("sand", sbox(x0, y0, x1, y1), SAND_Z, step, tint)
    if not fine:
        return
    for ((x0, y0, x1, y1),) in APRONS:
        g = sbox(x0, y0, x1, y1)
        m.drape("concrete", g, APRON_Z, 8, "#a9a59d")
        for _ in range(2):                        # oil stains, patched pours
            cx = r.uniform(x0 + 0.4, x1 - 0.4)
            cy = r.uniform(y0 + 0.4, y1 - 0.4)
            s = r.uniform(0.3, 0.8)
            m.drape("concrete", sbox(cx - s, cy - s * 0.7, cx + s, cy + s * 0.7),
                    APRON_Z + 0.02, 2, r.choice(("#8f8b83", "#b6b2aa")))
    for p0, p1 in CLOTHESLINES:
        _clothesline(m, p0, p1, r)


def place(cell):
    r = rng(cell, "place")
    for n, x, y, dz, rot in (
        # hospital: benches and a bike rack by the south path, shrubs in the gaps
        ("furniture/bench", 1462.0, 3466.8, 0.0, 270),
        ("furniture/bench", 1476.0, 3465.8, 0.0, 265),
        ("furniture/bike_rack", 1470.0, 3466.0, 0.0, 90),
        ("furniture/bin_steel", 1480.0, 3463.5, 0.0, 0),
        ("trees/shrub", 1459.0, 3468.0, 0.0, 0),
        ("trees/shrub", 1465.0, 3468.0, 0.0, 40),
        ("trees/shrub", 1471.0, 3468.0, 0.0, 80),
        ("trees/shrub", 1476.5, 3468.5, 0.0, 60),
        ("trees/shrub", 1489.5, 3469.0, 0.0, 20),
        # tower court and playground
        ("furniture/bench_iron", 1566.5, 3549.0, 0.13, 275),
        ("furniture/bin_steel", 1571.5, 3549.5, 0.13, 0),
        ("furniture/bench", 1573.5, 3527.0, 0.0, 0),
    ):
        yield n, x, y, ground(x, y) + dz, rot + r.uniform(-6, 6), 0.95 + 0.1 * r.random()