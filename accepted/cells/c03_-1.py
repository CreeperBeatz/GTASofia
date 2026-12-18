"""c03_-1 - Buxton south, west half. Three things this cell misses without:
worn dirt paths from the old village houses to the streets, the cafe terrace at
the Кафе Кафе corner (w226679751), and the two building sites on the bare lots.
Sizes in metres; everything is draped on the terrain, nothing floats."""
import math
import numpy as np
import shapely
from shapely.geometry import LineString, Point, Polygon

from ks import D, ground, rng, surfaces
from ks import roads as R

CELL = "c03_-1"

VILLAGE = ("w313430954", "w1297591357", "w313430946", "w313430934", "w313430928", "w430434335", "w313430903")
PATH_W = 1.3               # worn dirt path width
FENCE_BAY = 2.5            # site fence bay
FENCE_H = 1.85
SHEET = ("#5d6b78", "#67727b", "#576470")      # muted site sheeting, never bright blue
CAFE = "w226679751"                          # the 4-fl corner with Кафе Кафе on edge 3


def _parts(g):
    return [] if g is None or g.is_empty else list(getattr(g, "geoms", [g]))


def _cafe_frame():
    """Wall corner, direction along the wall and outward normal of the cafe facade."""
    b = D.by_id.get(CAFE)
    if not b: return None
    ring = [tuple(p) for p in b["ring"]]
    if len(ring) < 5: return None
    p0, p1 = np.array(ring[3]), np.array(ring[4])
    d = p1 - p0
    L = float(np.hypot(*d)) or 1
    d = d / L
    return p0, d, np.array([d[1], -d[0]])          # ring is CCW: (dy,-dx) points out


def build(cell, m, lod):
    if lod: return
    r = rng(cell, "c03")
    sf = surfaces(cell)
    bld = shapely.union_all([Polygon(b["ring"]) for b in D.in_cell("buildings", cell)])
    avoid = shapely.union_all([q for q in (
        (sf.get("carriageway") or Polygon()).buffer(.3),
        (sf.get("pavement") or Polygon()).buffer(.05),
        (sf.get("path_paved") or Polygon()).buffer(.05),
        bld.buffer(.35)) if not q.is_empty])
    allowed = shapely.union_all([q for k in ("grass", "yard", "bare") for q in _parts(sf.get(k))]) if any(sf.get(k) for k in ("grass", "yard", "bare")) else None
    _paths(m, sf, avoid, allowed, r)
    _cafe(m, sf)
    for g in _parts(sf.get("bare")):
        if g.area > 60: _site(m, g, r)


# ---------------------------------------------------------------- worn village paths
def _paths(m, sf, avoid, allowed, r):
    for hid in VILLAGE:
        b = D.by_id.get(hid)
        if not b: continue
        cx, cy = b["centre"]
        near = R.drivable_near(cx, cy, 55)
        if not near: continue
        q = min(near, key=lambda q: R.line(q).distance(Point(cx, cy)) - q["width"] / 2)
        l = R.line(q)
        t = l.interpolate(l.project(Point(cx, cy)))
        dx, dy = cx - t.x, cy - t.y
        n = math.hypot(dx, dy) or 1
        end = (t.x + dx / n * (q["width"] / 2 + .6), t.y + dy / n * (q["width"] / 2 + .6))
        p = LineString([(cx, cy), end]).buffer(PATH_W / 2 + r.uniform(-.08, .2), cap_style=2, join_style=2)
        p = p.difference(avoid)
        if allowed is not None: p = p.intersection(allowed)
        if p.is_empty or p.area < 2: continue
        m.drape("soil", p, .035, 2.0)


# ---------------------------------------------------------------- cafe terrace
def _cafe(m, sf):
    f = _cafe_frame()
    if not f: return
    p0, d, n = f
    g = Polygon([tuple(p0 + d * u + n * v) for u, v in ((3.0, .15), (11.0, .15), (11.0, 3.6), (3.0, 3.6))])
    yard = sf.get("yard")
    if yard is not None and not yard.is_empty: g = g.intersection(yard)
    if g.is_empty or g.area < 6: return
    m.drape("paving", g, .05, 2.0)


# ---------------------------------------------------------------- building sites
def _site(m, g, r):
    x0, y0, x1, y1 = g.bounds
    for fx, fy, rad, h, mat in ((.3, .38, 2.9, 1.3, "gravel"), (.74, .62, 2.1, .95, "sand")):
        cx, cy = x0 + (x1 - x0) * fx, y0 + (y1 - y0) * fy
        a = np.linspace(0, 2 * math.pi, 12, endpoint=False)
        if R.in_lane(cx, cy, .5) or any(R.in_lane(cx + math.cos(t) * rad * .8, cy + math.sin(t) * rad * .8, .5) for t in a): continue
        m.revolve(mat, [(0., -.3), (rad, -.3), (rad * .85, h * .3), (rad * .45, h * .78), (0., h)], (cx, cy, ground(cx, cy)), sides=10)
    # fence along the lot edges that stay clear of the traffic
    ring = list(g.exterior.coords)
    runs = []
    for a, b in zip(ring[:-1], ring[1:]):
        a, b = np.array(a), np.array(b)
        Ln = float(np.hypot(*(b - a)))
        if Ln < 1.5: continue
        k = max(2, int(Ln // FENCE_BAY))
        run = []
        for t in range(k + 1):
            p = a + (b - a) * t / k
            if R.in_lane(p[0], p[1], .5):
                if len(run) > 1: runs.append(run)
                run = []
            else: run.append(p)
        if len(run) > 1: runs.append(run)
    for run in runs:
        for p, q in zip(run[:-1], run[1:]):
            za, zb = float(ground(*p)), float(ground(*q))
            w = q - p
            w = w / (float(np.hypot(*w)) or 1)
            nn = np.array([-w[1], w[0]]) * .03
            col = r.choice(SHEET)
            for s in (1., -1.):
                m.quad("metal", (p[0] + nn[0] * s, p[1] + nn[1] * s, za - .05), (q[0] + nn[0] * s, q[1] + nn[1] * s, zb - .05),
                       (q[0] + nn[0] * s, q[1] + nn[1] * s, zb + FENCE_H), (p[0] + nn[0] * s, p[1] + nn[1] * s, za + FENCE_H), col)
        for p in run:
            zg = float(ground(*p))
            m.box("metal_dark", (p[0], p[1], zg + FENCE_H / 2 - .05), (.09, .09, FENCE_H + .1), 0, "#4a5056")


# ---------------------------------------------------------------- placed props
def place(cell):
    r = rng(cell, "c03p")
    bld = [Polygon(b["ring"]).buffer(-.2) for b in D.in_cell("buildings", cell)]

    def spot(x, y, dz=.06):
        if R.in_lane(x, y, .35): return None
        if any(b.contains(Point(x, y)) for b in bld): return None
        return ground(x, y) + dz

    f = _cafe_frame()
    if f:
        p0, d, n = f
        wall_ang = math.degrees(math.atan2(d[1], d[0]))
        out_ang = math.degrees(math.atan2(-n[1], -n[0]))
        for u, v, name, rot in ((4.8, 1.9, "picnic_table", wall_ang + 12), (9.2, 1.9, "picnic_table", wall_ang - 70),
                                (7.0, 3.0, "bench_iron", out_ang), (3.6, 3.0, "bench", out_ang + 90)):
            x, y = p0 + d * u + n * v
            z = spot(x, y, .05)
            if z is not None: yield "furniture/" + name, x, y, z, rot, .95 + .1 * r.random()
    for x, y, rot in ((-1131.5, -1672.5, 150), (-1121.0, -1662.0, 200)):
        z = spot(x, y)
        if z is not None: yield "furniture/bench_iron", x, y, z, rot, .92 + .16 * r.random()
    # site container and a couple of bags by the big site
    for x, y, rot, name in ((-1071.0, -1637.5, 25, "container"), (-1066.5, -1640.0, 0, "trashbag"), (-1067.5, -1639.0, 130, "trashbag")):
        z = spot(x, y, 0.)
        if z is not None: yield "furniture/" + name, x, y, z, rot, 1.0