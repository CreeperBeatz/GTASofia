"""Cell c-5_23: the last village houses on the slope above the Sukhodol ravine (one 1953
house, one 2010 brick house) at the end of the residential street and two grass tracks.
Worn paved feet from the pavement to the doors, a dirt apron where the track ends,
clotheslines in the yards behind the houses, a small wire-fenced garden plot west of the
old house, a bench and a bin by the pavement."""
import math
import shapely
from shapely.geometry import LineString, Polygon, box as sbox
from ks import D, ground, rng, cell_box
from ks import roads as R

PAVE_Z = 0.11
GRAVEL_Z = 0.09         # above the grass surface (+0.06)
# worn paved feet: polyline, width, tint
PATHS = [
    ([(-2742.0, 3098.0), (-2741.0, 3106.0), (-2740.5, 3112.0), (-2740.3, 3116.0)], 1.8, "#c6c2b8"),  # pavement -> 2010 house door
    ([(-2764.5, 3138.5), (-2766.0, 3141.0), (-2767.5, 3143.0)], 1.6, "#c9c5bb"),                    # pavement -> 1953 house door
    ([(-2732.0, 3135.0), (-2735.0, 3131.0), (-2738.0, 3128.0)], 1.5, "#c4c0b6"),                    # track end -> old house
]
DIRT = [
    ([(-2733.0, 3135.5), (-2736.0, 3132.5), (-2739.0, 3130.0)], 2.6, "#b0a48e"),   # apron at the track end
]
CLOTHESLINES = [
    ((-2775.0, 3152.5), (-2769.0, 3153.5)),   # yard behind the 1953 house
    ((-2744.0, 3129.0), (-2738.0, 3130.0)),   # yard behind the 2010 house
]
GARDEN = [(-2753.0, 3113.0), (-2748.0, 3112.5), (-2747.0, 3119.0), (-2752.0, 3119.5)]   # plot west of the old house
FABRIC = ("#c9c2b4", "#8f9aa3", "#c4b8a8", "#9aa7a0", "#b9a8a0", "#a86a55", "#7d8a92", "#d3cec2")
PATCH_DARK = ("#b2aea4", "#a8a49a")
PATCH_LIGHT = ("#d6d2c8", "#dedad0")


def _neighbours(cell):
    s, rest = cell[2:].split("_")
    c, r = int(s), int(rest)
    return [f"c{c + dc}_{r + dr}" for dc, dr in ((0, 0), (-1, 0), (1, 0), (0, -1), (0, 1))]


def _free(cell):
    """Cell box minus building footprints, road corridors and parking: ribbons are clipped to this."""
    x0, y0, x1, y1 = cell_box(cell).bounds
    free = sbox(x0 + 1, y0 + 1, x1 - 1, y1 - 1)
    bad = []
    for c in _neighbours(cell):
        for b in D.in_cell("buildings", c):
            bad.append(Polygon(b["ring"]).buffer(1.2))
        for rd in D.in_cell("roads", c):
            if rd["kind"] in ("footway", "path"):
                continue
            bad.append(LineString(rd["pts"]).buffer(rd.get("width", 4) / 2 + 0.7))
    if bad:
        free = free.difference(shapely.union_all(bad))
    return free


def _ribbon(m, free, pts, w, mat, dz, tint, step, r, patches):
    g = LineString(pts).buffer(w / 2, cap_style=1, join_style=1).intersection(free)
    if g.is_empty or g.area < 0.4:
        return
    m.drape(mat, g, dz, step, tint)
    if not patches:
        return
    line = LineString(pts)
    for _ in range(max(2, int(line.length / 10))):
        p = line.interpolate(r.random() * line.length)
        s = r.uniform(0.8, 1.8)
        a = r.uniform(0, math.pi)
        ca, sa = math.cos(a), math.sin(a)
        q = [(p.x + s * (dx * ca - dy * sa), p.y + s * (dx * sa + dy * ca))
             for dx, dy in ((-0.5, -0.4), (0.5, -0.5), (0.5, 0.45), (-0.45, 0.5))]
        poly = shapely.Polygon(q).intersection(g)
        if poly.is_empty or poly.area < 0.3:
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
        top1 = tuple(top0[k] + (b[k] - a[k]) * 0.25 for k in range(3))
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


def _garden(m, ring):
    """Small fenced plot: soil, low wire fence on metal tubes."""
    g = Polygon(ring)
    m.drape("soil", g, 0.09, 4, "#8a7a5e")
    pts = list(ring) + [ring[0]]
    for i in range(len(pts) - 1):
        (x0, y0), (x1, y1) = pts[i], pts[i + 1]
        n = max(2, int(math.hypot(x1 - x0, y1 - y0) / 2.5))
        for k in range(n + 1):
            t = k / n
            x, y = x0 + (x1 - x0) * t, y0 + (y1 - y0) * t
            gz = ground(x, y)
            m.tube("metal_dark", [(x, y, gz), (x, y, gz + 1.0)], 0.03, 5, "#6e6a63")
        for h in (0.5, 1.0):
            m.tube("metal_dark", [(x0, y0, ground(x0, y0) + h), (x1, y1, ground(x1, y1) + h)], 0.008, 4, "#8a8781")


def build(cell, m, lod):
    if lod > 1:
        return
    r = rng(cell, "yards")
    step = 3 if lod == 0 else 10
    fine = lod == 0
    free = _free(cell)
    for pts, w, tint in PATHS:
        _ribbon(m, free, pts, w, "paving_slab", PAVE_Z, tint, step, r, fine)
    for pts, w, tint in DIRT:
        _ribbon(m, free, pts, w, "gravel", GRAVEL_Z, tint, step, r, fine)
    if fine:
        for p0, p1 in CLOTHESLINES:
            _clothesline(m, p0, p1, r)
        _garden(m, GARDEN)


def place(cell):
    r = rng(cell, "place")
    for n, x, y, rot in (
        ("furniture/bench_iron", -2762.0, 3141.0, 90),    # by the pavement at the 1953 house
        ("furniture/bin_steel", -2737.5, 3133.5, 0),      # track end by the old house
        ("furniture/trashbag", -2736.0, 3132.0, 0),
        ("trees/shrub", -2750.0, 3115.0, 0),              # garden plot
        ("trees/shrub", -2749.0, 3117.0, 0),
        ("trees/shrub", -2751.0, 3117.5, 0),
    ):
        dz = 0.08 if n.startswith("trees") else PAVE_Z
        yield n, x, y, ground(x, y) + dz, rot + r.uniform(-8, 8), 0.9 + 0.2 * r.random()