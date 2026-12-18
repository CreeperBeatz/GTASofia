"""c06_-4 (Manastriski livadi, south): yards, the small industrial row and the glass tower under construction.

What this cell needs that no other module draws: the construction site around the 9-storey
glass building (hoarding with gates where the roads enter, a tower crane, site containers),
worn dirt paths through the bare yards between the blocks, and a few bins and a bench.
The parking entrance gets bollards either side of the mouth."""
import math
from ks import Wall, D, ground, rng, cell_box, surfaces
from ks import roads as RO
from shapely.geometry import Point, Polygon, box as SBox

HOARD = "#77828a"          # dusty blue-grey site hoarding
CRANE = "#a08c50"          # faded crane yellow
CONT = ("#5d6f63", "#8b8274")

_C = {}
def _ctx(cell):
    if cell not in _C:
        bx = cell_box(cell).bounds
        near = SBox(*bx).buffer(30)
        roads = [(RO.line(r), r) for r in RO.drivable() if not r["tunnel"] and not r["bridge"] and RO.line(r).intersects(near)]
        _C[cell] = (bx, roads, [b.poly() for b in D.buildings if b.poly().intersects(near)])
    return _C[cell]

def _near_road(cell, x, y):
    p = Point(x, y); best = None
    for ln, r in _ctx(cell)[1]:
        d = p.distance(ln)
        if d < 90 and (best is None or d < best[0]): best = (d, ln, r)
    return best

def _fix(cell, x, y):
    p = Point(x, y)
    if RO.in_lane(x, y, .25):
        q = RO.push_out(x, y, .6)
        if q is None or math.dist(q, (x, y)) > 4: return None
        x, y = q; p = Point(x, y)
    for b in _ctx(cell)[2]:
        if b.contains(p): return None
    return x, y

def _dz(cell, x, y):
    sf = surfaces(cell)
    for k, dz in (("pavement", .13), ("path_paved", .13), ("steps", .13), ("parking", .0),
                  ("carriageway", .0), ("yard", .06), ("grass", .06), ("wood", .06), ("bare", .05)):
        g = sf.get(k)
        if g is not None and g.contains(Point(x, y)): return dz
    return .06

def _road_angle(cell, x, y):
    b = _near_road(cell, x, y)
    if not b: return 0.0
    ln = b[1]; s = ln.project(Point(x, y))
    a, c = ln.interpolate(max(0., s - .5)), ln.interpolate(min(ln.length, s + .5))
    return math.degrees(math.atan2(c.y - a.y, c.x - a.x))

def _fence(m, poly, h=2.2, color=HOARD, lod=0, cell=None):
    """Sheet-steel hoarding around a polygon; segments that would stand in a lane or inside a building are left out (gates)."""
    ring = list(poly.exterior.coords)
    blds = _ctx(cell)[2] if cell else []
    for i in range(len(ring) - 1):
        (x0, y0), (x1, y1) = ring[i], ring[i + 1]
        n = max(1, round(math.dist((x0, y0), (x1, y1)) / 3.))
        for j in range(n):
            ax, ay = x0 + (x1 - x0) * j / n, y0 + (y1 - y0) * j / n
            bx, by = x0 + (x1 - x0) * (j + 1) / n, y0 + (y1 - y0) * (j + 1) / n
            za, zb = ground(ax, ay), ground(bx, by)
            mx, my = (ax + bx) / 2, (ay + by) / 2
            if RO.in_lane(mx, my, .4): continue
            if any(b.contains(Point(mx, my)) for b in blds): continue
            m.wall("metal", Wall((ax, ay), (bx, by), min(za, zb) - .1, max(za, zb) + h), color=color)
            if lod == 0:
                m.tube("metal_dark", [(ax, ay, za - .1), (ax, ay, za + h + .12)], .05, 4, color="#5a6167")

def _crane(m, x, y, ang, h=34.0, jib=26.0, lod=0):
    """Tower crane: lattice mast, cab, jib over the building, counter-jib with weights."""
    z = ground(x, y); ca, sa = math.cos(ang), math.sin(ang)
    deg = math.degrees(ang)
    def P(u, v, zz): return (x + u * ca - v * sa, y + u * sa + v * ca, zz)
    m.box("concrete", (x, y, z + .1), (2.6, 2.6, .4))                    # base pad, under 30 cm
    w = .7
    cs = [(1, 1), (1, -1), (-1, -1), (-1, 1)]
    nseg, dh = 4, h / 4
    for i in range(1, nseg + 1):
        zz = z + i * dh
        for k in range(4):
            a, b2 = cs[k], cs[(k + 1) % 4]
            m.tube("metal", [P(a[0] * w, a[1] * w, zz), P(b2[0] * w, b2[1] * w, zz)], .06, 4, color=CRANE)
    for cu, cv in cs:
        m.tube("metal", [P(cu * w, cv * w, z), P(cu * w, cv * w, z + h)], .08, 4, color=CRANE)
    if lod == 0:
        for i in range(nseg):
            z0, z1 = z + i * dh, z + (i + 1) * dh
            for k in range(4):
                a, b2 = cs[k], cs[(k + 1) % 4]
                m.tube("metal", [P(a[0] * w, a[1] * w, z0), P(b2[0] * w, b2[1] * w, z1)], .05, 4, color=CRANE)
    top = z + h
    m.box("metal", (x, y, top + .9), (2.2, 1.8, 1.8), rot=deg, color=CRANE)
    for v in (-.55, .55):
        m.tube("metal", [P(0, v, top + 1.6), P(jib, v * .35, top + 1.6)], .07, 4, color=CRANE)
    m.tube("metal", [P(0, 0, top + 3.0), P(jib * .85, 0, top + 1.9)], .07, 4, color=CRANE)
    if lod == 0:
        for i in range(8):
            u0, u1 = jib * i / 8, jib * (i + 1) / 8
            m.tube("metal", [P(u0, .55 * (1 - u0 / jib * .65), top + 1.6), P(u1, 0, top + 1.9 + u1 / jib * 1.1)], .04, 4, color=CRANE)
    m.box("metal", (x - ca * 4.5, y - sa * 4.5, top + 1.7), (9.0, 1.6, .5), rot=deg, color=CRANE)
    m.box("concrete", (x - ca * 8.0, y - sa * 8.0, top + 1.2), (2.4, 1.4, 2.2), rot=deg)
    m.tube("metal", [P(0, 0, top + 4.6), P(jib * .7, 0, top + 2.0)], .03, 3, color="#3f4245")
    m.tube("metal", [P(0, 0, top + 4.6), P(-8.0, 0, top + 2.0)], .03, 3, color="#3f4245")
    m.tube("metal", [P(.9, 0, top + 1.6), P(0, 0, top + 4.6)], .06, 4, color=CRANE)
    m.tube("metal", [P(-.9, 0, top + 1.6), P(0, 0, top + 4.6)], .06, 4, color=CRANE)

def _container(m, x, y, ang, color):
    z = ground(x, y)
    m.box("metal", (x, y, z + 1.3), (6.0, 2.4, 2.6), rot=ang, color=color)

def _path(m, pts, wd=1.3):
    r = rng("path", pts[0])
    for i in range(len(pts) - 1):
        a, b = pts[i], pts[i + 1]
        za, zb = ground(*a) + .03, ground(*b) + .03
        dx, dy = b[0] - a[0], b[1] - a[1]; L = math.hypot(dx, dy) or 1
        nx, ny = -dy / L * wd / 2, dx / L * wd / 2
        k = .92 + .12 * r.random()
        m.quad("soil", (a[0] - nx, a[1] - ny, za), (b[0] - nx, b[1] - ny, zb),
               (b[0] + nx, b[1] + ny, zb), (a[0] + nx, a[1] + ny, za), color="#%02x%02x%02x" % (int(150 * k), int(136 * k), int(114 * k)))

# ------------------------------------------------------------------ the cell
def build(cell, m, lod):
    site = D.by_id["w1150081861"]
    _cbox = cell_box(cell).buffer(-2)
    _fence(m, Polygon(site.ring).buffer(5.0).intersection(_cbox), 2.2, HOARD, lod, cell)
    cx = sum(p[0] for p in site.ring) / len(site.ring); cy = sum(p[1] for p in site.ring) / len(site.ring)
    _crane(m, -492, -2368, math.atan2(cy + 2368, cx + 492), 34.0, 26.0, lod)
    _container(m, -448, -2392, _road_angle(cell, -448, -2392), CONT[0])
    _container(m, -476, -2354, _road_angle(cell, -476, -2354), CONT[1])
    # worn paths through the yards: between the blocks, from street to street
    _path(m, [(-492, -2296), (-490, -2304), (-484, -2310), (-477, -2309)])
    _path(m, [(-492, -2296), (-502, -2298), (-512, -2298), (-518, -2302)])
    _path(m, [(-500, -2252), (-486, -2254), (-472, -2254), (-462, -2250), (-456, -2242)])
    _path(m, [(-517, -2296), (-517, -2286), (-517, -2272), (-519, -2258), (-520, -2246)])
    _path(m, [(-440, -2300), (-450, -2306), (-455, -2292), (-453, -2282)])

def place(cell):
    out = []
    def add(name, x, y, to=None, rot=None):
        q = _fix(cell, x, y)
        if q is None: return
        x, y = q
        if rot is None:
            rot = math.degrees(math.atan2(to[1] - y, to[0] - x)) if to else 0.
        out.append((name, round(x, 2), round(y, 2), round(ground(x, y) + _dz(cell, x, y), 2), round(rot, 1), 1.0))
    add("furniture/bench", -476, -2228, to=(-480, -2233))
    add("furniture/bin_steel", -475, -2231)
    add("furniture/bin_steel", -440, -2296)
    add("furniture/container_green", -446, -2296, rot=90.)
    # bollards either side of the parking entrance mouth
    b = _near_road(cell, -422, -2380)
    if b:
        ln = b[1]; s = ln.project(Point(-422, -2380))
        a, c = ln.interpolate(max(0., s - .5)), ln.interpolate(min(ln.length, s + .5))
        ang = math.atan2(c.y - a.y, c.x - a.x) + math.pi / 2
        for sgn in (-1, 1):
            add("furniture/bollard", -422 + math.cos(ang) * 2.4 * sgn, -2380 + math.sin(ang) * 2.4 * sgn)
    return out