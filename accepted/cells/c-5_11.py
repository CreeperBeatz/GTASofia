"""Cell c-5_11 (the village strip west of Монтевидео, the open car wash, the
industrial shed by 762-ра and the garage/utility rows on the north edge).

Hand-made details:
   - worn dirt front paths from the village house doors out to the lane, gate
     leaf where the path crosses the garden fence;
   - an open steel car-wash bay on the mapped amenity=car_wash lot (east of the
     wash building): four posts, a low flat roof, a water tank and a utility box;
   - clothes lines in the village front yards, a few muted towels on two of them;
   - two short worn trails linking the village houses to the car-wash apron and
     the footpath; a bench and a bin at the Монтевидео / signals corner.
Sizes in metres, everything follows the terrain; nothing in a traffic lane.
"""
import math
import numpy as np
import shapely
from shapely.geometry import LineString, Point, Polygon, box as SBox
from ks import D, ground, rng, surfaces, cell_box
from ks import roads as R
from ks.build import arch_of
import ground.barriers as GB

CELL = "c-5_11"
BOX = cell_box(CELL)

PATH_W = 1.0             # worn dirt front path
PATH_DZ = 0.04
PATH_COL = "#b3a68d"
MAX_RAY = 30.0
FENCE_PROBE = 0.9

# car wash: mapped lot x -2702.1..-2676.2, y 744.8..774.6; the wash building
# (w312789024) stands on its west end, the open bay goes on the east part
CW = dict(x0=-2687.0, x1=-2678.0, y0=751.0, y1=765.0, h=3.15)
CW_POST = 0.18
CW_ROOF_COL = "#7f858b"
CW_TANK = (-2690.1, 761.0)           # horizontal water tank between wall and bay

LINE_HALF = 3.6                    # clothes line half length
LINE_H = 2.15
TOWEL_COL = ("#a8b0ae", "#b9ae9c", "#8f9aa5", "#b5ada2")


def _polys(g):
    if g is None or g.is_empty: return []
    return list(g.geoms) if g.geom_type.startswith("Multi") else [g]


def _cls(sf, x, y):
    for k, g in sf.items():
        if g is not None and not g.is_empty and g.contains(Point(x, y)): return k
    return None


def _strip(m, a, b, w=PATH_W, dz=PATH_DZ, col=PATH_COL, mat="soil"):
    """A worn strip of ground from a to b (2-tuples), flat."""
    a = np.asarray(a, float); b = np.asarray(b, float)
    d = b - a; L = np.hypot(*d)
    if L < 0.5: return
    u = np.array([-d[1], d[0]]) / L * (w / 2.0)
    ring = [tuple(a + u), tuple(b + u), tuple(b - u), tuple(a - u)]
    s = sum(ring[i][0] * ring[(i + 1) % 4][1] - ring[(i + 1) % 4][0] * ring[i][1] for i in range(4))
    if s < 0: ring.reverse()
    m.drape(mat, Polygon(ring), dz, 2, col)


def _coords(g):
    """First coordinate point of every part of any intersection result."""
    if g is None or g.is_empty: return []
    t = g.geom_type
    if t == "GeometryCollection": return [c for q in g.geoms for c in _coords(q)]
    if t.startswith("Multi"): return [c for q in g.geoms for c in _coords(q)]
    if t in ("Point",): return [g]
    if t in ("LineString",): return [Point(g.coords[0])]
    if t in ("Polygon",): return [Point(g.exterior.coords[0])]
    return []


# ---------------------------------------------------------------- village front paths
def _front_paths(cell, m, lod, kinds=("house",)):
    """One worn dirt path per house front door: from the lane/pavement edge to the
    wall, gate leaf where it meets the garden fence."""
    sf = surfaces(cell)
    pav = sf.get("pavement")
    if pav is None or pav.is_empty: return
    bx = cell_box(cell).buffer(2.0)
    yards = _polys(sf.get("yard"))
    pavb = pav.buffer(FENCE_PROBE)
    pathg = shapely.union_all([g for g in (sf.get("path_paved"), sf.get("path_unpaved")) if g is not None and not g.is_empty]) if (sf.get("path_paved") is not None or sf.get("path_unpaved") is not None) else None
    if pathg is not None and not pathg.is_empty: pathg = pathg.buffer(1.0)
    for b in D.in_cell("buildings", cell):
        if arch_of(b) not in kinds: continue
        r = rng(b["id"], "front")
        es = [e for e in b["edges"] if e["party"] < .5 and e.get("road_dist", 99) < 22 and e["len"] >= 3.0]
        if not es: continue
        e = min(es, key=lambda e: e["road_dist"])
        ring = b["ring"]; i = e["i"]
        p, q = ring[i], ring[(i + 1) % len(ring)]
        M = np.array([(p[0] + q[0]) / 2.0, (p[1] + q[1]) / 2.0])
        n = np.array(e["normal"], float)
        ln = np.linalg.norm(n)
        if ln < 1e-9: continue
        n = n / ln
        cen = np.array(Polygon(ring).centroid.coords[0])
        if float(np.dot(n, M - cen)) < 0: n = -n
        L = LineString([tuple(M), tuple(M + n * MAX_RAY)]).intersection(bx)
        if L.is_empty or L.length < 3.0: continue
        t_end = None
        ts = [L.project(c) for c in _coords(L.intersection(pav))]
        if ts: t_end = min(ts)
        cw = sf.get("carriageway")
        if cw is not None:                      # doors across the lane: path starts at the kerb
            ts = [t for t in (L.project(c) for c in _coords(L.intersection(cw))) if t > 1.0]
            if ts: t_end = min(ts) if t_end is None else min(t_end, min(ts))
        for o in D.in_cell("buildings", cell):
            if o["id"] == b["id"]: continue
            ts = [t for t in (L.project(c) for c in _coords(L.intersection(Polygon(o["ring"])))) if t > 0.5]
            if ts:
                t = min(ts)
                t_end = t if t_end is None else min(t_end, t)
        if t_end is None or t_end < 3.0: continue
        gate = None
        for yd in yards:
            for c in _coords(L.intersection(yd.boundary)):
                t = L.project(c)
                if not (1.0 < t < t_end - 0.5): continue
                G = L.interpolate(t)
                if pathg is not None and pathg.contains(G): break
                for bl in (yd.boundary.geoms if yd.boundary.geom_type == "MultiLineString" else [yd.boundary]):
                    if bl.geom_type != "LineString": continue
                    if bl.distance(c) < 0.2 and bl.intersection(pavb).length > 1.0:
                        gate = (G.x, G.y); break
                if gate: break
            if gate: break
        S = M + n * t_end
        u = np.array([-n[1], n[0]]) * (PATH_W / 2.0)
        ring_p = [tuple(S + u), tuple(M + u), tuple(M - u), tuple(S - u)]
        a = sum(ring_p[k][0] * ring_p[(k + 1) % 4][1] - ring_p[(k + 1) % 4][0] * ring_p[k][1] for k in range(4))
        if a < 0: ring_p.reverse()
        m.drape("soil", Polygon(ring_p), PATH_DZ, 2, "#b5a88f" if r.random() < .5 else "#b0a389")
        if gate and lod == 0:
            ang = math.atan2(u[1], u[0])
            GB._gate_leaf(m, gate[0], gate[1], ground(*gate), ang, 2.2, r.choice(("wood", "metal")), r, lod)


# ---------------------------------------------------------------- car wash bay
def _carwash(m, lod):
    """Open steel bay on the mapped car-wash lot, east of the wash building."""
    x0, x1, y0, y1, h = CW["x0"], CW["x1"], CW["y0"], CW["y1"], CW["h"]
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    z = min(ground(x0, y0), ground(x1, y1), ground(cx, cy))
    for px, py in ((x0, y0), (x1, y0), (x0, y1), (x1, y1)):
        m.box("metal", (px, py, ground(px, py) + h / 2), (CW_POST, CW_POST, h + .3), 0, "#6f757b", bottom=False)
    m.box("metal", (cx, cy, z + h), (x1 - x0 + 1.2, y1 - y0 + 1.2, 0.14), 0, CW_ROOF_COL, bottom=True)
    # gutter along the east edge and a downpipe to a small drain box
    m.tube("metal_dark", [(x1 + .6, y0 - .6, z + h - .1), (x1 + .6, y1 + .6, z + h - .1)], .06, 6, "#5d6368")
    m.tube("metal_dark", [(x1 + .6, y0 - .4, z + h - .1), (x1 + .6, y0 - .4, ground(x1 + .6, y0 - .4) + .1)], .06, 6, "#5d6368")
    # horizontal water tank on two saddles (a tube reads as a cylinder)
    tx, ty = CW_TANK
    tz = ground(tx, ty)
    for sy in (-.8, .8):
        m.box("concrete", (tx, ty + sy, tz + .22), (.9, .25, .44), 0, "#9d9a92")
    m.tube("metal", [(tx, ty - 1.2, tz + .98), (tx, ty + 1.2, tz + .98)], .72, 14, "#8b9298")
    # utility box by the wash building wall
    m.box("metal_dark", (-2689.6, 757.0, ground(-2689.6, 757.0) + .55), (.5, .8, 1.1), 0, "#77807a", bottom=False)


# ---------------------------------------------------------------- clothes lines
def _clothesline(m, x, y, rot, r, lod, towels=0):
    """Two wooden posts, one sagging wire, optional hanging towels."""
    sf = surfaces("c-5_11")
    a = math.radians(rot)
    ux, uy = math.cos(a), math.sin(a)
    ends = []
    for s in (-1, 1):
        px, py = x + ux * LINE_HALF * s, y + uy * LINE_HALF * s
        if _cls(sf, px, py) not in ("yard", "grass") or R.in_lane(px, py, .2): return
        ends.append((px, py))
    (ax, ay), (bx, by) = ends
    za, zb = ground(ax, ay), ground(bx, by)
    zm = ground(x, y)
    for px, py, pz in ((ax, ay, za), (bx, by, zb)):
        GB._post(m, "wood", px, py, pz - .05, LINE_H, .05, "#8a7a63")
    # wire: parabola through (ends at 2.02, middle sagging to 1.88)
    pts = []
    for t in np.linspace(-1, 1, 7):
        px, py = x + ux * LINE_HALF * t, y + uy * LINE_HALF * t
        pts.append((px, py, zm + 2.02 - .14 * (1 - t * t)))
    m.tube("metal_dark", pts, .012, 4, "#6d6a63")
    if towels and lod == 0:
        for i in range(towels):
            t = r.uniform(-.75, .75)
            px, py = x + ux * LINE_HALF * t, y + uy * LINE_HALF * t
            zt = zm + 2.02 - .14 * (1 - t * t)
            w = r.uniform(.38, .5); hl = r.uniform(.5, .68)
            col = r.choice(TOWEL_COL)
            m.quad("fabric", (px - ux * w / 2, py - uy * w / 2, zt - .02), (px + ux * w / 2, py + uy * w / 2, zt - .02),
                   (px + ux * w / 2, py + uy * w / 2, zt - hl), (px - ux * w / 2, py - uy * w / 2, zt - hl), color=col)


# ---------------------------------------------------------------- worn trails
def _trails(m, lod):
    _strip(m, (-2690.5, 741.0), (-2687.5, 749.5), w=1.2)          # house -> car-wash apron
    _strip(m, (-2684.0, 694.0), (-2686.5, 702.0), w=1.2)          # along the village footpath


def build(cell, m, lod):
    if lod: return
    _front_paths(cell, m, lod)
    _carwash(m, lod)
    r = rng(cell, "lines")
    _clothesline(m, -2682.0, 733.0, 20, r, lod, towels=2)
    _clothesline(m, -2686.0, 703.0, 100, r, lod, towels=3)
    _clothesline(m, -2650.0, 780.0, 60, r, lod, towels=0)
    _clothesline(m, -2630.0, 780.0, -15, r, lod, towels=0)
    _trails(m, lod)


# ---------------------------------------------------------------- props
def place(cell):
    sf = surfaces(cell)
    blds = [Polygon(b["ring"]).buffer(0.4) for b in D.in_cell("buildings", cell)]

    def ok(x, y, allow, lane=.25):
        if not BOX.contains(Point(x, y)): return False
        if R.in_lane(x, y, lane): return False
        if any(p.contains(Point(x, y)) for p in blds): return False
        return _cls(sf, x, y) in allow

    def zof(x, y):
        c = _cls(sf, x, y)
        return float(ground(x, y)) + (0.13 if c in ("pavement", "path_paved", "steps", "parking") else 0.0)

    out = []
    items = [
        # (name, x, y, rot, allowed surfaces)
        ("furniture/bench",      -2655.0, 720.0, 250, ("yard", "pavement")),   # signals corner
        ("furniture/bin_steel",  -2656.3, 721.6,   0, ("yard", "pavement")),
        ("furniture/bin_steel",  -2685.5, 747.5,   0, ("parking", "yard")),    # car wash
        ("furniture/bench",      -2693.0, 736.5, 120, ("yard",)),              # village stop
    ]
    for name, x, y, rot, allow in items:
        if not ok(x, y, allow): continue
        out.append((name, x, y, zof(x, y), rot, 1.0))
    return out