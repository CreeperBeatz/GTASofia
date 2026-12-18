"""c40_-9: Парк Въртопо - Orthodox chapel complex in the woods, two houses at the NW edge.
Hand-made details: paved forecourt in front of the chapel, worn forest paths (chapel to the
road stub, houses to the construction site), house-yard post fence + clothesline, shrubs and
flowerbeds. Muted, worn, nothing invented on the facades."""
import math
import shapely
from shapely.geometry import Point, Polygon, LineString, box
from ks import D, ground, rng, surfaces, cell_box

DZ = {"pavement": .13, "path_paved": .13, "cycleway": .13, "steps": .13,
      "path_unpaved": .02, "grass": .06, "wood": .06, "playground": .06,
      "pitch": .06, "flowerbed": .06, "yard": .05, "bare": .04, "parking": .0}
_ORDER = ("pavement", "path_paved", "cycleway", "yard", "grass", "wood", "bare",
          "playground", "pitch", "flowerbed", "parking", "path_unpaved", "steps",
          "carriageway", "building", "water", "tram_bed", "cut", "industrial")


def _cls(sf, x, y):
    p = Point(x, y)
    for k in _ORDER:
        g = sf.get(k)
        if g is not None and g.covers(p): return k
    return None


def _z(x, y, c): return float(ground(x, y)) + DZ.get(c, .06)


def _blob(cx, cy, rx, ry, r, n=10, wob=.22):
    pts = []
    for i in range(n):
        a = 2 * math.pi * i / n
        w = 1 + r.uniform(-wob, wob)
        pts.append((cx + math.cos(a) * rx * w, cy + math.sin(a) * ry * w))
    return Polygon(pts)


def _shrub(m, x, y, h, r, tint=None):
    """two crossed leaf cards - the cheap shrub every cell uses"""
    z = float(ground(x, y)) + .04
    w = h * .85
    for a in (r.uniform(0, 3.14), r.uniform(0, 3.14) + 1.57):
        dx, dy = math.cos(a) * w / 2, math.sin(a) * w / 2
        m.quad("leaf", (x - dx, y - dy, z), (x + dx, y + dy, z), (x + dx, y + dy, z + h), (x - dx, y - dy, z + h),
               tint, [(0, 0), (1, 0), (1, 1), (0, 1)])


def _flowers(m, x, y, n, r, cols):
    """a few dusty flower heads poking out of a soil bed"""
    for i in range(n):
        px = x + r.uniform(-1, 1); py = y + r.uniform(-.7, .7)
        z = float(ground(px, py)) + .05
        h = r.uniform(.18, .34)
        m.quad("leaf", (px - .09, py, z), (px + .09, py, z), (px + .09, py, z + h), (px - .09, py, z + h),
               cols[i % len(cols)], [(0, 0), (1, 0), (1, 1), (0, 1)])


def _clothes(m, ax, ay, bx, by, r, nclo=3):
    za, zb = float(ground(ax, ay)), float(ground(bx, by))
    for px, py, pz in ((ax, ay, za), (bx, by, zb)):
        m.tube("wood", [(px, py, pz), (px, py, pz + 2.1)], .05, sides=6)
    L = math.hypot(bx - ax, by - ay)
    ux, uy = (bx - ax) / L, (by - ay) / L
    pts = []
    for t in (0, .25, .5, .75, 1.0):
        px, py = ax + (bx - ax) * t, ay + (by - ay) * t
        pts.append((px, py, za + (zb - za) * t + 2.02 - .16 * math.sin(math.pi * t)))
    m.tube("metal_dark", pts, .012, sides=4)
    cols = ("#b6b1a4", "#8d98a4", "#a47c6d", "#98a48d")
    for i in range(nclo):
        t = .2 + .6 * i / max(1, nclo - 1) + r.uniform(-.05, .05)
        t = min(max(t, .12), .88)
        px, py = ax + (bx - ax) * t, ay + (by - ay) * t
        pz = za + (zb - za) * t + 2.02 - .16 * math.sin(math.pi * t)
        h = r.uniform(.55, .8)
        m.quad("fabric", (px - ux * .38, py - uy * .38, pz), (px + ux * .38, py + uy * .38, pz),
               (px + ux * .38, py + uy * .38, pz - h), (px - ux * .38, py - uy * .38, pz - h), cols[i % 4])


def _post_fence(m, pts, r, h=1.15):
    """two-rail wooden fence along a polyline, gate gap in the middle of the first segment"""
    for i in range(len(pts) - 1):
        ax, ay = pts[i]; bx, by = pts[i + 1]
        L = math.hypot(bx - ax, by - ay)
        n = max(1, int(L // 2.4))
        gate = (.42, .58) if i == 0 else None
        for k in range(n + 1):
            t = k / n
            if gate and gate[0] < t < gate[1]: continue                # gate opening
            px, py = ax + (bx - ax) * t, ay + (by - ay) * t
            pz = float(ground(px, py))
            m.tube("wood", [(px, py, pz), (px, py, pz + h)], .045, sides=6)
        runs = [(0, gate[0]), (gate[1], 1)] if gate else [(0, 1)]
        for t0, t1 in runs:
            for zz in (.45, .95):
                seg = [(ax + (bx - ax) * t, ay + (by - ay) * t) for t in (t0, t1)]
                m.tube("wood", [(px, py, float(ground(px, py)) + zz) for px, py in seg], .03, sides=5)


def _court(cell, sf):
    """paved apron hugging the chapel's north-east side, clipped off road and buildings"""
    ch = D.by_id["w222477396"]
    g = ch.poly().buffer(4.2).intersection(box(6366, -3319.2, 6399.5, -3308.0))
    g = g.difference(ch.poly())
    for k in ("carriageway", "pavement", "path_paved", "building"):
        q = sf.get(k)
        if q is not None: g = g.difference(q)
    return g.intersection(cell_box(cell))


def build(cell, m, lod):
    sf = surfaces(cell)
    r = rng(cell, "details")
    bx = cell_box(cell)

    # ---- worn forest paths (dirt ribbons slightly above the wood drape)
    zg = lambda xs, ys: ground(xs, ys) + .085
    m.ribbon("soil", [(6394.2, -3320.6), (6396.2, -3317.6), (6397.6, -3314.6), (6396.6, -3312.9)], 1.6, zg)
    m.ribbon("soil", [(6222.2, -3249.6), (6221.4, -3252.6), (6222.8, -3256.2), (6224.6, -3260.4), (6224.2, -3265.0)], 1.5, zg)
    m.ribbon("soil", [(6218.6, -3248.4), (6219.6, -3251.4), (6221.2, -3253.6)], 1.3, zg)

    if lod: return

    # ---- chapel forecourt: paving_slab 8.5 cm above the wood
    court = _court(cell, sf)
    if not court.is_empty: m.drape("paving_slab", court, .145, 4)

    # ---- flowerbeds and shrubs around the forecourt
    for cx, cy, rx, ry in ((6376.5, -3317.6, 1.7, 1.0), (6391.5, -3315.6, 1.5, .9)):
        g = _blob(cx, cy, rx, ry, r).intersection(cell_box(cell))
        if g.is_empty: continue
        m.drape("soil", g, .10, 4)
        _flowers(m, cx, cy, 7, r, ("#96584a", "#a8873f", "#7d6a8a"))
    for x, y, h in ((6377.6, -3316.2, .8), (6382.4, -3315.4, .7), (6388.6, -3314.6, .9),
                    (6394.6, -3313.4, .7), (6374.6, -3318.6, .8), (6396.4, -3316.0, .6)):
        _shrub(m, x, y, h, r)

    # ---- houses at the NW edge: yard fence, clothesline, a couple of shrubs
    _post_fence(m, [(6214.6, -3254.6), (6222.4, -3254.9), (6230.2, -3254.4)], r)
    _clothes(m, 6220.2, -3251.4, 6226.4, -3250.4, r)
    for x, y, h in ((6215.4, -3250.8, .9), (6229.4, -3250.2, .8), (6224.8, -3237.6, .7), (6231.6, -3243.4, .9)):
        _shrub(m, x, y, h, r)

    # ---- a few shrubs along the river bank and the wood edge
    for x, y, h in ((6252.4, -3341.6, 1.0), (6258.6, -3349.4, .9), (6264.2, -3325.6, 1.0), (6279.4, -3314.6, .8),
                    (6281.6, -3302.4, .9), (6294.4, -3271.6, 1.0)):
        _shrub(m, x, y, h, r)


def place(cell):
    sf = surfaces(cell)
    g = lambda x, y: float(ground(x, y))
    # chapel forecourt benches (on my own paving, 14.5 cm up) and one bin by the road stub
    for x, y, rot in ((6380.0, -3315.6, 268), (6389.6, -3314.6, 268)):
        yield "furniture/bench", x, y, g(x, y) + .145, rot, 1.0
    yield "furniture/bin_steel", 6393.2, -3314.2, g(6393.2, -3314.2) + .145, 40, 1.0
    # by the drinking fountain, out on the wood
    yield "furniture/bench", 6399.0, -3316.4, g(6399.0, -3316.4) + .06, 180, 0.95
    # house yard: bench turned to the fence gate
    yield "furniture/bench", 6226.8, -3252.6, g(6226.8, -3252.6) + .05, 200, 0.95
    yield "furniture/bin_steel", 6224.0, -3252.0, g(6224.0, -3252.0) + .05, 120, 0.95