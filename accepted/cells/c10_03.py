"""c10_03 - the west end of бул. България: tower and brick-block entrances get
forecourts and worn paths to the footway, the two tram stops of ж.к. Мотописта
get a shelter, bench and bin on the platform (the furniture module cannot reach
them), and a couple of trash bags by the mapped waste point at the forest."""
import math
import shapely
from shapely.geometry import Point, LineString
from shapely.ops import unary_union, nearest_points
from ks import D, ground, rng, surfaces, cell_box
from ks import roads as RO

SOFT = ("grass", "yard", "bare", "path_unpaved", "path_paved", "pavement", "cycleway")
HARD = ("building", "cut", "carriageway", "tram_bed", "water", "parking", "pitch",
        "playground", "steps", "industrial")
PATH_DZ, FORE_DZ = .09, .14

STOPS = [((281.5, -895.4), (275.5, -891.4), (278.0, -889.0)),   # stop, shelter, bench
         ((262.2, -917.9), (258.2, -915.9), (256.2, -919.9))]


def _masks(cell):
    sf = surfaces(cell)
    g = lambda keys: unary_union([sf[k] for k in keys if sf.get(k) is not None and not sf[k].is_empty]) or shapely.Polygon()
    return g(SOFT), g(HARD), cell_box(cell).buffer(2.0)


def _along(p0, p1, t):
    L = math.hypot(p1[0] - p0[0], p1[1] - p0[1])
    f = min(1.0, max(0.0, t / max(L, .1)))
    return p0[0] + (p1[0] - p0[0]) * f, p0[1] + (p1[1] - p0[1]) * f


def _entrances(cell):
    out = []
    for b in D.buildings:
        if b.cell != cell: continue
        ring = b["ring"]
        for en in (b.get("entrances") or []):
            i = en["edge"] % len(ring)
            e = b["edges"][i]
            if e.get("party", 0) > .5: continue
            x, y = _along(ring[i], ring[(i + 1) % len(ring)], en.get("at", 0.0))
            out.append((x, y, e["normal"][0], e["normal"][1],
                        math.degrees(math.atan2(ring[(i + 1) % len(ring)][1] - ring[i][1],
                                                ring[(i + 1) % len(ring)][0] - ring[i][0])), b.id))
    return out


def build(cell, m, lod):
    soft, hard, box = _masks(cell)
    roads = [(LineString(r["pts"]), r) for r in D.in_cell("roads", cell) if len(r["pts"]) > 1]
    step = 4 if lod == 0 else 8
    for x, y, nx, ny, ang, bid in _entrances(cell):
        r = rng(bid, round(x, 1), round(y, 1), "ent")
        best = min(roads, key=lambda t: Point(x, y).distance(t[0]))
        q = nearest_points(Point(x, y), best[0])[1]
        d = math.hypot(q.x - x, q.y - y)
        if not (2.5 < d < 45): continue
        sx, sy = x + nx * .35, y + ny * .35
        corridor = LineString([(sx, sy), (q.x, q.y)]).buffer(1.15)
        path = corridor.intersection(soft).difference(hard).intersection(box)
        if path.area > 5:
            m.drape("gravel" if r.random() < .22 else "soil", path, PATH_DZ, step)
        cx, cy = x + nx * 1.5, y + ny * 1.5
        a = math.radians(ang)
        ux, uy = math.cos(a), math.sin(a)
        fore = shapely.Polygon([(cx - ux * 2.3 - nx * 1.25, cy - uy * 2.3 - ny * 1.25),
                                (cx + ux * 2.3 - nx * 1.25, cy + uy * 2.3 - ny * 1.25),
                                (cx + ux * 2.3 + nx * 1.25, cy + uy * 2.3 + ny * 1.25),
                                (cx - ux * 2.3 + nx * 1.25, cy - uy * 2.3 + ny * 1.25)])
        fore = fore.intersection(soft).difference(hard).intersection(box)
        if fore.area > 2:
            m.drape("paving", fore, FORE_DZ, 2)


_SF = {}
def _ok(cell, x, y):
    if _SF.get(cell) is None:
        sf = surfaces(cell)
        _SF[cell] = unary_union([sf[k] for k in ("building", "cut", "carriageway", "tram_bed", "water")
                                 if sf.get(k) is not None])
    if _SF[cell].contains(Point(x, y)) or RO.in_lane(x, y, .35): return False
    return cell_box(cell).buffer(-1).contains(Point(x, y))


def place(cell):
    for (sx, sy), (hx, hy), (bx, by) in STOPS:
        z = float(ground(hx, hy)) + .13
        yield "furniture/shelter", hx, hy, z, math.degrees(math.atan2(sy - hy, sx - hx)), 1.0
        yield "furniture/bench", bx, by, float(ground(bx, by)) + .13, math.degrees(math.atan2(sy - by, sx - bx)), 1.0
        yield "furniture/bin_steel", hx + 1.6, hy - 1.0, float(ground(hx, hy)) + .13, 0, 1.0
    # trash bags beside the mapped waste point at the tower end
    for dx, dy in ((1.1, .4), (-.8, 1.0), (.3, -1.1)):
        x, y = 205.1 + dx, -912.2 + dy
        if _ok(cell, x, y):
            yield "furniture/trashbag", x, y, float(ground(x, y)) + .06, rng(x, y, "bag").uniform(0, 360), 1.0