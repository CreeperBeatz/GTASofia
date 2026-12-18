"""c22_11 hand-made details: the Evlogi & Christo Georgievi canal in the median gets its
bank railings and promenade furniture; Cup & Roll (2 fl, front to the SW carriageway) gets a
small terrace of cafe tables with parasols; the mapped billboards, vending machines, ATM and
the flagpole by the Cherni vrah intersection are drawn here (no prop modules cover them)."""
import math
from shapely.geometry import Point
from ks import Mesh, ground, rng, surfaces
from ks import roads as R

RAIL_OFF = 0.7          # railing line stands this far off the water edge
RAIL_H = 1.05           # railing height above the kerb
POST_STEP = 2.5         # post spacing, m
BENCH_OFF = 3.5         # benches stand this far off the bank, on the grass strip


def _cls(sf, x, y):
    pt = Point(x, y)
    for k, g in sf.items():
        if g.contains(pt): return k
    return None


def _banks(cell, sf):
    """[(p, q)] the long straight bank edges of the canal, walked along the water."""
    w = sf.get("water")
    out = []
    if w is None: return out
    for g in getattr(w, "geoms", [w]):
        if g.geom_type != "Polygon": continue
        xy = list(g.exterior.coords)[:-1]
        c = g.centroid
        for i in range(len(xy)):
            p, q = xy[i], xy[(i + 1) % len(xy)]
            L = math.dist(p, q)
            if L < 18: continue                                     # only the long bank walls
            dx, dy = (q[0] - p[0]) / L, (q[1] - p[1]) / L
            n = (-dy, dx)                                           # outward: away from the water
            if (c.x - p[0]) * n[0] + (c.y - p[1]) * n[1] > 0: n = (dy, -dx)
            out.append((p, q, n))
    return out


def _railings(cell, m, lod, sf):
    """Concrete kerb + steel post railing along every bank that is not the carriageway."""
    if lod >= 2: return
    for p, q, n in _banks(cell, sf):
        L = math.dist(p, q)
        a = (p[0] + (q[0] - p[0]) * 1.6 / L, p[1] + (q[1] - p[1]) * 1.6 / L)      # stop clear of the corners
        b = (q[0] - (q[0] - p[0]) * 1.6 / L, q[1] - (q[1] - p[1]) * 1.6 / L)
        off = [(a[0] + (b[0] - a[0]) * t + n[0] * RAIL_OFF,
                a[1] + (b[1] - a[1]) * t + n[1] * RAIL_OFF) for t in (0, .25, .5, .75, 1)]
        if any(_cls(sf, x, y) in ("carriageway", "building", "water", None) for x, y in off): continue
        z0 = ground(sum(x for x, _ in off) / 5, sum(y for _, y in off) / 5)
        m.sweep("concrete", [(-.14, 0), (.14, 0), (.14, .22), (-.14, .22)], off, z0, caps=True, color="#a8a49a")
        top = [(x, y, z0 + RAIL_H) for x, y in off]
        mid = [(x, y, z0 + RAIL_H * .55) for x, y in off]
        m.sweep("metal", [(-.035, RAIL_H), (.035, RAIL_H)], off, z0, caps=False, color="#6f7478")
        m.sweep("metal", [(-.025, RAIL_H * .55), (.025, RAIL_H * .55)], off, z0, caps=False, color="#6f7478")
        if lod: continue
        nn = max(2, int(math.dist(a, b) / POST_STEP))
        for k in range(nn + 1):
            t = k / nn
            x, y = a[0] + (b[0] - a[0]) * t + n[0] * RAIL_OFF, a[1] + (b[1] - a[1]) * t + n[1] * RAIL_OFF
            m.box("metal_dark", (x, y, z0 + RAIL_H / 2 + .11), (.06, .06, RAIL_H), 0, "#565b5f")


def _billboard(m, x, y, rot, lod):
    """4 x 2.2 m board on two posts, plain dusty face (no invented logos)."""
    z = ground(x, y)
    for s in (-1.4, 1.4):
        a = math.radians(rot)
        m.box("metal_dark", (x + math.cos(a) * -s * 0 + -math.sin(a) * s, y + math.sin(a) * s, z + 1.3), (.12, .12, 2.6), rot, "#5d6165")
    m.box("metal", (x, y, z + 3.6), (.16, 4.2, 2.3), rot, "#8d9094")
    if not lod:
        a = math.radians(rot)
        m.box("flat", (x + math.cos(a) * .09, y + math.sin(a) * .09, z + 3.6), (.03, 3.9, 2.0), rot, "#c9c4b2")


def _vending(m, x, y, rot, lod):
    """Coffee / drinks machine against the wall of the Evlogi block."""
    z = ground(x, y) + .06
    m.box("metal", (x, y, z + .95), (.62, .9, 1.9), rot, "#4e5c66")
    if not lod:
        a = math.radians(rot)
        m.box("glass", (x + math.cos(a) * .32, y + math.sin(a) * .32, z + 1.25), (.02, .62, .95), rot, "#2f3a42")
        m.box("sign", (x + math.cos(a) * .32, y + math.sin(a) * .32, z + 1.82), (.02, .7, .22), rot, "#b8bec2")


def _flagpole(m, x, y, h, lod):
    """Ground flagpole with the Bulgarian tricolour hanging from the top."""
    z = ground(x, y)
    m.box("concrete", (x, y, z + .15), (.5, .5, .3), 0, "#a9a59b")
    m.tube("metal", [(x, y, z), (x, y, z + h)], .06, 8, "#9aa0a4")
    m.revolve("metal", [(0, h + .18), (.09, h + .1), (.09, 0)], (x, y, z + h - .1), 8, "#b9bec2")
    if lod: return
    wdt = 1.6
    for i, col in enumerate(("#e8e6e0", "#2e7d5b", "#b03a2e")):      # white, green, red
        zt = z + h - .15 - i * .34
        m.quad("fabric", (x + .07, y, zt), (x + .07, y + wdt, zt), (x + .07, y + wdt, zt - .34), (x + .07, y, zt - .34), col)


def _terrace(m, lod):
    """Cup & Roll terrace: three round tables with parasols on the strip north of the front."""
    spots = [(2674.0, 647.0), (2679.0, 648.2), (2684.0, 649.4)]
    for i, (x, y) in enumerate(spots):
        cls = _cls(surfaces("c22_11"), x, y)
        if cls in ("carriageway", "building", "water", None): continue
        z = ground(x, y) + (.13 if cls in ("pavement", "path_paved") else .06)
        m.tube("metal_dark", [(x, y, z), (x, y, z + .74)], .035, 6, "#6a6e72")
        m.revolve("plastic", [(0, .76), (.42, .74), (.42, .70), (0, .72)], (x, y, z), 10, "#cfc9b8")
        if i % 2 == 0:                                               # parasol over every second table
            m.tube("metal", [(x, y, z), (x, y, z + 2.5)], .03, 6, "#8a8e92")
            m.revolve("fabric", [(0, 2.52), (1.25, 2.1)], (x, y, z), 8, "#9c6b54")
        if not lod:
            for k in range(3):                                       # three simple chairs
                a = math.radians(120 * k + 30 * i)
                cx, cy = x + math.cos(a) * .75, y + math.sin(a) * .75
                m.box("plastic", (cx, cy, z + .23), (.36, .36, .46), math.degrees(a), "#7a8288")
                m.box("plastic", (cx + math.cos(a) * .16, cy + math.sin(a) * .16, z + .62), (.06, .36, .38), math.degrees(a), "#7a8288")


def build(cell, m, lod):
    sf = surfaces(cell)
    _railings(cell, m, lod, sf)
    _terrace(m, lod)
    _billboard(m, 2616, 692, 0, lod)                                  # faces the Cherni vrah carriageway
    _billboard(m, 2603, 652, 0, lod)
    _vending(m, 2661.5, 635, 0, lod)
    _vending(m, 2661.5, 636.4, 0, lod)
    _flagpole(m, 2601, 610, 9.5, lod)                                 # by the metro apron


def place(cell):
    """Promenade furniture on the grass strips between the canal and the two carriageways."""
    sf = surfaces(cell)
    r = rng(cell, "prom")
    for p, q, n in _banks(cell, sf):
        L = math.dist(p, q)
        rot = math.degrees(math.atan2(-n[1], -n[0]))                  # bench looks at the water
        for t in (.18, .38, .58, .78):
            x, y = p[0] + (q[0] - p[0]) * t + n[0] * BENCH_OFF, p[1] + (q[1] - p[1]) * t + n[1] * BENCH_OFF
            cls = _cls(sf, x, y)
            if cls not in ("grass", "pavement", "path_paved", "yard") or R.in_lane(x, y, .5): continue
            yield "furniture/bench_iron", x, y, ground(x, y) + .06, rot + r.uniform(-6, 6), 1.0
        x, y = p[0] + (q[0] - p[0]) * .48 + n[0] * (BENCH_OFF + 1.2), p[1] + (q[1] - p[1]) * .48 + n[1] * (BENCH_OFF + 1.2)
        if _cls(sf, x, y) in ("grass", "pavement", "path_paved", "yard") and not R.in_lane(x, y, .5):
            yield "furniture/bin_steel", x, y, ground(x, y) + .06, 0, 1.0