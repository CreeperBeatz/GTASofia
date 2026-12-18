"""Cell c-14_-7 (Синята скала): the village half of the district. Concrete and
gravel drives run from the street to the houses on both sides, the garage at
the south end gets its own apron, the brook that gives the quarter its name
runs down the middle in a damp gravel bed, and the yards have clothes lines,
vegetable plots and woodpiles like every Sofia krai has."""
import math
import shapely
from shapely.geometry import LineString, box as sbox
from ks import D, ground, rng
from ks import roads as R

DRIVE_Z = 0.15
APRON_Z = 0.12
PLOT_Z = 0.10
STREAM_Z = 0.075      # above the 0.06 grass drape, below the pavement

# road edge -> house side, width, material, tint
DRIVES = [
    ((-4553.2, -2979.3), (-4545.7, -2979.6), 2.8, "concrete", "#b2ada3"),   # w489162274
    ((-4558.5, -2976.9), (-4563.1, -2976.7), 2.4, "gravel", "#c2b8a2"),     # w176936069, old house
    ((-4558.6, -2962.5), (-4585.3, -2962.9), 2.6, "gravel", "#c5bba5"),     # w176936071, long village track
    ((-4552.0, -2952.9), (-4530.6, -2954.3), 2.6, "concrete", "#ada89e"),   # w489162293
    ((-4550.8, -2907.5), (-4587.2, -2906.2), 2.6, "gravel", "#c2b8a2"),     # w176936050, along w176936058's south side
    ((-4551.0, -2905.8), (-4566.7, -2901.7), 2.8, "concrete", "#b0aba1"),   # w176936058
    ((-4546.2, -2887.6), (-4550.4, -2886.5), 2.4, "concrete", "#b4afa5"),   # w176936065
    ((-4544.5, -2850.0), (-4578.2, -2849.2), 2.6, "gravel", "#c5bba5"),     # w411834447, long village track
    ((-4545.5, -2839.4), (-4550.7, -2839.8), 2.6, "concrete", "#b6b1a7"),   # w176936052
    ((-4540.2, -2839.0), (-4534.5, -2838.5), 2.4, "gravel", "#c2b8a2"),     # w411834444
    ((-4545.3, -2831.8), (-4554.6, -2830.9), 2.8, "concrete", "#ada89e"),   # garage m1544317169
    ((-4543.9, -2817.5), (-4555.9, -2816.3), 3.0, "concrete", "#b0aba1"),   # w176928587, the big house
]
APRON = [(-4562.4, -2836.2), (-4561.6, -2825.4), (-4552.2, -2825.0), (-4552.6, -2835.6)]

STREAM = [(-4414.5, -3009.7), (-4432.8, -2996.7), (-4444.4, -2973.7), (-4452.5, -2955.5),
          (-4467.2, -2909.5), (-4472.3, -2885.8), (-4471.4, -2859.3), (-4463.9, -2839.1),
          (-4461.9, -2815.0), (-4470.3, -2799.9), (-4489.4, -2784.1), (-4491.1, -2770.3)]

CLOTHESLINES = [
    ((-4568.5, -2985.5), (-4564.0, -2986.5)),   # yard of w176936069
    ((-4550.0, -2823.0), (-4546.0, -2824.5)),   # yard of w176928587
]

PLOTS = [
    (-4560.0, -2984.5, 7.0, 5.0, 4),            # w176936069 / w489162274 corner
    (-4556.5, -2822.0, 8.0, 5.5, -6),           # south of the big house
    (-4543.5, -2889.0, 6.0, 4.5, 10),           # w176936065 yard
]
WOODPILES = [(-4551.5, -2828.5, 1.2), (-4598.0, -2895.0, -0.4)]   # by the garage, by w176936050

FABRIC = ("#c9c2b4", "#aeb6bd", "#c4b8a8", "#9aa7a0", "#b9a8a0", "#d3cec2")
PATCH_DARK = ("#a5a199", "#9c988f", "#a8a094")
PATCH_LIGHT = ("#c4c0b6", "#cbc7bd")
GRAVEL_DARK = ("#b3a88f", "#aa9f88")
GRAVEL_LIGHT = ("#cfc5ad", "#d6ccb6")
DAMP = ("#8f887a", "#847d70", "#98917f")
SOIL = "#8a7658"
FURROW = "#6f5f47"


def _zone(cell):
    x0, y0, x1, y1 = D.cells[cell]["bounds"]
    return sbox(x0 - 2, y0 - 2, x1 + 2, y1 + 2)


def _cut(g, zone, lane):
    q = g.intersection(zone)
    if not lane.is_empty:
        q = q.difference(lane)
    return q if (q is not None and not q.is_empty and q.area > .3) else None


def _ribbon(m, pts, w, mat, tint, dz, zone, lane, r):
    (x0, y0), (x1, y1) = pts
    L = math.hypot(x1 - x0, y1 - y0) or 1.0
    nx, ny = -(y1 - y0) / L, (x1 - x0) / L
    k = r.uniform(-.9, .9)
    line = LineString([(x0, y0), ((x0 + x1) / 2 + nx * k, (y0 + y1) / 2 + ny * k), (x1, y1)])
    q = _cut(line.buffer(w / 2, cap_style=1, join_style=1), zone, lane)
    if q is None:
        return
    m.drape(mat, q, dz, 3, tint)
    cols = (PATCH_DARK + PATCH_LIGHT) if mat == "concrete" else (GRAVEL_DARK + GRAVEL_LIGHT)
    for _ in range(max(2, int(L / 12))):
        p = line.interpolate(r.random() * line.length)
        s = r.uniform(0.8, 2.0)
        a = r.uniform(0, math.pi)
        ca, sa = math.cos(a), math.sin(a)
        poly = shapely.Polygon([(p.x + s * (dx * ca - dy * sa), p.y + s * (dx * sa + dy * ca))
                                for dx, dy in ((-0.5, -0.4), (0.5, -0.5), (0.5, 0.45), (-0.45, 0.5))]).intersection(q)
        if poly.is_empty or poly.area < .4:
            continue
        m.drape(mat, poly, dz + 0.02, 2, r.choice(cols))


def _plot(m, x, y, w, h, ang, dz, r):
    a = math.radians(ang)
    ca, sa = math.cos(a), math.sin(a)
    q = shapely.Polygon([(x + u * ca - v * sa, y + u * sa + v * ca)
                         for u, v in ((-w / 2, -h / 2), (w / 2, -h / 2), (w / 2, h / 2), (-w / 2, h / 2))])
    m.drape("soil", q, dz, 3, SOIL)
    for i in range(3):
        v = (i - 1) * h / 3.4
        f = shapely.Polygon([(x + u * ca - (v + dv) * sa, y + u * sa + (v + dv) * ca)
                             for u, dv in ((-w / 2 + .3, -.28), (w / 2 - .3, -.28), (w / 2 - .3, .28), (-w / 2 + .3, .28))])
        m.drape("soil", f, dz + 0.02, 2, FURROW)


def _woodpile(m, x, y, ang, r):
    ca, sa = math.cos(ang), math.sin(ang)
    z = ground(x, y)
    for row in range(3):
        for i in range(4 - row):
            u = (i - (3 - row) / 2) * .24
            px, py = x + u * ca, y + u * sa
            zb = z + .1 + row * .19
            m.tube("wood", [(px - .75 * sa, py + .75 * ca, zb), (px + .75 * sa, py - .75 * ca, zb)],
                   .1, 6, "#7d6c52" if row != 1 else "#8a795e")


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


def build(cell, m, lod):
    if lod:
        return
    r = rng(cell, "skala")
    zone, lane = _zone(cell), R._lane_area(.3)
    for p0, p1, w, mat, tint in DRIVES:
        _ribbon(m, (p0, p1), w, mat, tint, DRIVE_Z, zone, lane, r)
    apron = _cut(shapely.Polygon(APRON), zone, lane)
    if apron is not None:
        m.drape("concrete", apron, APRON_Z, 4, "#a9a59d")
        for _ in range(2):
            cx, cy = r.uniform(-4560, -4554), r.uniform(-2834, -2827)
            s = r.uniform(.4, .9)
            m.drape("concrete", shapely.box(cx - s, cy - s * .7, cx + s, cy + s * .7), APRON_Z + 0.02, 2,
                    r.choice(("#8f8b83", "#b6b2aa")))
    damp = _cut(LineString(STREAM).buffer(1.7, cap_style=2), zone, lane)
    if damp is not None:
        m.drape("gravel", damp, STREAM_Z, 4, r.choice(DAMP))
        ln = LineString(STREAM)
        for _ in range(int(ln.length / 25)):
            p = ln.interpolate(r.random() * ln.length)
            s = r.uniform(.7, 1.6)
            wet = shapely.box(p.x - s, p.y - s * .6, p.x + s, p.y + s * .6).intersection(damp)
            if not wet.is_empty and wet.area > .3:
                m.drape("gravel", wet, STREAM_Z + 0.02, 2, r.choice(DAMP))
    for x, y, w, h, ang in PLOTS:
        _plot(m, x, y, w, h, ang, PLOT_Z, r)
    for x, y, ang in WOODPILES:
        _woodpile(m, x, y, ang, r)
    for p0, p1 in CLOTHESLINES:
        _clothesline(m, p0, p1, r)


def place(cell):
    r = rng(cell, "place")
    for n, x, y, rot in (
        ("furniture/postbox", -4560.3, -2979.6, 350),    # gate of w176936069
        ("furniture/bin_steel", -4548.3, -2841.2, 80),   # where the south drives meet the street
        ("furniture/bin_steel", -4549.6, -2951.0, 260),  # by w489162293
        ("furniture/bench", -4478.5, -2872.0, 15),       # quiet spot by the brook
    ):
        yield n, x, y, ground(x, y), rot + r.uniform(-6, 6), 0.95 + 0.1 * r.random()