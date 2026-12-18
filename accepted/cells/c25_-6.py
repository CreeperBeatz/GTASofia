"""c25_-6 (Vitosha NE): the Перлата courtyard.
A sand playground with timber edging and worn dirt paths radiating to the courtyard,
bollards flanking the parking entrance off the service road, benches and bins under
the mapped trees around the blocks."""
import math
import numpy as np
import shapely
import shapely.ops
from shapely.geometry import Point, LineString, Polygon, box as sbox
from ks import D, ground, rng, surfaces, roads, cell_box

PG = (3325.58, -2688.92)          # the mapped playground point, on yard at z 23.69
Z_SAND = 0.09                     # sand above terrain (the yard surface lies at 0.06)
Z_PATH = 0.05                     # worn dirt paths above the yard
BLOCK = ("building", "cut", "carriageway", "water", "tram_bed")
_DZ = {"pavement": 0.13, "path_paved": 0.13, "cycleway": 0.13, "steps": 0.13,
       "path_unpaved": 0.02, "grass": 0.06, "yard": 0.06, "wood": 0.06,
       "playground": 0.06, "pitch": 0.06, "flowerbed": 0.06}


def _cls(sf, x, y):
    pt = Point(x, y)
    for k in BLOCK:
        g = sf.get(k)
        if g is not None and shapely.covers(g, pt): return k
    for k, g in sf.items():
        if k not in BLOCK and g is not None and shapely.covers(g, pt): return k
    return None


def _ok(sf, x, y):
    """A free standing spot: no building, no road, not in a traffic lane."""
    return _cls(sf, x, y) not in BLOCK and not roads.in_lane(x, y)


def _z(sf, x, y):
    return float(ground(x, y)) + _DZ.get(_cls(sf, x, y), 0.0)


def _road_near(sf, x, y, cell):
    """nearest point on any road line in this cell, and its direction (deg)"""
    best, bd = None, 1e18
    for r in D.in_cell("roads", cell):
        if len(r["pts"]) < 2: continue
        g = LineString(r["pts"])
        q = shapely.ops.nearest_points(Point(x, y), g)[1]
        d = (q.x - x) ** 2 + (q.y - y) ** 2
        if d < bd:
            bd, best = d, (q.x, q.y, g)
    if best is None: return (x + 1, y), 0.0
    q = Point(best[0], best[1])
    g = best[2]
    loc = shapely.line_locate_point(g, q)
    r2 = shapely.line_interpolate_point(g, min(loc + 2, g.length))
    return (best[0], best[1]), math.degrees(math.atan2(r2.y - q.y, r2.x - q.x))


def _path(m, sf, pts, w=1.5):
    """a worn dirt path from the playground out into the courtyard"""
    g = LineString(pts).buffer(w / 2, cap_style=2, join_style=2)
    b = sf.get("building")
    if b is not None: g = g.difference(b)
    c = sf.get("carriageway")
    if c is not None: g = g.difference(c)
    if g.is_empty: return
    for q in (g.geoms if hasattr(g, "geoms") else [g]):
        if q.area > 1: m.drape("soil", q, dz=Z_PATH, step=2)


def build(cell, m, lod):
    if cell != "c25_-6": return
    sf = surfaces(cell)
    cx, cy = PG

    # ---- the sand pad: a rounded rectangle, flat-topped on the terrain ----------
    pad = sbox(cx - 9, cy - 6, cx + 9, cy + 6).buffer(3.0, join_style=1)
    b = sf.get("building")
    if b is not None: pad = pad.difference(b)
    if not pad.is_empty:
        m.drape("sand", pad, dz=Z_SAND, step=2)

        # ---- timber sleeper edging that follows the terrain ---------------------
        if lod == 0:
            ring = np.array(pad.buffer(0.14).exterior.coords)
            keep = [ring[0]]
            for p in ring[1:]:
                if np.linalg.norm(p - keep[-1]) > 1.1: keep.append(p)
            if np.linalg.norm(keep[-1] - keep[0]) < 2.5: keep.pop()
            P3 = [(float(p[0]), float(p[1]), float(ground(p[0], p[1])) + 0.14) for p in keep]
            P3.append(P3[0])
            m.tube("wood", P3, 0.085, sides=5, color="#8a6f50")

    # ---- worn paths: playground -> parking entrance, -> the big slab, -> south --
    _path(m, sf, [(cx - 9, cy + 0.5), (3308, -2683), (3300, -2675), (3296.5, -2669)])
    _path(m, sf, [(cx + 6, cy + 5.5), (3334, -2694), (3340, -2700)])
    _path(m, sf, [(cx - 3, cy - 8.5), (3320, -2699), (3312, -2704)])

    # ---- a few flat stones at the pad edges (the shortcut wear) -----------------
    r = rng(cell, "stones")
    if lod == 0:
        for _ in range(5):
            a = r.uniform(0, 2 * math.pi)
            x = cx + math.cos(a) * r.uniform(12.5, 15)
            y = cy + math.sin(a) * r.uniform(9.5, 12)
            if not _ok(sf, x, y): continue
            s = r.uniform(0.5, 0.85)
            m.box("concrete", (x, y, float(ground(x, y)) + 0.05), (s * 1.6, s, 0.09),
                  rot=r.uniform(0, 180), color="#a9a49a", bottom=False)


def place(cell):
    if cell != "c25_-6": return
    sf = surfaces(cell)
    r = rng(cell, "props")
    box = cell_box(cell)
    cx, cy = PG
    z = float(ground(cx, cy)) + Z_SAND

    # ---- playground equipment on the sand, each facing the middle ---------------
    for name, dx, dy in (("slide", -5.0, 2.0), ("swing", 5.5, -1.5),
                         ("climbing_frame", 1.0, -4.5), ("spring_rider", -2.5, -4.0),
                         ("seesaw", 4.5, 3.0)):
        x, y = cx + dx, cy + dy
        yield "furniture/" + name, x, y, z, math.degrees(math.atan2(cy - y, cx - x)), 1.0

    # ---- benches and bins under the mapped trees around the courtyard -----------
    trees = [p for p in D.points.get("tree", []) if box.contains(Point(p["x"], p["y"]))]
    cands = [p for p in trees
             if 14 < Point(p["x"], p["y"]).distance(Point(cx, cy)) < 60 and _ok(sf, p["x"], p["y"])]
    r.shuffle(cands)
    n = 0
    for p in cands:
        if n >= 3: break
        x, y = p["x"], p["y"]
        for a in [r.uniform(0, 2 * math.pi) for _ in range(4)]:                     # a spot beside the trunk
            bx, by = x + math.cos(a) * 1.8, y + math.sin(a) * 1.8
            if not _ok(sf, bx, by): continue
            (rx, ry), _ = _road_near(sf, bx, by, cell)
            rot = math.degrees(math.atan2(ry - by, rx - bx))
            yield "furniture/bench", bx, by, _z(sf, bx, by), rot, 1.0
            tx, ty = bx + math.cos(a + 1.9) * 1.1, by + math.sin(a + 1.9) * 1.1
            if _ok(sf, tx, ty):
                yield "furniture/bin_steel", tx, ty, _z(sf, tx, ty), rot, 1.0
            n += 1
            break

    # ---- bollards flanking the parking entrance off the service road ------------
    pe = Point(3295.7, -2668.02)
    (_rx, _ry), bang = _road_near(sf, pe.x, pe.y, cell)
    pa = math.radians(bang + 90)
    for side in (1, -1):
        x, y = pe.x + math.cos(pa) * 2.4 * side, pe.y + math.sin(pa) * 2.4 * side
        if _ok(sf, x, y):
            yield "furniture/bollard", x, y, _z(sf, x, y), 0.0, 1.0