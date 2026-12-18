"""c32_20 — the dense commercial corner under Мост Чавдар: boulevard retail rows,
Силистра/Чамкория side streets, the stepped tower at Силистра 10 and the bare
dirt under the viaduct. Details: gravel under the viaduct, kerb furniture along
the boulevard, parked vans and cars in the yard under the bridge."""
import math
import shapely
from shapely.geometry import Point, LineString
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
        """outside lanes, outside buildings, inside the cell"""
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
    """point at arclength d + unit normal (left) + heading deg"""
    L = LineString([p[:2] for p in line])
    p = L.interpolate(d)
    t = L.interpolate(min(d + 1.5, L.length))
    dx, dy = t.x - p.x, t.y - p.y
    n = math.hypot(dx, dy) or 1.0
    return p.x, p.y, -dy / n, dx / n, math.degrees(math.atan2(dy, dx))


def build(cell, m, lod):
    S = _S(cell)
    step = 10 if lod >= 1 else 5
    # gravel under the viaduct: the bare dirt between the piers becomes a yard
    bare = S.sf.get("bare")
    if bare is not None and not bare.is_empty:
        m.drape("gravel", bare, .04, step)
    # a few worn soil patches on the yard under the bridge
    r = rng(cell, "c32", "wear")
    if bare is not None and not bare.is_empty:
        x0, y0, x1, y1 = bare.bounds
        for _ in range(8):
            px, py = r.uniform(x0 + 6, x1 - 6), r.uniform(y0 + 6, y1 - 6)
            w, h = r.uniform(4, 9), r.uniform(3, 6)
            m.drape("soil", shapely.box(px - w / 2, py - h / 2, px + w / 2, py + h / 2), .06, step)


def place(cell):
    S = _S(cell)
    r = rng(cell, "c32", "place")
    out = []

    def put(n, x, y, rot, sc=1.0):
        if S.ok(x, y):
            out.append((n, x, y, S.z(x, y), rot, sc))

    # ---- boulevard: kerb furniture, probing out from the carriageway edge
    for rd in D.in_cell("roads", cell):
        if rd["kind"] != "primary" or rd.get("bridge"):
            continue
        L = LineString([p[:2] for p in rd["pts"]])
        half = rd["width"] / 2
        for side in (1, -1):
            rr = rng(cell, "blvd", side)
            for d in range(6, int(L.length) - 6, 3):
                x, y, nx, ny, hd = _frame(rd["pts"], d)
                x, y = x + nx * side * half, y + ny * side * half
                for o in (1.2, 2.0, 2.8, 3.6):
                    xx, yy = x + nx * side * o, y + ny * side * o
                    if S.cls(xx, yy) not in _PAVE:
                        continue
                    if rr.random() < .10:                  # gaps: bins and benches, not a wall of them
                        k = rr.random()
                        if k < .34:
                            put("furniture/bin_steel", xx, yy, hd + 90)
                        elif k < .62:
                            rot = math.degrees(math.atan2(-ny * side, -nx * side))   # sitter looks at the road
                            put("furniture/bench_iron" if rr.random() < .5 else "furniture/bench", xx, yy, rot, .95 + .1 * rr.random())
                        elif k < .85:
                            put("furniture/bollard", xx, yy, 0)
                    break
    # ---- side streets: the odd bin on the pavement
    for rd in D.in_cell("roads", cell):
        if rd["kind"] not in ("secondary", "residential") or rd.get("bridge"):
            continue
        L = LineString([p[:2] for p in rd["pts"]])
        half = rd["width"] / 2
        rr = rng(cell, "side", rd["tags"].get("name", "?"))
        for d in range(8, int(L.length) - 8, 26):
            x, y, nx, ny, hd = _frame(rd["pts"], d)
            for side in (1, -1):
                for o in (1.0, 1.8, 2.6):
                    xx, yy = x + nx * side * (half + o), y + ny * side * (half + o)
                    if S.cls(xx, yy) in _PAVE:
                        if rr.random() < .5:
                            put("furniture/bin_steel", xx, yy, hd + 90)
                        break
    # ---- under the viaduct: parked cars and two containers on the gravel
    bare = S.sf.get("bare")
    if bare is not None and not bare.is_empty:
        x0, y0, x1, y1 = bare.bounds
        cars = ["punto", "logan", "hatch", "wagon", "compact", "saloon"]
        for i in range(18):
            x, y = r.uniform(x0 + 4, x1 - 4), r.uniform(y0 + 4, y1 - 4)
            if S.cls(x, y) not in ("bare", "yard"):
                continue
            if shapely.distance(Point(x, y), S.hs) < 1.5:
                continue
            out.append(("vehicles/" + r.choice(cars), x, y, ground(x, y) + .02, r.uniform(0, 360), 1.0))
        for i in range(2):
            x, y = r.uniform(x0 + 6, x1 - 6), r.uniform(y0 + 6, y1 - 6)
            if S.cls(x, y) in ("bare", "yard"):
                out.append(("furniture/container" if i else "furniture/container_green", x, y, ground(x, y) + .06, r.uniform(0, 180), 1.0))
    # ---- hydrant and postbox on the boulevard pavement
    for rd in D.in_cell("roads", cell):
        if rd["kind"] != "primary" or rd.get("bridge"):
            continue
        x, y, nx, ny, hd = _frame(rd["pts"], 0)
        L = LineString([p[:2] for p in rd["pts"]])
        px, py, nx, ny, _ = _frame(rd["pts"], L.length * .4)
        for side in (1, -1):
            xx, yy = px + nx * side * 7, py + ny * side * 7
            if S.cls(xx, yy) in _PAVE:
                put("furniture/hydrant", xx + 1.5, yy, 0)
                put("furniture/postbox", xx - 2.0, yy, 0)
                break
    return out