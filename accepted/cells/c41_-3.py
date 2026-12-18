"""c41_-3: the quiet end of South Park - four houses on a dirt lane, park paths, picnic spot.

Life the generic modules leave empty: wire-fenced garden plots with clothes lines
around the houses, worn dirt desire lines between the houses and the park paths,
benches where the paths bend, and a picnic table by the largest house.
"""
import math
import shapely
from shapely.geometry import Polygon, Point, LineString, box
from shapely.ops import nearest_points
from ks import D, ground, rng, surfaces, cell_box, roads

BLOCK = ("building", "cut", "carriageway", "tram_bed", "water", "steps")
WALK = ("yard", "path_unpaved", "grass", "wood", "parking")
_DZ = {"pavement": 0.13, "path_paved": 0.13, "cycleway": 0.13, "steps": 0.13,
       "path_unpaved": 0.02, "grass": 0.06, "wood": 0.06, "yard": 0.06,
       "playground": 0.06, "pitch": 0.06, "flowerbed": 0.06}
HOUSES = ("w259066687", "w259066696", "w259066691", "w1314865255")
LAUNDRY = ["#d8d2c2", "#b9c3c8", "#c8a99a", "#a9b5a0", "#cfc4a8", "#8f9aa5", "#b04a3a"]
DIRT = "#a5946f"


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
        if r["kind"] not in ("residential", "service", "tertiary", "unclassified", "living_street") or len(r["pts"]) < 2:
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

    # ---- worn desire lines: from each house face towards the park paths
    for b in D.buildings:
        if b.cell != cell or b.id not in HOUSES:
            continue
        r = rng(b.id, "paths")
        ring = b.ring
        for i in range(len(ring)):
            p, q = ring[i], ring[(i + 1) % len(ring)]
            L = math.dist(p, q)
            if L < 4.0 or r.random() < 0.45:
                continue
            d = ((q[0] - p[0]) / L, (q[1] - p[1]) / L)
            n = (d[1], -d[0])                              # ring is ccw -> n points out
            mx, my = (p[0] + q[0]) / 2 + n[0] * 0.8, (p[1] + q[1]) / 2 + n[1] * 0.8
            a = math.atan2(n[1], n[0]) + math.radians(r.uniform(-20, 20))
            pts, x, y = [(mx, my)], mx, my
            for k in range(9):
                x += 1.2 * math.cos(a)
                y += 1.2 * math.sin(a)
                a += math.radians(r.uniform(-12, 12))
                if not B.covers(Point(x, y)):
                    break
                c = _cls(sf, x, y)
                if c in (None,) or c in BLOCK or c in ("pavement", "path_paved", "parking"):
                    break
                pts.append((x, y))
            if len(pts) > 3:
                zs = [_z(px, py, _cls(sf, px, py) or "grass") + 0.035 for px, py in pts]
                m.ribbon("soil", pts, r.uniform(0.8, 1.15), zs, color=DIRT)

    # ---- small fenced house gardens: wire fence, clothes line
    for b in D.buildings:
        if b.cell != cell or b.id not in HOUSES:
            continue
        r = rng(b.id, "garden")
        fp = Polygon(b.ring)
        c = fp.centroid
        ang = _road_dir(cell, c.x, c.y)
        if ang is None:
            ang = math.degrees(math.atan2(c.y - -2160.0, c.x - 6460.0)) + 180.0
        plot = fp.buffer(r.uniform(3.6, 5.0)).intersection(B)
        for k in ("carriageway", "pavement", "building", "path_paved", "path_unpaved", "parking", "playground"):
            g = sf.get(k)
            if g is not None:
                plot = plot.difference(g.buffer(0.6))
        if plot.is_empty or plot.area < 25:
            continue
        if plot.geom_type != "Polygon":
            plot = max(plot.geoms, key=lambda g: g.area)
        ring = list(plot.exterior.coords)[:-1]
        cnt = max(6, int(LineString(ring + [ring[0]]).length / 2.2))
        posts = []
        gl = LineString(ring + [ring[0]])
        for k in range(cnt):
            q = shapely.line_interpolate_point(gl, gl.length * k / cnt)
            near_road = any(sf.get(kk) is not None and sf[kk].buffer(0.3).covers(q)
                            for kk in ("carriageway", "pavement", "path_paved", "path_unpaved", "parking", "building", "playground"))
            posts.append((q.x, q.y, not near_road))
        run = []
        for i in range(cnt):
            if posts[i][2]:
                run.append(i)
            else:
                if len(run) > 1:
                    _fence_run(m, posts, run)
                run = []
        if len(run) > 1:
            _fence_run(m, posts, run)
        # clothes line on the side away from the lane
        back = ang + 180.0
        ca, sa = math.cos(math.radians(back)), math.sin(math.radians(back))
        side = (-sa, ca)
        pa = (c.x + ca * 2.6, c.y + sa * 2.6)
        if plot.contains(Point(pa)) and _cls(sf, pa[0], pa[1]) not in BLOCK:
            p1 = (pa[0] - side[0] * 2.4, pa[1] - side[1] * 2.4)
            p2 = (pa[0] + side[0] * 2.4, pa[1] + side[1] * 2.4)
            _clothesline(m, p1, p2, r)


def place(cell):
    sf = surfaces(cell)
    # ---- benches where the park paths bend
    for x, y in ((6487, -2119), (6520, -2085)):
        c = _cls(sf, x, y)
        if c is None or c in BLOCK:
            continue
        rot = _face(sf, x, y)
        yield "furniture/bench", x, y, _z(x, y, c), rot, 1.0
    # ---- picnic table by the biggest house
    x, y = 6466, -2146
    c = _cls(sf, x, y)
    if c and c not in BLOCK and not roads.in_lane(x, y, .3):
        yield "furniture/picnic_table", x, y, _z(x, y, c), rng(x, y, "picnic").uniform(0, 180), 1.0


def _face(sf, x, y):
    bd, best = 1e18, None
    for k in ("path_paved", "path_unpaved", "pavement"):
        g = sf.get(k)
        if g is None:
            continue
        q = nearest_points(Point(x, y), g)[1]
        d = (q.x - x) ** 2 + (q.y - y) ** 2
        if d < bd:
            bd, best = d, (q.x, q.y)
    if best is None or bd > 900:
        return 0.0
    return math.degrees(math.atan2(best[1] - y, best[0] - x))


def _fence_run(m, posts, run):
    """posts: [(x, y, ok)], run: indices -> wooden posts + two thin wires"""
    pts = [(posts[i][0], posts[i][1]) for i in run]
    for (x, y) in pts:
        z = float(ground(x, y))
        m.tube("wood", [(x, y, z - 0.15), (x, y, z + 1.05)], 0.035, sides=5, color="#7a6a52")
    for h in (0.5, 0.95):
        zs = [float(ground(x, y)) + h for (x, y) in pts]
        m.tube("metal", [(x, y, zz) for (x, y), zz in zip(pts, zs)], 0.02, sides=4, color="#6e6a62", caps=False)


def _clothesline(m, p1, p2, r):
    """two steel poles, a sagging wire, a few muted sheets of laundry"""
    for (x, y) in (p1, p2):
        z = float(ground(x, y))
        m.tube("metal", [(x, y, z - 0.1), (x, y, z + 2.3)], 0.035, color="#9aa0a4")
    z1, z2 = float(ground(*p1)) + 2.25, float(ground(*p2)) + 2.25
    n = 6
    pts = [(p1[0] + (p2[0] - p1[0]) * t / n, p1[1] + (p2[1] - p1[1]) * t / n,
            z1 + (z2 - z1) * t / n - 0.12 * math.sin(math.pi * t / n)) for t in range(n + 1)]
    m.tube("metal", pts, 0.006, sides=4, color="#777", caps=False)
    for k in range(r.randint(2, 4)):
        t = r.uniform(0.15, 0.85)
        x = p1[0] + (p2[0] - p1[0]) * t
        y = p1[1] + (p2[1] - p1[1]) * t
        z = z1 + (z2 - z1) * t - 0.12 * math.sin(math.pi * t)
        w, h = r.uniform(0.5, 0.75), r.uniform(0.6, 0.85)
        a = math.atan2(p2[1] - p1[1], p2[0] - p1[0])
        ca, sa = math.cos(a + math.pi / 2), math.sin(a + math.pi / 2)
        col = r.choice(LAUNDRY)
        m.quad("fabric",
               (x - ca * w / 2, y - sa * w / 2, z), (x + ca * w / 2, y + sa * w / 2, z),
               (x + ca * w / 2, y + sa * w / 2, z - h), (x - ca * w / 2, y - sa * w / 2, z - h), col)