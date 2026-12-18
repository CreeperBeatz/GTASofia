"""c24_29 - the garden plots between the service roads north-east of the depot.
Nobody mapped paths here, but the land is clearly worked: two small allotment
clusters with raised soil beds, clothes lines, a tool shed, a wire fence and
worn dirt paths from the service roads. Heights kept clear of the lanes.

Standalone: no imports from other gen/cells or gen/landmarks files.
"""
import math
import shapely
from shapely.geometry import Point
from ks import D, ground, rng, surfaces

# ---- colours (muted, sun-faded) --------------------------------------------------
WOOD = "#84704f"          # bed frames, shed boards, weathered
SOIL = "#e5dccb"          # light warm tint over the soil texture (colour only darkens)
SOIL2 = "#f0e9da"         # a second, drier soil tone
PATH = "#ece5d4"          # worn dirt path over grass
POLE = "#8b9094"          # galvanised clothes-line poles
WIRE = "#43474b"          # fencing wire
SHED = "#8a7458"          # shed boards
SHEDROOF = "#77685a"      # rusty sheet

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


def _path(m, pts, w=1.5, dz=.13, color=PATH):
    m.ribbon("soil", pts, w, lambda xs, ys: ground(xs, ys) + dz, color)


def _bed(m, x, y, rot, r, L=3.6, W=1.2):
    """raised bed: tall weathered wood frame, soil mound just below the rim"""
    z = ground(x, y)
    m.box("wood", (x, y, z + .09), (L, W, .46), rot, WOOD)
    m.box("soil", (x, y, z + .36), (L - .24, W - .24, .12), rot, SOIL if r.random() < .6 else SOIL2)


def _line(m, p, q, h=1.85):
    """clothes line: two poles, one sagging wire"""
    for (x, y) in (p, q):
        z = ground(x, y)
        m.tube("metal", [(x, y, z - .05), (x, y, z + h)], .035, 6, POLE)
    a = (p[0], p[1], ground(*p) + h)
    b = (q[0], q[1], ground(*q) + h)
    mid = ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2, (a[2] + b[2]) / 2 - .14)
    m.tube("metal_dark", [a, mid, b], .009, 4, WIRE)


def _fence(m, cell, ring, h=1.05, step=2.4):
    """plain wire fence: steel posts every step metres, two wires"""
    pts = []
    for i in range(len(ring)):
        p, q = ring[i], ring[(i + 1) % len(ring)]
        L = math.dist(p, q)
        n = max(1, int(L / step))
        for k in range(n):
            pts.append((p[0] + (q[0] - p[0]) * k / n, p[1] + (q[1] - p[1]) * k / n))
    for (x, y) in pts:
        if not _clear(cell, x, y, .8):
            continue
        z = ground(x, y)
        m.tube("metal", [(x, y, z - .05), (x, y, z + h)], .028, 5, POLE)
    for hv in (.55, h - .05):
        wire = [(x, y, ground(x, y) + hv) for (x, y) in pts] + [(pts[0][0], pts[0][1], ground(*pts[0]) + hv)]
        m.tube("metal_dark", wire, .008, 4, WIRE)


def _shed(m, x, y, rot, L=2.4, W=1.9, H=2.1):
    """allotment tool shed: board box, low sheet roof, door on the front"""
    z = ground(x, y)
    m.box("wood", (x, y, z + H / 2 - .06), (L, W, H), rot, SHED)
    m.box("roof_metal", (x, y, z + H + .02), (L + .3, W + .3, .1), rot, SHEDROOF)
    c, s = math.cos(math.radians(rot)), math.sin(math.radians(rot))
    fx, fy = x - s * (W / 2 + .03), y + c * (W / 2 + .03)          # front face centre
    m.box("wood", (fx, fy, z + .95), (.85, .06, 1.9), rot, "#6e5b44")


# the two clusters (bed grids, clothes lines, fence, shed)
_CLUSTERS = {
    "A": dict(centre=(3154.0, 4299.0),
              beds=[(3150.0, 4293.0), (3150.0, 4299.0), (3150.0, 4305.0),
                    (3157.5, 4293.0), (3157.5, 4299.0), (3157.5, 4305.0)],
              line=((3147.5, 4308.0), (3153.5, 4310.5)),
              fence=[(3145.5, 4289.5), (3162.0, 4289.5), (3162.0, 4312.0), (3145.5, 4312.0)],
              shed=(3165.0, 4307.0, 168.0)),
    "B": dict(centre=(3056.0, 4306.0),
              beds=[(3053.0, 4303.0), (3059.5, 4303.0), (3053.0, 4309.0), (3059.5, 4309.0)],
              line=((3051.0, 4313.0), (3057.0, 4315.0)),
              fence=None, shed=None),
}
_PATHS = {"A": [(3141.0, 4296.0), (3147.0, 4298.0), (3152.0, 4300.0)],
          "B": [(3046.0, 4299.0), (3052.0, 4304.0), (3056.5, 4307.0)]}


# ===============================================================================
def build(cell, m, lod):
    r = rng(cell, "plots")
    if lod >= 2:
        return

    for key in ("A", "B"):
        cl = _CLUSTERS[key]
        for (bx, by) in cl["beds"]:
            x, y = bx + r.uniform(-.35, .35), by + r.uniform(-.35, .35)
            if not _clear(cell, x, y, .8):
                continue
            _bed(m, x, y, r.uniform(-2, 2), r)
        if lod == 0:
            if cl["line"] and all(_clear(cell, *p, .9) for p in cl["line"]):
                _line(m, *cl["line"])
            if cl["fence"]:
                _fence(m, cell, cl["fence"])
            if cl["shed"]:
                x, y, rot = cl["shed"]
                if _clear(cell, x, y, 1.6):
                    _shed(m, x, y, rot)
        if _PATHS[key]:
            _path(m, _PATHS[key])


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
    """a bench and a bin at each cluster, a bag by the shed"""
    sf = surfaces(cell)
    lane, blds = _site(cell)

    def ok(x, y):
        p = Point(x, y)
        return not blds.contains(p) and shapely.distance(lane, p) >= .35

    def put(name, x, y, rot, sc=1.0):
        if ok(x, y):
            yield name, x, y, _z(cell, sf, x, y), rot, sc

    r = rng(cell, "place")
    yield from put("furniture/bench", 3152.0, 4286.5, 92 + r.uniform(-6, 6))
    yield from put("furniture/bin_steel", 3141.5, 4295.5, r.uniform(0, 360))
    yield from put("furniture/bench", 3047.5, 4308.0, 30 + r.uniform(-6, 6))
    yield from put("furniture/bin_steel", 3047.0, 4300.5, r.uniform(0, 360))
    yield from put("furniture/trashbag", 3163.0, 4304.5, r.uniform(0, 360), r.uniform(.85, 1.1))