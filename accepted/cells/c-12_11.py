"""Cell c-12_11 (Горна баня, village edge by Николай Хрелков / Бойчо Бойчев): the old
houses with their shed rows.  Worn dirt lanes in front of the garage-shed row and
through the house cluster, aprons at the shed doors, clothes lines in the yards,
a bench and bins where the lane ends."""
import math
import shapely
from shapely.geometry import LineString
from ks import ground, rng

GRAVEL_Z = 0.10      # dirt lane above the 0.06 grass
APRON_Z = 0.13       # concrete / hard apron at a door

# worn dirt lanes: polyline, width, tint
PATHS = [
    # along the shed row, on its open south-west side
    ([(-4130, 606), (-4142, 601), (-4155, 602), (-4170, 614), (-4182, 628), (-4194, 641)], 2.6, "#c3b9a3"),
    # through the house cluster on the Бойчо Бойчев side
    ([(-4050, 676), (-4044, 668), (-4040, 660), (-4034, 654), (-4026, 650)], 2.2, "#c8bea8"),
]

# hard aprons at the shed doors, toward the lane: (mid, outward normal, half length)
APRONS = [
    ((-4145.5, 609.5), (-0.59, -0.81), 5),   # w399121034
    ((-4173.5, 627), (-0.66, -0.75), 5),     # w399121067
    ((-4054, 680.5), (0.0, -1.0), 6),        # w381366749, south face
]

CLOTHESLINES = [
    ((-4157, 602), (-4153, 600)),   # yard of w399121049
    ((-4027, 655), (-4024, 651)),   # yard between w521574507 and w381366743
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
            for s, o in ((-h, -1.2), (h, -1.2), (h, 1.4), (-h, 1.4))]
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
    r = rng(cell, "village")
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
    for x, y in ((-4146, 600), (-4016, 644), (-4186, 634)):   # bins at the lane ends
        yield "furniture/bin_steel", x, y, ground(x, y) + 0.06, r.uniform(0, 360), 1.0
    for x, y, rot in ((-4144, 604, 250), (-4024, 654, 300)):  # benches by the houses
        yield "furniture/bench_iron", x, y, ground(x, y) + 0.06, rot, 1.0