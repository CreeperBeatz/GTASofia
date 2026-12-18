"""c08_-8: the top of the slope - the ribbon-window office and the two kindergartens
(Голяма могила 109А/109Б) on a wooded hillside. Fills what the map leaves empty: the
kindergartens' fenced yard with play equipment and a sand pit, the office approach from
the service road, benches and bins."""
import math
import shapely
from shapely.geometry import LineString, Point, Polygon
from ks import D, ground, rng, Mesh
from ks import roads as R

PAVE_DZ = 0.13           # paved approach above terrain, like the pavements
SAND_DZ = 0.08
YARD = (-39.3, -3172.0, -18.5, -3165.4)      # x0, y0, x1, y1 of the kindergarten play yard
# (Голяма могила runs along the east side of the yard at x > -17.9)
FENCE_H = 1.5

def build(cell, m, lod):
    g = lambda x, y: ground(x, y)
    x0, y0, x1, y1 = YARD
    # low metal-tube fence on three sides, a gate gap in the middle of the south side
    sides = [((x0, y0), (x0, y1)), ((x0, y0), (x1, y0)), ((x1, y0), (x1, y1))]
    for p, q in sides:
        L = math.dist(p, q)
        n = max(1, round(L / 2.5))
        gap = 1.6 if q == (x1, y0) and p == (x0, y0) else 0     # gate on the south side
        for k in range(n + 1):
            t = k / n
            if gap and abs(t - 0.5) < gap / (2 * L): continue
            px, py = p[0] + (q[0] - p[0]) * t, p[1] + (q[1] - p[1]) * t
            m.tube("metal_dark", [(px, py, g(px, py)), (px, py, g(px, py) + FENCE_H)], 0.035, 5)
        segs = max(1, round(L / 2.5))
        for k in range(segs):
            t0, t1 = k / segs, (k + 1) / segs
            if gap and t0 < 0.5 + gap / (2 * L) and t1 > 0.5 - gap / (2 * L): continue
            a = (p[0] + (q[0] - p[0]) * t0, p[1] + (q[1] - p[1]) * t0)
            b = (p[0] + (q[0] - p[0]) * t1, p[1] + (q[1] - p[1]) * t1)
            for h in (0.45, 0.9, FENCE_H - 0.08):
                m.tube("metal_dark", [(a[0], a[1], g(*a) + h), (b[0], b[1], g(*b) + h)], 0.022, 4)
    # sand pit under the swings
    cx, cy, r = -26.5, -3169.3, 2.2
    ring = [(cx + r * math.cos(t), cy + r * math.sin(t)) for t in [i * math.pi / 8 for i in range(16)]]
    m.drape("sand", Polygon(ring), SAND_DZ, 2)
    # office approach: paved strip from the nearest street to the building wall
    office = D.by_id["w402538000"]
    c = Point(sum(p[0] for p in office.ring) / len(office.ring), sum(p[1] for p in office.ring) / len(office.ring))
    best = None
    for r_ in D.roads:
        if r_["kind"] not in ("service", "residential", "track"): continue
        line = LineString([p[:2] for p in r_["pts"]])
        d = line.distance(c)
        if d < 60 and (best is None or d < best[0]): best = (d, line, r_["width"])
    if best:
        d, line, w = best
        pr = line.interpolate(line.project(c))
        ring = LineString(office.ring + [office.ring[0]])
        pb = ring.interpolate(ring.project(pr))
        v = Point(pr.x, pr.y) - Point(pb.x, pb.y)
        L = v.length
        if L > 2:
            v = Point(v.x / L, v.y / L)
            m.ribbon("paving_slab", [(pb.x + v.x * 0.2, pb.y + v.y * 0.2),
                                      (pr.x - v.x * (w / 2 + 0.1), pr.y - v.y * (w / 2 + 0.1))],
                     2.6, lambda xs, ys: ground(xs, ys) + PAVE_DZ, color="#c4c0b4")

def place(cell):
    g = lambda x, y: ground(x, y)
    # playground in the yard
    yield "furniture/swing", -22.0, -3168.2, g(-22.0, -3168.2) + SAND_DZ, 90, 1
    yield "furniture/slide", -31.0, -3168.6, g(-31.0, -3168.6) + 0.06, 200, 1
    yield "furniture/climbing_frame", -19.0, -3169.6, g(-19.0, -3169.6) + 0.06, 0, 1
    yield "furniture/bench_iron", -36.5, -3167.2, g(-36.5, -3167.2) + 0.06, 90, 1
    yield "furniture/bin_steel", -28.5, -3166.6, g(-28.5, -3166.6) + 0.06, 0, 1
    # bench inside the yard, near the gate
    yield "furniture/bench_iron", -24.0, -3166.6, g(-24.0, -3166.6) + 0.06, 200, 1
    # office: bins at the path head
    yield "furniture/bin_steel", -96.0, -3024.0, g(-96.0, -3024.0) + 0.13, 0, 1
    yield "furniture/bin_steel", -97.5, -3022.5, g(-97.5, -3022.5) + 0.13, 0, 1