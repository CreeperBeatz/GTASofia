"""c34_20 — the warehouse and yard side along the Перловска canal: big halls on
Йоаким Осоговски / Рудозем, garages, the houses of бул. Владимир Вазов and the
canal path at the west edge. Details: gravel loading aprons in front of the
halls, oil-stained soil patches, benches and bins on the canal path, vans and
cars standing in the yards."""
import math
import shapely
from shapely.geometry import Point, LineString
from shapely.ops import linemerge
from ks import D, ground, rng, roads, surfaces

_PAVE = ("pavement", "path_paved", "cycleway")
_SOFT = ("grass", "yard", "path_unpaved", "wood", "bare", "parking", "industrial")
_HALL = ("w166920116", "w416478437", "w166927076", "w166920563", "w166920839", "w416478438", "w166923081", "w166923733")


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


def build(cell, m, lod):
    S = _S(cell)
    step = 8 if lod >= 1 else 4
    r = rng(cell, "c34", "yard")
    # keep the aprons off the asphalt and the buildings
    cut = [S.sf.get(k) for k in ("carriageway", "tram_bed", "water", "building")
           if S.sf.get(k) is not None and not S.sf.get(k).is_empty]

    def offroad(g):
        for c in cut:
            g = g.difference(c)
        return g
    # gravel loading aprons wrapping the big halls and warehouses
    for bid in _HALL:
        b = D.by_id.get(bid)
        if b is None or b["cell"] != cell:
            continue
        poly = b.poly()
        pad = poly.buffer(8, join_style=2).difference(poly).intersection(shapely.box(*D.cells[cell]["bounds"]))
        if pad.is_empty or pad.area < 30:
            continue
        m.drape("gravel", offroad(pad), .12, step)
    # oil-stained soil patches where the trucks stand
    for _ in range(6):
        x = r.uniform(5005, 5195)
        y = r.uniform(2405, 2595)
        c = S.cls(x, y)
        if c not in ("yard", "industrial", "bare"):
            continue
        w, h = r.uniform(3, 8), r.uniform(2.5, 5)
        m.drape("soil", shapely.box(x - w / 2, y - h / 2, x + w / 2, y + h / 2), .13, step)


def place(cell):
    S = _S(cell)
    r = rng(cell, "c34", "place")
    out = []

    def put(n, x, y, rot, sc=1.0):
        if S.ok(x, y):
            out.append((n, x, y, S.z(x, y), rot, sc))

    # ---- canal path: benches and bins looking at the water
    water = S.sf.get("water")
    if water is not None and not water.is_empty:
        rings = [LineString(g.exterior.coords) for g in
                 (water.geoms if water.geom_type == "MultiPolygon" else [water])
                 if g.geom_type == "Polygon" and g.exterior.length > 40]
        for L in rings[:2]:
            for d in range(12, int(L.length) - 12, 38):
                p = L.interpolate(d)
                t = L.interpolate(min(d + 2, L.length))
                dx, dy = t.x - p.x, t.y - p.y
                n = math.hypot(dx, dy) or 1.0
                for sgn in (1, -1):
                    nx, ny = -dy / n * sgn, dx / n * sgn
                    xx, yy = p.x + nx * 3.0, p.y + ny * 3.0
                    b = S.bx.bounds
                    if not (b[0] + 2 < xx < b[2] - 2 and b[1] + 2 < yy < b[3] - 2):
                        continue                      # other bank belongs to the next cell
                    if S.cls(xx, yy) in _PAVE + _SOFT:
                        rot = math.degrees(math.atan2(p.y - yy, p.x - xx))
                        out.append(("furniture/bench", xx, yy, S.z(xx, yy), rot, 1.0))
                        put("furniture/bin_steel", xx - nx * 1.2, yy - ny * 1.2, rot)
                        break
    # ---- kerb furniture along the two main streets
    for rd in D.in_cell("roads", cell):
        if rd["kind"] not in ("residential", "tertiary", "secondary") or rd.get("bridge"):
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
                        if rr.random() < .06:
                            put("furniture/bin_steel", xx, yy, hd + 90)
                        break
    # ---- yards: vans and cars standing by the halls, containers at the docks
    for bid in _HALL:
        b = D.by_id.get(bid)
        if b is None or b["cell"] != cell:
            continue
        poly = b.poly()
        x0, y0, x1, y1 = poly.bounds
        for _ in range(4):
            x, y = r.uniform(x0 - 8, x1 + 8), r.uniform(y0 - 8, y1 + 8)
            c = S.cls(x, y)
            if c not in ("yard", "industrial", "parking", "bare", "gravel"):
                continue
            if shapely.distance(Point(x, y), poly) > 9 or shapely.contains(S.hs, Point(x, y)):
                continue
            van = r.random() < .45
            out.append(("vehicles/" + ("ducato" if van else r.choice(["punto", "logan", "hatch", "wagon", "compact"])),
                        x, y, ground(x, y) + .02, r.uniform(0, 360), 1.0))
        x, y = r.uniform(x0 - 5, x1 + 5), r.uniform(y0 - 5, y1 + 5)
        if S.cls(x, y) in ("yard", "industrial"):
            out.append(("furniture/container" if r.random() < .5 else "furniture/container_green", x, y, ground(x, y) + .06, r.uniform(0, 180), 1.0))
    return out