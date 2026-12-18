"""Courtyards and street life of c-3_-9 (old village core around Св. Пантелеймон):
church yard with fence, gate, benches and shrubs; worn dirt paths between the houses;
clothes lines, vegetable plots ringed with tyres; sheet-steel fence around the building site.
Lod 1 (far) gets nothing - the ground modules already carry the silhouette."""
import math
import shapely
from shapely.geometry import Point, Polygon, LineString
from ks import ground, rng, D
from ks import roads as R

CELL = "c-3_-9"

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

def _site(m, ring, r):
    """Sheet-steel construction fence with posts and one open gate."""
    P = LineString(list(ring) + [ring[0]])
    n = max(4, int(P.length / 2.5))
    pp = [P.interpolate(t * P.length / n) for t in range(n)]
    gate = P.length * .35
    cols = ["#9aa0a4", "#8d9498", "#a2a8ac", "#93999d"]
    for i in range(n):
        p, q = pp[i], pp[(i + 1) % n]
        zp, zq = ground(p.x, p.y), ground(q.x, q.y)
        m.box("metal", (p.x, p.y, zp + .9), (.07, .07, 1.8), 0, "#7c8286")
        if abs(P.project(p) - gate) > 2.2:
            m.quad("metal", (p.x, p.y, zp + .05), (q.x, q.y, zq + .05), (q.x, q.y, zq + 1.75), (p.x, p.y, zp + 1.75), cols[i % 4])

# ---------------------------------------------------------------- the cell
def build(cell, m, lod):
    if lod:
        return
    r = rng(cell, "yard")
    # ---- church front: low fence with the gate in front of the door, paved walk to the steps.
    #      West and north stay open - Църковна runs right along the church's west wall.
    _fence(m, [(-2218, -3252), (-2217.4, -3252)], 1.1, r, closed=False)        # gate jamb, west
    _fence(m, [(-2214.6, -3252), (-2204, -3252)], 1.1, r, closed=False)        # south fence
    _fence(m, [(-2204, -3252), (-2204, -3230)], 1.1, r, closed=False)          # east fence
    gz = ground(-2216, -3252)
    m.tube("metal", [(-2217.4, -3252, gz + 1.0), (-2218.1, -3250.6, gz + .5)], .015, 4, "#6d7073")   # open gate leaves
    m.tube("metal", [(-2214.6, -3252, gz + 1.0), (-2213.9, -3250.6, gz + .5)], .015, 4, "#6d7073")
    _path(m, [(-2216, -3251.5), (-2216, -3244.5)], 1.6)
    m.drape("paving_slab", Polygon([(-2218.5, -3251), (-2213.5, -3251), (-2213.5, -3244), (-2218.5, -3244)]), dz=.13, step=2)
    for sx, sy in ((-2210.5, -3250.8), (-2205.8, -3250.6)):
        _shrub(m, sx, sy, 1.1, r)
    # ---- worn dirt paths the residents actually take between the houses
    _path(m, [(-2300, -3288), (-2310, -3290), (-2320, -3294), (-2330, -3298)], 1.0)
    _path(m, [(-2262, -3284), (-2270, -3282), (-2280, -3278)], 1.0)
    _path(m, [(-2345, -3272), (-2352, -3274), (-2358, -3276)], 1.0)
    # ---- clothes lines in the yards along Богова стъпка
    for x, y, a in ((-2262, -3286, 10), (-2302, -3299, 30), (-2341, -3284, 20)):
        if _ok(x, y):
            _clothes(m, x, y, a, r)
    # ---- vegetable plots with tyres
    if _ok(-2333, -3311): _veg(m, -2333, -3311, 5, 4, 5, r)
    if _ok(-2322, -3345): _veg(m, -2322, -3345, 5, 4, 0, r)
    # ---- the building site between the church and the houses (fence set back 3 m from the plot edge)
    _site(m, [(-2267.9, -3242.1), (-2255.1, -3264.4), (-2233.7, -3252.2), (-2246.5, -3229.9)], r)

def place(cell):
    r = rng(cell, "place")
    # benches: one in the church front, one at the bus stop corner on Църковна
    for x, y, rot in ((-2210, -3248.5, 90), (-2317.5, -3357.5, 45)):
        if _ok(x, y):
            yield "furniture/bench", x, y, ground(x, y) + .06, rot, 1