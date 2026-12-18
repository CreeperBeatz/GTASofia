"""c41_-2: the panelka quarter west of the South Park, plus the fenced house row on its east edge.

Courtyard life the generic modules leave empty: worn dirt desire lines from the slab
stair faces across the yards, grey container groups and bike racks by the stairwells,
benches on the park paths, and small wire-fenced garden plots with clothes lines behind
the three houses at the park edge.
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
SLABS = ("w166110845", "w166110843", "w226061043", "w686631682")
HOSPITAL = "w393288784"
HOUSES = ("m2655218171", "w259066689", "w259066695")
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
    """direction (deg) of the nearest vehicle road at (x, y)"""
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

    # ---- worn desire lines: dirt ribbons from every long slab face across the yard
    for b in D.buildings:
        if b.cell != cell or b.id not in SLABS + (HOSPITAL,):
            continue
        r = rng(b.id, "paths")
        ring = b.ring
        for i in range(len(ring)):
            p, q = ring[i], ring[(i + 1) % len(ring)]
            L = math.dist(p, q)
            if L < 6.0:
                continue
            d = ((q[0] - p[0]) / L, (q[1] - p[1]) / L)
            n = (d[1], -d[0])                              # ring is ccw -> n points out
            mx, my = (p[0] + q[0]) / 2 + n[0] * 0.9, (p[1] + q[1]) / 2 + n[1] * 0.9
            a = math.atan2(n[1], n[0]) + math.radians(r.uniform(-18, 18))
            pts, x, y = [(mx, my)], mx, my
            for k in range(11):
                x += 1.15 * math.cos(a)
                y += 1.15 * math.sin(a)
                a += math.radians(r.uniform(-10, 10))
                if not B.covers(Point(x, y)):
                    break
                c = _cls(sf, x, y)
                if c in (None,) or c in BLOCK or c in ("pavement", "path_paved"):
                    break
                pts.append((x, y))
            if len(pts) > 3:
                zs = [_z(px, py, _cls(sf, px, py) or "grass") + 0.035 for px, py in pts]
                m.ribbon("soil", pts, r.uniform(0.9, 1.35), zs, color=DIRT)

    # ---- small fenced house gardens: wire fence, clothes line, sometimes a sandbox
    for b in D.buildings:
        if b.cell != cell or b.id not in HOUSES:
            continue
        r = rng(b.id, "garden")
        fp = Polygon(b.ring)
        c = fp.centroid
        ang = _road_dir(cell, c.x, c.y) or 0.0
        plot = fp.buffer(r.uniform(4.0, 5.5)).intersection(B)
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
        # clothes line on the side away from the road
        back = ang + 180.0
        ca, sa = math.cos(math.radians(back)), math.sin(math.radians(back))
        side = (-sa, ca)
        pa = (c.x + ca * 3.0, c.y + sa * 3.0)
        if plot.contains(Point(pa)) and _cls(sf, pa[0], pa[1]) not in BLOCK:
            p1 = (pa[0] - side[0] * 2.6, pa[1] - side[1] * 2.6)
            p2 = (pa[0] + side[0] * 2.6, pa[1] + side[1] * 2.6)
            _clothesline(m, p1, p2, r)
        if plot.area > 60 and r.random() < 0.7:
            sb = plot.representative_point()
            sx = sb.x + side[0] * 2.0
            sy = sb.y + side[1] * 2.0
            if plot.contains(Point(sx, sy)) and _cls(sf, sx, sy) not in BLOCK:
                _sandbox(m, sx, sy, 2.4, r.uniform(0, 40))


def place(cell):
    sf = surfaces(cell)
    # ---- benches on the park paths and by the hospital
    for x, y, rot in ((6487, -1822, None), (6502, -1895, None), (6547, -1850, None), (6436, -1852, 90.0)):
        c = _cls(sf, x, y)
        if c is None or c in BLOCK:
            continue
        rot = rot if rot is not None else _face(sf, x, y)
        yield "furniture/bench", x, y, _z(x, y, c), rot, 1.0
    # ---- container groups beside the stair faces, aligned with the road
    for x, y in ((6432, -1896), (6410, -1925)):
        c = _cls(sf, x, y)
        if c is None or c in BLOCK:
            continue
        ang = _road_dir(cell, x, y) or 0.0
        yield "furniture/container", x, y, _z(x, y, c), ang, 1.0
        if rng(x, y, "wd").random() < 0.6:
            yield "furniture/container_green", x + 1.7 * math.cos(math.radians(ang + 90)), y + 1.7 * math.sin(math.radians(ang + 90)), _z(x, y, c), ang + 3.0, 1.0
    # ---- bike racks and bins by the stairwells
    for x, y in ((6408, -1825), (6406, -1864)):
        c = _cls(sf, x, y)
        if c is None or c in BLOCK or roads.in_lane(x, y, .3):
            continue
        ang = _road_dir(cell, x, y) or 0.0
        yield "furniture/bike_rack", x, y, _z(x, y, c), ang + 90.0, 1.0
    for x, y in ((6436, -1838), (6434, -1890)):
        c = _cls(sf, x, y)
        if c is None or c in BLOCK or roads.in_lane(x, y, .3):
            continue
        yield "furniture/bin_steel", x, y, _z(x, y, c), rng(x, y, "bin").uniform(0, 360), 1.0


def _face(sf, x, y):
    """rotation so the bench +x faces the nearest walkable path"""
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


def _sandbox(m, x, y, size, ang):
    """wooden frame with sand inside, sitting on the ground"""
    z = float(ground(x, y))
    s = size / 2
    r = math.radians(ang)
    ca, sa = math.cos(r), math.sin(r)
    cor = [(x + u * ca - v * sa, y + u * sa + v * ca) for u, v in ((-s, -s), (s, -s), (s, s), (-s, s))]
    for i in range(4):
        p, q = cor[i], cor[(i + 1) % 4]
        m.box("wood", ((p[0] + q[0]) / 2, (p[1] + q[1]) / 2, z + 0.16),
              (math.dist(p, q), 0.06, 0.32), rot=math.degrees(math.atan2(q[1] - p[1], q[0] - p[0])), color="#8a6f4e")
    m.polygon("sand", cor, z + 0.05)