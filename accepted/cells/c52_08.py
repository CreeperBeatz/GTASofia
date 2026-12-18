"""c52_08 - the GeoTrading yard on the south edge: three one-storey warehouse halls on
old grass, a service loop at the north-east and a paved footpath crossing the yard.
What the generic modules leave empty: gravel drives from the path and the roads to
each hall door, worn paths across the grass, waste containers and parked vans by the
doors, a bench by the path where the workers sit."""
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

def _path(m, pts, width, mat="gravel", dz=.10, clip=None):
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

def _door_wall(b, min_len=8.0):
    E = {e["i"]: e for e in b.edges}
    free = [i for i, e in E.items() if e["party"] < .5 and e["len"] >= min_len]
    if not free: return None
    road = [i for i in free if E[i].get("road")]
    if road: return min(road, key=lambda i: E[i].get("road_dist", 99))
    return max(free, key=lambda i: E[i]["len"])

HALLS = ["w306132244", "w306132246", "w306132249"]

# ------------------------------------------------------------------ build
def build(cell, m, lod):
    sf = surfaces(cell)
    soft = _union(sf, "grass", "yard", "bare", "industrial")
    walk = _union(sf, "path_paved", "pavement", "path_unpaved")
    hard = _union(sf, "carriageway", "building", "water")
    x0, y0, x1, y1 = D.cells[cell]["bounds"]
    clip = shapely.box(x0 + 1, y0 + 1, x1 - 1, y1 - 1)

    for hid in HALLS:
        b = D.by_id.get(hid)
        if b is None: continue
        i = 0 if hid == "w306132249" else _door_wall(b, 8.0)   # Multipak: south end to the footpath, its doors are at the far north
        if i is None: continue
        s = _side(b, i, _union(sf, "yard", "grass", "path_paved", "industrial"))
        p, d, n, L = _edge(b, i)
        # gravel drive from the door wall out to the footpath / road
        a = p + d * (L * .5) + n * s * 1.0
        tgt = None
        for surf in (walk, sf.get("carriageway")):
            if surf is not None and not surf.is_empty:
                q = nearest_points(surf, Point(a))
                if q[0] is not None:
                    t = np.array(q[1].centroid.coords[0]) if surf is sf.get("carriageway") else np.array(q[1].centroid.coords[0])
                    tgt = t; break
        if tgt is None:
            tgt = a + n * s * 12.0
        k = (a + tgt) / 2 + np.array([1.0, -1.5])
        _path(m, [a, k, tgt], 2.2, mat="gravel", dz=.10, clip=clip)
        # a wider gravel pad in front of the doors where trucks stand
        a0 = p + d * (L * .15); c0 = p + d * (L * .85)
        _poly(m, "gravel", [tuple(a0), tuple(c0), tuple(c0 + n * s * 5.0), tuple(a0 + n * s * 5.0)], .11, clip)

    # worn paths across the grass: north loop -> Multipak door, path -> halls
    r = rng(cell, "desire")
    for a, b in [((8783, 60), (8740, 110)), ((8700, 130), (8660, 160)), ((8760, 90), (8720, 120)), ((8640, 150), (8660, 140))]:
        a = np.array(a, float); b = np.array(b, float)
        if not soft.contains(Point(a)) or not soft.contains(Point(b)): continue
        k = (a + b) / 2 + np.array([r.uniform(-3, 3), r.uniform(-3, 3)])
        g = LineString([a, k, b]).difference(hard.buffer(1.0))
        for pp in shapely.get_parts(g):
            if pp.geom_type == "LineString" and pp.length >= 4:
                _path(m, np.asarray(pp.coords), r.uniform(1.6, 2.2), mat="soil", dz=.10, clip=clip)

    if lod >= 1: return

# ------------------------------------------------------------------ place
def place(cell):
    sf = surfaces(cell)
    bld = _union(sf, "building")
    water = sf.get("water") or Polygon()
    def ok(x, y, gap=.6):
        p = Point(x, y)
        return (not bld.buffer(gap).contains(p)) and (not water.contains(p)) and not R.in_lane(x, y, .35)
    out = []
    for hid in HALLS:
        b = D.by_id.get(hid)
        if b is None: continue
        i = 0 if hid == "w306132249" else _door_wall(b, 8.0)
        if i is None: continue
        s = _side(b, i, _union(sf, "yard", "grass", "path_paved", "industrial"))
        p, d, n, L = _edge(b, i)
        ang = math.degrees(math.atan2(d[1], d[0]))
        # vans parked square to the doors on the gravel pad
        for t in (.3, .6):
            q = p + d * (L * t) + n * s * 3.2
            if ok(q[0], q[1], 1.5):
                out.append(("vehicles/ducato", q[0], q[1], ground(*q) + .05, ang + 90.0, 1.0))
        # waste containers and bins at the corner of the door wall
        q = p + d * (L * .9) + n * s * 2.0
        if ok(q[0], q[1], 1.0):
            out.append(("furniture/container", q[0], q[1], ground(*q) + .05, ang, 1.0))
        q = p + d * (L * .08) + n * s * 1.2
        if ok(q[0], q[1], .6):
            out.append(("furniture/bin_steel", q[0], q[1], ground(*q) + .05, ang, 1.0))
    # a bench by the footpath where the yard narrows
    for x, y, rot in [(8712.0, 128.0, 250.0), (8668.0, 143.0, 200.0)]:
        if ok(x, y, 1.0):
            out.append(("furniture/bench", x, y, ground(x, y) + .06, rot, 1.0))
    return out