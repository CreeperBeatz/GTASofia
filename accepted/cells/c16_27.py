"""c16_27 - east shoulder of бул. Скопие: garage rows, the МВР ДМТОСО lands with the
"Скопие 3" halls, an office and a house.

Hand-made details: worn dirt paths between the garage rows and to the bus stop,
a connector lane linking the three garages. Props: waste containers and bins by the
garages, a bench by the bus stop.
"""
import math
import shapely
from shapely.geometry import Point, Polygon, LineString
from shapely.ops import nearest_points
from ks import D, ground, rng, surfaces, roads, cell_box

_DZ = {"pavement": 0.13, "path_paved": 0.13, "cycleway": 0.13, "steps": 0.13,
       "path_unpaved": 0.02, "grass": 0.06, "wood": 0.06, "playground": 0.06,
       "pitch": 0.06, "flowerbed": 0.06}
_BLOCK = ("building", "cut", "carriageway", "tram_bed", "water")
GARS = ["w395683682", "w673902820", "w673902818"]


class _Site:
    def __init__(self, cell):
        self.sf = surfaces(cell)

    def cls(self, x, y):
        pt = Point(x, y)
        for k in _BLOCK:
            g = self.sf.get(k)
            if g is not None and shapely.covers(g, pt):
                return k
        for k, g in self.sf.items():
            if k not in _BLOCK and g is not None and shapely.covers(g, pt):
                return k
        return None

    def ok(self, x, y):
        return self.cls(x, y) not in _BLOCK

    def z(self, x, y, c=None):
        return float(ground(x, y)) + _DZ.get(c or self.cls(x, y), 0.0)


def _roadlines(cell, kinds):
    out = []
    for r in D.in_cell("roads", cell):
        if r["kind"] in kinds and len(r.get("pts") or []) > 1:
            out.append(shapely.LineString(r["pts"]))
    return out


def _centroid(bid):
    b = D.by_id[bid]
    n = len(b["ring"])
    return Point(sum(p[0] for p in b["ring"]) / n, sum(p[1] for p in b["ring"]) / n)


def _outside(bid, dx, dy, gap=3.0):
    """a point `gap` metres outside the building wall in direction (dx, dy) of the centroid"""
    b = D.by_id[bid]
    ring = [tuple(p[:2]) for p in b["ring"]]
    poly = Polygon(ring + [ring[0]])
    c = poly.centroid
    inter = poly.boundary.intersection(LineString([(c.x, c.y), (c.x + dx * 80, c.y + dy * 80)]))
    if inter.is_empty:
        return None
    pts = list(inter.geoms) if hasattr(inter, "geoms") else [inter]
    p = max(pts, key=lambda q: q.distance(c))
    n = math.hypot(dx, dy) or 1.0
    return (p.x + dx / n * gap, p.y + dy / n * gap)


def _worn(m, S, box, p, q, w=1.8):
    g = LineString([p, q]).buffer(w / 2, cap_style=1, join_style=1)
    for k in ("carriageway", "tram_bed", "water", "building", "cut"):
        s = S.sf.get(k)
        if s is not None and not g.is_empty:
            g = g.difference(s)
    if not g.is_empty:
        g = g.intersection(box)
    if g.is_empty:
        return
    for part in (g.geoms if hasattr(g, "geoms") else [g]):
        if not part.is_empty:
            m.drape("soil", part, 0.09, 4, "#e6dfd2")


def build(cell, m, lod):
    rl = _roadlines(cell, ("residential", "tertiary", "service", "living_street", "unclassified"))
    S = _Site(cell)
    box = cell_box(cell)
    if not rl:
        return

    # worn path from each garage row to the nearest street
    cent = {}
    for bid in GARS:
        c = _centroid(bid)
        cent[bid] = c
        best, bd = None, 1e18
        for g in rl:
            q = nearest_points(c, g)[1]
            d = c.distance(q)
            if d < bd:
                bd, best = d, (c, q)
        if best:
            (c, q) = best
            ring = [tuple(p[:2]) for p in D.by_id[bid]["ring"]]
            e = nearest_points(LineString(ring + [ring[0]]), c)[1]
            dx, dy = e.x - c.x, e.y - c.y
            n = math.hypot(dx, dy) or 1.0
            p0 = (e.x + dx / n * 1.2, e.y + dy / n * 1.2)
            if S.ok(p0[0], p0[1]):
                _worn(m, S, box, p0, (q.x, q.y), 1.8)

    # connector lane between the three garages (they line the same street)
    order = sorted(GARS, key=lambda b: cent[b].y)
    for a, b in zip(order, order[1:]):
        if S.ok((cent[a].x + cent[b].x) / 2, (cent[a].y + cent[b].y) / 2):
            _worn(m, S, box, (cent[a].x, cent[a].y), (cent[b].x, cent[b].y), 2.2)

    # bus stop apron link
    for k, v in D.points.items():
        if k == "bus_stop":
            for p in v:
                if p["cell"] == cell and S.ok(p["x"], p["y"]):
                    best = min(rl, key=lambda g: nearest_points(Point(p["x"], p["y"]), g)[1].distance(Point(p["x"], p["y"])))
                    q = nearest_points(Point(p["x"], p["y"]), best)[1]
                    _worn(m, S, box, (p["x"], p["y"]), (q.x, q.y), 1.6)


_OKCLS = ("pavement", "path_paved", "grass", "yard", "bare", "path_unpaved")


def _wall_spots(S, box, bid, rl):
    """(x, y) for a bin along the wall nearest the road, clear of lanes and the cell edge"""
    b = D.by_id[bid]
    ring = [tuple(p[:2]) for p in b["ring"]]
    poly = Polygon(ring + [ring[0]])
    c = poly.centroid
    best, bd = None, 1e18
    for g in rl:
        e = nearest_points(poly.boundary, g)[1]
        if e.distance(c) < bd:
            bd, best = e.distance(c), e
    if best is None:
        return None
    nx, ny = best.x - c.x, best.y - c.y
    n = math.hypot(nx, ny) or 1.0
    nx, ny = nx / n, ny / n
    tx, ty = -ny, nx
    for s in (-8, -5, 5, 8):
        for a in (1.5, 3.0, 4.5):
            x, y = best.x + nx * a + tx * s, best.y + ny * a + ty * s
            if not box.contains(Point(x, y)) or S.cls(x, y) not in _OKCLS:
                continue
            if roads.in_lane(x, y, .5) or roads.prop_blocks_lane("furniture/bin_steel", x, y, 0, 1.0):
                continue
            return (x, y)
    return None


def place(cell):
    S = _Site(cell)
    box = cell_box(cell)
    r = rng(cell, "furniture")
    rl = _roadlines(cell, ("residential", "tertiary", "service", "living_street", "unclassified"))

    # waste containers beside the garage rows
    for bid, (dx, dy) in ((GARS[0], (1, .3)), (GARS[1], (-1, -.3))):
        p = _outside(bid, dx, dy, 3.0)
        if not p:
            continue
        for nm, sx, sy in (("furniture/container", 0, 0), ("furniture/container_green", 0, 2.8)):
            x, y = p[0] + sx, p[1] + sy
            if box.contains(Point(x, y)) and S.ok(x, y) and not roads.prop_blocks_lane(nm, x, y, 90, 1.0):
                yield nm, x, y, S.z(x, y), 90 + r.uniform(-8, 8), 1.0

    # bins at the garage entrances + office entrance
    for bid in GARS + ["w673902821"]:
        p = _wall_spots(S, box, bid, rl)
        if p:
            yield "furniture/bin_steel", p[0], p[1], S.z(p[0], p[1]), r.uniform(0, 360), 1.0

    # bench by the bus stop: pushed out of the lane if needed
    for k, v in D.points.items():
        if k == "bus_stop":
            for p in v:
                if p["cell"] != cell:
                    continue
                ang = (p.get("road_dir") or 0) + 180
                x = p["x"] - 2.5 * math.cos(math.radians(ang))
                y = p["y"] - 2.5 * math.sin(math.radians(ang))
                q = roads.push_out(x, y, 1.5)
                if q:
                    x, y = q
                if box.contains(Point(x, y)) and S.ok(x, y) and not roads.in_lane(x, y, .4) \
                        and not roads.prop_blocks_lane("furniture/bench", x, y, ang, 1.0):
                    yield "furniture/bench", x, y, S.z(x, y), ang, 1.0