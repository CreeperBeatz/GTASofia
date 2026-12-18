"""Street life of c-2_-10 (the Орешарска / Телериг bend, villas, garages and the wood):
a sheet-steel fence around the building site with its gate to the street, worn dirt stubs
towards the memorial and the fitness corner, clothes lines, vegetable plots with tyres,
a picnic spot at the wood edge.
Lod 1 (far) gets nothing - the ground modules already carry the silhouette."""
import math
import shapely
from shapely.geometry import Point, Polygon, LineString
from ks import ground, rng, D
from ks import roads as R

CELL = "c-2_-10"

# ---------------------------------------------------------------- shared helpers (standalone)
_HS = None
def _hs():
    global _HS
    if _HS is None:
        _HS = shapely.union_all([Polygon(b.ring).buffer(.2) for b in D.in_cell("buildings", CELL)] or [Polygon()])
    return _HS

def _ok(x, y):
    if R.in_lane(x, y, .4):
        return False
    return not _hs().contains(Point(x, y))

def _fence(m, pts, h, r, closed=True):
    """Wire fence: square posts every ~2.4 m, two tubes between."""
    P = LineString(list(pts) + ([pts[0]] if closed else []))
    n = max(2, int(P.length / 2.4) + 1)
    pp = [P.interpolate(t * P.length / (n - 1)) for t in range(n)]
    z = [ground(p.x, p.y) for p in pp]
    for p, zz in zip(pp, z):
        m.box("metal", (p.x, p.y, zz + h / 2 - .05), (.05, .05, h), 0, "#6d7073")
    for hh in (.52 * h, .92 * h):
        m.tube("metal", [(p.x, p.y, zz + hh) for p, zz in zip(pp, z)], .012, 4, "#7a7d80")

def _clothes(m, x, y, ang, r):
    """Two posts and a wire with a few faded sheets of laundry."""
    a = math.radians(ang); dx, dy = math.cos(a), math.sin(a); L = 3.2
    p1 = (x - dx * L / 2, y - dy * L / 2); p2 = (x + dx * L / 2, y + dy * L / 2)
    z1, z2 = ground(*p1), ground(*p2)
    for (px, py), zz in ((p1, z1), (p2, z2)):
        m.box("metal", (px, py, zz + 1.05), (.06, .06, 2.1), 0, "#8a8d90")
    m.tube("metal", [(p1[0], p1[1], z1 + 2.0), (p2[0], p2[1], z2 + 2.0)], .008, 4, "#5f6265")
    for k in range(r.randint(2, 3)):
        t = .22 + .3 * k + r.uniform(-.04, .04)
        cx, cy = p1[0] + dx * L * t, p1[1] + dy * L * t
        zz = z1 + (z2 - z1) * t + 1.98
        w, h = r.uniform(.7, 1.1), r.uniform(.6, .9)
        m.quad("fabric", (cx - dx * w / 2, cy - dy * w / 2, zz), (cx + dx * w / 2, cy + dy * w / 2, zz),
               (cx + dx * w / 2, cy + dy * w / 2, zz - h), (cx - dx * w / 2, cy - dy * w / 2, zz - h),
               r.choice(["#d8d4c6", "#b8c4cc", "#c9a8a8", "#a8b8a0", "#e0d8c0"]))

def _veg(m, x, y, w, d, ang, r):
    """Fenced vegetable plot with a soil bed and old tyres at the corners."""
    a = math.radians(ang); dx, dy = math.cos(a), math.sin(a); px, py = -dy, dx
    ring = [(x + dx * u + px * v, y + dy * u + py * v) for u, v in ((-w / 2, -d / 2), (w / 2, -d / 2), (w / 2, d / 2), (-w / 2, d / 2))]
    m.polygon("soil", ring, z=lambda xs, ys: ground(xs, ys) + .03)
    _fence(m, ring, .8, r)
    for tx, ty in (ring[0], ring[2]):
        m.revolve("rubber", [(.19, 0), (.33, 0), (.33, .24), (.19, .24), (.19, 0)], (tx, ty, ground(tx, ty)), 10, "#26282a")
    for k in range(3):                                            # ridges of soil, freshly dug
        u = -w / 2 + (k + 1) * w / 4
        m.ribbon("soil", [(x + px * u - dx * d * .35, y + py * u - dy * d * .35), (x + px * u + dx * d * .35, y + py * u + dy * d * .35)],
                 .3, z=lambda xs, ys: ground(xs, ys) + .12)

def _path(m, pts, wd):
    m.ribbon("soil", pts, wd, z=lambda xs, ys: ground(xs, ys) + .02)

def _shrub(m, x, y, s, r):
    z = ground(x, y)
    for k in range(4):
        a = k * math.pi / 4 + r.uniform(-.2, .2)
        dx, dy = math.cos(a) * s / 2, math.sin(a) * s / 2
        m.quad("leaf", (x - dx, y - dy, z), (x + dx, y + dy, z), (x + dx, y + dy, z + s * .8), (x - dx, y - dy, z + s * .8),
               uv=[(0, 0), (1, 0), (1, 1), (0, 1)], color=r.choice(["#7d8f6d", "#8a9a78", "#75876a"]))

def _site(m, ring, gate, r):
    """Sheet-steel construction fence with posts; panels omitted near the gate (x, y)."""
    P = LineString(list(ring) + [ring[0]])
    n = max(4, int(P.length / 2.5))
    pp = [P.interpolate(t * P.length / n) for t in range(n)]
    g = Point(*gate)
    cols = ["#9aa0a4", "#8d9498", "#a2a8ac", "#93999d"]
    for i in range(n):
        p, q = pp[i], pp[(i + 1) % n]
        zp, zq = ground(p.x, p.y), ground(q.x, q.y)
        m.box("metal", (p.x, p.y, zp + .9), (.07, .07, 1.8), 0, "#7c8286")
        if g.distance(Point(p.x, p.y)) > 2.2 and g.distance(Point(q.x, q.y)) > 2.2:
            m.quad("metal", (p.x, p.y, zp + .05), (q.x, q.y, zq + .05), (q.x, q.y, zq + 1.75), (p.x, p.y, zp + 1.75), cols[i % 4])

# ---------------------------------------------------------------- the cell
def build(cell, m, lod):
    if lod:
        return
    r = rng(cell, "bend")
    # ---- the building site at the Орешарска / Герганица corner: fence set back from the
    #      plot edge, gate opening towards the street (the mapped plot touches the lane)
    _site(m, [(-2062.3, -3551.7), (-2056.5, -3539.6), (-2080.0, -3528.5), (-2085.8, -3540.6)],
          (-2059.4, -3545.6), r)
    # ---- worn dirt stubs: one from the fitness corner down to the pavement,
    #      one from the Герганица corner towards the memorial
    _path(m, [(-2035, -3573), (-2038, -3578), (-2042, -3583)], 1.0)
    _path(m, [(-2023, -3545), (-2028, -3540), (-2033, -3536), (-2040, -3532)], 0.9)
    # ---- shrubs by the corners and one inside the site gate
    for sx, sy in ((-2031, -3560), (-2025, -3548), (-2037, -3537), (-2070, -3545)):
        if _ok(sx, sy):
            _shrub(m, sx, sy, .9 + r.random() * .5, r)
    # ---- clothes lines in the yards
    for x, y, a in ((-2063, -3424, 15), (-2122, -3468, -25), (-2108, -3432, 20)):
        if _ok(x, y):
            _clothes(m, x, y, a, r)
    # ---- vegetable plots with tyres
    if _ok(-2092, -3417): _veg(m, -2092, -3417, 4, 3, -10, r)
    if _ok(-2148, -3577): _veg(m, -2148, -3577, 5, 4, 40, r)

def place(cell):
    r = rng(cell, "place")
    # a picnic spot at the wood edge, bench facing the path
    for nm, x, y, rot in (("furniture/bench", -2170, -3585, 90), ("furniture/picnic_table", -2174, -3588, 30)):
        if _ok(x, y):
            yield nm, x, y, ground(x, y) + .06, rot, 1