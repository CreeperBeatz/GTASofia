"""Cell c13_21 (Krasno Selo centre, бул. Тодор Александров / Царибродска / Зайчар):
worn paving_slab ribbons across the big courtyard between the 1970s blocks and the
2000s towers, concrete aprons in front of the garage row by Царибродска and of the
old car wash by Зайчар, and a few clothes lines strung between poles in the court.
Nothing tall stands in a traffic lane or inside a building footprint."""
import math
import shapely
from shapely.geometry import LineString, box
from ks import ground, rng, D

PAVE_Z = 0.13        # path surface above terrain, same as ground/paths
APRON_Z = 0.13       # concrete apron, same as a pavement

# courtyard ribbons: polyline, width, material, base tint (all verified on the
# yard polygon between бл. Тодор Александров 7 and the new towers)
PATHS = [
    ([(880.0, 2746.0), (890.0, 2753.0), (900.0, 2756.0), (908.0, 2755.0)], 2.0, "#c6c2b8"),
    ([(899.0, 2757.0), (901.0, 2766.0), (902.0, 2773.0)], 1.6, "#c9c5bb"),
    ([(867.0, 2771.0), (868.0, 2777.0), (868.0, 2781.0)], 1.4, "#c4c0b6"),
    # west court by Зайчар, between the low houses
    ([(818.0, 2752.0), (817.0, 2762.0), (818.0, 2765.0)], 1.4, "#c7c3b9"),
]

# concrete aprons (box corners); clipped against the building footprints below
APRONS = [
    ((905.0, 2611.0), (931.0, 2631.0)),   # garage row by Царибродска (w477575660/692)
    ((910.0, 2632.0), (930.0, 2646.0)),   # garage "Царибродска 91" (w672378832)
    ((850.0, 2659.0), (864.0, 2669.0)),   # old car wash by Зайчар (w669578132)
]

CLOTHESLINES = [
    ((874.0, 2757.0), (880.0, 2761.0)),   # between the towers, by the bench tree
    ((886.0, 2745.0), (892.0, 2748.0)),   # south court, near бл. entrance
    ((884.0, 2753.0), (890.0, 2756.0)),   # middle court
]

FABRIC = ("#c9c2b4", "#aeb6bd", "#c4b8a8", "#9aa7a0", "#b9a8a0", "#d3cec2")
PATCH_DARK = ("#b2aea4", "#a8a49a", "#9d998f")
PATCH_LIGHT = ("#d6d2c8", "#dedad0")


# ---------------------------------------------------------------- pieces
def _ribbon(m, pts, w, tint, dz, step, r, patches):
    """A worn path: the ribbon itself, then a few darker / lighter pours on top."""
    line = LineString(pts)
    g = line.buffer(w / 2, cap_style=1, join_style=1)
    m.drape("paving_slab", g, dz, step, tint)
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
        col = r.choice(PATCH_DARK + PATCH_LIGHT)
        m.drape("paving_slab", poly, dz + 0.02, 2, col)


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
        top1 = tuple(top0[k] + (b[k] - a[k]) * 0.55 for k in range(3))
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


def _footprints(x0, y0, x1, y1):
    out = []
    for b in D.buildings:
        poly = shapely.geometry.Polygon(b.ring)
        if poly.intersection(box(x0, y0, x1, y1)).area > 1:
            out.append(poly)
    return out


# ---------------------------------------------------------------- build
def build(cell, m, lod):
    if lod > 1:
        return
    r = rng(cell, "court")
    step = 4 if lod == 0 else 16
    fine = lod == 0
    for pts, w, tint in PATHS:
        _ribbon(m, pts, w, tint, PAVE_Z, step, r, fine)
    if fine:
        for (x0, y0), (x1, y1) in APRONS:
            bx0, by0, bx1, by1 = min(x0, x1), min(y0, y1), max(x0, x1), max(y0, y1)
            g = box(bx0, by0, bx1, by1)
            for poly in _footprints(bx0 - 2, by0 - 2, bx1 + 2, by1 + 2):
                g = g.difference(poly)
            if g.is_empty:
                continue
            m.drape("concrete", g, APRON_Z, 8, "#a9a59d")
            for _ in range(2):                        # oil stains and patched pours
                cx = r.uniform(bx0 + 0.6, bx1 - 0.6)
                cy = r.uniform(by0 + 0.6, by1 - 0.6)
                s = r.uniform(0.3, 0.8)
                stain = shapely.box(cx - s, cy - s * 0.7, cx + s, cy + s * 0.7)
                if g.contains(shapely.Point(cx, cy)):
                    m.drape("concrete", stain.intersection(g), APRON_Z + 0.02, 2,
                            r.choice(("#8f8b83", "#b6b2aa")))
        for p0, p1 in CLOTHESLINES:
            _clothesline(m, p0, p1, r)


# ---------------------------------------------------------------- place
def place(cell):
    r = rng(cell, "place")
    for n, x, y, rot in (
        ("furniture/bench_iron", 878.0, 2767.0, 160),   # under the court tree
        ("furniture/bench", 898.0, 2760.0, 25),         # by the tower entrance
        ("furniture/bin_steel", 884.0, 2752.0, 0),      # court entrance from the blvd
        ("furniture/bin_steel", 875.0, 2748.0, 120),    # blk. corner
        ("furniture/bin_steel", 900.0, 2751.0, 40),     # between the two towers
        ("furniture/bin_steel", 820.0, 2760.0, 90),     # west court by Зайчар
    ):
        yield n, x, y, ground(x, y), rot + r.uniform(-6, 6), 0.95 + 0.1 * r.random()