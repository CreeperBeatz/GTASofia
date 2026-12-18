"""c07_-5 (Manastriski livadi, north): the Бяло поле / бул. България corner with the two towers.

What this cell needs that no other module draws: two billboards by the roads, the 110 kV line
that runs through the cell on four pylons (the map even has the line as data), worn dirt paths
from the small parking to the tower entrances and into the wood, and a little street furniture
by the tower lobbies."""
import math
from ks import Wall, D, ground, rng, cell_box, surfaces
from ks import roads as RO
from shapely.geometry import Point, Polygon, box as SBox
from signs import sign_uv

HOARD = "#77828a"
WIRE = "#4a4742"
STEEL = "#9aa0a0"         # galvanized lattice steel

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

def _billboard(m, cell, x, y, kind, w=6.0, h=3.0, ph=4.3):
    z = ground(x, y)
    b = _near_road(cell, x, y)
    if b:
        ln = b[1]; s = ln.project(Point(x, y))
        p1, p2 = ln.interpolate(max(0., s - .5)), ln.interpolate(min(ln.length, s + .5))
        ang = math.atan2(p2.y - p1.y, p2.x - p1.x)
        q = ln.interpolate(s); fx, fy = q.x - x, q.y - y
    else:
        ang, fx, fy = 0., 1., 0.
    fl = math.hypot(fx, fy) or 1.; fx, fy = fx / fl, fy / fl
    tx, ty = math.cos(ang), math.sin(ang)
    for sgn in (-1, 1):
        px, py = x + tx * sgn * (w / 2 - .5), y + ty * sgn * (w / 2 - .5)
        m.tube("metal_dark", [(px, py, z - .15), (px, py, z + ph)], .13, 6, color="#4a4d50")
    cz = z + ph
    m.box("metal_dark", (x - fx * .05, y - fy * .05, cz + h / 2), (w + .12, .12, h + .12), rot=math.degrees(ang))
    uv = sign_uv(kind)
    rx, ry = -fy, fx                                             # viewer's right when standing on the road looking at the poster
    def pt(u, v): return (x + u * rx + fx * .04, y + u * ry + fy * .04, cz + v)
    m.quad("sign", pt(-w / 2, 0), pt(w / 2, 0), pt(w / 2, h), pt(-w / 2, h), uv=uv)
    def pb(u, v): return (x + u * rx - fx * .12, y + u * ry - fy * .12, cz + v)
    m.quad("metal", pb(w / 2, h), pb(-w / 2, h), pb(-w / 2, 0), pb(w / 2, 0), color="#9a958a")

def _pylon(m, x, y, ang, h=32.0, lod=0):
    z = ground(x, y); ca, sa = math.cos(ang), math.sin(ang)
    def P(u, v, zz): return (x + u * ca - v * sa, y + u * sa + v * ca, zz)
    fr = [0., .22, .45, .68, .86, 1.]
    rad = [2.3 + (.9 - 2.3) * f for f in fr]
    cs = [(1, 1), (1, -1), (-1, -1), (-1, 1)]
    for cu, cv in cs:
        m.tube("metal", [P(cu * rad[i], cv * rad[i], z + fr[i] * h) for i in range(len(fr))], .09, 4, color=STEEL)
    for i in range(1, len(fr)):
        for k in range(4):
            a, b2 = cs[k], cs[(k + 1) % 4]
            m.tube("metal", [P(a[0] * rad[i], a[1] * rad[i], z + fr[i] * h), P(b2[0] * rad[i], b2[1] * rad[i], z + fr[i] * h)], .06, 4, color=STEEL)
            if lod == 0:
                m.tube("metal", [P(a[0] * rad[i - 1], a[1] * rad[i - 1], z + fr[i - 1] * h), P(b2[0] * rad[i], b2[1] * rad[i], z + fr[i] * h)], .05, 4, color=STEEL)
    tips = []
    for f, arm in ((.86, 5.2), (1., 4.2)):
        zz = z + f * h
        m.tube("metal", [P(-arm, 0, zz), P(arm, 0, zz)], .08, 4, color=STEEL)
        for sgn in (-1, 1):
            if lod == 0:
                m.tube("metal", [P(sgn * 1.2, sgn * 1.2, z + (f - .14) * h), P(sgn * arm, 0, zz)], .06, 4, color=STEEL)
            tips.append((sgn, f, P(sgn * arm, 0, zz)))
    return tips

def _wire(m, a, b, sag, lod=0):
    n = 6 if lod == 0 else 4
    pts = [(a[0] + (b[0] - a[0]) * i / n, a[1] + (b[1] - a[1]) * i / n,
            a[2] + (b[2] - a[2]) * i / n - sag * 4 * (i / n) * (1 - i / n)) for i in range(n + 1)]
    m.tube("metal_dark", pts, .035, 3, color=WIRE)

def _to_box(x, y, dx, dy, bx):
    t = 1e9
    for p0, d0, lo, hi in ((x, dx, bx[0], bx[2]), (y, dy, bx[1], bx[3])):
        if abs(d0) > 1e-9:
            t = min(t, max((lo - p0) / d0, (hi - p0) / d0))
    return (x + dx * t, y + dy * t)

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
PYLONS = [(-359, -2455), (-365, -2470), (-317, -2546), (-278, -2524)]     # the line, in map order

def build(cell, m, lod):
    r = rng(cell, "cell")
    kinds = ["poster_sale", "poster_concert", "poster_loto", "notice"]
    for (x, y) in ((-392, -2522), (-303, -2576)):
        _billboard(m, cell, x, y, r.choice(kinds))
    # one arm direction for the whole line so the conductors line up pylon to pylon
    bx = cell_box(cell).bounds
    dx, dy = PYLONS[1][0] - PYLONS[0][0], PYLONS[1][1] - PYLONS[0][1]
    dl = math.hypot(dx, dy); dx, dy = dx / dl, dy / dl
    ang = math.atan2(dy, dx) + math.pi / 2
    tips = [_pylon(m, x, y, ang, 32.0, lod) for x, y in PYLONS]
    for i in range(len(PYLONS) - 1):
        for (s1, f1, t1), (s2, f2, t2) in zip(tips[i], tips[i + 1]):
            _wire(m, t1, t2, math.dist(t1, t2) * .03, lod)
    for end, (px, py) in ((0, PYLONS[0]), (-1, PYLONS[-1])):              # stubs to the cell edge
        d = (dx, dy) if end else (-dx, -dy)
        e = _to_box(px, py, d[0], d[1], bx)
        for s, f, t in tips[0 if end == -1 else -1]:
            _wire(m, t, (e[0], e[1], t[2] - 1.0), math.dist(t[:2], e) * .02, lod)
    # worn paths: parking -> tower lobby -> into the wood
    _path(m, [(-394, -2444), (-372, -2450), (-350, -2456), (-330, -2464), (-316, -2484), (-302, -2488), (-290, -2484)])
    _path(m, [(-330, -2464), (-330, -2480), (-330, -2498), (-322, -2512), (-304, -2530), (-284, -2546), (-262, -2562), (-242, -2576)])
    _path(m, [(-290, -2484), (-286, -2476), (-288, -2470)])               # spur to the lobby door

def place(cell):
    out = []
    def add(name, x, y, to=None):
        q = _fix(cell, x, y)
        if q is None: return
        x, y = q
        rot = math.degrees(math.atan2(to[1] - y, to[0] - x)) if to else 0.
        out.append((name, round(x, 2), round(y, 2), round(ground(x, y) + _dz(cell, x, y), 2), round(rot, 1), 1.0))
    add("furniture/bench", -288, -2468, to=(-290, -2470))
    add("furniture/bin_steel", -286, -2466)
    add("furniture/bench", -277, -2401, to=(-281, -2402))
    add("furniture/bin_steel", -275, -2405)
    add("furniture/info_board", -331, -2497, to=(-330, -2480))
    add("furniture/bench_iron", -322, -2492, to=(-330, -2497))
    return out