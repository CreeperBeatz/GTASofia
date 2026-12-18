"""c52_09 - east gate service side: a row of small shops with its parking court, the
10-floor glass office on the Tangent road, the DiGeSt logistics hall, a company office
and an old house left over from the village. What the generic modules leave empty:
worn paths between parking, shops, office and hall; a paved apron with a row of
bollards at the shop row; benches and bins at the office entrance; waste containers
and vans by the hall; a low fenced yard round the old house."""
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
    """start point, unit direction, outward normal, length of ring edge i (CCW ring)."""
    p = np.array(b.ring[i], float); q = np.array(b.ring[(i + 1) % len(b.ring)], float)
    d = q - p; L = float(np.hypot(*d))
    if L < 1e-6: return p, np.array([1.0, 0.0]), np.array([0.0, -1.0]), L
    d = d / L
    return p, d, np.array([d[1], -d[0]]), L

def _side(b, i, soft, probe=2.5):
    """+1 if the soft surface (yard/parking/pavement...) lies outwards of edge i, -1 inwards."""
    p, d, n, L = _edge(b, i)
    mid = p + d * (L / 2)
    if soft.buffer(.6).contains(Point(*(mid + n * probe))): return 1
    if soft.buffer(.6).contains(Point(*(mid - n * probe))): return -1
    return 1

def _path(m, pts, width, mat="soil", dz=.10, clip=None):
    """worn footpath: a flat strip lying on the ground."""
    p = np.asarray(pts, float)
    if len(p) < 2: return
    s = np.r_[0, np.cumsum(np.hypot(*np.diff(p, axis=0).T))]
    if s[-1] < .5: return
    n = max(2, int(s[-1] / 2.5) + 1); t = np.linspace(0, s[-1], n)
    q = np.column_stack([np.interp(t, s, p[:, 0]), np.interp(t, s, p[:, 1])])
    if clip is not None:
        g = LineString(q).intersection(clip)
        q = [np.asarray(pp.coords) for pp in shapely.get_parts(g) if pp.geom_type == "LineString" and pp.length >= .5]
        if not q: return
    for pp in (q if isinstance(q, list) else [q]):
        m.ribbon(mat, pp, width, lambda xs, ys: ground(xs, ys) + dz)

def _poly(m, mat, ring, dz, clip=None, color=None):
    """filled polygon clipped to the cell box, draped on the ground"""
    g = Polygon(ring)
    if clip is not None: g = g.intersection(clip)
    if g.is_empty: return
    for q in ([g] if g.geom_type == "Polygon" else list(g.geoms)):
        if q.geom_type != "Polygon" or q.area < 1e-3: continue
        m.polygon(mat, list(q.exterior.coords)[:-1], lambda xs, ys: ground(xs, ys) + dz, color=color)

def _apron(m, b, i, w, side, mat="paving_slab", dz=.12, t0=0.0, t1=1.0, clip=None):
    """paved strip w metres wide along the outside (or inside) of edge i."""
    p, d, n, L = _edge(b, i)
    a = p + d * (L * t0); c = p + d * (L * t1)
    _poly(m, mat, [tuple(a), tuple(c), tuple(c + n * w * side), tuple(a + n * w * side)], dz, clip)

def _door_wall(b, min_len=8.0):
    """the wall the loading doors go on: nearest street among free walls, else longest."""
    E = {e["i"]: e for e in b.edges}
    free = [i for i, e in E.items() if e["party"] < .5 and e["len"] >= min_len]
    if not free: return None
    road = [i for i in free if E[i].get("road")]
    if road: return min(road, key=lambda i: E[i].get("road_dist", 99))
    return max(free, key=lambda i: E[i]["len"])

# ------------------------------------------------------------------ build
def build(cell, m, lod):
    sf = surfaces(cell)
    soft = _union(sf, "grass", "yard", "industrial", "bare")
    walk = _union(sf, "pavement", "path_paved", "path_unpaved")
    hard = _union(sf, "carriageway", "building", "water", "parking")
    x0, y0, x1, y1 = D.cells[cell]["bounds"]
    clip = shapely.box(x0 + 1, y0 + 1, x1 - 1, y1 - 1)
    step = 2.5 if lod == 0 else 6.0

    shop = D.by_id.get("w1239899018")
    office = D.by_id.get("w306132242")
    hall = D.by_id.get("w167326940")
    house = D.by_id.get("m2875420242")

    # paved verge along the shop row (the service road starts ~2 m from the wall)
    if shop is not None:
        i = _door_wall(shop, 20.0)
        if i is not None:
            s = _side(shop, i, _union(sf, "yard", "parking", "pavement"))
            _apron(m, shop, i, 1.6, s, mat="gravel", dz=.11, clip=clip)
    # worn path: parking court -> shop apron
    if shop is not None and i is not None:
        p, d, n, L = _edge(shop, i)
        a = p + d * (L * .5) + n * s * 3.0
        pk = sf.get("parking")
        if pk is not None and not pk.is_empty:
            t = np.array(nearest_points(pk, Point(a))[1].centroid.coords[0])
            _path(m, [a, (a + t) / 2 + np.array([1.5, 1.5]), t], 1.6, clip=clip)
    # office entrance: worn path from the pavement to the door (both office blocks)
    for ob in (D.by_id.get("w306132242"), D.by_id.get("w306132247")):
        if ob is None: continue
        i = _door_wall(ob, 12.0)
        if i is None or walk.is_empty: continue
        p, d, n, L = _edge(ob, i)
        s = _side(ob, i, walk)
        a = p + d * (L * .5) + n * s * 1.0
        tgt = nearest_points(walk, Point(a))[0]
        if not getattr(tgt, "is_empty", True):
            t = np.array(tgt.coords[0])
            _path(m, [a, t], 1.5, mat="gravel", clip=clip)
    # logistics hall: gravel maintenance strip along the south wall + path to the parking
    if hall is not None:
        i = _door_wall(hall, 30.0)
        if i is not None:
            s = _side(hall, i, _union(sf, "yard", "parking", "industrial"))
            _apron(m, hall, i, 4.0, s, mat="gravel", dz=.11, clip=clip)
    # worn paths across the soft ground: house <-> shops, house <-> hall court
    if house is not None and shop is not None:
        a = np.array(house.centre[:2]) + np.array([6.0, -6.0])
        b = np.array(shop.centre[:2]) + np.array([-14.0, 10.0])
        k = (a + b) / 2 + np.array([2.0, 2.0])
        _path(m, [a, k, b], 1.4, clip=clip)
    # old house yard: low wire fence with a gate towards the shops
    if house is not None and lod == 0:
        poly = Polygon(house.ring).buffer(1.8)
        ring = list(poly.exterior.coords)[:-1]
        gate = np.array(house.centre[:2]) + np.array([7.0, -7.0])
        gt = nearest_points(LineString(ring + [ring[0]]), Point(gate))[0]
        gt = np.array(gt.coords[0])
        for a, bq in zip(ring, ring[1:] + [ring[0]]):
            a = np.array(a); bq = np.array(bq)
            seg = bq - a; Ln = float(np.hypot(*seg))
            if Ln < 1.0: continue
            u = seg / Ln
            npost = max(1, int(Ln / 2.2))
            for k in range(npost + 1):
                p = a + u * (Ln * k / npost)
                if np.linalg.norm(p - gt) < 1.2: continue          # gate opening
                m.box("metal_dark", (p[0], p[1], ground(*p) + .55), (.08, .08, 1.1), 0, "#6b6660")
            if np.linalg.norm((a + bq) / 2 - gt) < 1.4: continue
            for h in (.45, .85):
                m.tube("metal_dark", [(a[0], a[1], ground(*a) + h), (bq[0], bq[1], ground(*bq) + h)], .025, 4, "#4a463f")

    if lod >= 1: return

    # ---- lod 0 extras: bench pad at every office entrance
    for ob in (D.by_id.get("w306132242"), D.by_id.get("w306132247")):
        if ob is None: continue
        i = _door_wall(ob, 12.0)
        if i is None: continue
        p, d, n, L = _edge(ob, i)
        s = _side(ob, i, walk)
        a = p + d * (L * .18); c = p + d * (L * .82)
        _poly(m, "paving_slab", [tuple(a), tuple(c), tuple(c + n * s * 2.2), tuple(a + n * s * 2.2)], .10, clip)
    # worn desire paths across the big soft yard towards the service road, 2-3 of them
    r = rng(cell, "desire")
    if not soft.is_empty:
        for a, b in [((8760, 300), (8745, 330)), ((8770, 285), (8735, 305)), ((8700, 260), (8680, 280))]:
            a = np.array(a, float); b = np.array(b, float)
            k = (a + b) / 2 + np.array([r.uniform(-3, 3), r.uniform(-3, 3)])
            g = LineString([a, k, b]).difference(hard.buffer(1.0))
            for pp in shapely.get_parts(g):
                if pp.geom_type == "LineString" and pp.length >= 4:
                    _path(m, np.asarray(pp.coords), r.uniform(1.8, 2.6), clip=clip)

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
    def inside(q, m=1.5):
        return x0 + m <= q[0] <= x1 - m and y0 + m <= q[1] <= y1 - m
    shop = D.by_id.get("w1239899018")
    office = D.by_id.get("w306132242")
    hall = D.by_id.get("w167326940")

    # bin + bench on the shop verge (the bollard row would stand in the service lane)
    if shop is not None:
        i = _door_wall(shop, 20.0)
        if i is not None:
            s = _side(shop, i, _union(sf, "yard", "parking", "pavement"))
            p, d, n, L = _edge(shop, i)
            for t, mod in ((.30, "furniture/bin_steel"), (.62, "furniture/bench_iron")):
                q = p + d * (L * t) + n * s * 1.1
                if inside(q, 1.0) and ok(q[0], q[1], .4):
                    out.append((mod, q[0], q[1], ground(*q) + .11, 0.0 if mod != "furniture/bench_iron" else math.degrees(math.atan2(-n[1] * s, -n[0] * s)), 1.0))
    # bins + bench by the office entrance, on the pavement pad
    if office is not None:
        i = _door_wall(office, 12.0)
        if i is not None:
            p, d, n, L = _edge(office, i)
            s = _side(office, i, _union(sf, "pavement", "path_paved"))
            a = p + d * (L * .30) + n * s * 1.4
            out.append(("furniture/bin_steel", a[0], a[1], ground(*a) + .10, 90.0, 1.0))
            b = p + d * (L * .72) + n * s * 1.4
            if ok(b[0], b[1], .4):
                out.append(("furniture/bench_iron", b[0], b[1], ground(*b) + .10, math.degrees(math.atan2(-n[1] * s, -n[0] * s)), 1.0))
    # waste containers and a pair of vans by the logistics hall
    if hall is not None:
        i = _door_wall(hall, 30.0)
        if i is not None:
            s = _side(hall, i, _union(sf, "yard", "parking", "industrial"))
            p, d, n, L = _edge(hall, i)
            ang = math.degrees(math.atan2(d[1], d[0]))
            for t, sc in ((.25, 1.0), (.30, 1.0)):
                q = p + d * (L * t) + n * s * 6.0
                if inside(q, 1.5) and ok(q[0], q[1], 1.2):
                    out.append(("furniture/container", q[0], q[1], ground(*q) + .06, ang, sc))
            for t in (.55, .62):
                q = p + d * (L * t) + n * s * 8.0
                if inside(q, 1.5) and ok(q[0], q[1], 1.5):
                    out.append(("vehicles/ducato", q[0], q[1], ground(*q) + .06, ang + 90.0, 1.0))
    # a van at the shop court edge
    if shop is not None:
        for x, y, rot in [(8776.0, 252.0, 135.0), (8770.0, 258.0, 135.0)]:
            if inside((x, y), 1.5) and ok(x, y, 1.2):
                out.append(("vehicles/minivan", x, y, ground(x, y) + .06, rot, 1.0))
    return out