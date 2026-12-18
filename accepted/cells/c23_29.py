"""c23_29 - the 1947 co-op houses on bul. История Славянобългарска, the playground,
the garage row and the substations. Hand-made details the ground modules do not draw:
concrete entrance slabs and worn gravel spurs at the two old houses, a worn apron in
front of the garage row, sand pads and a bin pad around the playground.

Standalone: no imports from other gen/cells or gen/landmarks files.
"""
import math
import shapely
from shapely.geometry import Point
from ks import D, ground, rng, surfaces

# ---- colours (muted, sun-faded) --------------------------------------------------
CONC = "#a5a094"          # entrance slabs, worn concrete
GRAVEL = "#ded8c8"        # light tint over the gravel texture
SAND = "#efe6cf"          # playground sand, light tint

_S = {}


def _site(cell):
    """lane buffers (as the checker builds them) and building footprints, once per cell"""
    s = _S.get(cell)
    if s is None:
        from ks import roads as RO
        from shapely.geometry import box as sbox
        bx = D.cells[cell]["bounds"]
        near = sbox(*bx).buffer(30)
        ls = [RO.line(r).buffer(r["width"] / 2 - .1, cap_style=2)
              for r in RO.drivable() if not r.get("tunnel") and not r.get("bridge") and RO.line(r).intersects(near)]
        lane = shapely.union_all(ls) if ls else shapely.Point(1e9, 1e9)
        bs = [b.poly().buffer(-.3) for b in D.buildings if b.poly().intersects(near)]
        blds = shapely.union_all(bs) if bs else shapely.Point(1e9, 1e9)
        s = _S[cell] = (lane, blds)
    return s


def _clear(cell, x, y, pad=1.2):
    """True when (x, y) stands pad metres clear of traffic lanes and buildings."""
    lane, blds = _site(cell)
    p = Point(x, y)
    if blds.contains(p):
        return False
    return shapely.distance(lane, p) >= pad


def _doors(bid):
    """[(x, y, nx, ny, rot_deg)] of every mapped door, with the outward normal."""
    b = D.by_id[bid]
    ring = b["ring"]
    ed = {e["i"]: e for e in b.get("edges", [])}
    out = []
    for e in b.get("entrances") or []:
        i = e["edge"] % len(ring)
        p, q = ring[i], ring[(i + 1) % len(ring)]
        L = math.dist(p, q)
        if L < .1:
            continue
        dx, dy = (q[0] - p[0]) / L, (q[1] - p[1]) / L
        t = min(max(e.get("at", L / 2), .3), L - .3)
        n = ed.get(i, {}).get("normal") or (dy, -dx)
        out.append((p[0] + dx * t, p[1] + dy * t, n[0], n[1], math.degrees(math.atan2(dy, dx))))
    return out


def _slab(m, x, y, rot, w=2.6, d=1.6):
    """flat concrete slab in front of a door (top 10 cm above ground)"""
    m.box("concrete", (x, y, ground(x, y) + .03), (w, d, .14), rot, CONC)


def _path(m, pts, w=1.4, dz=.09, mat="gravel", color=GRAVEL):
    m.ribbon(mat, pts, w, lambda xs, ys: ground(xs, ys) + dz, color)


def _pad(m, x, y, r=2.3, mat="sand", color=SAND, dz=.08):
    """oval sand / gravel pad draped on the terrain"""
    ring = [(x + r * math.cos(a), y + r * .8 * math.sin(a)) for a in
            [i * math.pi / 6 for i in range(12)]]
    m.drape(mat, shapely.geometry.Polygon(ring), dz, step=1.0, color=color)


# ===============================================================================
def build(cell, m, lod):
    r = rng(cell, "cells")

    if lod >= 2:
        return

    # ---- entrance slabs + worn spurs of the two 1947 houses
    for bid, spur in (("w362477781", ((2852.0, 4368.6), (2853.6, 4371.2))),
                      ("w362477785", ((2820.0, 4384.6), (2821.4, 4387.2)))):
        for (dx, dy, nx, ny, rot) in _doors(bid):
            fx, fy = dx + nx * 1.05, dy + ny * 1.05
            if _clear(cell, fx, fy, .2):
                _slab(m, fx, fy, rot)
            if lod == 0:
                _path(m, [spur[0], spur[1]], w=1.6, dz=.08)

    # ---- worn apron along the garage row (south-east front, 3 m out)
    if _clear(cell, 2884.5, 4355.0, .2) and _clear(cell, 2901.5, 4387.5, .2):
        _path(m, [(2884.1, 4354.3), (2902.5, 4388.7)], w=2.6, dz=.06, mat="gravel")
        if lod == 0:                                    # a few oil stains / patches
            for _ in range(4):
                t = r.uniform(.15, .85)
                px = 2884.1 + (2902.5 - 2884.1) * t + r.uniform(-.7, .7)
                py = 4354.3 + (4388.7 - 4354.3) * t + r.uniform(-.7, .7)
                m.polygon("asphalt_old", [(px - .35, py), (px, py - .25), (px + .35, py), (px, py + .25)],
                          ground(px, py) + .075, color="#b9b4a8")

    # ---- sand pads at the mapped playground points of the block (playground area
    #      west of the houses already has its equipment from props/furniture)
    for (x, y) in ((2836.0, 4330.0), (2842.0, 4318.0)):
        if _clear(cell, x, y, .5):
            _pad(m, x, y, r=2.0, dz=.075)

    # ---- bin pad by the playground path
    if _clear(cell, 2848.5, 4326.0, .5):
        m.box("concrete", (2848.5, 4326.0, ground(2848.5, 4326.0) + .02), (1.6, 1.0, .1), 12, CONC)


# ===============================================================================
_DZ = {"pavement": .13, "path_paved": .13, "cycleway": .13, "steps": .13,
       "path_unpaved": .02, "grass": .06, "wood": .06, "playground": .06,
       "pitch": .06, "flowerbed": .06}


def _z(cell, sf, x, y):
    p = Point(x, y)
    for k in ("pavement", "path_paved", "path_unpaved", "steps", "playground", "wood", "grass"):
        g = sf.get(k)
        if g is not None and shapely.covers(g, p):
            return float(ground(x, y)) + _DZ[k]
    return float(ground(x, y)) + .06


def place(cell):
    """benches, bins and a container for the houses, garages and the bus stop"""
    sf = surfaces(cell)
    lane, blds = _site(cell)

    def ok(x, y):
        p = Point(x, y)
        return not blds.contains(p) and shapely.distance(lane, p) >= .35

    def put(name, x, y, rot, sc=1.0):
        if not ok(x, y):
            return
        yield name, x, y, _z(cell, sf, x, y), rot, sc

    r = rng(cell, "place")

    # benches towards the playground (east and south edges)
    yield from put("furniture/bench", 2846.0, 4345.0, 182 + r.uniform(-5, 5))
    yield from put("furniture/bench", 2843.0, 4318.5, 18 + r.uniform(-6, 6))
    # bins: one by the playground path, one by the house door
    yield from put("furniture/bin_steel", 2849.5, 4326.5, r.uniform(0, 360))
    yield from put("furniture/bin_steel", 2854.0, 4363.0, r.uniform(0, 360))
    # two grey containers by the garage row, along its front
    for (cx, cy) in ((2887.0, 4360.5), (2889.6, 4365.4)):
        yield from put("furniture/container", cx, cy, 52.6 + r.uniform(-4, 4))
    yield from put("furniture/trashbag", 2886.2, 4358.6, r.uniform(0, 360), r.uniform(.85, 1.1))
    # bike rack and a bench by the bus stop on the boulevard pavement
    yield from put("furniture/bike_rack", 2912.6, 4246.2, 96)
    yield from put("furniture/bench", 2907.3, 4247.4, 122 + r.uniform(-4, 4))