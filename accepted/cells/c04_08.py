"""c04_08 - ж.к. Славия blk. 26-36: worn desire paths from the pavement to the brick rows,
clothes lines and small fenced garden plots in the courtyards, a flagpole by the school.
Geometry in lod 0 only (props carry the far view)."""
import math, functools
import numpy as np, shapely
from shapely.geometry import Point, Polygon, LineString, box as SBox
from ks import D, ground, rng, Mesh
from ks import roads as RO

CLOTH = ("#93a0a8", "#79897c", "#ad8a72", "#68788c", "#b5ab97", "#8a6a5c", "#5d6870", "#9c968a")

# ------------------------------------------------------------------ where things may stand
@functools.lru_cache(None)
def _blockers(cell):
    x0, y0, x1, y1 = D.cells[cell]["bounds"]; near = SBox(x0, y0, x1, y1).buffer(50)
    lane = shapely.union_all([RO.line(r).buffer(r["width"] / 2 - .1, cap_style=2)
                              for r in RO.drivable() if not r.get("tunnel") and not r.get("bridge")
                              and RO.line(r).intersects(near)] or [Point(1e7, 1e7)])
    hs = shapely.union_all([b.poly().buffer(-.3) for b in D.buildings if b.poly().intersects(near)] or [Point(1e7, 1e7)])
    shapely.prepare(lane); shapely.prepare(hs); return lane, hs

def _free(cell, x, y, r=1.2):
    lane, hs = _blockers(cell)
    s = SBox(x - r, y - r, x + r, y + r)
    return not lane.intersects(s) and not hs.intersects(s)

def _spot(cell, cx, cy, rad, r, tries=40, rect=(1.0, 1.0)):
    """A free spot near (cx, cy); None if there is none."""
    for _ in range(tries):
        a, d = r.uniform(0, 2 * math.pi), r.uniform(rad * .3, rad)
        x, y = cx + math.cos(a) * d, cy + math.sin(a) * d
        if _free(cell, x, y, max(rect)): return x, y
    return None

# ------------------------------------------------------------------ courtyard details
def clothes_line(m, p, q, r):
    """Two steel poles, a sagging wire, a few pieces of laundry between them."""
    H = 1.85
    za, zb = ground(*p), ground(*q)
    for (x, y), z in ((p, za), (q, zb)):
        m.tube("metal_dark", [(x, y, z), (x, y, z + H)], .032, 5, color="#3c4043")
    mid = ((p[0] + q[0]) / 2, (p[1] + q[1]) / 2, (za + zb) / 2 + H - .22)
    m.tube("metal_dark", [(*p, za + H - .06), mid, (*q, zb + H - .06)], .02, 3, color="#55595d")
    L = math.dist(p, q); n = max(2, round(L / 2.4))
    rot = math.degrees(math.atan2(q[1] - p[1], q[0] - p[0]))
    for i in range(n):
        t = (i + .8) / (n + .6)
        x = p[0] + (q[0] - p[0]) * t; y = p[1] + (q[1] - p[1]) * t
        zw = za + (zb - za) * t + H - .10 - .22 * math.sin(math.pi * t)      # wire sags in the middle
        if r.random() < .3:                                                  # a small towel among the sheets
            w, h = r.uniform(.3, .45), r.uniform(.35, .5)
        else:
            w, h = r.uniform(.55, .95), r.uniform(.6, 1.05)
        m.box("fabric", (x, y, zw - h / 2 - .02), (w, .015, h), rot=rot + r.uniform(-6, 6), color=r.choice(CLOTH))

def garden_plot(m, cx, cy, w, h, r):
    """A small wire-fenced plot with bare soil and a stack of old tyres."""
    ring = [(cx - w / 2, cy - h / 2), (cx + w / 2, cy - h / 2), (cx + w / 2, cy + h / 2), (cx - w / 2, cy + h / 2)]
    zs = [ground(x, y) for x, y in ring]
    m.drape("soil", Polygon(ring), dz=.05, step=2)
    posts = []
    for i in range(4):
        p, q = ring[i], ring[(i + 1) % 4]
        L = math.dist(p, q); k = max(1, round(L / 2.6))
        for j in range(k):
            t = j / k; x, y = p[0] + (q[0] - p[0]) * t, p[1] + (q[1] - p[1]) * t
            z = ground(x, y); posts.append((x, y, z))
            m.tube("metal_dark", [(x, y, z), (x, y, z + 1.05)], .025, 4, color="#3c4043")
        for hgt in (.35, .65, .95):                                            # three strands of wire
            a, b = p, q; za = ground(*a) + hgt; zb = ground(*b) + hgt
            m.tube("metal_dark", [(*a, za), (*b, zb)], .008, 3, color="#4a4e52")
    for _ in range(r.randint(1, 2)):                                          # tyre stacks
        x = cx + r.uniform(-w / 2 + 1.2, w / 2 - 1.2); y = cy + r.uniform(-h / 2 + 1.2, h / 2 - 1.2)
        z = ground(x, y)
        for k in range(r.randint(1, 2)):
            m.revolve("rubber", [(.28, .0), (.55, .02), (.56, .17), (.29, .20), (.28, .0)],
                      (x, y, z + k * .21), sides=10, color="#4c4a46")

def worn_path(m, pts, wdt=1.4):
    """A worn unpaved strip draped on the terrain."""
    m.ribbon("soil", pts, wdt, lambda xs, ys: ground(xs, ys) + .03, color="#b3a488")

def desire_paths(m, cell, r):
    """Short worn stubs from the pavement towards the block entrances."""
    x0, y0, x1, y1 = D.cells[cell]["bounds"]
    for bid in r.sample(sorted(b["id"] for b in D.in_cell("buildings", cell)
                               if b["kind"] == "apartments" and b["levels"] >= 3), 5):
        b = D.by_id[bid]; c = b.poly().centroid
        best = None
        for e in RO.drivable():
            road = e[1] if isinstance(e, tuple) else e
            if road.get("bridge") or road.get("tunnel"): continue
            L = RO.line(road)
            if not L.intersects(b.poly().buffer(30)): continue
            p = L.interpolate(L.project(c))
            if best is None or math.dist((p.x, p.y), (c.x, c.y)) < best[0]: best = (math.dist((p.x, p.y), (c.x, c.y)), p, road)
        if best is None: continue
        d, p, road = best
        if d < 8 or d > 30: continue
        u = np.array([(c.x - p.x) / d, (c.y - p.y) / d])
        s0 = np.array([p.x, p.y]) + u * (road["width"] / 2 + .8)               # start at the pavement edge
        s1 = np.array([c.x, c.y]) - u * 5.5                                    # stop short of the wall
        if np.linalg.norm(s1 - s0) < 3: continue
        s1 = s0 + u * min(np.linalg.norm(s1 - s0), r.uniform(6, 10))
        pts = [tuple(s0 + (s1 - s0) * t + np.array([-u[1], u[0]]) * r.uniform(-.4, .4)) for t in (0, .5, 1)]
        pts = [(min(max(x, x0 + 2.5), x1 - 2.5), min(max(y, y0 + 2.5), y1 - 2.5)) for x, y in pts]
        worn_path(m, pts)

# ------------------------------------------------------------------ build
def build(cell, m, lod):
    if lod > 0: return
    r = rng(cell, "yard")
    desire_paths(m, cell, r)
    # clothes lines in three courtyards between the brick rows
    for p, q in (((-866, 58), (-857, 63)), ((-874, 124), (-866, 129)), ((-845, 150), (-837, 155))):
        if _free(cell, p[0], p[1], 1.6) and _free(cell, q[0], q[1], 1.6): clothes_line(m, p, q, rng(cell, f"cloth{p}"))
    # two little garden plots in the green
    for cx, cy in ((-898, 62), (-934, 116)):
        if all(_free(cell, cx + sx * 4, cy + sy * 3, .3) for sx in (-1, 1) for sy in (-1, 1)):
            garden_plot(m, cx, cy, r.uniform(6, 8), r.uniform(4.5, 6), rng(cell, f"plot{cx}"))
    # flagpole in the school yard (132. СУ "Ваня Войнова")
    x, y = -916, 16
    if _free(cell, x, y, .6):
        z = ground(x, y)
        m.box("concrete", (x, y, z + .1), (.6, .6, .2), color="#c4bfb4")
        m.tube("metal", [(x, y, z), (x, y, z + 8.5)], .06, 8)
        m.tube("metal_dark", [(x, y, z + 8.5), (x, y, z + 8.62)], .09, 8)

# ------------------------------------------------------------------ place
def place(cell):
    r = rng(cell, "furniture")
    for cx, cy, n in ((-905, 40, 2), (-872, 106, 1), (-833, 80, 1), (-934, 60, 1)):   # school yard + courtyards
        for _ in range(n):
            s = _spot(cell, cx, cy, 9, r, rect=(1.1, .6))
            if s: yield "furniture/bench", s[0], s[1], ground(*s), r.uniform(0, 360), 1.0
    for cx, cy in ((-903, 33), (-876, 103)):
        s = _spot(cell, cx, cy, 6, r, rect=(1.4, 1.0))
        if s: yield "furniture/picnic_table", s[0], s[1], ground(*s), r.uniform(0, 360), 1.0
    for cx, cy in ((-912, 24), (-905, 22)):                                           # bikes by the school
        s = _spot(cell, cx, cy, 5, r, rect=(1.0, .5))
        if s: yield "furniture/bike_rack", s[0], s[1], ground(*s), r.uniform(0, 180), 1.0