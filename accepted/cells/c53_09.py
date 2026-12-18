"""c53_09 - the BLU Offices business plot on bul. Brussels: a 14-floor hotel tower and
its low annex on a service road, a small kiosk, and a big planted lawn with the
detected trees of the old park. What the generic modules leave empty: the paved
entrance plaza of the tower with planters and bollards, a path from the plaza over
the lawn to the service road, worn desire lines of the park, benches under the trees."""
import math
import numpy as np
import shapely
from shapely.geometry import Point, LineString, Polygon
from shapely.ops import unary_union, nearest_points
from ks import D, ground, rng, surfaces, Mesh, Wall, Opening
from ks import roads as R

# ------------------------------------------------------------------ helpers (cells stand alone)
def _union(sf, *keys):
    g = [sf[k] for k in keys if sf.get(k) is not None and not sf[k].is_empty]
    return unary_union(g) if g else Polygon()

def _edge(b, i):
    p = np.array(b.ring[i], float); q = np.array(b.ring[(i + 1) % len(b.ring)], float)
    d = q - p; L = float(np.hypot(*d))
    if L < 1e-6: return p, np.array([1.0, 0.0]), np.array([0.0, -1.0]), L
    d = d / L
    return p, d, np.array([d[1], -d[0]]), L

def _side(b, i, soft, probe=2.5):
    p, d, n, L = _edge(b, i)
    mid = p + d * (L / 2)
    if soft.buffer(.6).contains(Point(*(mid + n * probe))): return 1
    if soft.buffer(.6).contains(Point(*(mid - n * probe))): return -1
    return 1

def _poly(m, mat, ring, dz, clip=None, color=None):
    """filled polygon clipped to the cell box, draped on the ground"""
    g = Polygon(ring)
    if clip is not None: g = g.intersection(clip)
    if g.is_empty: return
    for q in ([g] if g.geom_type == "Polygon" else list(g.geoms)):
        if q.geom_type != "Polygon" or q.area < 1e-3: continue
        m.polygon(mat, list(q.exterior.coords)[:-1], lambda xs, ys: ground(xs, ys) + dz, color=color)

def _path(m, pts, width, mat="soil", dz=.10, clip=None):
    p = np.asarray(pts, float)
    if len(p) < 2: return
    s = np.r_[0, np.cumsum(np.hypot(*np.diff(p, axis=0).T))]
    if s[-1] < .5: return
    n = max(2, int(s[-1] / 2.5) + 1); t = np.linspace(0, s[-1], n)
    q = np.column_stack([np.interp(t, s, p[:, 0]), np.interp(t, s, p[:, 1])])
    if clip is not None:
        g = LineString(q).intersection(clip)
        qs = [np.asarray(pp.coords) for pp in shapely.get_parts(g) if pp.geom_type == "LineString" and pp.length >= .5]
        if not qs: return
    else:
        qs = [q]
    for pp in qs:
        m.ribbon(mat, pp, width, lambda xs, ys: ground(xs, ys) + dz)

def _front(b, clip, softset, sf):
    """index of the longest edge whose outward probe hits open ground inside the cell
    (the plain longest edge can be one that pokes over the cell bound)"""
    best, bi = 0.0, 0
    for i in range(len(b.ring)):
        p, d, n, L = _edge(b, i)
        q = p + d * (L / 2) + n * 2.5
        pt = Point(q[0], q[1])
        if not clip.buffer(3).contains(pt): continue
        if any((not sf[k].is_empty) and sf[k].buffer(.6).contains(pt) for k in softset):
            if L > best: best, bi = L, i
    return bi

def _planter(m, cx, cy, w, h, rot=0.0):
    """concrete planter box with dry grass inside"""
    zg = ground(cx, cy)
    m.box("concrete", (cx, cy, zg + .25), (w, h, .5), rot, "#a5a199")
    m.box("grass_dry", (cx, cy, zg + .42), (w - .3, h - .3, .3), rot)

# ------------------------------------------------------------------ build
def build(cell, m, lod):
    sf = surfaces(cell)
    soft = _union(sf, "grass", "yard", "bare", "wood")
    walk = _union(sf, "pavement", "path_paved", "path_unpaved")
    hard = _union(sf, "carriageway", "building", "water")
    x0, y0, x1, y1 = D.cells[cell]["bounds"]
    clip = shapely.box(x0 + 1, y0 + 1, x1 - 1, y1 - 1)

    tower = D.by_id.get("w364255050")
    annex = D.by_id.get("w364255049")

    # entrance plaza of the tower along its south (service-road) face
    if tower is not None:
        i = _front(tower, clip, ("industrial", "carriageway", "yard", "pavement"), sf)
        p, d, n, L = _edge(tower, i)
        mid = p + d * (L / 2)
        soft4 = _union(sf, "industrial", "carriageway", "yard", "pavement")
        s = 1 if soft4.buffer(.6).contains(Point(*(mid + n * 2.5))) else -1
        a = p + d * (L * .10); c = p + d * (L * .86)
        ring = [tuple(a), tuple(c), tuple(c + n * s * 5.0), tuple(a + n * s * 5.0)]
        _poly(m, "paving_slab", ring, .12, clip)
        # planters at both ends of the plaza
        for t in (.16, .80):
            q = p + d * (L * t) + n * s * 3.2
            if clip.buffer(2).contains(Point(q[0], q[1])):
                _planter(m, q[0], q[1], 5.0, 1.6, math.degrees(math.atan2(d[1], d[0])))
        if lod == 0:
            # path from the plaza across the lawn to the service road in the south-west
            a2 = p + d * (L * .12) + n * s * 4.5
            tgt = None
            road = sf.get("carriageway")
            if road is not None and not road.is_empty:
                tgt = nearest_points(road, Point(a2))[0]
            if tgt is not None:
                t = np.array(tgt.coords[0])
                _path(m, [a2, (a2 + t) / 2 + np.array([-4.0, 2.0]), t], 1.6, clip=clip)
            # annex entrance: short paved link
            if annex is not None:
                j = 0
                pa, da, na, La = _edge(annex, j)
                sa = _side(annex, j, _union(sf, "yard", "grass", "carriageway"))
                e = pa + da * (La * .5) + na * sa * 3.0
                b2 = np.array(tower.centre[:2]) + np.array([10.0, -16.0])
                _path(m, [e, b2], 1.5, mat="gravel", clip=clip)
    # worn desire lines across the park lawn (trees -> road, trees -> bench)
    r = rng(cell, "desire")
    for pts in [[(8940, 370), (8930, 330)],
                [(8945, 354), (8930, 344), (8908, 312)],
                [(8900, 359), (8882, 322), (8864, 286)],
                [(8858, 346), (8846, 310), (8838, 272)],
                [(8926, 308), (8912, 272), (8898, 242)],
                [(8954, 347), (8942, 312), (8928, 278)],
                [(8880, 330), (8852, 292), (8836, 258)],
                [(8905, 315), (8878, 278), (8856, 246)],
                [(8870, 300), (8890, 270)],
                [(8960, 350), (8980, 320)]]:
        a = np.array(pts[0], float); b = np.array(pts[-1], float)
        if not soft.contains(Point(a)) or not soft.contains(Point(b)): continue
        mid = [(a + b) / 2 + np.array([r.uniform(-4, 4), r.uniform(-4, 4)])]
        line = [a] + mid + [b] if len(pts) == 2 else [np.array(q, float) + np.array([r.uniform(-2, 2), r.uniform(-2, 2)]) for q in pts]
        g = LineString(line).difference(hard.buffer(1.0))
        for pp in shapely.get_parts(g):
            if pp.geom_type == "LineString" and pp.length >= 4:
                _path(m, np.asarray(pp.coords), r.uniform(2.2, 3.2), dz=.10, clip=clip)
    # worn bare soil around every trunk of the old park
    for p in D.points["tree"]:
        if p.get("cell") != cell: continue
        x, y = float(p["x"]), float(p["y"])
        if not (x0 + 2.5 <= x <= x1 - 2.5 and y0 + 2.5 <= y <= y1 - 2.5): continue
        if hard.buffer(1.2).contains(Point(x, y)): continue
        rr = 1.3 + r.uniform(0, .9)
        ring = [(x + rr * math.cos(t), y + rr * math.sin(t)) for t in np.linspace(0, 2 * math.pi, 9, endpoint=False)]
        _poly(m, "soil", ring, .12, clip)
        _poly(m, "bark", [(x + .4 * math.cos(t), y + .4 * math.sin(t)) for t in np.linspace(0, 2 * math.pi, 7, endpoint=False)], .14, clip)

    if lod >= 1: return
    # lod 0: a worn gravel court in front of the kiosk so it stands on something
    k = D.by_id.get("m2881320267")
    if k is not None:
        poly = Polygon(k.ring).buffer(3.5)
        m.drape("gravel", poly.intersection(clip), .10, 2.0)

# ------------------------------------------------------------------ place
def place(cell):
    sf = surfaces(cell)
    bld = _union(sf, "building")
    water = sf.get("water") or Polygon()
    def ok(x, y, gap=.6):
        p = Point(x, y)
        return (not bld.buffer(gap).contains(p)) and (not water.contains(p)) and not R.in_lane(x, y, .35)
    out = []
    x0, y0, x1, y1 = D.cells[cell]["bounds"]
    def inside(q, m=1.2):
        return x0 + m <= q[0] <= x1 - m and y0 + m <= q[1] <= y1 - m
    tower = D.by_id.get("w364255050")
    if tower is not None:
        clip = shapely.box(x0 + 1, y0 + 1, x1 - 1, y1 - 1)
        i = _front(tower, clip, ("industrial", "carriageway", "yard", "pavement", "grass"), sf)
        p, d, n, L = _edge(tower, i)
        mid = p + d * (L / 2)
        soft4 = _union(sf, "industrial", "carriageway", "yard", "pavement", "grass")
        s = 1 if soft4.buffer(.6).contains(Point(*(mid + n * 2.5))) else -1
        # bollard row along the outer edge of the plaza
        for t in np.linspace(.06, .94, 11):
            q = p + d * (L * t) + n * s * 4.6
            if inside(q) and ok(q[0], q[1], .4):
                out.append(("furniture/bollard", q[0], q[1], ground(*q) + .12, 0.0, 1.0))
        a = p + d * (L * .5) + n * s * 1.5
        if inside(a):
            out.append(("furniture/bin_steel", a[0], a[1], ground(*a) + .12, 90.0, 1.0))
    # benches under the trees at the lawn edge, looking at the tower
    for x, y, rot in [(8946.0, 362.0, 20.), (8930.0, 344.0, 60.)]:
        if ok(x, y, 1.0):
            out.append(("furniture/bench_iron", x, y, ground(x, y) + .06, rot, 1.0))
    # a couple of cars where staff park off the road, near the service road bend
    for x, y, rot in [(8975.0, 372.0, 100.0), (8981.0, 371.0, 100.0)]:
        if ok(x, y, 1.2):
            out.append(("vehicles/punto", x, y, ground(x, y) + .06, rot, 1.0))
    # the kiosk gets a bench and a bin on its court
    k = D.by_id.get("m2881320267")
    if k is not None:
        for mod, dx, dy, rot in [("furniture/bench_iron", -5.0, 1.0, 75.0), ("furniture/bin_steel", 4.6, -1.5, 0.0)]:
            x, y = k.centre[0] + dx, k.centre[1] + dy
            if inside((x, y), 2.0) and ok(x, y, .8):
                out.append((mod, x, y, ground(x, y) + .06, rot, 1.0))
    return out