"""c06_-5 (Manastriski livadi, NW): the four buildings under the Околовръстен път ramps.

The cell is mostly grass and yards with a saw-tooth block against the interchange, so what it
needs that no other module draws: two roadside billboards, the 110 kV pylon that crosses the
cell (the line continues into the neighbours), worn dirt paths from the street to the two
staircase entrances of the block, and a small fence around the substation."""
import math
from ks import Wall, D, ground, rng, cell_box, surfaces
from ks import roads as RO
from shapely.geometry import Point, Polygon, box as SBox
from signs import sign_uv

HOARD = "#77828a"          # dusty blue-grey site hoarding
MAST = "#8f8878"
WIRE = "#4a4742"
STEEL = "#9aa0a0"         # galvanized lattice steel

_C = {}
def _ctx(cell):
    """Cell box, nearby drivable road centrelines and building polygons (once per process)."""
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
    """A prop position: pushed out of a traffic lane, dropped when inside a building."""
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

# ------------------------------------------------------------------ billboards
def _billboard(m, cell, x, y, kind, w=6.0, h=3.0, ph=4.3):
    """Two steel posts and a framed panel, face turned to the road it advertises to."""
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
    for sgn in (-1, 1):                                   # posts, single tube: no vertex in the 0.2-3.2 m band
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

# ------------------------------------------------------------------ pylon and wires
def _pylon(m, x, y, ang, h=32.0, lod=0):
    """110 kV lattice pylon; returns the four conductor attachment points."""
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
    """Where the ray (x,y)+t*(dx,dy) leaves the cell box."""
    t = 1e9
    for p0, d0, lo, hi in ((x, dx, bx[0], bx[2]), (y, dy, bx[1], bx[3])):
        if abs(d0) > 1e-9:
            t = min(t, max((lo - p0) / d0, (hi - p0) / d0))
    return (x + dx * t, y + dy * t)

# ------------------------------------------------------------------ fences and paths
def _fence(m, poly, h=2.2, color=HOARD, lod=0):
    """Sheet-steel fence around a polygon; segments that would stand in a lane are left out (gates)."""
    ring = list(poly.exterior.coords)
    for i in range(len(ring) - 1):
        (x0, y0), (x1, y1) = ring[i], ring[i + 1]
        n = max(1, round(math.dist((x0, y0), (x1, y1)) / 3.))
        for j in range(n):
            ax, ay = x0 + (x1 - x0) * j / n, y0 + (y1 - y0) * j / n
            bx, by = x0 + (x1 - x0) * (j + 1) / n, y0 + (y1 - y0) * (j + 1) / n
            za, zb = ground(ax, ay), ground(bx, by)
            if RO.in_lane((ax + bx) / 2, (ay + by) / 2, .4): continue
            m.wall("metal", Wall((ax, ay), (bx, by), min(za, zb) - .1, max(za, zb) + h), color=color)
            if lod == 0:
                m.tube("metal_dark", [(ax, ay, za - .1), (ax, ay, za + h + .12)], .05, 4, color="#5f5c55")

def _path(m, pts, wd=1.3):
    """Worn dirt path: flat quads 3 cm above the terrain, one per leg."""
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
    r = rng(cell, "cell")
    kinds = ["poster_sale", "poster_concert", "poster_loto", "notice"]
    for (x, y) in ((-410, -2557), (-448, -2508)):
        _billboard(m, cell, x, y, r.choice(kinds))
    # the 110 kV line crosses the cell west-east; stubs run to the cell edge, wires sag between
    px, py = -526, -2435
    z = ground(px, py)
    tx, ty = -365 - px, -2470 - py
    tl = math.hypot(tx, ty); tx, ty = tx / tl, ty / tl
    ang = math.atan2(ty, tx) + math.pi / 2                    # arms across the line
    tips = _pylon(m, px, py, ang, 32.0, lod)
    bx = cell_box(cell).bounds
    for sgn, (dx, dy) in ((1, (tx, ty)), (-1, (-tx, -ty))):
        e = _to_box(px, py, dx, dy, bx)
        for s, f, tip in tips:
            _wire(m, tip, (e[0], e[1], tip[2] - 1.5), math.dist(tip[:2], e) * .02, lod)
    # worn paths: from the street by w1288149629 to the two staircase entrances
    _path(m, [(-542, -2440), (-536, -2428), (-532, -2416), (-529, -2407)])
    _path(m, [(-560, -2432), (-550, -2426), (-540, -2423), (-532, -2416)])
    _path(m, [(-504, -2404), (-510, -2414), (-520, -2426), (-532, -2416)])
    sub = D.by_id["w1446567586"]
    _fence(m, Polygon(sub.ring).buffer(2.5), 2.0, "#8d8a80", lod)

def place(cell):
    out = []
    def add(name, x, y, to=None):
        q = _fix(cell, x, y)
        if q is None: return
        x, y = q
        rot = math.degrees(math.atan2(to[1] - y, to[0] - x)) if to else 0.
        out.append((name, round(x, 2), round(y, 2), round(ground(x, y) + _dz(cell, x, y), 2), round(rot, 1), 1.0))
    add("furniture/bench", -527, -2402, to=(-529, -2405))
    add("furniture/bench", -506, -2396, to=(-504, -2399))
    add("furniture/bin_steel", -531, -2401)
    add("furniture/bin_steel", -508, -2394)
    add("furniture/bin_steel", -468, -2421, to=(-468, -2429))
    return out