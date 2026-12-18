"""Cell c-2_28 (Lyulin 7 north: blk. 710/711/711A/712, the MIN Super and the
"При Иван" market court, the big box on бул. Царица Йоанна): worn paved
ribbons through the courts, a dirt lane behind the small shops, two market
stalls on the market court, one clothes line in the blk.712 court."""
import math
import shapely
from shapely.geometry import LineString, box as sbox
from ks import D, ground, rng, cell_box
from ks import roads as R

PAVE_Z = 0.13
UNPAVE_Z = 0.02
GRASS_Z = 0.06

PATHS = [
    ([(-2146, 4008), (-2138, 4016), (-2130, 4022)], 2.0, "#c6c2b8"),      # gap blk.710 / 711A -> blk.711
    ([(-2164.2, 4071.5), (-2161.2, 4075.5), (-2158.2, 4079.4)], 5.0, "#c9c5bb"),  # market court "При Иван" (along the shutter wall)
    ([(-2160, 4062), (-2150, 4068), (-2142, 4072)], 2.0, "#c4c0b6"),      # MIN Super -> market court
    ([(-2150, 4100), (-2142, 4106), (-2136, 4112)], 2.0, "#c8c4ba"),      # blk.712 court
    ([(-2040, 4122), (-2032, 4116), (-2024, 4110)], 2.0, "#c5c1b7"),      # big box -> parking apron
]
DIRT = [
    ([(-2186, 4064), (-2178, 4066), (-2170, 4068)], 2.0, "#b0a48e"),      # behind MIN Super / sheds
    ([(-2146, 4150), (-2138, 4154), (-2130, 4156)], 2.0, "#cfc4ac"),      # behind the roofed hall
]
CLOTHESLINES = [
    ((-2156.5, 4091.5), (-2151.5, 4094.5)),
]
# market stalls on the court, in front of the shutter wall (edge facing Йордан Антонов)
STALLS = [
    (-2163.2, 4074.0, 53),
    (-2160.3, 4077.8, 53),
]
FABRIC = ("#c9c2b4", "#aeb6bd", "#c4b8a8", "#9aa7a0", "#b9a8a0", "#d3cec2")
AWNING = ("#a06a4a", "#5f7482", "#75774e")
PATCH_DARK = ("#b2aea4", "#a8a49a", "#9d998f")
PATCH_LIGHT = ("#d6d2c8", "#dedad0")


def _neighbours(cell):
    s, rest = cell[2:].split("_")
    c, r = int(s), int(rest)
    return [f"c{c + dc}_{r + dr}" for dc, dr in ((0, 0), (-1, 0), (1, 0), (0, -1), (0, 1))]


def _free(cell):
    x0, y0, x1, y1 = cell_box(cell).bounds
    free = sbox(x0 + 1, y0 + 1, x1 - 1, y1 - 1)
    bad = []
    for c in _neighbours(cell):
        for b in D.in_cell("buildings", c):
            bad.append(shapely.Polygon(b["ring"]).buffer(1.5))
        for rd in D.in_cell("roads", c):
            if rd["kind"] in ("footway", "path"):
                continue
            bad.append(LineString(rd["pts"]).buffer(rd.get("width", 4) / 2 + 0.7))
        for a in D.in_cell("areas", c):
            k = (a.get("tags") or {}).get("amenity") or a.get("kind")
            if k in ("parking", "fuel"):
                g = a.get("geom") or a.get("polygon")
                if g is not None:
                    bad.append(shapely.shape(g) if not isinstance(g, shapely.Geometry) else g)
    if bad:
        free = free.difference(shapely.union_all(bad))
    return free


def _ribbon(m, free, pts, w, mat, dz, tint, step, r, patches, patch_cols):
    g = LineString(pts).buffer(w / 2, cap_style=1, join_style=1).intersection(free)
    if g.is_empty or g.area < 0.5:
        return
    m.drape(mat, g, dz, step, tint)
    if not patches:
        return
    line = LineString(pts)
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


def _stall(m, x, y, rot, r):
    """Market stall: 2.4 x 1.2 table on four legs, striped awning on two poles."""
    a = math.radians(rot)
    ca, sa = math.cos(a), math.sin(a)

    def P(u, v):
        return (x + u * ca - v * sa, y + u * sa + v * ca)

    gz = ground(x, y)
    # table top 0.9 high
    ring = [P(-1.2, -0.6), P(1.2, -0.6), P(1.2, 0.6), P(-1.2, 0.6)]
    m.prism("wood", ring, gz + 0.75, gz + 0.82)
    for u, v in ((-1.1, -0.5), (1.1, -0.5), (1.1, 0.5), (-1.1, 0.5)):
        px, py = P(u, v)
        m.tube("metal_dark", [(px, py, gz), (px, py, gz + 0.75)], 0.03, 5, "#5d5a54")
    # crates of fruit on the table
    for i in range(3):
        u = -0.8 + i * 0.8
        px, py = P(u, 0.0)
        m.box("plastic", (px, py, gz + 0.82), (0.35, 0.28, 0.16), rot=rot,
              color=("#9d5a44", "#6f6f42", "#a8823f")[i])
    # awning poles + cloth
    for u in (-1.2, 1.2):
        px, py = P(u, 0.55)
        m.tube("metal_dark", [(px, py, gz), (px, py, gz + 2.2)], 0.035, 5, "#5d5a54")
    col = r.choice(AWNING)
    p0, p1 = P(-1.3, 0.6), P(1.3, 0.6)
    p2, p3 = P(1.3, -0.7), P(-1.3, -0.7)
    z0 = gz + 2.2
    m.quad("fabric", (p0[0], p0[1], z0), (p1[0], p1[1], z0),
           (p2[0], p2[1], z0 - 0.35), (p3[0], p3[1], z0 - 0.35), col)
    m.quad("fabric", (p0[0], p0[1], z0), (p3[0], p3[1], z0 - 0.35),
           (p3[0], p3[1], z0 - 0.5), (p0[0], p0[1], z0 - 0.15), col)


def build(cell, m, lod):
    if lod > 1:
        return
    r = rng(cell, "court")
    step = 4 if lod == 0 else 16
    fine = lod == 0
    free = _free(cell)
    for pts, w, tint in PATHS:
        _ribbon(m, free, pts, w, "paving_slab", PAVE_Z, tint, step, r, fine, PATCH_DARK + PATCH_LIGHT)
    for pts, w, tint in DIRT:
        _ribbon(m, free, pts, w, "gravel", UNPAVE_Z, tint, step, r, fine, ("#a89c86", "#d8ceb8"))
    if fine:
        for p0, p1 in CLOTHESLINES:
            _clothesline(m, p0, p1, r)
        for x, y, rot in STALLS:
            _stall(m, x, y, rot, r)


def place(cell):
    r = rng(cell, "place")
    for n, x, y, rot, dz in (
        ("furniture/bench", -2140.0, 4020.0, 30, PAVE_Z),      # blk.711 foot
        ("furniture/bench_iron", -2165.5, 4072.5, 53, PAVE_Z),  # market court, by the stalls
        ("furniture/bin_steel", -2136.0, 4022.0, 0, PAVE_Z),
        ("furniture/bin_steel", -2168.0, 4070.0, 0, GRASS_Z),
        ("furniture/bin_steel", -2056.0, 4120.0, 0, GRASS_Z),   # big box apron
        ("furniture/bin_steel", -2144.0, 4100.0, 0, GRASS_Z),   # blk.712 court
    ):
        yield n, x, y, ground(x, y) + dz, rot + r.uniform(-6, 6), 0.9 + 0.2 * r.random()