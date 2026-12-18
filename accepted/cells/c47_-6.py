"""c47_-6: the Anna Akhmatova workshop yard - warehouses, carports, small retail pavilions
and the last old houses before the woods.

What the generic modules leave empty: worn soil desire lines through the yard between the
carports, the office and the retail pavilions, and the containers / bins the waste points
do not cover out here.
"""
import math
import shapely
from shapely.geometry import Polygon, Point, LineString, box
from shapely.ops import nearest_points
from ks import D, ground, rng, surfaces, cell_box
from ks import roads as RO

BLOCK = ("carriageway", "pavement", "building", "parking", "playground", "steps", "tram_bed", "pitch")
HARD = ("building", "carriageway", "parking", "playground", "steps", "tram_bed")   # what really blocks furniture

WAREHOUSE = "w166110175"          # Anna Akhmatova 1
RETAIL = "w363479227"             # Krastyo Rakovski 4, the restaurant pavilion
KIOSK = "w363479226"
OFFICE = "w363479234"
CARPORTS = ("w363479225", "w363479228", "w431978991", "w363479223")
HOUSES = ("w363479230", "w363479232")


def _sf(cell):
    return surfaces(cell)


def _blocked(sf, x, y, pad=0.0):
    p = Point(x, y) if pad <= 0 else Point(x, y).buffer(pad, quad_segs=8)
    for k in BLOCK:
        g = sf.get(k)
        if g is not None and (g.covers(Point(x, y)) if pad <= 0 else g.intersects(p)):
            return True
    return False


def _hard(sf, x, y, pad=0.0):
    """only buildings / roads / parking block furniture; pavement, yard and grass do not"""
    p = Point(x, y) if pad <= 0 else Point(x, y).buffer(pad, quad_segs=8)
    for k in HARD:
        g = sf.get(k)
        if g is not None and (g.covers(Point(x, y)) if pad <= 0 else g.intersects(p)):
            return True
    return False


def _road_dir(cell, x, y):
    """direction (deg) of the nearest vehicle road at (x, y)"""
    best, bd = None, 1e18
    for r in D.in_cell("roads", cell):
        if r["kind"] not in ("residential", "service", "tertiary") or len(r["pts"]) < 2:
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


SOFT = ("grass", "bare", "yard")                          # desire-line ground


def _cls(sf, x, y):
    """surface class at (x, y) among the classes we care about, else None"""
    for name in HARD + SOFT + ("pavement", "path_paved", "pitch", "wood"):
        g = sf.get(name)
        if g is not None and g.covers(Point(x, y)):
            return name
    return None


def _road_pt(cell, x, y):
    """nearest point of the nearest vehicle road, or None"""
    best, bd = None, 1e18
    for r in D.in_cell("roads", cell):
        if r["kind"] not in ("residential", "service", "tertiary") or len(r["pts"]) < 2:
            continue
        g = LineString(r["pts"])
        q = nearest_points(Point(x, y), g)[1]
        d = (q.x - x) ** 2 + (q.y - y) ** 2
        if d < bd:
            bd = d
            best = (q.x, q.y)
    return best


def _edge_towards(b, tx, ty):
    """point on the building ring on the side facing (tx, ty), then 0.8 m further out"""
    poly = b.poly()
    cx, cy = b.centre
    a = math.atan2(ty - cy, tx - cx)
    for t in [i * 0.25 for i in range(1, 81)]:          # walk out from the centre
        x, y = cx + t * math.cos(a), cy + t * math.sin(a)
        if not poly.covers(Point(x, y)):
            return x + 0.8 * math.cos(a), y + 0.8 * math.sin(a)
    return cx, cy


def build(cell, m, lod):
    if lod > 0:
        return
    sf = _sf(cell)
    B = box(*D.cells[cell]["bounds"])

    # ---- worn desire lines across the yard: carports -> office -> retail pavilion,
    #      warehouse door -> the road. Dirt ribbons, only over free ground.
    targets = [(c, (7700.0, -2724.0)) for c in CARPORTS]
    targets.append((OFFICE, (7660.0, -2735.0)))
    targets.append((RETAIL, (7636.0, -2748.0)))
    targets.append((WAREHOUSE, (7740.0, -2760.0)))
    for bid, (tx_, ty_) in targets:
        b = D.by_id[bid]
        x, y = _edge_towards(b, tx_, ty_)
        r = rng(bid, "track")
        if _cls(sf, x, y) in HARD:
            continue
        a = math.atan2(ty_ - y, tx_ - x)
        runs, cur = [], []
        for k in range(40):
            x += 1.2 * math.cos(a)
            y += 1.2 * math.sin(a)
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
            if math.dist((x, y), (tx_, ty_)) < 3.0:     # arrived
                break
        if len(cur) >= 3:
            runs.append(cur)
        for run in runs:
            m.ribbon("soil", run, 1.1 + r.uniform(-0.1, 0.3),
                     lambda xs, ys: ground(xs, ys) + 0.03, color="#a29272")


def place(cell):
    sf = _sf(cell)
    B = box(*D.cells[cell]["bounds"])
    z = lambda x, y, dz=0.06: float(ground(x, y)) + dz

    def ok(x, y):
        return B.covers(Point(x, y)) and not _hard(sf, x, y, 0.5)

    # ---- containers by the warehouse: grey + one green, aligned with its long wall
    b = D.by_id[WAREHOUSE]
    R = b.ring
    longest = max(range(len(R)), key=lambda i: math.dist(R[i], R[(i + 1) % len(R)]))
    p, q = R[longest], R[(longest + 1) % len(R)]
    ang = math.degrees(math.atan2(q[1] - p[1], q[0] - p[0]))
    ca, sa = math.cos(math.radians(ang)), math.sin(math.radians(ang))
    d = ((q[0] - p[0]) / math.dist(p, q), (q[1] - p[1]) / math.dist(p, q))
    n = (d[1], -d[0])
    mid = ((p[0] + q[0]) / 2, (p[1] + q[1]) / 2)
    r = rng(WAREHOUSE, "bins")
    for i, nm in enumerate(("furniture/container", "furniture/container_green")):
        t = 0.35 + 0.16 * i
        x, y = mid[0] + d[0] * (t - 0.5) * math.dist(p, q) + n[0] * 2.2, mid[1] + d[1] * (t - 0.5) * math.dist(p, q) + n[1] * 2.2
        if ok(x, y):
            yield nm, x, y, z(x, y), ang + r.uniform(-4, 4), 1.0

    # ---- steel bin at the retail pavilion and at the kiosk, on the street side
    for bid in (RETAIL, KIOSK):
        b = D.by_id[bid]
        cx, cy = b.centre
        q = _road_pt(cell, cx, cy)
        if q is None:
            continue
        x, y = _edge_towards(b, q[0], q[1])
        if ok(x, y):
            yield "furniture/bin_steel", x, y, z(x, y), 0, 1.0

    # ---- a bike rack by the office entrance side
    b = D.by_id[OFFICE]
    cx, cy = b.centre
    ang3 = _road_dir(cell, cx, cy)
    if ang3 is not None:
        ca3, sa3 = math.cos(math.radians(ang3 + 90)), math.sin(math.radians(ang3 + 90))
        for s in (2.5, 4.0, 5.5):
            x, y = cx + ca3 * s, cy + sa3 * s
            if ok(x, y):
                yield "furniture/bike_rack", x, y, z(x, y), ang3, 1.0
                break