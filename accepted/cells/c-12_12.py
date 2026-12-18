"""Cell c-12_12 (Горна баня, бул. Президент Линкълн side): the service yard behind the
boulevard.  A worn gravel lane through the old house cluster and to the retail block,
concrete aprons in front of the two warehouses, clothes lines between the houses,
bins where the loaders empty them."""
import math
import shapely
from shapely.geometry import LineString
from ks import ground, rng

GRAVEL_Z = 0.10      # dirt / gravel lane above the 0.06 grass
APRON_Z = 0.13       # concrete apron in front of the warehouse doors

# worn gravel lanes: polyline, width, tint.  The service road (-4124,928)-(-4170,989)
# splits the yard, so the lane stops at its west edge and restarts east of it.
PATHS = [
    # house cluster along the old lane, west of the service road
    ([(-4196, 956), (-4180, 958), (-4166, 960), (-4154, 958)], 2.6, "#c3b9a3"),
    # east of the road: main track to the retail block
    ([(-4100, 950), (-4086, 958), (-4076, 966)], 2.2, "#c8bea8"),
    # branch round the shed to the warehouse yard
    ([(-4100, 950), (-4104, 954), (-4112, 954), (-4120, 952), (-4127, 937)], 2.2, "#bfb59f"),
]

# concrete aprons in front of the warehouse doors: (mid, outward normal, half length)
APRONS = [
    ((-4136.5, 962.5), (-0.79, -0.62), 5),   # m1587320970, southwest face to the yard
    ((-4132.5, 919), (0.58, -0.81), 5),      # w167324128, southeast face
]

CLOTHESLINES = [
    ((-4112, 948), (-4106, 952)),   # between the two small houses
    ((-4166, 964), (-4160, 967)),   # house w167324496 yard
]

FABRIC = ("#c9c2b4", "#aeb6bd", "#c4b8a8", "#9aa7a0", "#b9a8a0", "#d3cec2")
DIRT_DARK = ("#b0a48e", "#a89c86")
DIRT_LIGHT = ("#cfc4ac", "#d8ceb8")


# ---------------------------------------------------------------- pieces
def _ribbon(m, pts, w, tint, dz, step, r, patches):
    line = LineString(pts)
    g = line.buffer(w / 2, cap_style=1, join_style=1)
    m.drape("gravel", g, dz, step, tint)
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
        m.drape("gravel", poly, dz + 0.02, 2, r.choice(DIRT_DARK + DIRT_LIGHT))


def _apron(m, mid, n, h):
    t = (-n[1], n[0])
    x, y = mid
    ring = [(x + t[0] * s + n[0] * o, y + t[1] * s + n[1] * o)
            for s, o in ((-h, -1.6), (h, -1.6), (h, 1.8), (-h, 1.8))]
    m.drape("concrete", shapely.Polygon(ring), APRON_Z, 4, "#a9a59d")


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
        pts.append((x, y, g0 + (g1 - g0) * t + 1.86 - 0.24 * math.sin(math.pi * t)))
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


# ---------------------------------------------------------------- build
def build(cell, m, lod):
    if lod > 1:
        return
    r = rng(cell, "yard")
    step = 4 if lod == 0 else 16
    for pts, w, tint in PATHS:
        _ribbon(m, pts, w, tint, GRAVEL_Z, step, r, lod == 0)
    if lod == 0:
        for mid, n, h in APRONS:
            _apron(m, mid, n, h)
        for p0, p1 in CLOTHESLINES:
            _clothesline(m, p0, p1, r)


# ---------------------------------------------------------------- place
def place(cell):
    r = rng(cell, "place")
    for x, y in ((-4050, 972), (-4142, 958), (-4098, 946)):   # bins: retail, warehouse, houses
        yield "furniture/bin_steel", x, y, ground(x, y) + 0.06, r.uniform(0, 360), 1.0
    for x, y, rot in ((-4116, 952, 200), (-4072, 966, 160)):  # benches at the lane and retail
        yield "furniture/bench_iron", x, y, ground(x, y) + 0.06, rot, 1.0