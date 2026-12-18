"""c-3_07 (Овча купел 1, бл. 40 and theDragoman/Бързарица side streets).

What the generic modules leave empty, filled here:
  - the blk 40 courtyard between the two 8-floor slabs: paved aprons at the stair
    entrances, benches, waste containers, flower beds, worn paths;
  - the yard of KG "Ласка" (Драгоман 26/26А): low fence with a gate, sand box,
    play equipment (props), paths from the gate to the doors, parent bench;
  - the Бързарица 19А/19Б courtyard: paths, bench, containers;
  - the 74 m garage row: forecourt path, parked cars (props), clothes lines, bins;
  - Dragoman street houses: worn gate paths and small front flower beds.
lod 1 keeps only the main paths (flat, cheap)."""
import math
import shapely
from shapely.geometry import LineString, Point, box as SBox
from shapely.ops import unary_union
from ks import D, ground, rng, surfaces

CELL = SBox(-2400, -200, -2200, 0)
PAV = 0.15          # our paving lies >= 2 cm above yard (0.06) / pavement (0.13)
BED = 0.12          # flower beds on grass
FENCE_H = 0.95      # kg yard fence
KINDER = ("w1241298403", "w1241298404")


def _clip(g):
    return g.intersection(CELL) if g and not g.is_empty else g


def _strip(m, pts, w, mat="paving", dz=PAV):
    g = _clip(LineString(pts).buffer(w / 2, cap_style=2, join_style=2))
    if g is None or g.is_empty or g.area < 0.5:
        return
    m.drape(mat, g, dz, step=2)


def _pad(m, poly, mat="paving_slab", dz=PAV, color=None):
    g = _clip(poly)
    if g is None or g.is_empty or g.area < 0.5:
        return
    m.drape(mat, g, dz, step=2, color=color)


FLOWERS = ["#b04a4a", "#c9a13b", "#d8d3c8", "#7a5aa0", "#c96a3b", "#a83a5a", "#c2b04a"]


def _clump(m, x, y, z, w, h, color):
    for rot in (0, math.pi / 2):
        ca, sa = math.cos(rot), math.sin(rot); dx, dy = ca * w / 2, sa * w / 2
        m.quad("plastic", (x - dx, y - dy, z), (x + dx, y + dy, z), (x + dx, y + dy, z + h), (x - dx, y - dy, z + h), color=color)


def _bed(m, x, y, w, h, r, n=10):
    """small front flower bed: soil, kerb stones, flower clumps"""
    g = SBox(x - w / 2, y - h / 2, x + w / 2, y + h / 2)
    if not CELL.contains(g):
        return
    m.drape("soil", g, BED, step=2)
    for k in range(n):
        cx, cy = r.uniform(x - w / 2 + .3, x + w / 2 - .3), r.uniform(y - h / 2 + .3, y + h / 2 - .3)
        _clump(m, cx, cy, ground(cx, cy) + BED, r.uniform(.45, .8), r.uniform(.2, .38), r.choice(FLOWERS))


def _aprons(m, bid, cap=10, w=2.6, d=2.4):
    """paved pads in front of the stair entrances of one block"""
    b = D.by_id[bid]
    n = 0
    for e in b.get("entrances") or []:
        i, at = e.get("edge"), e.get("at")
        if i is None or n >= cap:
            continue
        r = b["ring"]
        p, q = r[i], r[(i + 1) % len(r)]
        L = math.hypot(q[0] - p[0], q[1] - p[1]) or 1
        ux, uy = (q[0] - p[0]) / L, (q[1] - p[1]) / L
        nx, ny = uy, -ux                      # outward (ring ccw)
        cx, cy = p[0] + ux * at + nx * d / 2, p[1] + uy * at + ny * d / 2
        rot = math.degrees(math.atan2(uy, ux))
        poly = shapely.affinity.rotate(SBox(-w / 2, -d / 2, w / 2, d / 2), rot, origin=(0, 0))
        poly = shapely.affinity.translate(poly, cx, cy)
        _pad(m, poly, "paving_slab", PAV)
        n += 1


def _fence_run(m, p, q, h=FENCE_H, mat="metal_dark", posts=True, gate=None):
    """thin fence: one quad per side + top rail; optional gate gap (t = 0..1 along p->q)"""
    z = ground(*p)
    segs = [(p, q)]
    if gate:
        t0, t1 = gate
        a = (p[0] + (q[0] - p[0]) * t0, p[1] + (q[1] - p[1]) * t0)
        b = (p[0] + (q[0] - p[0]) * t1, p[1] + (q[1] - p[1]) * t1)
        segs = [(p, a), (b, q)]
    for (s, e) in segs:
        zs, ze = ground(*s), ground(*e)
        m.quad(mat, (*s, zs), (*e, ze), (*e, ze + h), (*s, zs + h))
        m.quad(mat, (*s, zs + h), (*e, ze + h), (*e, ze + h + 0.06), (*s, zs + h + 0.06))
        if posts:
            n = max(1, int(math.dist(s, e) / 2.5))
            for k in range(n + 1):
                t = k / n
                x, y = s[0] + (e[0] - s[0]) * t, s[1] + (e[1] - s[1]) * t
                zz = ground(x, y)
                m.box("metal_dark", (x, y, zz + (h + 0.1) / 2), (0.09, 0.09, h + 0.1), bottom=False)


def build(cell, m, lod):
    r = rng(cell, "cells3_07")
    main = lod <= 1

    # ---- blk 40 courtyard: aprons at every staircase, paved court by the middle entrance
    for bid in ("w167325868", "w167325864"):
        _aprons(m, bid, cap=14 if not main else 6)
    _pad(m, SBox(-2384, -118, -2370, -104), "paving_slab", PAV)          # court between the slabs
    if main:
        _strip(m, [(-2377, -111), (-2360, -100), (-2340, -84)], 2.2)     # link to the mapped path
        _strip(m, [(-2390, -150), (-2377, -130), (-2377, -111)], 2.2)

    # ---- KG "Ласка" yard: fence, gate, sand box, paths.
    # Dragoman runs diagonally through (-2220,-177)/(-2275,-186); the fence follows
    # it 2.5 m north, and house w174906531 splits the yard, so the play area is the
    # strip between the KG buildings and that house (x -2231..-2224).
    f_se = ((-2262, -179), (-2207, -170.5))   # parallel to the Dragoman kerb, 4 m clear
    f_e = ((-2207, -170.5), (-2207, -116))    # east edge
    f_n = ((-2256, -116), (-2207, -116))      # north edge (stops clear of the Люлинска падина road)
    _fence_run(m, *f_se, gate=(0.45, 0.58), posts=not main)
    _fence_run(m, *f_e, posts=not main)
    _fence_run(m, *f_n, posts=not main)
    _strip(m, [(-2233, -174), (-2232, -164), (-2233, -150), (-2235, -140), (-2236, -130)], 1.8)   # gate -> doors
    _strip(m, [(-2232, -164), (-2237, -163)], 1.6)
    _pad(m, SBox(-2231, -152, -2224, -140), "paving", PAV)                           # yard hard
    sand = SBox(-2230, -147.5, -2225.5, -143)
    m.drape("sand", sand, 0.10, step=2)
    for (p, q) in (((-2230, -147.5), (-2225.5, -147.5)), ((-2230, -143), (-2225.5, -143)),
                   ((-2230, -147.5), (-2230, -143)), ((-2225.5, -147.5), (-2225.5, -143))):
        z = ground(*p)
        m.box("wood", ((p[0] + q[0]) / 2, (p[1] + q[1]) / 2, z + 0.16), (math.dist(p, q), 0.12, 0.14),
              rot=math.degrees(math.atan2(q[1] - p[1], q[0] - p[0])), color="#8a6f52")
    for (bx, by) in ((-2250, -174.5), (-2242, -174.5), (-2234, -174.5)):
        _bed(m, bx, by, 5.5, 1.6, r, n=5 if main else 10)

    # ---- Бързарица 19А/19Б: the two L-slabs leave a paved court wedge between them
    # (x -2293..-2280, y -88..-81 is open); no road fronts it, so it is a quiet court.
    _pad(m, SBox(-2293, -88, -2280, -81), "paving_slab", PAV)
    if not main:
        _strip(m, [(-2293, -84.5), (-2304, -84)], 1.6)          # west exit into the block
        _bed(m, -2288, -91, 4.0, 1.5, r, n=8)

    # ---- garage row (74 m) forecourt
    g = D.by_id["w312687571"]
    rp = g["ring"]
    # longest edge = the front (facing the service road to the NE)
    best = max(range(len(rp)), key=lambda i: math.dist(rp[i], rp[(i + 1) % len(rp)]))
    p, q = rp[best], rp[(best + 1) % len(rp)]
    L = math.dist(p, q)
    nx, ny = (q[1] - p[1]) / L, -(q[0] - p[0]) / L       # one of the two normals
    mid = ((p[0] + q[0]) / 2, (p[1] + q[1]) / 2)
    # pick the normal that points away from the building centre
    if nx * (mid[0] - g["centre"][0]) + ny * (mid[1] - g["centre"][1]) < 0:
        nx, ny = -nx, -ny
    _strip(m, [(p[0] + nx * 2.2, p[1] + ny * 2.2), (q[0] + nx * 2.2, q[1] + ny * 2.2)], 2.6, "paving", PAV)
    # clothes lines between two garage pairs
    for t in (0.22, 0.55, 0.8):
        cx, cy = p[0] + (q[0] - p[0]) * t + nx * 3.4, p[1] + (q[1] - p[1]) * t + ny * 3.4
        z = ground(cx, cy)
        ax, ay = -(q[1] - p[1]) / L, (q[0] - p[0]) / L
        for s in (-2.6, 2.6):
            m.box("metal", (cx + ax * s, cy + ay * s, z + 1.1), (0.06, 0.06, 2.2), bottom=False)
        m.tube("metal_dark", [(cx - ax * 2.6, cy - ay * 2.6, z + 2.1), (cx + ax * 2.6, cy + ay * 2.6, z + 2.1)], 0.012, 4)
        for k, col in enumerate(("#c8c2b4", "#7d8894", "#b06a5a")):
            u0 = -1.8 + k * 1.3
            m.quad("fabric", (cx + ax * u0, cy + ay * u0, z + 2.0), (cx + ax * (u0 + 0.9), cy + ay * (u0 + 0.9), z + 2.0),
                   (cx + ax * (u0 + 0.9), cy + ay * (u0 + 0.9), z + 1.1), (cx + ax * u0, cy + ay * u0, z + 1.1), color=col)

    # ---- kiosk + Evolink forecourt
    _pad(m, SBox(-2372, -60, -2358, -50), "paving_slab", PAV)
    _strip(m, [(-2365, -50), (-2360, -40), (-2350, -30)], 1.8)

    # ---- Dragoman street houses: gate paths + beds
    for bid, (gx, gy), (sx, sy) in (
            ("w174767227", (-2258, -193), (-2258, -186)),      # Драгоман 13
            ("w397712724", (-2201, -185), (-2205, -180)),      # Драгоман 11А
            ("w174767238", (-2217, -193), (-2222, -187))):     # Маньово бърдо 27
        if main:
            _strip(m, [(gx, gy), (sx, sy)], 1.4, "gravel", 0.03)
    if not main:
        for (bx, by) in ((-2262, -192), (-2196, -186), (-2222, -192), (-2372, -180)):
            _bed(m, bx, by, 4.5, 1.5, r, n=5)


def place(cell):
    r = rng(cell, "place3_07")
    # KG yard equipment (the strip between the KG buildings and house w174906531)
    yield "furniture/swing", -2228, -154, ground(-2228, -154), 200, 1.0
    yield "furniture/slide", -2225.5, -151, ground(-2225.5, -151), 160, 1.0
    yield "furniture/climbing_frame", -2229.5, -138, ground(-2229.5, -138), 20, 1.0
    yield "furniture/seesaw", -2226.5, -136.5, ground(-2226.5, -136.5), 90, 1.0
    # benches: kg gate, blk40 court, Бързарица court, wood
    for (x, y, a) in ((-2238.5, -173.5, 160), (-2229.5, -172.5, 160), (-2377, -112, 0), (-2381, -106, 90),
                      (-2287, -84, 45), (-2330, -160, 200), (-2318, -140, 20)):
        yield "furniture/bench", x, y, ground(x, y), a, 1.0
    # waste: container groups by the slab entrances, bins on the street
    for (x, y, a) in ((-2374, -110, 0), (-2375.5, -112.5, 0), (-2379, -108, 30), (-2368, -76, 30),
                      (-2295, -57, 60), (-2263, -105, 60)):
        yield "furniture/container", x, y, ground(x, y), a, 1.0
    for (x, y) in ((-2231.5, -172.8), (-2377, -116), (-2282, -86.5), (-2352, -33)):
        yield "furniture/bin_steel", x, y, ground(x, y), r.uniform(0, 360), 1.0
    # cars: garage row front + visitor bays at blk 40
    g = D.by_id["w312687571"]
    rp = g["ring"]
    best = max(range(len(rp)), key=lambda i: math.dist(rp[i], rp[(i + 1) % len(rp)]))
    p, q = rp[best], rp[(best + 1) % len(rp)]
    L = math.dist(p, q)
    nx, ny = (q[1] - p[1]) / L, -(q[0] - p[0]) / L
    if nx * ((p[0] + q[0]) / 2 - g["centre"][0]) + ny * ((p[1] + q[1]) / 2 - g["centre"][1]) < 0:
        nx, ny = -nx, -ny
    rot = math.degrees(math.atan2(q[1] - p[1], q[0] - p[0]))
    cars = ("punto", "hatch", "logan", "wagon", "compact", "suzuki", "vaz")
    for k, t in enumerate((0.12, 0.3, 0.47, 0.66, 0.85)):
        x = p[0] + (q[0] - p[0]) * t + nx * 4.6
        y = p[1] + (q[1] - p[1]) * t + ny * 4.6
        if not CELL.buffer(-4).contains(Point(x, y)):
            continue
        yield "vehicles/" + cars[k % len(cars)], x, y, ground(x, y), rot + r.uniform(-3, 3), 1.0
    for (x, y, a) in ((-2372, -116, 20), (-2376, -121, 20), (-2389, -104, 110)):
        yield "vehicles/hatch", x, y, ground(x, y), a, 1.0
    # bollards at the kg gate (flanking it, outside the Dragoman lane) and the kiosk
    for (x, y) in ((-2237.8, -175.4), (-2229.6, -174.2), (-2370, -59), (-2360, -59)):
        yield "furniture/bollard", x, y, ground(x, y), 0, 1.0