"""c-4_38: the Nestle Bulgaria plant yard (former food factory, now inside the Lyulin blocks).
What the generic modules leave empty here: the big bare/yard fields between the halls have no worn paths,
the entrance drive has no guard house or barrier, the warehouses have no container row and no parked work
vans, and the office / shop row has no hedges, benches or lamps. All of that is added here, nothing moves."""
import math
import numpy as np
import shapely
from shapely.geometry import LineString, Point, Polygon
from ks import D, ground, rng, surfaces
from ks import roads as R

SHEET = ["#6e7d84", "#7c6a54", "#8a5f43", "#5f6a6e", "#77857b"]     # faded sheet-steel fence colours


# ---------------------------------------------------------------- helpers (copied, files stand alone)
def _open(S):
    gs = [S[c] for c in ("grass", "yard", "bare", "industrial", "wood") if c in S and not S[c].is_empty]
    return shapely.union_all(gs) if gs else None


def _blocked(x, y, near):
    """True where a person or a van must not stand: traffic lane or inside a building."""
    if R.in_lane(x, y): return True
    for b in near:
        if b.poly().buffer(-.3).contains(Point(x, y)): return True
    return False


def worn_path(m, S, near, pts, width=1.7, mat="gravel", dz=.09, color=None):
    """A worn path people actually take: soft strip of gravel/soil on the open ground, clipped off roads and buildings."""
    g = LineString(pts).buffer(width / 2, cap_style=1).intersection(_open(S))
    for b in near:
        if g.is_empty: break
        if b.poly().buffer(.4).intersects(g): g = g.difference(b.poly().buffer(.4))
    if not g.is_empty: m.drape(mat, g, dz, step=4, color=color)


def fence(m, pts, h=1.9, r=None, skips=()):
    """Sheet-steel plant fence along a polyline; skips = arc-length ranges (s0, s1) left open for gates."""
    line = LineString(pts); L = line.length; seg = 2.05; s = 0.0
    while s < L - .4:
        e = min(s + seg, L); mid = (s + e) / 2
        if not any(a <= mid <= b for a, b in skips):
            p, q = line.interpolate(s), line.interpolate(e)
            mx, my = (p.x + q.x) / 2, (p.y + q.y) / 2
            ln = math.hypot(q.x - p.x, q.y - p.y)
            ang = math.degrees(math.atan2(q.y - p.y, q.x - p.x))
            m.box("metal", (mx, my, ground(mx, my) + h / 2 - .06), (ln + .04, .05, h), rot=ang,
                  color=r.choice(SHEET) if r else "#6e7d84")
        s = e
    s = 0.0
    while s <= L:
        if not any(a <= s <= b for a, b in skips):
            p = line.interpolate(s)
            m.box("metal_dark", (p.x, p.y, ground(p.x, p.y) + (h + .18) / 2 - .06), (.09, .09, h + .18))
        s += 4.1
    for a, b in skips:                       # concrete gate posts
        for s in (a, b):
            p = line.interpolate(s)
            m.box("concrete", (p.x, p.y, ground(p.x, p.y) + 1.15), (.28, .28, 2.3), color="#b3aea2")


def hut(m, x, y, rot=0.0, color="#b0aca0"):
    """Transformer hut: small concrete box with louvre slots and a flat slab roof."""
    zg = ground(x, y); c, s = math.cos(math.radians(rot)), math.sin(math.radians(rot))
    m.box("concrete", (x, y, zg + 1.05), (2.3, 1.7, 2.1), rot=rot, color=color)
    m.box("concrete", (x, y, zg + 2.16), (2.5, 1.9, .12), rot=rot, color="#9d9a92")
    for k in range(3):
        m.box("metal_dark", (x - s * .88, y + c * .88, zg + .7 + k * .35), (1.5, .06, .14), rot=rot, color="#4a4d4f")


def guard(m, x, y, rot=0.0):
    """Guard house at the drive plus a barrier pedestal with its arm raised (daytime position)."""
    zg = ground(x, y); c, s = math.cos(math.radians(rot)), math.sin(math.radians(rot))
    m.box("plaster", (x, y, zg + 1.3), (2.7, 2.3, 2.6), rot=rot, color="#c9c2b2")
    m.box("concrete", (x, y, zg + 2.68), (3.1, 2.7, .16), rot=rot, color="#a8a49a")
    m.box("glass", (x + c * 1.16, y + s * 1.16, zg + 1.7), (1.6, .06, 1.0), rot=rot, color="#59646a")   # window to the drive
    m.box("door", (x - c * 1.36, y - s * 1.36, zg + 1.05), (.9, .06, 2.1), rot=rot, color="#7c8286")
    m.box("metal_dark", (x - 1.7, y + 1.1, zg + .5), (.3, .3, 1.0))                                     # barrier pedestal
    m.box("marking", (x - 1.7, y + 1.1, zg + 2.7), (.1, .1, 3.4), color="#c9c2b2")                      # arm raised, clear of the drive


# ---------------------------------------------------------------- the yard
def build(cell, m, lod, ):
    S = surfaces(cell)
    r = rng(cell, "detail")
    near = [b for b in D.buildings if abs(b.centre[0] + 2500) < 260 and abs(b.centre[1] - 6100) < 260]
    if lod > 1: return

    # worn paths: car park -> office, car park -> shop row, shop row -> warehouses, entrance drive -> shops
    worn_path(m, S, near, [(-2584, 6100), (-2588, 6078), (-2591, 6062)], 1.8, "gravel")
    worn_path(m, S, near, [(-2578, 6112), (-2545, 6120), (-2516, 6126)], 2.0, "gravel")
    worn_path(m, S, near, [(-2489, 6136), (-2478, 6130), (-2466, 6127)], 1.8, "gravel")
    worn_path(m, S, near, [(-2492, 6152), (-2497, 6140), (-2500, 6132)], 2.2, "soil", color="#8f8776")
    worn_path(m, S, near, [(-2516, 6126), (-2530, 6140), (-2540, 6155)], 1.5, "soil", color="#8f8776")
    worn_path(m, S, near, [(-2447, 6035), (-2445, 6055), (-2448, 6080)], 1.6, "soil", color="#93897a")

    # gate house and barrier where the plant drive leaves the yard
    guard(m, -2457.0, 6159.0, rot=141)
    hut(m, -2452.0, 6055.0, rot=20)
    hut(m, -2556.0, 6142.0, rot=0, color="#a8a49a")

    if lod == 0:
        # hedge and flower beds along the shop row frontage
        for (x0, y0, x1, y1) in [(-2492, 6110.5, -2523, 6125), (-2527, 6130, -2530, 6138)]:
            ln = math.hypot(x1 - x0, y1 - y0); mx, my = (x0 + x1) / 2, (y0 + y1) / 2
            ang = math.degrees(math.atan2(y1 - y0, x1 - x0))
            m.box("hedge", (mx, my, ground(mx, my) + .35), (ln, .5, .7), rot=ang, color="#4a5d3a")
        for k, (fx, fy) in enumerate([(-2528.5, 6131.0), (-2531.5, 6135.0)]):
            m.box("soil", (fx, fy, ground(fx, fy) + .12), (1.6, 1.0, .24), color="#6b5a44")
            for j in range(5):
                rr = rng(cell, "bed", k, j)
                m.box("leaf", (fx + rr.uniform(-.6, .6), fy + rr.uniform(-.3, .3), ground(fx, fy) + .3), (.3, .3, .3), color=["#8a8f4a", "#7a8f5a", "#96904e"][j % 3])


def place(cell):
    S = surfaces(cell)
    r = rng(cell, "props")
    near = [b for b in D.buildings if abs(b.centre[0] + 2500) < 260 and abs(b.centre[1] - 6100) < 260]
    z = lambda x, y: ground(x, y) + (.13 if any(S.get(c) and not S[c].is_empty and shapely.contains(S[c], Point(x, y)) for c in ("pavement", "path_paved")) else .02)

    def ok(x, y): return not _blocked(x, y, near)

    # work vans and cars parked by the warehouses and in the bare yard
    for nm, x, y, rot in [("vehicles/ducato", -2478, 6096, 52), ("vehicles/wagon", -2472, 6088, 52),
                          ("vehicles/minivan", -2466, 6080, 52), ("vehicles/hatch", -2528, 6118, 130),
                          ("vehicles/compact", -2448, 6057, 52), ("vehicles/ducato", -2455, 6049, 232)]:
        if ok(x, y): yield nm, x, y, z(x, y), rot, 1.0
    # container row and bins behind the shops
    for nm, x, y, rot in [("furniture/container", -2430, 6120, 52), ("furniture/container_green", -2434, 6127, 52),
                          ("furniture/bin_steel", -2437, 6116, 0), ("furniture/bin_steel", -2439, 6114, 0),
                          ("furniture/bin_steel", -2526, 6122, 0)]:
        if ok(x, y): yield nm, x, y, z(x, y), rot, 1.0
    # office front: bench, bike rack, bollards by the drive
    for nm, x, y, rot in [("furniture/bench", -2582, 6072, 90), ("furniture/bike_rack", -2586, 6076, 0),
                          ("furniture/bollard", -2453.5, 6157.5, 0), ("furniture/bollard", -2451, 6159, 0)]:
        if ok(x, y): yield nm, x, y, z(x, y), rot, 1.0
    # yard lamps
    for x, y in [(-2580, 6090), (-2552, 6150), (-2470, 6155), (-2443, 6062)]:
        if ok(x, y): yield "lights/lamp_park", x, y, z(x, y), 0, 1.0