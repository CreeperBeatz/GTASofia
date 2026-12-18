"""Cell c48_-21 (Младост 4 - юг, middle): worn paths from бл.479 up through the
court, a paved courtyard and front walk at the old feldsher station with a bus
shelter on it, an oil-stained concrete strip at the "Сервиз гуми" garage west
face, a clothes line in the 479 court.  The big bare areas are construction
sites - left to the ground modules."""
import math
import shapely
from shapely.geometry import LineString
from ks import ground, rng

PAVE_Z = 0.13        # path surface above terrain, same as ground/paths
APRON_Z = 0.13

# ribbons: polyline, width, material, base tint
PATHS = [
    # blk.479 doors -> north through the court, west of the service road
    ([(7816, -5783), (7818, -5772), (7820, -5760), (7821, -5750)], 1.7, "paving_slab", "#c7c3b9"),
    # feldsher front walk: apron -> west into the open ground
    ([(7862, -5770.3), (7856, -5768.3), (7851, -5766.8)], 1.6, "paving_slab", "#c4c0b6"),
]

# concrete aprons: centerline p0->p1, width, oil-stained?
APRONS = [
    ((7858.2, -5774.2), (7866.4, -5774.2), 3.4, False),  # feldsher courtyard notch
    ((7861.0, -5770.3), (7880.5, -5770.3), 2.6, False),  # feldsher front, bus shelter on it
    ((7924.2, -5774.2), (7928.6, -5782.6), 3.2, True),   # Сервиз гуми west face, oil
]

CLOTHESLINES = [
    ((7808.0, -5778.0), (7803.0, -5780.5)),   # blk.479 court
]

FABRIC = ("#c9c2b4", "#aeb6bd", "#c4b8a8", "#9aa7a0", "#b9a8a0", "#d3cec2")
PATCH_DARK = ("#b2aea4", "#a8a49a", "#9d998f")
PATCH_LIGHT = ("#d6d2c8", "#dedad0")
OIL = ("#8f8b83", "#7c7870")


# ---------------------------------------------------------------- pieces
def _ribbon(m, pts, w, mat, tint, dz, step, r, patches, patch_cols):
    """A worn path: the ribbon itself, then a few darker / lighter pours on top."""
    line = LineString(pts)
    g = line.buffer(w / 2, cap_style=1, join_style=1)
    m.drape(mat, g, dz, step, tint)
    if not patches:
        return
    n = max(2, int(line.length / 14))
    for _ in range(n):
        t = r.random()
        p = line.interpolate(t * line.length)
        s = r.uniform(0.9, 2.2)
        a = r.uniform(0, math.pi)
        ca, sa = math.cos(a), math.sin(a)
        q = [(p.x + s * (dx * ca - dy * sa), p.y + s * (dx * sa + dy * ca))
             for dx, dy in ((-0.5, -0.4), (0.5, -0.5), (0.5, 0.45), (-0.45, 0.5))]
        poly = shapely.Polygon(q).intersection(g)
        if poly.is_empty or poly.area < 0.4:
            continue
        m.drape(mat, poly, dz + 0.02, 2, r.choice(patch_cols))


def _apron(m, p0, p1, w, oil, r):
    """An oriented concrete apron: one pour, then oil / patched stains clipped to it."""
    line = LineString([p0, p1])
    g = line.buffer(w / 2, cap_style=1, join_style=1)
    m.drape("concrete", g, APRON_Z, 8, "#a9a59d")
    cols = OIL if oil else PATCH_DARK + PATCH_LIGHT
    for _ in range(3 if oil else 2):
        t = r.random()
        p = line.interpolate(t * line.length)
        s = r.uniform(0.35, 0.95)
        a = r.uniform(0, math.pi)
        ca, sa = math.cos(a), math.sin(a)
        q = [(p.x + s * (dx * ca - dy * sa), p.y + s * (dx * sa + dy * ca))
             for dx, dy in ((-0.5, -0.4), (0.5, -0.5), (0.5, 0.45), (-0.45, 0.5))]
        poly = shapely.Polygon(q).intersection(g)
        if poly.is_empty or poly.area < 0.25:
            continue
        m.drape("concrete", poly, APRON_Z + 0.02, 2, r.choice(cols))


def _clothesline(m, p0, p1, r):
    (x0, y0), (x1, y1) = p0, p1
    L = math.hypot(x1 - x0, y1 - y0)
    if L < 1.5:
        return
    nx, ny = -(y1 - y0) / L, (x1 - x0) / L          # line normal, for the cloth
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
        top1 = (top0[0] + (b[0] - a[0]) * 0.55, top0[1] + (b[1] - a[1]) * 0.55, top0[2])
        drop = r.uniform(0.9, 1.15)
        sway = r.uniform(-0.15, 0.15)
        bot0 = (top0[0] + nx * sway, top0[1] + ny * sway, top0[2] - drop)
        bot1 = (top1[0] + nx * sway, top1[1] + ny * sway, top1[2] - drop + r.uniform(-0.06, 0.06))
        col = r.choice(FABRIC)
        for off in (0.015, -0.015):                  # two faces 3 cm apart, no flicker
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
    r = rng(cell, "court")
    step = 4 if lod == 0 else 16
    fine = lod == 0
    for pts, w, mat, tint in PATHS:
        _ribbon(m, pts, w, mat, tint, PAVE_Z, step, r, fine, PATCH_DARK + PATCH_LIGHT)
    if fine:
        for p0, p1, w, oil in APRONS:
            _apron(m, p0, p1, w, oil, r)
        for p0, p1 in CLOTHESLINES:
            _clothesline(m, p0, p1, r)


# ---------------------------------------------------------------- place
def place(cell):
    r = rng(cell, "place")
    for n, x, y, rot in (
        ("furniture/bench_iron", 7818.5, -5770.0, 270),   # blk.479 court, by the path
        ("furniture/bin_steel", 7816.5, -5783.5, 20),     # blk.479 door
        ("furniture/bin_steel", 7862.2, -5769.6, 0),      # feldsher front, by the shelter
        ("furniture/bike_rack", 7819.5, -5752.5, 90),     # end of the 479 path
        ("furniture/bollard", 7857.5, -5769.0, 0),        # feldsher walk head
    ):
        yield n, x, y, ground(x, y), rot + r.uniform(-6, 6), 0.95 + 0.1 * r.random()