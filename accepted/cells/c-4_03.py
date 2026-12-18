"""c-4_03: the villa quarter of Vitosha Polyana (Ovcha kupel South 2).

Streets: Zagrebenska, Kievska, Ljublyana, Vitosha polyana, Novo selo. Old village houses
with front gardens, a few 4-6 floor co-op blocks and 2000s flats at the Ljublyana /
Vitosha polyana corner, two garage rows. What the generic modules leave empty here:
yard life - clothes lines, small fenced vegetable plots, a sandbox with tired tyres,
concrete aprons in front of the garage doors, a worn pad and bench by the bus stop at
Kalogyanovo, benches and a waste container at the corner block.
"""
import math
import numpy as np
import shapely
from shapely.geometry import Point, Polygon, LineString
from shapely.ops import nearest_points
from ks import D, ground, rng, surfaces
from ks import roads as R

CELL = "c-4_03"

WOOD = "#8a6f52"
WIRE = "#5d5a55"
CONC = "#b3aea4"
CLOTH = ["#d8d3c4", "#9fb4c4", "#c48f8f", "#8fa98c", "#d9c9a8", "#b9a8c4", "#c9b48f"]     # sun-faded sheets on the line


def _bounds():
    return D.cells[CELL]["bounds"]


def _inb(x, y, marg=.6):
    x0, y0, x1, y1 = _bounds()
    return x0 + marg <= x <= x1 - marg and y0 + marg <= y <= y1 - marg


def _blocked(sf):
    keys = ("building", "carriageway", "pavement", "path_paved", "water", "tram_bed", "cut", "pitch", "playground")
    gs = [sf[k] for k in keys if sf.get(k) is not None]
    g = shapely.union_all(gs) if gs else Polygon()
    shapely.prepare(g)
    return g


def _trees():
    P = [p for p in D.points.get("tree", []) if -2620 < p["x"] < -2380 and -1020 < p["y"] < -780]
    return shapely.STRtree(shapely.points(np.array([[p["x"], p["y"]] for p in P]).reshape(-1, 2))) if P else None


def _free(x, y, blocked, trees, r=1.2, tr=2.2, marg=.6):
    if not _inb(x, y, marg): return False
    if R.in_lane(x, y): return False
    if blocked.contains(Point(x, y)): return False
    if trees is not None and len(trees.query(Point(x, y).buffer(tr), predicate="intersects")): return False
    return True


def _free_pts(pts, blocked, trees, r=.4, tr=1.2, marg=.6):
    """All points of a feature must be inside the cell, out of lanes and out of buildings."""
    return all(_free(x, y, blocked, trees, r, tr, marg) for x, y in pts)


def _front(b):
    """(midpoint, outward normal, road name) of the edge with the smallest road_dist."""
    best = None
    for e in b.edges:
        rd = e.get("road_dist")
        if rd and (best is None or rd < best[0]):
            p, q = b.ring[e["i"]], b.ring[(e["i"] + 1) % len(b.ring)]
            best = (rd, ((p[0] + q[0]) / 2, (p[1] + q[1]) / 2), e["normal"], e.get("road"))
    return best


def _pole(m, x, y, h, w=.09, mat="wood", color=WOOD):
    z = ground(x, y)
    m.box(mat, (x, y, z + h / 2), (w, w, h), 0, color)


def _line(m, p0, p1, r=.012, color=WIRE):
    z0, z1 = ground(p0[0], p0[1]), ground(p1[0], p1[1])
    m.tube("metal_dark", [(p0[0], p0[1], z0), (p1[0], p1[1], z1)], r, 4, color)


def _cl_points(x, y, ang, L=4.2):
    ca, sa = math.cos(ang), math.sin(ang)
    return [(x - ca * L / 2, y - sa * L / 2), (x + ca * L / 2, y + sa * L / 2)]


def _veg_points(x, y, ang, w, d):
    ca, sa = math.cos(ang), math.sin(ang)
    cx = (-sa, ca)
    return [(x + ca * u * w / 2 + cx[0] * v * d / 2, y + sa * u * w / 2 + cx[1] * v * d / 2)
            for u, v in ((-1, -1), (1, -1), (1, 1), (-1, 1))]


def _clothes_line(m, x, y, ang, r):
    """Two poles with three wires across; a couple of sheets hanging on the middle one."""
    ca, sa = math.cos(ang), math.sin(ang)
    L = 4.2
    p0 = (x - ca * L / 2, y - sa * L / 2)
    p1 = (x + ca * L / 2, y + sa * L / 2)
    z0, z1 = ground(*p0), ground(*p1)
    _pole(m, *p0, 2.5); _pole(m, *p1, 2.5)
    for h in (2.35, 2.05):
        m.tube("metal_dark", [(p0[0], p0[1], z0 + h), (p1[0], p1[1], z1 + h)], .011, 4, WIRE)
    # sheets on the lower wire
    for t in r.sample([.22, .5, .78], k=r.randint(2, 3)):
        px = p0[0] + (p1[0] - p0[0]) * t
        py = p0[1] + (p1[1] - p0[1]) * t
        pz = z0 + (z1 - z0) * t + 2.05
        w, h = r.uniform(.7, 1.1), r.uniform(.9, 1.3)
        col = r.choice(CLOTH)
        m.quad("fabric", (px - ca * w / 2, py - sa * w / 2, pz), (px + ca * w / 2, py + sa * w / 2, pz),
               (px + ca * w / 2, py + sa * w / 2, pz - h), (px - ca * w / 2, py - sa * w / 2, pz - h), col)


def _veg_plot(m, x, y, ang, w, d, r):
    """Small fenced vegetable plot: soil, wooden posts, two wires, a few raised rows."""
    ca, sa = math.cos(ang), math.sin(ang)
    cx = (-sa, ca)                                     # across
    corn = [(x + ca * u * w / 2 + cx[0] * v * d / 2, y + sa * u * w / 2 + cx[1] * v * d / 2)
            for u, v in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    m.polygon("soil", corn, ground(x, y) + .075)
    posts = []
    for u in (-1, 1):
        for t in np.linspace(-.5, .5, 4):
            posts.append((x + ca * u * w / 2 + cx[0] * t * d, y + sa * u * w / 2 + cx[1] * t * d))
    for t in np.linspace(-.34, .34, 3):
        posts.append((x + ca * t * w + cx[0] * d / 2, y + sa * t * w + cx[1] * d / 2))
        posts.append((x + ca * t * w - cx[0] * d / 2, y + sa * t * w - cx[1] * d / 2))
    for px, py in posts:
        _pole(m, px, py, 1.0, .06)
    for h in (.45, .85):
        ring = corn + [corn[0]]
        for i in range(4):
            m.tube("metal_dark", [(ring[i][0], ring[i][1], ground(*ring[i]) + h),
                                  (ring[i + 1][0], ring[i + 1][1], ground(*ring[i + 1]) + h)], .012, 4, WIRE)
    # three low rows of greens
    for t in (-.3, 0, .3):
        px, py = x + cx[0] * t * d, y + cx[1] * t * d
        m.box("grass", (px, py, ground(px, py) + .13), (w * .75 * abs(ca) + d * .16 * abs(sa),
              w * .75 * abs(sa) + d * .16 * abs(ca), .14), math.degrees(ang), "#8aa25c")


def _sandbox(m, x, y, r):
    """Wood-framed sandbox with sand and two old tyres lying beside it."""
    s = 2.4
    z = ground(x, y)
    m.box("wood", (x, y, z + .17), (s + .16, s + .16, .34), 0, "#9a8468")
    m.polygon("sand", [(x - s / 2, y - s / 2), (x + s / 2, y - s / 2), (x + s / 2, y + s / 2), (x - s / 2, y + s / 2)], z + .35)
    for k in range(2):
        tx, ty = x + s / 2 + .8 + k * .75, y + (k - .5) * .9
        tz = ground(tx, ty)
        m.revolve("rubber", [(.19, 0), (.36, 0), (.36, .13), (.19, .13)], (tx, ty, tz + .02), 10)


def _apron(m, b, e, depth=4.6):
    """Worn concrete apron in front of one edge (garage doors / shed fronts)."""
    p, q = b.ring[e["i"]], b.ring[(e["i"] + 1) % len(b.ring)]
    n = e["normal"]
    poly = Polygon([p, q, (q[0] + n[0] * depth, q[1] + n[1] * depth), (p[0] + n[0] * depth, p[1] + n[1] * depth)])
    return poly


def build(cell, m, lod):
    if lod > 0: return                                   # lod 1+: nothing, the ground reads fine from far
    sf = surfaces(cell)
    blocked = _blocked(sf)
    trees = _trees()
    r = rng(cell, "yard")

    houses = [b for b in D.buildings if b.cell == cell and (b.levels or 0) <= 2 and b.area >= 60]

    # ---- clothes lines and vegetable plots in the roomy front gardens
    n_line = n_plot = n_sand = 0
    used = []                                     # keep features apart: one garden detail per few houses
    def apart(x, y, d=13.):
        return all(math.dist((x, y), u) > d for u in used)
    for b in houses:
        f = _front(b)
        if not f: continue
        rd, mid, nrm, road = f
        if rd < 9.5: continue
        t = min(rd * .58, 7.5)
        x, y = mid[0] + nrm[0] * t, mid[1] + nrm[1] * t
        if not _free(x, y, blocked, trees, 1.4, 2.6) or not apart(x, y): continue
        ang = math.atan2(nrm[1], nrm[0]) + math.pi / 2      # line across the garden, parallel to the road
        pick = r.random()
        if pick < .40 and n_line < 4:
            if _free_pts(_cl_points(x, y, ang), blocked, trees, .3, 1.2):
                _clothes_line(m, x, y, ang, r); n_line += 1; used.append((x, y))
        elif pick < .72 and n_plot < 3:
            w, d = r.uniform(3.2, 4.4), r.uniform(2.4, 3.2)
            ox, oy = -nrm[1] * (w / 2 + 1.2) * r.choice([-1, 1]), nrm[0] * (w / 2 + 1.2) * r.choice([-1, 1])
            px, py = x + ox, y + oy
            if _free_pts(_veg_points(px, py, ang, w, d), blocked, trees, .3, 1.0):
                _veg_plot(m, px, py, ang, w, d, r); n_plot += 1; used.append((px, py))
        elif pick < .84 and n_sand < 2:
            px, py = x + nrm[1] * 2.2, y - nrm[0] * 2.2
            pts = [(px + u * 1.9, py + v * 1.9) for u, v in ((-1, -1), (1, -1), (1, 1), (-1, 1), (1.4, 0), (2.2, -.5))]
            if _free_pts(pts, blocked, trees, .3, 1.0):
                _sandbox(m, px, py, r); n_sand += 1; used.append((px, py))

    # ---- concrete aprons in front of the two garage rows
    for bid in ("w312677013", "w312676983"):
        b = D.by_id[bid]
        for e in b.edges:
            if e.get("road") and e["len"] > 6:
                poly = _apron(m, b, e)
                poly = poly.difference(shapely.union_all([sf[k] for k in ("carriageway", "pavement", "path_paved", "building") if sf.get(k) is not None]))
                if poly.is_empty: continue
                m.drape("paving_slab", poly, .075, 2.0, "#a8a49b")

    # ---- bus stop at Kaloyanovo: worn concrete pad along the kerb + bench space
    a = math.radians(32.6)                                  # road_dir of the stop
    ca, sa = math.cos(a), math.sin(a)
    pad = Polygon([(-2574.3 + ca * u + -sa * v, -816.8 + sa * u + ca * v)
                   for u, v in ((-3.4, -1.5), (3.4, -1.5), (3.4, 1.5), (-3.4, 1.5))])
    pad = pad.difference(shapely.union_all([sf[k] for k in ("building", "carriageway", "pavement", "path_paved") if sf.get(k) is not None]))
    if not pad.is_empty:
        m.drape("concrete", pad, .085, 2.0, "#b0aba1")


def place(cell):
    """Benches, bin and bike rack where people stop; nothing in a traffic lane."""
    sf = surfaces(cell)
    blocked = _blocked(sf)
    trees = _trees()
    r = rng(cell, "props")

    def spot(x, y, want_road=True):
        if not _free(x, y, blocked, trees, .8, .6): return None
        q = R.push_out(x, y, .5)
        if q and math.dist(q, (x, y)) > .05: x, y = q
        return x, y

    def face_road(x, y):
        best, bd = None, 1e18
        for rr in D.in_cell("roads", cell):
            if rr["kind"] not in ("residential", "service", "footway"): continue
            g = LineString([p[:2] for p in rr["pts"]])
            q = nearest_points(Point(x, y), g)[1]
            d = (q.x - x) ** 2 + (q.y - y) ** 2
            if d < bd: bd, best = d, (q.x, q.y)
        if not best: return 0.0
        return math.degrees(math.atan2(best[1] - y, best[0] - x))

    def z(x, y):
        c = None
        for k in ("pavement", "path_paved", "cycleway"):
            g = sf.get(k)
            if g is not None and g.contains(Point(x, y)): c = k; break
        return float(ground(x, y)) + (.13 if c else .0)

    # ---- bus stop (mapped bin=yes): bench facing the road, steel bin
    for dx, off in ((-1.6, 0), (1.8, .3)):
        x, y = -2574.3 + dx, -815.2 - 2.2 + off
        s = spot(x, y)
        if s:
            yield "furniture/bench_iron", s[0], s[1], z(*s), face_road(*s) + r.uniform(-6, 6), 1.0
    s = spot(-2571.8, -817.8)
    if s: yield "furniture/bin_steel", s[0], s[1], z(*s), r.uniform(0, 360), 1.0

    # ---- corner block (Vitosha polyana 4 / Ljublyana): bench, bike rack, waste container
    for x, y in ((-2588.5, -852.5), (-2578.0, -848.0)):
        s = spot(x, y)
        if s:
            yield "furniture/bench", s[0], s[1], z(*s), face_road(*s) + r.uniform(-8, 8), 1.0
    s = spot(-2583.0, -846.5)
    if s: yield "furniture/bike_rack", s[0], s[1], z(*s), face_road(*s) + 90, 1.0
    s = spot(-2592.0, -851.0)
    if s: yield "furniture/container", s[0], s[1], z(*s), face_road(*s), 1.0

    # ---- one bench under the trees by the garage row on Zagrebenska
    s = spot(-2503.0, -894.0)
    if s:
        yield "furniture/bench_iron", s[0], s[1], z(*s), face_road(*s), 1.0