"""c33_20 — the old single-family neighbourhood between Батак, Брацигово, Брод and
бул. Владимир Вазов: small houses with gardens, garage rows, the Перловска canal at
the west edge. Details: worn dirt paths from house doors to the kerb, gravel in
front of the garages, bins and benches, a few cars in the garden aprons."""
import math
import shapely
from shapely.geometry import Point, LineString
from shapely.ops import nearest_points
from ks import D, ground, rng, roads, surfaces

_PAVE = ("pavement", "path_paved", "cycleway")
_SOFT = ("grass", "yard", "path_unpaved", "wood", "bare", "parking")


class _S:
    """surface classes + 'may a thing stand here' for one cell (standalone copy)"""

    def __init__(self, cell):
        self.cell = cell
        self.sf = surfaces(cell)
        self.bx = shapely.box(*D.cells[cell]["bounds"])
        blds = [b.poly() for b in D.buildings if b.poly().intersects(self.bx)]
        self.hs = shapely.union_all(blds) if blds else shapely.Point(1e7, 1e7)
        shapely.prepare(self.hs)

    def cls(self, x, y):
        pt = Point(x, y)
        for k in ("building", "cut", "carriageway", "tram_bed", "water"):
            g = self.sf.get(k)
            if g is not None and shapely.covers(g, pt):
                return k
        for k, g in self.sf.items():
            if k not in ("building", "cut", "carriageway", "tram_bed", "water") and g is not None and shapely.covers(g, pt):
                return k
        return None

    def ok(self, x, y):
        b = self.bx.bounds
        if not (b[0] + 1 <= x <= b[2] - 1 and b[1] + 1 <= y <= b[3] - 1):
            return False
        if roads.in_lane(x, y, .25):
            return False
        if shapely.contains(self.hs, Point(x, y)):
            return False
        return self.cls(x, y) not in (None, "building", "cut", "carriageway", "tram_bed", "water")

    def z(self, x, y, c=None):
        c = c or self.cls(x, y)
        return ground(x, y) + (.13 if c in _PAVE else .06 if c in _SOFT else 0.0)


def _frame(line, d):
    L = LineString([p[:2] for p in line])
    p = L.interpolate(d)
    t = L.interpolate(min(d + 1.5, L.length))
    dx, dy = t.x - p.x, t.y - p.y
    n = math.hypot(dx, dy) or 1.0
    return p.x, p.y, -dy / n, dx / n, math.degrees(math.atan2(dy, dx))


def _houses(cell):
    """single-family houses and garages of the cell, with their cad use"""
    for b in D.buildings:
        if b["cell"] != cell:
            continue
        yield b


def build(cell, m, lod):
    S = _S(cell)
    step = 8 if lod >= 1 else 4
    r = rng(cell, "c33", "path")
    # keep drapes off the asphalt, the buildings and the water
    cut = [S.sf.get(k) for k in ("carriageway", "tram_bed", "water", "building")
           if S.sf.get(k) is not None and not S.sf.get(k).is_empty]

    def offroad(g):
        for c in cut:
            g = g.difference(c)
        return g
    # worn dirt path from each small house towards the nearest street
    for b in _houses(cell):
        use = (b.get("cad") or {}).get("use")
        if use not in (100, 190) and b["kind"] not in ("house",):
            continue
        poly = b.poly()
        best, bd = None, 1e18
        for rd in D.in_cell("roads", cell):
            if rd["kind"] not in ("residential", "tertiary", "secondary") or rd.get("bridge"):
                continue
            L = LineString([p[:2] for p in rd["pts"]])
            q = nearest_points(poly, L)[1]
            d = q.distance(poly.representative_point())
            if d < bd:
                bd, best = d, q
        if best is None:
            continue
        q0 = poly.representative_point()
        # start at the house wall point nearest the street, end at the kerb
        a = nearest_points(poly.exterior, shapely.Point(best.x, best.y))[1]
        mid = ((a.x + best.x) / 2 + r.uniform(-1.5, 1.5), (a.y + best.y) / 2 + r.uniform(-1.5, 1.5))
        line = LineString([(a.x, a.y), mid, (best.x, best.y)])
        m.drape("soil", offroad(line.buffer(.7, cap_style=2)), .05, step)
    # gravel apron in front of the garages
    for b in _houses(cell):
        if (b.get("cad") or {}).get("use") != 470:
            continue
        poly = b.poly()
        for rd in D.in_cell("roads", cell):
            if rd["kind"] not in ("residential", "service", "tertiary") or rd.get("bridge"):
                continue
            L = LineString([p[:2] for p in rd["pts"]])
            q = nearest_points(poly, L)[1]
            pad = poly.buffer(6).difference(poly).intersection(shapely.box(*D.cells[cell]["bounds"]))
            if not pad.is_empty and pad.contains(Point(q.x, q.y)) or (q.distance(poly) < 7 and pad.area > 20):
                m.drape("gravel", offroad(pad), .10, step)
                break


def place(cell):
    S = _S(cell)
    r = rng(cell, "c33", "place")
    out = []

    def put(n, x, y, rot, sc=1.0):
        if S.ok(x, y):
            out.append((n, x, y, S.z(x, y), rot, sc))

    # ---- kerb furniture on the residential streets
    for rd in D.in_cell("roads", cell):
        if rd["kind"] not in ("residential", "secondary") or rd.get("bridge"):
            continue
        L = LineString([p[:2] for p in rd["pts"]])
        half = rd["width"] / 2
        rr = rng(cell, "kerb", rd["tags"].get("name", "?"))
        for d in range(10, int(L.length) - 10, 4):
            x, y, nx, ny, hd = _frame(rd["pts"], d)
            x, y = x + nx * half, y + ny * half
            for side in (1, -1):
                for o in (1.0, 1.8, 2.6):
                    xx, yy = x + nx * side * o, y + ny * side * o
                    if S.cls(xx, yy) in _PAVE:
                        if rr.random() < .07:
                            k = rr.random()
                            if k < .5:
                                put("furniture/bin_steel", xx, yy, hd + 90)
                            elif k < .8:
                                put("furniture/bench", xx, yy, math.degrees(math.atan2(-ny * side, -nx * side)), .95 + .1 * rr.random())
                            else:
                                put("furniture/bollard", xx, yy, 0)
                        break
    # ---- canal side: benches and bins looking at the water
    water = S.sf.get("water")
    if water is not None and not water.is_empty:
        rings = [LineString(g.exterior.coords) for g in
                 (water.geoms if water.geom_type == "MultiPolygon" else [water])
                 if g.geom_type == "Polygon" and g.exterior.length > 40]
        for L in rings[:2]:
            for d in range(15, int(L.length) - 15, 42):
                p = L.interpolate(d)
                t = L.interpolate(min(d + 2, L.length))
                dx, dy = t.x - p.x, t.y - p.y
                n = math.hypot(dx, dy) or 1.0
                for sgn in (1, -1):
                    nx, ny = -dy / n * sgn, dx / n * sgn
                    xx, yy = p.x + nx * 3.5, p.y + ny * 3.5
                    b = S.bx.bounds
                    if not (b[0] + 2 < xx < b[2] - 2 and b[1] + 2 < yy < b[3] - 2):
                        continue                      # other bank belongs to the next cell
                    if S.cls(xx, yy) in _PAVE + _SOFT:
                        rot = math.degrees(math.atan2(p.y - yy, p.x - xx))
                        out.append(("furniture/bench", xx, yy, S.z(xx, yy), rot, 1.0))
                        if r.random() < .5:
                            put("furniture/bin_steel", xx - nx * 1.2, yy - ny * 1.2, rot)
                        break
    # ---- a few cars standing in the garden aprons
    cars = ["logan", "hatch", "punto", "compact", "suzuki", "wagon"]
    for b in _houses(cell):
        poly = b.poly()
        x0, y0, x1, y1 = poly.bounds
        for _ in range(3):
            x, y = r.uniform(x0 - 6, x1 + 6), r.uniform(y0 - 6, y1 + 6)
            if not (S.cls(x, y) in _SOFT and not shapely.contains(S.hs, Point(x, y))):
                continue
            if shapely.distance(Point(x, y), poly) > 7:
                continue
            out.append(("vehicles/" + r.choice(cars), x, y, ground(x, y) + .02, r.uniform(0, 360), 1.0))
            break
    # ---- hydrant + postbox near the middle of the main street
    for rd in D.in_cell("roads", cell):
        if rd["kind"] != "residential" or rd.get("bridge"):
            continue
        L = LineString([p[:2] for p in rd["pts"]])
        if L.length < 80:
            continue
        x, y, nx, ny, hd = _frame(rd["pts"], L.length * .5)
        for side in (1, -1):
            xx, yy = x + nx * side * 7, y + ny * side * 7
            if S.cls(xx, yy) in _PAVE:
                put("furniture/hydrant", xx + 1.5, yy, 0)
                put("furniture/postbox", xx - 2.0, yy, 0)
                break
    return out