"""Cell c-13_-8 (the Къпина / Витошки бор corner): concrete driveways from the
street up to the three villas and across to the garage-and-shed pair with one
shared apron, the damp gravel beds of the brooks running down the west slope,
and the small yard things Sofia villas actually have - clothes lines, two
vegetable plots, a woodpile, a post box by the gate."""
import math
import shapely
from shapely.geometry import LineString, box as sbox
from ks import D, ground, rng
from ks import roads as R

DRIVE_Z = 0.15        # driveways: 2 cm above the 0.13 pavement, never coplanar
APRON_Z = 0.12        # garage apron: above the terrain module's 0.08 apron
PLOT_Z = 0.10
STREAM_Z = 0.075      # damp gravel of the brook beds: above the 0.06 grass drape

# road edge -> house side, width, material, tint (from the kerb to the gate)
DRIVES = [
    ((-4316.0, -3022.7), (-4313.5, -3014.7), 2.8, "concrete", "#b2ada3"),   # w176844698
    ((-4297.5, -3028.5), (-4291.7, -3010.1), 2.8, "concrete", "#b6b1a7"),   # w398432893
    ((-4257.4, -3018.0), (-4268.9, -3007.1), 3.0, "concrete", "#ada89e"),   # w176844671
    ((-4253.0, -3015.0), (-4252.0, -3009.0), 3.0, "concrete", "#b0aba1"),   # garage pair, from Къпина
]
# one apron for the garage (m1574616990) and the shed (m1575016994)
APRON = [(-4258.1, -3008.4), (-4254.6, -3014.3), (-4249.8, -3011.6),
         (-4246.0, -3008.2), (-4249.3, -3001.0), (-4254.9, -3003.6)]

# the two brooks of the west slope (data lines; clipped where a street crosses)
STREAMS = [
    [(-4353.0, -3196.1), (-4353.9, -3190.5), (-4358.2, -3151.9), (-4352.9, -3112.5), (-4349.4, -3087.1), (-4351.3, -3060.0)],
    [(-4280.2, -3155.1), (-4285.5, -3135.5), (-4298.2, -3130.5), (-4302.4, -3110.8), (-4319.8, -3104.0), (-4332.3, -3089.3), (-4345.3, -3072.2), (-4351.3, -3060.0), (-4360.0, -3042.6), (-4383.5, -3028.3), (-4393.2, -3017.8), (-4414.5, -3009.7)],
]

CLOTHESLINES = [
    ((-4310.5, -3019.0), (-4306.5, -3021.5)),   # yard of w176844698, east of the drive
    ((-4288.5, -3015.5), (-4284.5, -3017.0)),   # yard of w398432893
]

# vegetable plots: (x, y, w, h, angle deg)
PLOTS = [
    (-4289.5, -3018.5, 7.0, 5.0, 8),            # w398432893, south of the house
    (-4320.5, -3019.5, 6.0, 4.5, -12),          # w176844698, west of the drive
]
WOODPILE = (-4259.5, -3006.5, 0.5)             # x, y, angle: west of the garage, off the street

FABRIC = ("#c9c2b4", "#aeb6bd", "#c4b8a8", "#9aa7a0", "#b9a8a0", "#d3cec2")
PATCH_DARK = ("#a5a199", "#9c988f", "#a8a094")
PATCH_LIGHT = ("#c4c0b6", "#cbc7bd")
DAMP = ("#8f887a", "#847d70", "#98917f")
SOIL = "#8a7658"
FURROW = "#6f5f47"


def _zone(cell):
    x0, y0, x1, y1 = D.cells[cell]["bounds"]
    return sbox(x0 - 2, y0 - 2, x1 + 2, y1 + 2)


def _cut(g, zone, lane):
    """Inside the cell (+-2 m) and off the carriageway."""
    q = g.intersection(zone)
    if not lane.is_empty:
        q = q.difference(lane)
    return q if (q is not None and not q.is_empty and q.area > .3) else None


def _ribbon(m, pts, w, mat, tint, dz, zone, lane, r):
    """A worn drive: the ribbon, then a few darker / lighter pours on top."""
    (x0, y0), (x1, y1) = pts
    L = math.hypot(x1 - x0, y1 - y0) or 1.0
    nx, ny = -(y1 - y0) / L, (x1 - x0) / L
    k = r.uniform(-.9, .9)                       # no drive is a ruler-straight line
    line = LineString([(x0, y0), ((x0 + x1) / 2 + nx * k, (y0 + y1) / 2 + ny * k), (x1, y1)])
    q = _cut(line.buffer(w / 2, cap_style=1, join_style=1), zone, lane)
    if q is None:
        return
    m.drape(mat, q, dz, 3, tint)
    for _ in range(max(2, int(L / 12))):
        p = line.interpolate(r.random() * line.length)
        s = r.uniform(0.8, 2.0)
        a = r.uniform(0, math.pi)
        ca, sa = math.cos(a), math.sin(a)
        poly = shapely.Polygon([(p.x + s * (dx * ca - dy * sa), p.y + s * (dx * sa + dy * ca))
                                for dx, dy in ((-0.5, -0.4), (0.5, -0.5), (0.5, 0.45), (-0.45, 0.5))]).intersection(q)
        if poly.is_empty or poly.area < .4:
            continue
        m.drape(mat, poly, dz + 0.02, 2, r.choice(PATCH_DARK + PATCH_LIGHT))


def _plot(m, x, y, w, h, ang, dz, r):
    a = math.radians(ang)
    ca, sa = math.cos(a), math.sin(a)
    q = shapely.Polygon([(x + u * ca - v * sa, y + u * sa + v * ca)
                         for u, v in ((-w / 2, -h / 2), (w / 2, -h / 2), (w / 2, h / 2), (-w / 2, h / 2))])
    m.drape("soil", q, dz, 3, SOIL)
    for i in range(3):                            # three dark furrows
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
    r = rng(cell, "kapina")
    zone, lane = _zone(cell), R._lane_area(.3)
    for p0, p1, w, mat, tint in DRIVES:
        _ribbon(m, (p0, p1), w, mat, tint, DRIVE_Z, zone, lane, r)
    apron = _cut(shapely.Polygon(APRON), zone, lane)
    if apron is not None:
        m.drape("concrete", apron, APRON_Z, 4, "#a9a59d")
        for _ in range(3):
            cx, cy = r.uniform(-4256, -4248), r.uniform(-3012, -3004)
            s = r.uniform(.4, 1.0)
            m.drape("concrete", shapely.box(cx - s, cy - s * .7, cx + s, cy + s * .7), APRON_Z + 0.02, 2,
                    r.choice(("#8f8b83", "#b6b2aa")))
    for pts in STREAMS:
        damp = _cut(LineString(pts).buffer(1.7, cap_style=2), zone, lane)
        if damp is None:
            continue
        m.drape("gravel", damp, STREAM_Z, 4, r.choice(DAMP))
        for _ in range(max(3, int(LineString(pts).length / 25))):
            p = LineString(pts).interpolate(r.random() * LineString(pts).length)
            s = r.uniform(.7, 1.6)
            wet = shapely.box(p.x - s, p.y - s * .6, p.x + s, p.y + s * .6).intersection(damp)
            if not wet.is_empty and wet.area > .3:
                m.drape("gravel", wet, STREAM_Z + 0.02, 2, r.choice(DAMP))
    for x, y, w, h, ang in PLOTS:
        _plot(m, x, y, w, h, ang, PLOT_Z, r)
    _woodpile(m, *WOODPILE, r)
    for p0, p1 in CLOTHESLINES:
        _clothesline(m, p0, p1, r)


def place(cell):
    r = rng(cell, "place")
    for n, x, y, rot in (
        ("furniture/postbox", -4295.8, -3026.8, 215),    # by the gate of w398432893
        ("furniture/bin_steel", -4245.8, -3003.2, 40),   # garage pair, by the shed
    ):
        yield n, x, y, ground(x, y), rot + r.uniform(-6, 6), 0.95 + 0.1 * r.random()