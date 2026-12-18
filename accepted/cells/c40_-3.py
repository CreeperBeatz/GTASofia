"""c40_-3: the Vartopo metro entrance quarter - canopy, plaza, park strip, school yard.

Life the generic modules leave empty: a ticket cabinet at the corner of the station
cover, a rest corner with bench, map board and planters at the foot of the plaza
steps, bins by the waste point, worn dirt desire lines through the park towards the
pitch, and a bench under the trees by the pitch itself.
"""
import math
import shapely
from shapely.geometry import Polygon, Point, LineString, box
from shapely.ops import nearest_points
from ks import D, ground, rng, surfaces, cell_box, roads

BLOCK = ("building", "cut", "carriageway", "tram_bed", "water", "steps")
WALK = ("yard", "path_unpaved", "grass", "wood", "parking", "pavement", "path_paved")
_DZ = {"pavement": 0.13, "path_paved": 0.13, "cycleway": 0.13, "steps": 0.13,
       "path_unpaved": 0.02, "grass": 0.06, "wood": 0.06, "yard": 0.06,
       "playground": 0.06, "pitch": 0.06, "flowerbed": 0.06}
DIRT = "#a5946f"
VEND = "#8f3b34"                                     # faded red cabinet front


def _cls(sf, x, y):
    p = Point(x, y)
    for k in BLOCK + WALK:
        g = sf.get(k)
        if g is not None and g.covers(p):
            return k
    for k, g in sf.items():
        if g is not None and g.covers(p):
            return k
    return None


def _z(x, y, c):
    return float(ground(x, y)) + _DZ.get(c, 0.0)


def _road_dir(cell, x, y):
    best, bd = None, 1e18
    for r in D.in_cell("roads", cell):
        if r["kind"] not in ("residential", "service", "tertiary", "unclassified", "living_street", "primary", "secondary") or len(r["pts"]) < 2:
            continue
        g = LineString(r["pts"])
        q = nearest_points(Point(x, y), g)[1]
        d = (q.x - x) ** 2 + (q.y - y) ** 2
        if d < bd:
            bd = d
            loc = shapely.line_locate_point(g, q)
            a = shapely.line_interpolate_point(g, max(0, loc - 2))
            b = shapely.line_interpolate_point(g, min(g.length, loc + 2))
            best = math.degrees(math.atan2(b.y - a.y, b.x - a.x))
    return best


def build(cell, m, lod):
    if lod > 0:
        return
    sf = surfaces(cell)
    B = box(*D.cells[cell]["bounds"])
    ent = [p for p in D.points.get("subway_entrance", []) if p.get("cell") == cell]
    ex, ey = (ent[0]["x"], ent[0]["y"]) if ent else (6220.0, -2098.0)

    # ---- ticket cabinet in the yard notch at the corner of the station cover
    x, y = 6226.2, -2092.3
    if _cls(sf, x, y) not in BLOCK and not roads.in_lane(x, y, .35):
        z = _z(x, y, _cls(sf, x, y) or "yard")
        a = math.atan2(ey - y, ex - x)                    # front faces the metro mouth
        ca, sa = math.cos(a), math.sin(a)
        wd, dp, ht = 0.78, 0.68, 1.88
        m.box("metal", (x, y, z + ht / 2), (dp, wd, ht), rot=math.degrees(a), color="#b9b4a8")
        m.box("glass", (x + ca * (dp / 2 + 0.01), y + sa * (dp / 2 + 0.01), z + ht * 0.58),
              (0.02, wd * 0.72, ht * 0.62), rot=math.degrees(a), color="#39424a")
        m.box("sign", (x + ca * (dp / 2 + 0.015), y + sa * (dp / 2 + 0.015), z + ht * 0.93),
              (0.03, wd * 0.9, 0.16), rot=math.degrees(a), color=VEND)
        m.box("metal_dark", (x + ca * (dp / 2 + 0.02), y + sa * (dp / 2 + 0.02), z + 0.95),
              (0.04, 0.3, 0.06), rot=math.degrees(a), color="#4a4f52")

    # ---- raised concrete planters at the rest corner by the steps
    for (x, y) in ((6225.5, -2124.8), (6222.8, -2126.5)):
        if _cls(sf, x, y) in BLOCK or roads.in_lane(x, y, .4):
            continue
        z = _z(x, y, _cls(sf, x, y) or "yard")
        a = math.atan2(ey - y, ex - x) + math.radians(rng(x, y, "planter").uniform(-14, 14))
        L, W2, H = 1.9, 0.95, 0.5
        ca, sa = math.cos(a), math.sin(a)
        m.box("concrete", (x, y, z + H / 2), (L, W2, H), rot=math.degrees(a), color="#b3ada0")
        m.box("soil", (x, y, z + H + 0.005), (L - 0.24, W2 - 0.24, 0.03), rot=math.degrees(a), color="#5c4d3c")

    # ---- worn desire lines: plaza steps -> park -> pitch, and the waste corner
    for (x0, y0, ang0) in ((6236, -2086, 95.0), (6245, -2090, 80.0), (6229.5, -2131, 120.0)):
        r = rng(x0, y0, "desire")
        a = math.radians(ang0 + r.uniform(-10, 10))
        pts, x, y = [(x0, y0)], x0, y0
        for k in range(14):
            x += 1.2 * math.cos(a)
            y += 1.2 * math.sin(a)
            a += math.radians(r.uniform(-12, 12))
            if not B.covers(Point(x, y)):
                break
            c = _cls(sf, x, y)
            if c in (None,) or c in BLOCK or c in ("parking", "path_paved"):
                break
            pts.append((x, y))
        if len(pts) > 3:
            zs = [_z(px, py, _cls(sf, px, py) or "grass") + 0.035 for px, py in pts]
            m.ribbon("soil", pts, r.uniform(0.85, 1.2), zs, color=DIRT)


def place(cell):
    sf = surfaces(cell)
    ent = [p for p in D.points.get("subway_entrance", []) if p.get("cell") == cell]
    ex, ey = (ent[0]["x"], ent[0]["y"]) if ent else (6220.0, -2098.0)
    # ---- rest corner at the foot of the plaza steps: bench, map board, shrubs
    for x, y, name in ((6223.0, -2123.0, "furniture/bench"),
                       (6222.3, -2124.2, "furniture/info_board")):
        c = _cls(sf, x, y)
        if c is None or c in BLOCK:
            continue
        rot = math.degrees(math.atan2(ey - y, ex - x))    # face the station cover
        yield name, x, y, _z(x, y, c), rot, 1.0
    for (x, y) in ((6224.8, -2121.6), (6230.5, -2128.5)):
        c = _cls(sf, x, y)
        if c is None or c in BLOCK or roads.in_lane(x, y, .3):
            continue
        yield "furniture/bin_steel", x, y, _z(x, y, c), rng(x, y, "bin").uniform(0, 360), 1.0
    # shrubs in the planters
    for (x, y) in ((6225.5, -2124.8), (6222.8, -2126.5)):
        c = _cls(sf, x, y)
        if c is None or c in BLOCK or roads.in_lane(x, y, .4):
            continue
        z = _z(x, y, c) + 0.5
        r = rng(x, y, "shrub")
        a = math.atan2(ey - y, ex - x)
        for k in range(r.randint(2, 3)):
            u = r.uniform(-0.5, 0.5)
            yield "trees/shrub", x + math.cos(a) * u, y + math.sin(a) * u, z, r.uniform(0, 360), r.uniform(0.32, 0.45)
    # ---- bench across the road from the cover, and one under the trees by the pitch
    x, y = 6213.0, -2082.0
    c = _cls(sf, x, y)
    if c and c not in BLOCK:
        yield "furniture/bench", x, y, _z(x, y, c), math.degrees(math.atan2(ey - y, ex - x)), 1.0
    x, y = 6292.0, -2093.0
    c = _cls(sf, x, y)
    if c and c not in BLOCK:
        yield "furniture/bench", x, y, _z(x, y, c), _road_dir(cell, x, y) or 0.0, 1.0