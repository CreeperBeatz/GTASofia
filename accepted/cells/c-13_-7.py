"""Cell c-13_-7 (Витошки бор / Утро / Смрика / Изгрев): the villa heart of the
district. Drives from the street to almost every house, a paved court with
bins and a bench at the Витошки бор dead end where бл.13 / 17 / 19 stand, the
worn centre of the unpaved track around the fallow common, plus the usual
yard things: clothes lines, vegetable plots, woodpiles."""
import math
import shapely
from shapely.geometry import LineString, box as sbox
from ks import D, ground, rng, surfaces
from ks import roads as R

DRIVE_Z = 0.15
COURT_Z = 0.14        # court slabs: 1 cm above the pavement, never coplanar
WORN_Z = 0.06         # worn centre of the dirt track, above the 0.02 path
PLOT_Z = 0.10

# road edge -> house side, width, material, tint
DRIVES = [
    ((-4323.6, -2991.9), (-4302.3, -2992.7), 2.6, "concrete", "#b2ada3"),   # w398432902
    ((-4323.5, -2990.0), (-4315.9, -2990.3), 2.6, "concrete", "#b6b1a7"),   # Витошки бор 23
    ((-4245.4, -3005.3), (-4259.6, -2991.9), 3.0, "concrete", "#ada89e"),   # Къпина 26
    ((-4236.0, -2995.4), (-4241.8, -2990.0), 3.0, "concrete", "#b0aba1"),   # Къпина 24
    ((-4323.0, -2976.5), (-4313.1, -2976.8), 2.4, "gravel", "#c2b8a2"),     # Витошки бор 21
    ((-4225.1, -2983.9), (-4237.6, -2972.1), 2.6, "concrete", "#b4afa5"),
    ((-4199.5, -2956.1), (-4203.1, -2952.9), 2.6, "concrete", "#b2ada3"),   # Къпина 22
    ((-4321.8, -2942.1), (-4318.6, -2942.3), 2.8, "concrete", "#b6b1a7"),   # Витошки бор 19
    ((-4232.3, -2919.3), (-4242.8, -2926.5), 2.6, "concrete", "#b0aba1"),
    ((-4321.2, -2927.4), (-4317.7, -2927.6), 2.8, "concrete", "#b4afa5"),   # Витошки бор 17
    ((-4227.5, -2918.8), (-4220.8, -2921.5), 2.6, "concrete", "#b2ada3"),   # Смрика 30
    ((-4320.9, -2916.7), (-4319.4, -2916.6), 2.8, "concrete", "#b6b1a7"),   # Витошки бор 13
    ((-4232.7, -2917.1), (-4242.6, -2914.6), 2.6, "concrete", "#ada89e"),   # Смрика 28
    ((-4302.6, -2876.4), (-4302.6, -2896.6), 2.4, "gravel", "#c5bba5"),
    ((-4272.7, -2868.2), (-4262.4, -2888.7), 2.6, "concrete", "#b0aba1"),
    ((-4213.6, -2884.4), (-4206.4, -2888.0), 2.6, "concrete", "#b4afa5"),   # Смрика 20
    ((-4289.0, -2875.3), (-4287.7, -2878.8), 2.4, "gravel", "#c2b8a2"),
    ((-4307.5, -2871.0), (-4307.5, -2863.9), 2.8, "concrete", "#b2ada3"),   # Утро 22
    ((-4235.1, -2849.4), (-4234.5, -2850.6), 2.8, "concrete", "#b6b1a7"),   # Утро 24
    ((-4258.5, -2855.1), (-4259.7, -2852.7), 2.4, "concrete", "#b0aba1"),
    ((-4308.3, -2825.5), (-4308.2, -2836.1), 2.4, "gravel", "#c5bba5"),
    ((-4250.9, -2851.3), (-4258.3, -2836.6), 2.6, "concrete", "#b4afa5"),
    ((-4305.1, -2822.0), (-4284.6, -2815.6), 2.4, "gravel", "#c2b8a2"),
    ((-4318.5, -2820.2), (-4318.5, -2815.3), 2.4, "gravel", "#c5bba5"),
    ((-4232.4, -2819.9), (-4223.1, -2813.4), 2.6, "concrete", "#b2ada3"),   # Изгрев 17
    ((-4306.3, -2820.5), (-4301.3, -2812.1), 2.4, "gravel", "#c2b8a2"),     # Витошки бор 18
]

# the paved court at the dead end of Витошки бор, in front of бл.13 / 17 / 19
COURT = [(-4327.5, -2947.0), (-4303.0, -2947.0), (-4303.0, -2907.0), (-4327.5, -2907.0)]

CLOTHESLINES = [
    ((-4296.5, -2856.5), (-4293.0, -2858.5)),   # east yard of Утро 22
    ((-4290.0, -2808.0), (-4286.5, -2810.0)),   # yard of Витошки бор 18
]

PLOTS = [
    (-4313.0, -2817.5, 7.0, 5.0, 6),            # south yard of Витошки бор
    (-4301.5, -2832.5, 6.0, 4.5, -5),
    (-4285.5, -2821.5, 7.0, 5.0, 4),
]
WOODPILES = [(-4311.0, -2814.5, 0.3), (-4296.0, -2819.0, -0.5)]

FABRIC = ("#c9c2b4", "#aeb6bd", "#c4b8a8", "#9aa7a0", "#b9a8a0", "#d3cec2")
PATCH_DARK = ("#a5a199", "#9c988f", "#a8a094")
PATCH_LIGHT = ("#c4c0b6", "#cbc7bd")
GRAVEL_DARK = ("#b3a88f", "#aa9f88")
GRAVEL_LIGHT = ("#cfc5ad", "#d6ccb6")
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
    r = rng(cell, "viti")
    zone, lane = _zone(cell), R._lane_area(.3)
    for p0, p1, w, mat, tint in DRIVES:
        _ribbon(m, (p0, p1), w, mat, tint, DRIVE_Z, zone, lane, r)
    # court at the dead end: slabs, minus the buildings themselves
    houses = shapely.union_all([shapely.Polygon(b.ring) for b in D.in_cell("buildings", cell)])
    court = _cut(shapely.Polygon(COURT).difference(houses.buffer(.15)), zone, lane)
    if court is not None:
        m.drape("paving_slab", court, COURT_Z, 4, "#c6c2b8")
        for _ in range(6):
            cx = r.uniform(court.bounds[0] + 2, court.bounds[2] - 2)
            cy = r.uniform(court.bounds[1] + 2, court.bounds[3] - 2)
            s = r.uniform(.8, 2.2)
            patch = shapely.box(cx - s, cy - s * .7, cx + s, cy + s * .7).intersection(court)
            if not patch.is_empty and patch.area > .4:
                m.drape("paving_slab", patch, COURT_Z + 0.02, 2, r.choice(PATCH_DARK + PATCH_LIGHT))
    # worn centre of the unpaved track around the common
    sf = surfaces(cell)
    g = sf.get("path_unpaved")
    if g is not None and not g.is_empty:
        parts = [p for p in (g.geoms if g.geom_type.startswith("Multi") else [g])]
        big = max(parts, key=lambda p: p.area)
        if big.area > 300:
            worn = _cut(big.buffer(-1.2).buffer(.9, join_style=2), zone, lane)
            if worn is not None:
                m.drape("gravel", worn, WORN_Z, 4, "#c9bfa9")
                for _ in range(8):
                    cx = r.uniform(worn.bounds[0], worn.bounds[2])
                    cy = r.uniform(worn.bounds[1], worn.bounds[3])
                    s = r.uniform(1.0, 3.0)
                    patch = shapely.box(cx - s, cy - s * .6, cx + s, cy + s * .6).intersection(worn)
                    if not patch.is_empty and patch.area > .5:
                        m.drape("gravel", patch, WORN_Z + 0.02, 2, r.choice(GRAVEL_DARK + GRAVEL_LIGHT))
    for x, y, w, h, ang in PLOTS:
        _plot(m, x, y, w, h, ang, PLOT_Z, r)
    for x, y, ang in WOODPILES:
        _woodpile(m, x, y, ang, r)
    for p0, p1 in CLOTHESLINES:
        _clothesline(m, p0, p1, r)


def place(cell):
    r = rng(cell, "place")
    for n, x, y, rot in (
        ("furniture/bin_steel", -4301.5, -2927.5, 0),      # blk.17, east side
        ("furniture/bin_steel", -4303.8, -2941.5, 0),      # blk.19, east side
        ("furniture/bin_steel", -4305.5, -2915.5, 0),      # blk.13, east side
        ("furniture/bench_iron", -4329.6, -2929.4, 250),   # court, under the tree
        ("furniture/postbox", -4322.6, -2990.6, 270),      # Витошки бор 23 gate
        ("furniture/bench", -4351.2, -2956.0, 100),        # common, under the tree
        ("furniture/bin_steel", -4329.8, -2951.8, 180),    # track entrance by the road
    ):
        yield n, x, y, ground(x, y), rot + r.uniform(-6, 6), 0.95 + 0.1 * r.random()