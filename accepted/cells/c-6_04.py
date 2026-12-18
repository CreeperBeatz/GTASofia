"""Cell c-6_04 (Karpuzitsa, bul. Nikola Petkov): a diagonal boulevard with a planted
median, institutional yards behind it (research institute, Riksim, warehouses) and an
old-village row of houses, sheds and a kiosk on the far side.  Fills what the generic
modules leave empty: worn paths to the institute entrance and through the yards, the
kindergarten (DG 125) playground fenced with low posts and wires, concrete aprons at
the kiosk and warehouse, clothes lines in the house court, and a handful of benches,
bins and play equipment.  Nothing tall near a carriageway, nothing inside a footprint."""
import math
import shapely
from shapely.geometry import LineString
from ks import ground, rng

PAVE_Z = 0.13        # path surface above terrain, same as ground/paths
UNPAVE_Z = 0.10      # dirt lane: above the 0.06 grass, below the pavement
APRON_Z = 0.13

# worn ribbons: polyline, width, material, base tint
PATHS = [
    # institute main entrance -> side-road pavement
    ([(-2926.7, -698.4), (-2929.0, -700.2), (-2932.2, -702.4)], 1.8, "paving_slab", "#c6c2b8"),
    # NE yard: service-road end -> past Riksim's SW corner -> toward the warehouses
    ([(-2858.0, -714.0), (-2856.5, -700.0), (-2856.0, -684.0), (-2860.0, -668.0), (-2864.0, -656.0), (-2866.0, -641.0)], 1.6, "gravel", "#c3b9a3"),
    # SW village court: along the sheds and kiosk, past the house row
    ([(-2988.0, -752.0), (-2975.0, -755.0), (-2960.0, -752.0), (-2948.0, -752.0), (-2938.0, -756.0), (-2930.0, -760.0)], 2.2, "gravel", "#b7ab92"),
    # kindergarten gate to the yard
    ([(-2962.0, -609.5), (-2972.0, -607.0), (-2982.0, -605.0), (-2990.0, -601.5)], 1.4, "gravel", "#c3b9a3"),
]

# concrete aprons in front of the kiosk and the warehouse (their street sides)
APRONS = [
    ((-2957.5, -745.5), (-2952.5, -740.5)),   # w416595501 kiosk, boulevard side
    ((-2874.0, -620.0), (-2868.0, -626.0)),   # w437510364 warehouse, service side
]

# kindergarten playground fence: posts + two wire rails, gate gap on the E side
FENCE = [
    [(-2989.0, -601.5), (-2963.0, -601.5)],         # N side
    [(-2962.0, -617.0), (-2963.0, -601.5)],         # E side
    [(-2988.0, -617.0), (-2962.0, -617.0)],         # S side
    [(-2989.0, -601.5), (-2988.0, -617.0)],         # W side (at the building)
]
FENCE_H = 1.2

CLOTHESLINES = [
    ((-2958.0, -752.0), (-2952.0, -748.0)),   # house court, between w176540880 and the sheds
    ((-2945.0, -751.0), (-2940.0, -748.0)),   # by w416595492
]

FABRIC = ("#c9c2b4", "#aeb6bd", "#c4b8a8", "#9aa7a0", "#b9a8a0", "#d3cec2")
PATCH_DARK = ("#b2aea4", "#a8a49a", "#9d998f")
PATCH_LIGHT = ("#d6d2c8", "#dedad0")
DIRT_DARK = ("#b0a48e", "#a89c86")
DIRT_LIGHT = ("#cfc4ac", "#d8ceb8")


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
        col = r.choice(patch_cols)
        m.drape(mat, poly, dz + 0.02, 2, col)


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


def _fence(m, p0, p1, r):
    """Low playground fence: concrete posts every ~2.2 m, two thin wire rails."""
    line = LineString([p0, p1])
    L = line.length
    if L < 0.5:
        return
    n = max(1, int(round(L / 2.2)))
    for i in range(n + 1):
        t = i / n
        x, y = line.interpolate(t * L).coords[0]
        gz = ground(x, y)
        m.box("concrete", (x, y, gz + FENCE_H / 2 - 0.05), (0.1, 0.1, FENCE_H + 0.1), 0, color="#a5a199")
    for h in (0.55, 1.05):
        pts = []
        for i in range(2 * n + 1):
            t = i / (2 * n)
            x, y = line.interpolate(t * L).coords[0]
            pts.append((x, y, ground(x, y) + h))
        m.tube("metal_dark", pts, 0.022, 4, "#6a6660")


# ---------------------------------------------------------------- build
def build(cell, m, lod):
    if lod > 1:
        return
    r = rng(cell, "court")
    step = 4 if lod == 0 else 16
    fine = lod == 0
    for pts, w, mat, tint in PATHS:
        _ribbon(m, pts, w, mat, tint, PAVE_Z if mat == "paving_slab" else UNPAVE_Z, step, r,
                fine, PATCH_DARK + PATCH_LIGHT if mat == "paving_slab" else DIRT_DARK + DIRT_LIGHT)
    if fine:
        # worn sand under the play equipment, and a dirt patch at the gate
        m.drape("sand", shapely.Point(-2976, -608).buffer(6.5, 16).intersection(shapely.box(-3000, -800, -2800, -600)), 0.075, 4)
        m.drape("soil", shapely.Point(-2961.5, -608).buffer(1.6, 12), 0.08, 2, "#b0a48e")
        for (x0, y0), (x1, y1) in APRONS:
            g = shapely.box(min(x0, x1), min(y0, y1), max(x0, x1), max(y0, y1))
            m.drape("concrete", g, APRON_Z, 8, "#a9a59d")
            for _ in range(2):
                cx = r.uniform(min(x0, x1) + 0.4, max(x0, x1) - 0.4)
                cy = r.uniform(min(y0, y1) + 0.4, max(y0, y1) - 0.4)
                s = r.uniform(0.3, 0.8)
                m.drape("concrete", shapely.box(cx - s, cy - s * 0.7, cx + s, cy + s * 0.7),
                        APRON_Z + 0.02, 2, r.choice(("#8f8b83", "#b6b2aa")))
        for p0, p1 in CLOTHESLINES:
            _clothesline(m, p0, p1, r)
        # kindergarten fence, with a ~2.5 m gate gap in the middle of the E side
        for p0, p1 in FENCE:
            if p0 == (-2962.0, -617.0):
                _fence(m, p0, (-2962.3, -610.8), r)
                _fence(m, (-2962.5, -608.3), p1, r)
            else:
                _fence(m, p0, p1, r)


# ---------------------------------------------------------------- place
def place(cell):
    r = rng(cell, "place")
    for n, x, y, rot, dz in (
        # institute entrance: bench and bin by the path, facing the road
        ("furniture/bench_iron", -2932.6, -702.6, 222, 0),
        ("furniture/bin_steel", -2931.2, -701.2, 0, 0),
        # NE yard by the Riksim corner
        ("furniture/bench_iron", -2868.5, -656.0, 160, 0),
        ("furniture/bin_steel", -2867.5, -655.0, 0, 0),
        ("furniture/bike_rack", -2869.0, -652.0, 45, 0),
        # warehouse apron
        ("furniture/bin_steel", -2870.0, -623.0, 0, 0),
        # SW court
        ("furniture/bench", -2938.0, -753.0, 210, 0),
        ("furniture/bin_steel", -2955.0, -748.0, 0, 0),
        # kindergarten: bench by the building, bin at the gate
        ("furniture/bench", -2985.0, -602.0, 324, 0),
        ("furniture/bin_steel", -2961.5, -608.0, 0, 0),
        # playground
        ("furniture/swing", -2984.0, -605.0, 90, 0),
        ("furniture/slide", -2977.0, -608.0, 200, 0),
        ("furniture/climbing_frame", -2970.0, -605.5, 0, 0),
        ("furniture/seesaw", -2981.0, -612.0, 30, 0),
        ("furniture/spring_rider", -2973.0, -613.0, 90, 0),
    ):
        yield n, x, y, ground(x, y) + dz, rot + r.uniform(-5, 5), 0.95 + 0.1 * r.random()