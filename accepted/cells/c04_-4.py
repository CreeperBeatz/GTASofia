"""Cell c04_-4 (Buxton South / Бъкстон-юг, x -1000..-800, y -2400..-2200): the village
core along Майстор Алекси Рилец - 1-2 floor lime-wash houses between trees - plus the
commercial strip on Околовръстен път (Маргел 7 and the workshop row) and the 1973 garage
colony at Майстор Алекси Рилец 34.

What is added (the shared modules leave the ground bare):
  - a worn paving-slab path through the court between the 5-floor block and the
    4-floor brick block
  - a dirt village spur from the garages, through the tree belt, to the house core
  - a gravel service track between the shop row and the ring road
  - a concrete apron with oil stains in front of the workshop containers
  - two clothes lines in the courts, a bench, bins at the waste point,
    containers by the workshop and the garages
Nothing is put into a traffic lane or into a building footprint."""
import math
import shapely
from shapely.geometry import Point, LineString, box as sbox
from shapely.ops import unary_union
from ks import D, ground, rng, surfaces
from ks import roads as R

PAVE_Z = 0.13        # slab path, same as ground/paths
DIRT_Z = 0.10        # worn dirt above the 0.06 grass
GRAVEL_Z = 0.10
APRON_Z = 0.13

# ribbons: polyline, width, material, base tint
PATHS = [
    # court path: from the lane side between w1206745805 and w174752063, into the court
    ([(-867.0, -2261.0), (-863.5, -2266.0), (-860.0, -2271.5)], 1.8, "paving_slab", "#c6c2b8"),
    # village spur: garages -> through the trees -> house core (w174751983, w174752011)
    ([(-947.0, -2274.0), (-936.0, -2269.0), (-925.0, -2263.0), (-914.0, -2256.0), (-905.0, -2251.0)],
     2.0, "soil", "#c9beaa"),
    # service track on the ring-road side of the shop row (kept where it is bare ground)
    ([(-890.0, -2397.0), (-902.0, -2392.0), (-914.0, -2386.0), (-922.0, -2382.0)],
     2.5, "gravel", "#c3b9a3"),
]

# concrete apron for the workshop containers (w174752069, north-east corner)
APRON = sbox(-946.5, -2342.5, -939.0, -2336.0)

CLOTHESLINES = [
    ((-866.5, -2265.5), (-861.5, -2263.5)),   # court between the two blocks
    ((-933.5, -2263.0), (-936.5, -2264.0)),   # village yard, by the spur
]

FABRIC = ("#c9c2b4", "#aeb6bd", "#c4b8a8", "#9aa7a0", "#b9a8a0", "#d3cec2")
PATCH_DARK = ("#b2aea4", "#a8a49a", "#9d998f")
PATCH_LIGHT = ("#d6d2c8", "#dedad0")
DIRT_DARK = ("#b0a48e", "#a89c86")
DIRT_LIGHT = ("#cfc4ac", "#d8ceb8")


def _ctx(cell):
    """free ground (grass/yard/bare/wood/parking) minus buildings and traffic lanes."""
    sf = surfaces(cell)
    free = unary_union([sf[n] for n in ("grass", "yard", "bare", "wood", "parking")
                        if n in sf and not sf[n].is_empty])
    near = sbox(-1040, -2440, -760, -2160)
    lane = unary_union([R.line(r).buffer(r["width"] / 2 + 0.6, cap_style=2)
                        for r in R.drivable() if not r["tunnel"] and not r["bridge"]
                        and R.line(r).intersects(near)] or [Point(1e7, 1e7)])
    hs = unary_union([shapely.Polygon(b["ring"]) for b in D.buildings
                      if b.get("cell") == cell] or [Point(1e7, 1e7)])
    return free.difference(lane).difference(hs.buffer(0.3))


def _ribbon(m, ctx, pts, w, mat, tint, dz, step, r, patches, patch_cols):
    """A worn path: the ribbon itself, then a few darker / lighter pours on top."""
    line = LineString(pts)
    g = line.buffer(w / 2, cap_style=1, join_style=1).intersection(ctx)
    if g.is_empty or g.area < 2.0:
        return
    m.drape(mat, g, dz, step, tint)
    if not patches:
        return
    n = max(2, int(line.length / 14))
    for _ in range(n):
        p = line.interpolate(r.random() * line.length)
        s = r.uniform(0.9, 2.2)
        a = r.uniform(0, math.pi)
        ca, sa = math.cos(a), math.sin(a)
        q = [(p.x + s * (dx * ca - dy * sa), p.y + s * (dx * sa + dy * ca))
             for dx, dy in ((-0.5, -0.4), (0.5, -0.5), (0.5, 0.45), (-0.45, 0.5))]
        poly = shapely.Polygon(q).intersection(g)
        if poly.is_empty or poly.area < 0.4:
            continue
        m.drape(mat, poly, dz + 0.02, 2, r.choice(patch_cols))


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


# ---------------------------------------------------------------- build
def build(cell, m, lod):
    if lod > 1:
        return
    ctx = _ctx(cell)
    r = rng(cell, "court")
    step = 4 if lod == 0 else 16
    fine = lod == 0
    for pts, w, mat, tint in PATHS:
        cols = PATCH_DARK + PATCH_LIGHT if mat == "paving_slab" else DIRT_DARK + DIRT_LIGHT
        dz = PAVE_Z if mat == "paving_slab" else (GRAVEL_Z if mat == "gravel" else DIRT_Z)
        _ribbon(m, ctx, pts, w, mat, tint, dz, step, r, fine, cols)
    if fine:
        pad = APRON.intersection(ctx)
        if not pad.is_empty and pad.area > 2:
            m.drape("concrete", pad, APRON_Z, 8, "#a9a59d")
            for _ in range(2):                        # oil stains and patched pours
                cx = r.uniform(-945.5, -940.0)
                cy = r.uniform(-2341.5, -2337.0)
                s = r.uniform(0.3, 0.8)
                m.drape("concrete", shapely.box(cx - s, cy - s * 0.7, cx + s, cy + s * 0.7).intersection(pad),
                        APRON_Z + 0.02, 2, r.choice(("#8f8b83", "#b6b2aa")))
        for p0, p1 in CLOTHESLINES:
            _clothesline(m, p0, p1, r)


# ---------------------------------------------------------------- place
def place(cell):
    r = rng(cell, "place")
    for n, x, y, rot in (
        ("furniture/bench", -864.5, -2265.0, 128),          # court between the two blocks
        ("furniture/bin_steel", -909.0, -2254.5, 25),       # waste point on the village spur
        ("furniture/bin_steel", -911.0, -2252.0, 205),
        ("furniture/container", -943.5, -2339.5, 328),      # workshop yard, w174752069
        ("furniture/container_green", -941.5, -2338.0, 328),
    ):
        yield n, x, y, ground(x, y), rot + r.uniform(-6, 6), 0.95 + 0.1 * r.random()