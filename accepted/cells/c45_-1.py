"""c45_-1: the Tsarigradsko shoussse front: fuel station furniture, billboards,
kiosk pavilions with worn paths and flower beds, garages with containers."""
import math
import shapely
from ks import D, ground, rng, surfaces
from ks import roads as R

SF = None
def _sf():
    global SF
    if SF is None: SF = surfaces(_CELL)
    return SF
_CELL = None

def _pt(x, y): return shapely.Point(x, y)

def _dz(x, y):
    sf = _sf()
    for k, dz in (("pavement", .13), ("path_paved", .13), ("cycleway", .13), ("steps", .13),
                  ("grass", .06), ("yard", .06), ("wood", .06), ("bare", .06), ("parking", .0)):
        g = sf.get(k)
        if g is not None and not g.is_empty and g.contains(_pt(x, y)): return dz
    return 0.06

def _clump(m, x, y, z, w, h, color):
    for rot in (0, math.pi / 2):
        ca, sa = math.cos(rot), math.sin(rot)
        dx, dy = ca * w / 2, sa * w / 2
        a, b, c, d = (x - dx, y - dy, z), (x + dx, y + dy, z), (x + dx, y + dy, z + h), (x - dx, y - dy, z + h)
        m.quad("plastic", a, b, c, d, color)
        m.quad("plastic", d, c, b, a, color)

FLOWERS = ["#a63d32", "#c8bfa0", "#7c3f62", "#b08a2e", "#8a4a3a"]

def _flowerbed(m, x, y, sx, sy, rot, r):
    co, si = math.cos(rot), math.sin(rot)
    ring = [(x + u * co - v * si, y + u * si + v * co) for u, v in
            ((-sx / 2, -sy / 2), (sx / 2, -sy / 2), (sx / 2, sy / 2), (-sx / 2, sy / 2))]
    m.sweep("kerb", [(-.07, 0), (.07, 0), (.07, .16), (-.07, .16)], ring, closed=True,
            z=lambda xs, ys: ground(xs, ys), caps=False)
    g = shapely.Polygon(ring)
    m.drape("soil", g, .10, 2)
    inner = g.buffer(-.25)
    x0, y0, x1, y1 = inner.bounds
    for _ in range(14):
        cx, cy = r.uniform(x0, x1), r.uniform(y0, y1)
        if inner.contains(_pt(cx, cy)):
            _clump(m, cx, cy, ground(cx, cy) + .10, r.uniform(.5, .8), r.uniform(.2, .38), r.choice(FLOWERS))

def _road_normal(x, y):
    """unit normal of the nearest street pointing towards (x, y) + street angle"""
    best, bd = None, 1e18
    for rr in D.in_cell("roads", _CELL):
        if rr.get("kind") not in ("trunk", "primary", "unclassified", "residential", "service", "construction"): continue
        pts = rr["pts"]
        for i in range(len(pts) - 1):
            a, b = pts[i][:2], pts[i + 1][:2]
            d = shapely.Point(x, y).distance(shapely.LineString([a, b]))
            if d < bd:
                bd, best = d, (a, b)
    if best is None: return 0.0
    a, b = best
    dx, dy = b[0] - a[0], b[1] - a[1]
    L = math.hypot(dx, dy) or 1
    ang = math.degrees(math.atan2(dy, dx))
    nx, ny = dy / L, -dx / L
    if nx * (x - a[0]) + ny * (y - a[1]) < 0: nx, ny = -nx, -ny
    return math.degrees(math.atan2(ny, nx))

def build(cell, m, lod):
    global _CELL
    _CELL = cell
    r = rng(cell, "a9")
    sf = _sf()

    # ---- OMV fuel station under the canopy (w1206555968)
    b = D.by_id["w1206555968"]
    cx, cy = b.centre
    ring = b.ring
    # paved forecourt under the canopy (flat, keeps clear of the checker's 0.2 m rule)
    m.drape("concrete", shapely.Polygon(ring).buffer(-.2), .10, 3)
    # long axis angle
    best, ba = 0, 0
    for i in range(len(ring)):
        d = math.hypot(ring[(i + 1) % len(ring)][0] - ring[i][0], ring[(i + 1) % len(ring)][1] - ring[i][1])
        if d > best:
            best = d; ba = math.degrees(math.atan2(ring[(i + 1) % len(ring)][1] - ring[i][1], ring[(i + 1) % len(ring)][0] - ring[i][0]))
    ca, sa = math.cos(math.radians(ba)), math.sin(math.radians(ba))
    # price totem at the street end of the canopy, just outside the footprint
    tx, ty = 7262.0, -1734.0
    tz = ground(tx, ty)
    m.box("metal", (tx, ty, tz + 1.6), (.28, .28, 3.2), rot=ba)
    m.box("metal", (tx, ty, tz + 3.0), (2.4, .22, 1.5), rot=ba, color="#a63d32")
    m.box("flat", (tx, ty, tz + 3.0), (2.2, .24, 1.3), rot=ba, color="#d8d5cb")

    # ---- billboards on the boulevard
    i = 0
    for p in D.points.get("billboard", []):
        if p.get("cell") != cell: continue
        x, y = p["x"], p["y"]
        rot = _road_normal(x, y)                      # direction the panel faces
        ca2, sa2 = math.cos(math.radians(rot)), math.sin(math.radians(rot))   # n (out)
        wx, wy = -sa2, ca2                            # w (along the panel)
        z = ground(x, y)
        for t in (-2.6, 2.6):
            m.tube("metal_dark", [(x + wx * t, y + wy * t, z), (x + wx * t, y + wy * t, z + 3.4)], .13, 6, "#565a5c")
        m.box("metal_dark", (x, y, z + 4.3), (6.4, .18, 2.7), rot=rot - 90, color="#565a5c")
        face = ("#5b7794", "#a05548", "#c8bfa0", "#3c6e46")[i % 4]
        a = (x - wx * 3 + ca2 * .1, y - wy * 3 + sa2 * .1, z + 3.1)
        c = (x + wx * 3 + ca2 * .1, y + wy * 3 + sa2 * .1, z + 3.1)
        d = (x + wx * 3 + ca2 * .1, y + wy * 3 + sa2 * .1, z + 5.5)
        f = (x - wx * 3 + ca2 * .1, y - wy * 3 + sa2 * .1, z + 5.5)
        m.quad("flat", a, c, d, f, color=face)
        i += 1

    # ---- worn gravel pad under the bench cluster + a worn path to the footway
    pad = shapely.Point(7228.0, -1697.0).buffer(2.6)
    m.drape("gravel", pad, .02, 2)
    way = shapely.LineString([(7228.0, -1697.0), (7225.0, -1700.5), (7221.0, -1703.5)]).buffer(.8)
    m.drape("gravel", way, .02, 2)

    # ---- flower beds along the retail frontage (бул. Цариградско шосе 113Б, edge 0 faces the boulevard)
    for (fx, fy, sx, sy, ro) in ((7232.7, -1613.2, 4.5, 1.1, -42.4), (7236.8, -1617.0, 4.5, 1.1, -42.4)):
        if not R.in_lane(fx, fy, .3):
            _flowerbed(m, fx, fy, sx, sy, math.radians(ro), r)
    b = D.by_id["w1256141498"]
    e = (b.entrances or [None])[0]
    if e:
        ed = b.edges[e["edge"]]
        p0, p1 = b.ring[e["edge"]], b.ring[(e["edge"] + 1) % len(b.ring)]
        d = (p1[0] - p0[0], p1[1] - p0[1]); L = math.hypot(*d) or 1
        px, py = p0[0] + d[0] * e["at"] / L, p0[1] + d[1] * e["at"] / L
        nx, ny = d[1] / L, -d[0] / L
        gx, gy = px + nx * 1.8, py + ny * 1.8
        if _dz(gx, gy) <= .1:
            m.box("paving_slab", (gx, gy, ground(gx, gy) + .065), (3.0, 2.0, .13),
                  rot=math.degrees(math.atan2(d[1], d[0])))

def place(cell):
    _CELL = cell
    def ok(x, y):
        q = R.push_out(x, y, .6)
        return q
    # waste containers by the garage rows
    for (x, y, ro) in ((7220.0, -1672.0, 40), (7246.0, -1682.0, 40)):
        q = ok(x, y)
        if q: yield "furniture/container", q[0], q[1], ground(*q) + .06, ro, 1.0
    # bins by the shop pavilions
    for (x, y) in ((7252.0, -1620.0), (7240.0, -1618.0), (7272.0, -1602.0)):
        q = ok(x, y)
        if q: yield "furniture/bin_steel", q[0], q[1], ground(*q) + _dz(q[0], q[1]), 0, 1.0