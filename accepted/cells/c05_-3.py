"""Streets and courtyards of c05_-3 (Ралевица 73 estate, village-house lanes).

The "Планекс" estate courtyard gets what real courtyards have and map data has not:
worn dirt footpaths between the gates, the bench cluster and the playground, worn
patches where people cut corners, two clothes lines with laundry, and small yard
details (woodpiles, vegetable plots, a washing pole) in the village-house lanes
along Ралевица and Българска легия. place() adds the bins, benches and shrubs the
data does not list.
"""
import math
import numpy as np
import shapely
from shapely.geometry import Point, Polygon
from ks import D, ground, rng, surfaces, cell_box, roads

CELL = "c05_-3"

# ---- named sizes / colours (metres) -------------------------------------------
PATH_W = 1.5          # worn footpath width
PATH_DZ = 0.09        # drape above terrain: over the yard patches (soil .045 .. grass .06)
SOIL = "#c6cdd6"      # cool tint: keeps the russet soil texture dusty, like worn town dirt
SOIL2 = "#ced5dd"     # lighter, for the corners everybody has worn out
CL_H = 2.2            # clothes-line post height
CL_SAG = 0.16         # wire sag in the middle
CLOTH = ("#d9d5c9", "#9fb2bd", "#c4ae97", "#8d979f", "#b7c0b2")   # sun-faded sheets
WOOD = "#7d6a4e"      # weathered stack wood
FRAME = "#8a785c"     # plot frames


def _gz(dz):
    return lambda xs, ys: ground(xs, ys) + dz


def _path(m, pts, w=PATH_W, dz=PATH_DZ, color=SOIL):
    """a worn dirt footpath, slightly bent so it was walked, not drawn"""
    r = rng(pts[0], pts[-1], "path")
    q = [pts[0]]
    for a, b in zip(pts, pts[1:]):
        n = max(1, int(math.dist(a, b) / 3.5))
        for k in range(1, n + 1):
            t = k / n
            j = r.uniform(-.5, .5) if k < n else 0.
            dx, dy = b[0] - a[0], b[1] - a[1]
            L = math.hypot(dx, dy) or 1.
            q.append((a[0] + dx * t - dy / L * j, a[1] + dy * t + dx / L * j))
    m.ribbon("soil", q, w, _gz(dz), color)


def _patch(m, x, y, rx, ry, ang=0.0, color=SOIL2, dz=PATH_DZ):
    """an oval worn spot"""
    t = np.linspace(0, 2 * math.pi, 9, endpoint=False)
    ca, sa = math.cos(ang), math.sin(ang)
    ring = [(x + rx * math.cos(a) * ca - ry * math.sin(a) * sa,
             y + rx * math.cos(a) * sa + ry * math.sin(a) * ca) for a in t]
    m.drape("soil", Polygon(ring), dz, 2, color)
    return m


def _clothesline(m, p, q, r, lod):
    """two steel posts, a sagging wire and a few sheets of laundry"""
    zp, zq = ground(*p), ground(*q)
    for e, z in ((p, zp), (q, zq)):
        m.tube("metal", [(e[0], e[1], z), (e[0], e[1], z + CL_H)], .035, 5, "#6f7476")
    dx, dy = q[0] - p[0], q[1] - p[1]
    L = math.hypot(dx, dy)
    wire = []
    for t in np.linspace(0, 1, 5):
        wire.append((p[0] + dx * t, p[1] + dy * t,
                     zp + (zq - zp) * t + CL_H - CL_SAG * math.sin(math.pi * t)))
    m.tube("metal_dark", wire, .012, 4, "#43464a")
    if lod: return
    ux, uy = dx / L, dy / L
    for t in r.sample(np.linspace(.12, .88, 6).tolist(), r.randint(2, 5)):
        if r.random() < .3: continue
        wdt, lng = r.uniform(.5, .8), r.uniform(.55, .85)
        col = r.choice(CLOTH)
        a = (p[0] + dx * t, p[1] + dy * t, zp + (zq - zp) * t + CL_H - CL_SAG * math.sin(math.pi * t) - .02)
        b = (a[0] + ux * wdt, a[1] + uy * wdt, a[2])
        m.quad("fabric", a, b, (b[0], b[1], b[2] - lng), (a[0], a[1], a[2] - lng), col)
        m.quad("fabric", (a[0], a[1], a[2] - lng), (b[0], b[1], b[2] - lng), b, a, col)


def _plot(m, x, y, ang, r):
    """a small vegetable plot: soil inside a low wooden frame"""
    w, d = r.uniform(2.2, 3.0), r.uniform(3.0, 4.0)
    ca, sa = math.cos(ang), math.sin(ang)
    ring = [(x + u * ca - v * sa, y + u * sa + v * ca) for u, v in
            ((-w / 2, -d / 2), (w / 2, -d / 2), (w / 2, d / 2), (-w / 2, d / 2))]
    z = ground(x, y)
    m.drape("soil", Polygon(ring), .10, 2, "#b9c2cc")
    for i in range(4):
        a, b = ring[i], ring[(i + 1) % 4]
        m.box("wood", ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2, z + .14),
              (math.dist(a, b), .09, .22), math.degrees(math.atan2(b[1] - a[1], b[0] - a[0])), FRAME)


def _woodpile(m, x, y, ang, r):
    L, W, H = r.uniform(1.0, 1.6), .55, r.uniform(.35, .5)
    z = ground(x, y)
    m.box("wood", (x, y, z + H / 2), (L, W, H), ang, WOOD)
    if r.random() < .6:                                   # a second, shorter stack on top
        m.box("wood", (x + r.uniform(-.2, .2), y, z + H + .14), (L * .7, W * .8, .28), ang + r.uniform(-6, 6), "#8a765a")


_BLD = None


def _blds():
    global _BLD
    if _BLD is None:
        _BLD = [b.poly() for b in D.buildings if b["cell"] == CELL]
    return _BLD


def _clear(x, y, w, d):
    """true when a w x d plot at (x, y) touches no building and no traffic lane"""
    pts = [(x - w / 2, y - d / 2), (x + w / 2, y - d / 2), (x + w / 2, y + d / 2), (x - w / 2, y + d / 2), (x, y)]
    for poly in _blds():
        for p in pts:
            if poly.covers(Point(*p)): return False
    for p in pts:
        if roads.in_lane(p[0], p[1], .2): return False
    return True


def build(cell, m, lod):
    if cell != CELL: return
    r = rng(CELL, "court")
    # ---- worn footpaths of the estate (gate -> benches -> playground -> 73Г)
    _path(m, [(-664, -2121), (-655, -2117), (-646, -2113), (-637, -2108), (-629, -2104)])
    _path(m, [(-646, -2113), (-642, -2124), (-640, -2136), (-641, -2148), (-643, -2158)])
    _path(m, [(-643, -2158), (-637, -2163), (-634, -2170), (-628, -2177)], w=1.3)
    _path(m, [(-641, -2148), (-649, -2152), (-656, -2156), (-659, -2162)], w=1.2)
    _path(m, [(-652, -2104), (-648, -2108), (-646, -2112)], w=1.2)
    # ---- worn corners and stopping spots
    _patch(m, -663, -2122, 3.0, 2.2, .4)
    _patch(m, -640, -2155, 2.6, 2.0, -.3)
    _patch(m, -630, -2176, 2.2, 1.8, .9)
    _patch(m, -641, -2140, 1.6, 2.6, 0)
    _patch(m, -654, -2096, 2.4, 1.8, .2)
    if not lod:
        _patch(m, -648, -2109, 2.0, 1.5, .5)
        _patch(m, -656, -2157, 1.8, 1.4, 0)
    # ---- clothes lines in the courtyard
    _clothesline(m, (-652, -2168), (-646, -2165), rng(CELL, "cl1"), lod)
    _clothesline(m, (-636, -2120), (-630, -2118), rng(CELL, "cl2"), lod)

    # ---- village-house lanes: one small yard item per house, some houses
    sf = surfaces(cell)
    houses = [("w428809557", -750, -2119), ("w428809566", -760, -2114), ("w428809565", -769, -2107),
              ("w428809562", -779, -2102), ("w428809560", -789, -2095), ("w174752019", -751, -2078),
              ("w428809568", -739, -2063), ("w430431904", -694, -2051), ("w174752058", -749, -2034)]
    for bid, hx, hy in houses:
        rh = rng(bid, "yard")
        if rh.random() < .35: continue
        what = rh.random()
        for _ in range(6):
            a = rh.uniform(0, 2 * math.pi); dist = rh.uniform(4.5, 8.)
            x, y = hx + math.cos(a) * dist, hy + math.sin(a) * dist
            if not (cell_box(cell).buffer(-3).covers(Point(x, y))): continue
            g = sf.get("yard")
            if g is None or not g.covers(Point(x, y)): continue
            if not _clear(x, y, 5.0, 5.0): continue          # not on a house, a lane or a wall
            break
        else:
            continue
        if what < .4: _woodpile(m, x, y, rh.uniform(0, 180), rh)
        elif what < .75: _plot(m, x, y, rh.uniform(0, 180), rh)
        else:
            z = ground(x, y)
            m.tube("metal", [(x, y, z), (x, y, z + 2.6)], .03, 5, "#6f7476")
            if not lod:
                m.tube("metal_dark", [(x, y, z + 2.5), (x + 1.1, y + .3, z + 2.35)], .01, 4, "#43464a")
                m.quad("fabric", (x + .5, y + .18, z + 2.42), (x + .9, y + .24, z + 2.4),
                       (x + .9, y + .24, z + 1.8), (x + .5, y + .18, z + 1.84), rh.choice(CLOTH))


def place(cell):
    if cell != CELL: return
    g = ground
    # a bin by the playground and one at the bench cluster
    yield "furniture/bin_steel", -627.5, -2174.5, g(-627.5, -2174.5) + .06, 20., 1.0
    yield "furniture/bin_steel", -645.5, -2152.5, g(-645.5, -2152.5) + .06, 200., 1.0
    # shrubs softening the footpaths and the estate corners
    for x, y, s in ((-636.5, -2166.5, .9), (-631.5, -2172.5, 1.0), (-644.5, -2131., .85),
                    (-650., -2166.5, .95), (-624., -2116., .9), (-644., -2096., 1.0)):
        yield "trees/shrub", x, y, g(x, y) + .06, 0., s
    # two shrubs in the village lanes
    for x, y in ((-766., -2112.), (-742.5, -2066.)):
        yield "trees/shrub_b", x, y, g(x, y) + .06, 0., .9