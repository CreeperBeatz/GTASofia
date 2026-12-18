"""c47_-7: Mladost 1A - the panel slab quarter (bl. 501-516) on Dr. Sofia Avramova.

What the generic modules leave empty: worn dirt desire lines from every stair door across
the lawns, clothes lines in the two courtyard pockets between 503/505 and 502/505A,
benches and bike racks at the stairwells, bins at the courtyard corners.
"""
import math
import shapely
from shapely.geometry import Polygon, Point, LineString, box
from shapely.ops import nearest_points
from ks import D, ground, rng, surfaces, cell_box

SLABS = ("w166111921", "w166111922", "w166111923", "w166111954", "w166111924")
BLOCK = ("carriageway", "pavement", "building", "parking", "playground", "steps", "tram_bed")
HARD = ("building", "carriageway", "parking", "playground", "steps", "tram_bed")  # walking stops here
SOFT = ("grass", "bare", "yard")                                                   # desire-line ground
LAUNDRY = ["#d8d2c2", "#b9c3c8", "#c8a99a", "#a9b5a0", "#cfc4a8", "#8f9aa5", "#c9b8b0"]


def _sf(cell):
    return surfaces(cell)


def _blocked(sf, x, y, pad=0.0):
    p = Point(x, y) if pad <= 0 else Point(x, y).buffer(pad, quad_segs=8)
    for k in BLOCK:
        g = sf.get(k)
        if g is not None and (g.covers(Point(x, y)) if pad <= 0 else g.intersects(p)):
            return True
    return False


def _on_grass(sf, x, y):
    g = sf.get("grass")
    return g is not None and g.covers(Point(x, y))


def _soft_at(sf, x, y):
    for name in SOFT:
        g = sf.get(name)
        if g is not None and g.covers(Point(x, y)):
            return True
    return False


def _cls(sf, x, y):
    """surface class at (x, y) among the classes we care about, else None"""
    for name in HARD + SOFT + ("pavement", "path_paved", "pitch", "wood"):
        g = sf.get(name)
        if g is not None and g.covers(Point(x, y)):
            return name
    return None


def _stair_xy(b, e):
    """(x, y, outward normal deg) of a doorway at edge e['edge'], e['at'] metres along it"""
    R = b.ring
    i = e["edge"]
    p, q = R[i], R[(i + 1) % len(R)]
    L = math.dist(p, q)
    if L < 0.2:
        return None
    d = ((q[0] - p[0]) / L, (q[1] - p[1]) / L)
    n = (d[1], -d[0])                       # ring is ccw -> n points out
    x, y = p[0] + d[0] * e["at"], p[1] + d[1] * e["at"]
    return x, y, math.degrees(math.atan2(n[1], n[0]))


def _road_dir(cell, x, y):
    best, bd = None, 1e18
    for r in D.in_cell("roads", cell):
        if r["kind"] not in ("residential", "service") or len(r["pts"]) < 2:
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
    sf = _sf(cell)
    B = box(*D.cells[cell]["bounds"])

    # ---- worn desire lines: dirt ribbons from every stair door across yard and grass.
    # Start 1 m out from the door, walk with slight jitter; pavements are passable gaps,
    # hard surfaces stop the walk; every contiguous grass/bare/yard run >=3 samples
    # becomes one ribbon (so a path may cross a pavement and resume on the far side).
    for b in D.buildings:
        if b.cell != cell or b.id not in SLABS:
            continue
        r = rng(b.id, "paths")
        for e in b.entrances:
            if e.get("kind") != "staircase":
                continue
            s = _stair_xy(b, e)
            if not s:
                continue
            x, y, ang = s
            a0 = math.radians(ang)
            x += 1.0 * math.cos(a0)
            y += 1.0 * math.sin(a0)
            if _cls(sf, x, y) in HARD:
                continue
            a = a0 + math.radians(r.uniform(-20, 20))
            runs, cur = [], []
            for k in range(26):
                x += 0.8 * math.cos(a)
                y += 0.8 * math.sin(a)
                a += math.radians(r.uniform(-10, 10))
                if not (B.bounds[0] + 1 <= x <= B.bounds[2] - 1 and B.bounds[1] + 1 <= y <= B.bounds[3] - 1):
                    break
                c = _cls(sf, x, y)
                if c in HARD:
                    break
                if c in SOFT:
                    cur.append((x, y))
                elif cur:
                    if len(cur) >= 3:
                        runs.append(cur)
                    cur = []
            if len(cur) >= 3:
                runs.append(cur)
            for run in runs:
                m.ribbon("soil", run, 0.95 + r.uniform(-0.15, 0.25),
                         lambda xs, ys: ground(xs, ys) + 0.03, color="#a89877")

    # ---- clothes lines in the courtyard pockets (validated, skipped if built on)
    for (cx, cy) in ((7661.0, -2910.0), (7678.0, -2837.0)):
        r = rng(cx, cy, "line")
        if not _on_grass(sf, cx, cy) or _blocked(sf, cx, cy, 1.0):
            continue
        ang = (_road_dir(cell, cx, cy) or 0.0) + 90.0
        ca, sa = math.cos(math.radians(ang)), math.sin(math.radians(ang))
        side = (-sa, ca)
        p1 = (cx - ca * 2.6, cy - sa * 2.6)
        p2 = (cx + ca * 2.6, cy + sa * 2.6)
        _clothesline(m, p1, p2, r)
        if r.random() < 0.6:
            _clothesline(m, (cx - side[0] * 1.4 - ca * 2.0, cy - side[1] * 1.4 - sa * 2.0),
                         (cx - side[0] * 1.4 + ca * 2.0, cy - side[1] * 1.4 + sa * 2.0), r)


def _clothesline(m, p1, p2, r):
    """two steel poles, a sagging wire, a few muted sheets of laundry"""
    for (x, y) in (p1, p2):
        z = float(ground(x, y))
        m.tube("metal", [(x, y, z - 0.1), (x, y, z + 2.3)], 0.035, color="#9aa0a4")
    z1, z2 = float(ground(*p1)) + 2.25, float(ground(*p2)) + 2.25
    n = 6
    pts = [(p1[0] + (p2[0] - p1[0]) * t / n, p1[1] + (p2[1] - p1[1]) * t / n,
            z1 + (z2 - z1) * t / n - 0.12 * math.sin(math.pi * t / n)) for t in range(n + 1)]
    m.tube("metal", pts, 0.006, sides=4, color="#777777", caps=False)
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


def place(cell):
    sf = _sf(cell)
    B = box(*D.cells[cell]["bounds"])
    z = lambda x, y, dz=0.06: float(ground(x, y)) + dz

    def ok(x, y):
        return B.covers(Point(x, y)) and not _blocked(sf, x, y, 0.4)

    # benches on the lawn side of the slabs, facing away from the facade
    for bid in SLABS:
        b = D.by_id[bid]
        R = b.ring
        placed = 0
        for i in range(len(R)):
            p, q = R[i], R[(i + 1) % len(R)]
            L = math.dist(p, q)
            if L < 20:
                continue
            d = ((q[0] - p[0]) / L, (q[1] - p[1]) / L)
            n = (d[1], -d[0])
            for t in (0.3, 0.7):
                bx, by = p[0] + (q[0] - p[0]) * t + n[0] * 2.6, p[1] + (q[1] - p[1]) * t + n[1] * 2.6
                if placed >= 2 or not ok(bx, by) or not _soft_at(sf, bx, by):
                    continue
                ang = math.degrees(math.atan2(n[1], n[0]))
                yield "furniture/bench", bx, by, z(bx, by), ang, 1.0
                placed += 1
        # bike rack beside a stair door (first doorway that has clear ground)
        for e in b.entrances:
            if e.get("kind") != "staircase":
                continue
            s = _stair_xy(b, e)
            if not s:
                continue
            x, y, ang = s
            bx, by = x + 2.2 * math.cos(math.radians(ang)), y + 2.2 * math.sin(math.radians(ang))
            if ok(bx, by):
                yield "furniture/bike_rack", bx, by, z(bx, by), ang, 1.0
                break

    # bins at the two courtyard pockets
    for (cx, cy) in ((7663.0, -2912.0), (7676.0, -2838.0)):
        if ok(cx, cy):
            yield "furniture/bin_steel", cx, cy, z(cx, cy), 0, 1.0