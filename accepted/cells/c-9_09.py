"""c-9_09 - the old village core of Gorna Banya east (ул. 640-та / 638-ма / Димитър Чинтулов,
trunk Бойчо Бойчев): 1956-1980 cadastre houses with gardens.

What the map does not carry and the village really has:
  * worn soil / gravel footpaths from every gate to the street it faces (the terrain
    only draws the paved pavement; between houses the ground is bare grass);
  * a couple of clothes lines strung across the front gardens;
  * the waste bin the mapped bus stop asks for (furniture.place() only drops a bin
    where shelter="no", and here the stop with bin="yes" gets a shelter).
Sizes in metres; everything is clipped against the cell's own surfaces and box.
"""
import math
import shapely
from shapely.geometry import LineString, Point
from shapely.ops import nearest_points
from ks import D, ground, rng, surfaces

# ---- sizes ---------------------------------------------------------------------
PATH_W = (1.0, 1.45)          # worn footpath width
PATH_DZ = 0.08                # a little above yard / grass (0.06), below pavement (0.13)
PATH_MAX = 34.0               # no path longer than this: deeper houses are reached by yard
LINE_H = 1.75                 # clothes line height
LINE_LEN = 4.4                # distance between the two posts
CLOTH = ("#b8c2c6", "#c8bfae", "#9fb0ba", "#c4c9bd", "#b5a89a")

def _blocked(cell):
    """surfaces a new path must not cross or stand on"""
    sf = surfaces(cell)
    keys = ("building", "carriageway", "tram_bed", "water", "cut", "pavement",
            "path_paved", "path_unpaved", "parking", "steps", "playground", "pitch")
    gs = [sf[k] for k in keys if sf.get(k) is not None and not shapely.is_empty(sf[k])]
    g = shapely.union_all(gs) if gs else shapely.Polygon()
    shapely.prepare(g)
    return g

def _corridor(pts, w):
    return LineString(pts).buffer(w / 2.0, cap_style=1, join_style=1, quad_segs=3)

def _drape(m, cell, segs, mat, dz, step, keep=6.0):
    bad = _blocked(cell)
    bb = shapely.box(*D.cells[cell]["bounds"])
    for pts, w in segs:
        g = _corridor(pts, w).intersection(bb).difference(bad)
        if g.is_empty:
            continue
        for q in (g.geoms if g.geom_type == "MultiPolygon" else [g]):
            if q.area >= keep:
                m.drape(mat, q, dz, step)

def _road_near(p, roads):
    """(distance, point on polygon, point on road line) of the nearest mapped road"""
    best = None
    for g in roads:
        s, q = nearest_points(p, g)
        d = s.distance(q)
        if best is None or d < best[0]:
            best = (d, s, q, g)
    return best

def _tangent(g, q):
    loc = g.project(q)
    a = g.interpolate(max(0.0, loc - 2.0))
    b = g.interpolate(min(g.length, loc + 2.0))
    dx, dy = b.x - a.x, b.y - a.y
    n = math.hypot(dx, dy) or 1.0
    return dx / n, dy / n

def build(cell, m, lod):
    step = 2 if lod == 0 else 8
    roads = [LineString(r["pts"]) for r in D.in_cell("roads", cell) if len(r["pts"]) > 1]
    soil, gravel = [], []
    for b in D.in_cell("buildings", cell):
        r = rng(b["id"], "path")
        d, s, q, g = _road_near(b.poly(), roads)
        if d > PATH_MAX:
            continue                                        # too deep in the village for a straight footpath
        mx, my = (s.x + q.x) / 2, (s.y + q.y) / 2
        tx, ty = _tangent(g, q)
        j = r.uniform(-1.2, 1.2)
        soil_seg = ((s.x, s.y), (mx - ty * j, my + tx * j), (q.x, q.y))
        (soil if r.random() > 0.22 else gravel).append((soil_seg, r.uniform(*PATH_W)))
    _drape(m, cell, soil, "soil", PATH_DZ, step)
    _drape(m, cell, gravel, "gravel", PATH_DZ, step)
    if lod >= 1:
        return
    # ---- clothes lines across the front gardens, parallel to the street
    sf = surfaces(cell)
    bad = shapely.union_all([sf[k] for k in ("building", "carriageway", "pavement", "path_paved") if sf.get(k)])
    lane = shapely.union_all([g.buffer(3.4, cap_style=2) for g in roads])
    shapely.prepare(bad)
    shapely.prepare(lane)
    lines = 0
    for b in D.in_cell("buildings", cell):
        if lines >= 3:
            break
        r = rng(b["id"], "line")
        if r.random() > 0.4:
            continue
        d, s, q, g = _road_near(b.poly(), [g for g in roads])
        if d > 20:
            continue
        tx, ty = _tangent(g, q)
        px, py = -ty, tx
        # a spot in the garden between the house and the street, clear of everything
        for f in (0.45, 0.35, 0.55):
            cx, cy = s.x + (q.x - s.x) * f, s.y + (q.y - s.y) * f
            pt = Point(cx, cy)
            if bad.contains(pt) or lane.contains(pt):
                continue
            if not any(shapely.covers(sf[k], pt) for k in ("yard", "grass")):
                continue
            _line(m, cx, cy, tx, ty, r)
            lines += 1
            break

def _line(m, cx, cy, tx, ty, r):
    """two wooden posts, a sagging wire and a few pieces of washed-out laundry"""
    z = float(ground(cx, cy)) + 0.06
    ax, ay = cx - tx * LINE_LEN / 2, cy - ty * LINE_LEN / 2
    bx, by = cx + tx * LINE_LEN / 2, cy + ty * LINE_LEN / 2
    for x, y in ((ax, ay), (bx, by)):
        m.tube("wood", [(x, y, z), (x, y, z + LINE_H)], 0.045, 6, "#6b5a44")
    mx, my = (ax + bx) / 2, (ay + by) / 2
    sag = r.uniform(0.10, 0.20)
    m.tube("metal_dark", [(ax, ay, z + LINE_H), (mx, my, z + LINE_H - sag), (bx, by, z + LINE_H)], 0.011, 4, "#8d8f8c")
    for k in range(r.randint(2, 3)):
        f = (k + 1) / (r.randint(2, 3) + 1)
        wx, wy = ax + (bx - ax) * f, ay + (by - ay) * f
        wz = z + LINE_H - sag * (1 - abs(2 * f - 1) ** 2) * 0.9
        m.box("fabric", (wx, wy, wz - 0.52), (0.8, 0.04, 1.0), math.degrees(math.atan2(ty, tx)), r.choice(CLOTH))

def place(cell):
    # the stop at the trunk road is mapped with bin="yes"; furniture.place() drops the
    # shelter but no bin when shelter="yes", so the bin comes from here
    x, y = -3581.9, 398.5
    yield "furniture/bin_steel", x, y, float(ground(x, y)) + 0.06, 0.0, 1.0