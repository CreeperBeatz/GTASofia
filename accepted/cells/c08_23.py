"""Cell c08_23 (zh. k. Ilinden blocks 69 / 70 / 71 / 75, the National
Cardiology Hospital campus with its DKC 6 polyclinic, the park strip along
bul. Todor Alexandrov): a dirt desire line through the park that meets the
zebra, the campus footpath from the guard-house gate to the ward doors,
concrete aprons at the annexes and the garages, worn ribbons and clothes
lines in the courts between the 1960s blocks.  Nothing in a traffic lane,
nothing floating: every height comes from ground(x, y)."""
import math
import shapely
from shapely.geometry import LineString, Point
from ks import ground, rng, surfaces

PAVE_Z = 0.15        # path surface above terrain (pavement is 0.13)
DIRT_Z = 0.09        # worn dirt on grass
APRON_Z = 0.11

# worn paved ribbons: polyline, width, material, tint
PATHS = [
    # zebra at Nikola Suknarov -> the yard wedge landing -> corridor NW between the road bands
    ([(-97.0, 3085.0), (-99.0, 3086.0), (-102.0, 3087.0), (-105.0, 3088.5), (-108.0, 3090.0),
      (-112.0, 3091.5), (-115.0, 3092.5)], 1.8, "paving_slab", "#cbc7bd"),
    # campus footpath: gate (guard house) north to the ward doors
    ([(-103.0, 3112.0), (-101.0, 3128.0), (-98.0, 3148.0), (-97.0, 3156.0)], 2.4, "paving_slab", "#c9c5bb"),
    ([(-101.0, 3128.0), (-116.0, 3146.0), (-124.0, 3164.0)], 1.8, "paving_slab", "#c6c2b8"),
    ([(-98.0, 3148.0), (-70.0, 3140.0), (-40.0, 3134.0)], 1.8, "paving_slab", "#c6c2b8"),
    # blk.71 south face court, between it and blocks 69 / 70
    ([(-195.0, 3042.0), (-170.0, 3036.0), (-145.0, 3030.0), (-128.0, 3026.0)], 1.8, "paving_slab", "#c7c3b9"),
    ([(-128.0, 3026.0), (-121.0, 3028.0)], 1.6, "paving_slab", "#c4c0b6"),
    # blk.75 north face
    ([(-97.0, 3033.0), (-60.0, 3024.5), (-30.0, 3018.0), (-4.0, 3012.0)], 1.8, "paving_slab", "#c7c3b9"),
    # annex w167324748: path along its south side
    ([(-190.0, 3164.0), (-172.0, 3171.0), (-157.0, 3180.0)], 1.6, "paving_slab", "#c4c0b6"),
]

# dirt desire lines (park strip and campus yard)
DIRT = [
    # through the park strip, parallel to the boulevard
    ([(-105.0, 3105.0), (-125.0, 3115.0), (-145.0, 3124.0), (-165.0, 3132.0)], 1.6),
    # campus yard: gate -> west, along the fence
    ([(-103.0, 3112.0), (-130.0, 3122.0), (-160.0, 3132.0)], 1.4),
    # campus yard: second line north of the first, towards the annex
    ([(-105.0, 3130.0), (-120.0, 3140.0), (-140.0, 3150.0), (-160.0, 3158.0)], 1.4),
]

# concrete aprons: x0, y0, x1, y1
APRONS = [
    (-150.5, 3170.0, -136.5, 3177.5),    # m1985623183, south side
    (-106.5, 3108.5, -99.0, 3116.0),     # landing at the campus gate
]

CLOTHESLINES = [
    ((-186.0, 3039.0), (-180.0, 3037.5)),   # court between 71 and 69
    ((-160.0, 3032.5), (-154.0, 3031.0)),   # court between 71 and 70
    ((-62.0, 3026.0), (-56.0, 3024.5)),     # blk.75 court
]

FABRIC = ("#c9c2b4", "#aeb6bd", "#c4b8a8", "#9aa7a0", "#b9a8a0", "#d3cec2")
PATCH_DARK = ("#b2aea4", "#a8a49a", "#9d998f")
PATCH_LIGHT = ("#d6d2c8", "#dedad0")
DIRT_DARK = ("#b0a48e", "#a89c86")
DIRT_LIGHT = ("#cfc4ac", "#d8ceb8")


def _ribbon(m, pts, w, mat, tint, dz, step, r, patches, patch_cols):
    line = LineString(pts)
    g = line.buffer(w / 2, cap_style=1, join_style=1)
    m.drape(mat, g, dz, step, tint)
    if not patches:
        return
    for _ in range(max(2, int(line.length / 16))):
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


def _gate(m, x, y, ang, r):
    """Campus gate: two brick piers and two open metal leaves, on the fence line."""
    a = math.radians(ang)
    ux, uy = math.cos(a), math.sin(a)          # along the fence
    gz = ground(x, y)
    for s in (-1, 1):
        px, py = x + ux * s * 1.9, y + uy * s * 1.9
        zg = ground(px, py)
        m.box("brick", (px, py, zg + 0.75), (0.5, 0.5, 1.5), ang, "#b09a80")
        m.box("concrete", (px, py, zg + 1.53), (0.6, 0.6, 0.08), ang, "#9c968c")
    # one leaf stands open at ~100 degrees, the other closed
    for s, open_ in ((-1, True), (1, False)):
        hx, hy = x + ux * s * 1.65, y + uy * s * 1.65
        leaf_a = ang + (95 * s if open_ else 0)
        b = math.radians(leaf_a)
        lx, ly = hx + math.cos(b) * s * -1.55 * -1, hy + math.sin(b) * s * -1.55 * -1
        # leaf runs from the hinge towards the middle when closed
        ex = hx - math.cos(b) * s * 1.55 if not open_ else hx + math.cos(b) * 1.55
        ey = hy - math.sin(b) * s * 1.55 if not open_ else hy + math.sin(b) * 1.55
        zh = gz + 0.15
        m.tube("metal_dark", [(hx, hy, zh), (hx, hy, zh + 1.45)], 0.03, 5, "#5d6165")
        m.tube("metal_dark", [(ex, ey, zh), (ex, ey, zh + 1.45)], 0.03, 5, "#5d6165")
        for v in (0.35, 0.75, 1.15, 1.42):
            m.tube("metal_dark", [(hx, hy, zh + v), (ex, ey, zh + v)], 0.016, 4, "#5d6165")
        n = 7
        for i in range(1, n):
            t = i / n
            bx, by = hx + (ex - hx) * t, hy + (ey - hy) * t
            m.tube("metal_dark", [(bx, by, zh + 0.1), (bx, by, zh + 1.42)], 0.012, 4, "#5d6165")


def _guard(m, x, y, r):
    """Small guard booth by the campus gate: plastered box, mono-pitch roof, window."""
    zg = ground(x, y)
    w, d, h = 2.2, 2.0, 2.5
    m.prism("plaster", [(x - w / 2, y - d / 2), (x + w / 2, y - d / 2), (x + w / 2, y + d / 2), (x - w / 2, y + d / 2)],
            zg - 0.05, zg + h, color="#d8d2c0")
    m.prism("roof_metal", [(x - w / 2 - 0.25, y - d / 2 - 0.25), (x + w / 2 + 0.25, y - d / 2 - 0.25),
                           (x + w / 2 + 0.25, y + d / 2 + 0.25), (x - w / 2 - 0.25, y + d / 2 + 0.25)],
            zg + h, zg + h + 0.18, color="#6d7377")
    # window band on the road side (south), door on the west
    m.quad("glass", (x - 0.8, y - d / 2 - 0.02, zg + 1.0), (x + 0.8, y - d / 2 - 0.02, zg + 1.0),
           (x + 0.8, y - d / 2 - 0.02, zg + 1.9), (x - 0.8, y - d / 2 - 0.02, zg + 1.9), "#8496a2")
    m.quad("door", (x - w / 2 - 0.02, y - 0.45, zg + 0.05), (x - w / 2 - 0.02, y + 0.45, zg + 0.05),
           (x - w / 2 - 0.02, y + 0.45, zg + 2.05), (x - w / 2 - 0.02, y - 0.45, zg + 2.05), "#5c6a72")


def build(cell, m, lod):
    if lod > 1:
        return
    r = rng(cell, "court")
    step = 4 if lod == 0 else 16
    fine = lod == 0
    for pts, w, mat, tint in PATHS:
        _ribbon(m, pts, w, mat, tint, PAVE_Z, step, r, fine, PATCH_DARK + PATCH_LIGHT)
    for pts, w in DIRT:
        _ribbon(m, pts, w, "gravel", "#c3b9a3", DIRT_Z, step, r, fine, DIRT_DARK + DIRT_LIGHT)
    if fine:
        for x0, y0, x1, y1 in APRONS:
            g = shapely.box(x0, y0, x1, y1)
            m.drape("concrete", g, APRON_Z, 8, "#a9a59d")
            for _ in range(2):
                cx = r.uniform(x0 + 0.4, x1 - 0.4)
                cy = r.uniform(y0 + 0.4, y1 - 0.4)
                s = r.uniform(0.3, 0.8)
                m.drape("concrete", shapely.box(cx - s, cy - s * 0.7, cx + s, cy + s * 0.7),
                        APRON_Z + 0.02, 2, r.choice(("#8f8b83", "#b6b2aa")))
        for p0, p1 in CLOTHESLINES:
            _clothesline(m, p0, p1, r)
        _gate(m, -103.0, 3111.5, 12, r)          # on the campus fence line, by the zebra
        _guard(m, -97.5, 3107.0, r)              # guard booth, SE of the gate


def place(cell):
    r = rng(cell, "place")
    sf = surfaces(cell)
    pav = [g for g in (sf.get("pavement"), sf.get("path_paved")) if g is not None]
    pg = shapely.union_all(pav) if pav else None

    def z(x, y):
        dz = 0.13 if (pg is not None and shapely.covers(pg, Point(x, y))) else 0.06
        return ground(x, y) + dz
    for n, x, y, rot in (
        ("furniture/bench_iron", -140.0, 3100.0, 215),     # park strip, facing the boulevard
        ("furniture/bench_iron", -115.0, 3092.0, 215),     # park strip, by the zebra
        ("furniture/bench", -95.0, 3122.0, 180),           # campus, by the gate
        ("furniture/bench", -150.0, 3032.0, 190),          # court between 71 and 69/70
        ("furniture/bench", -60.0, 3024.0, 190),           # blk.75 court
        ("furniture/bin_steel", -99.0, 3086.0, 0),         # park, by the zebra landing
        ("furniture/bin_steel", -150.0, 3104.0, 0),        # park strip
        ("furniture/bin_steel", -100.0, 3117.0, 0),        # campus gate
        ("furniture/bin_steel", -128.0, 3027.0, 0),        # 71/70 court
        ("furniture/bin_steel", -20.0, 3014.0, 0),         # blk.75 court
        ("furniture/container_green", -133.0, 3029.5, 115),  # waste point, 71 court
        ("furniture/container", -143.0, 3160.0, 30),       # waste point, campus yard
        ("furniture/bike_rack", -97.0, 3085.0, 90),        # park, by the zebra
        ("furniture/bike_rack", -99.0, 3160.0, 0),         # campus, by the ward door
        ("furniture/hydrant", -108.0, 3105.0, 0),          # campus gate
        ("furniture/bollard", -99.5, 3085.5, 0),            # zebra landing edges
        ("furniture/bollard", -101.2, 3086.6, 0),
        ("furniture/bollard", -106.0, 3108.0, 0),          # gate approaches
        ("furniture/bollard", -100.0, 3106.0, 0),
    ):
        yield n, x, y, z(x, y), rot + r.uniform(-6, 6), 0.95 + 0.1 * r.random()