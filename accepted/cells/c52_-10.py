"""c52_-10: the Sky Fort tower, the storage halls and the little lake to the
south-east. Mostly bare and industrial ground, so the cell file gives the lake
its gravel walking loop (computed from the water outline, never crossing it), a
worn spur from the loop north to the kiosk hut, lakeside benches and bins that
face the water, two park lamps, a drinks cabinet at the vending point and a
dirty apron by the big hall. Heights always from ground() - the site slopes."""
import math
import shapely
from shapely.ops import nearest_points
from shapely.geometry import Point
from ks import D, ground, rng, surfaces, roads

LOOP_W = 1.8                 # gravel loop width
LOOP_OFF = 3.2               # loop centreline distance from the water edge
SPUR_W = 1.5
GRAVEL_T = "#d8d2c4"
SOIL_T = "#cfc6b2"
_DZ = {"pavement": .13, "path_paved": .13, "cycleway": .13, "steps": .13,
       "path_unpaved": .02, "grass": .06, "yard": .06, "wood": .06,
       "flowerbed": .06, "parking": .0, "carriageway": .0, "tram_bed": .0,
       "industrial": .0, "bare": .0, "water": -.6}
_STAND = ("pavement", "path_paved", "grass", "yard", "wood", "bare", "flowerbed")


class _Site:
    def __init__(self, cell):
        self.cell = cell
        self.sf = surfaces(cell)
        self._roads = [(shapely.LineString(r["pts"]), r) for r in D.in_cell("roads", cell)
                       if r.get("kind") in ("service", "unclassified", "residential", "footway", "path", "pedestrian") and len(r["pts"]) > 1]

    def cls(self, x, y):
        pt = Point(x, y)
        for k, g in self.sf.items():
            if g is not None and shapely.covers(g, pt): return k
        return None

    def z(self, x, y):
        return float(ground(x, y)) + _DZ.get(self.cls(x, y), 0.0)

    def road_near(self, x, y):
        best, bd, bang = None, 1e18, 0.0
        for g, r in self._roads:
            q = nearest_points(Point(x, y), g)[1]
            d = (q.x - x) ** 2 + (q.y - y) ** 2
            if d < bd:
                bd, best = d, (q.x, q.y)
                loc = shapely.line_locate_point(g, q)
                r2 = shapely.line_interpolate_point(g, min(loc + 2, g.length))
                bang = math.degrees(math.atan2(r2.y - q.y, r2.x - q.x))
        return best, bang

    def lake_ring(self, off):
        """closed polyline `off` metres outside the water outline"""
        w = self.sf.get("water")
        if w is None: return None
        return list(w.buffer(off).exterior.coords)


def _subpaths(pts, step=.7):
    dense = []
    for a, b in zip(pts, pts[1:]):
        n = max(1, int(math.dist(a, b) / step))
        for i in range(n):
            t = i / n
            dense.append((a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t))
    dense.append(tuple(pts[-1]))
    out, cur = [], []
    for p in dense:
        if roads.in_lane(p[0], p[1], .0):
            if len(cur) > 1: out.append(cur)
            cur = []
        else:
            cur.append(p)
    if len(cur) > 1: out.append(cur)
    return out


# ------------------------------------------------------------------ geometry
def build(cell, m, lod):
    if cell != "c52_-10": return
    S = _Site(cell)

    # gravel loop around the lake
    ring = S.lake_ring(LOOP_OFF)
    if ring:
        for seg in _subpaths(ring):
            m.ribbon("gravel", seg, LOOP_W, lambda xs, ys: ground(xs, ys) + .10, color=GRAVEL_T)
        # worn spur from the loop's north end to the kiosk hut
        north = max(ring[:-1], key=lambda p: p[1])
        spur = [north, (8758.5, -3512.0), (8757.5, -3497.0), (8756.5, -3491.5)]
        for seg in _subpaths(spur):
            m.ribbon("soil", seg, SPUR_W, lambda xs, ys: ground(xs, ys) + .10, color=SOIL_T)

    # dirty apron east of the big storage hall, and a patch under the vending machine
    for x0, y0, x1, y1 in ((8681.5, -3536.0, 8694.0, -3516.5),):
        ring2 = [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]
        m.drape("soil", shapely.Polygon(ring2), dz=.08, step=2.0, color=SOIL_T)
    cx, cy, rad = 8612.6, -3406.3, 2.2
    patch = [(cx + rad * math.cos(a), cy + rad * math.sin(a)) for a in [i * math.pi / 6 for i in range(12)]]
    m.drape("soil", shapely.Polygon(patch), dz=.08, step=1.0, color=SOIL_T)


# ------------------------------------------------------------------ props
def place(cell):
    if cell != "c52_-10": return iter(())
    S = _Site(cell)
    r = rng(cell, "props")
    out = []

    def add(name, x, y, rot=0.0, k=1.0, want=_STAND):
        if roads.in_lane(x, y, .25):
            q = roads.push_out(x, y, .5)
            if q is None or math.dist(q, (x, y)) > 4: return
            x, y = q
        if S.cls(x, y) not in want: return
        out.append((name, x, y, S.z(x, y), rot, k))

    # lakeside: benches on the loop facing the water, bins beside them
    w = S.sf.get("water")
    ring = S.lake_ring(4.6)
    if w is not None and ring:
        c = w.centroid
        for deg in (150.0, 205.0, 320.0):
            a = math.radians(deg)
            tgt = Point(c.x + 80 * math.cos(a), c.y + 80 * math.sin(a))
            q = shapely.LineString(ring).interpolate(shapely.LineString(ring).project(tgt))
            rot = math.degrees(math.atan2(c.y - q.y, c.x - q.x))
            add("furniture/bench", q.x, q.y, rot)
            t = math.radians(deg + 90)
            add("furniture/bin_steel", q.x + 1.7 * math.cos(t), q.y + 1.7 * math.sin(t))
        # two park lamps on the loop
        for deg in (75.0, 250.0):
            a = math.radians(deg)
            tgt = Point(c.x + 80 * math.cos(a), c.y + 80 * math.sin(a))
            q = shapely.LineString(ring).interpolate(shapely.LineString(ring).project(tgt))
            add("lights/lamp_park", q.x, q.y)

    # drinks cabinet at the vending point: the point lies on the wall of the big
    # warehouse of the next cell, so stand it at the wall base facing outwards
    vx, vy, rot = 8612.57, -3406.27, 0.0
    bx = next((b for b in D.buildings if b.poly().covers(Point(vx, vy))), None)
    if bx is not None:
        poly = bx.poly()
        q = nearest_points(Point(vx, vy), poly.exterior)[1]
        ux, uy = q.x - vx, q.y - vy
        L = math.hypot(ux, uy) or 1.0
        ux, uy = ux / L, uy / L
        for t in (.7, 1.0, 1.4, 1.8, 2.4):
            xx, yy = q.x + ux * t, q.y + uy * t
            if not poly.covers(Point(xx, yy)):
                vx, vy = xx, yy
                break
        rot = math.degrees(math.atan2(uy, ux))
    add("furniture/cabinet_s", vx, vy, rot, want=("bare", "industrial", "pavement", "grass", "yard", "parking"))

    # bollards guarding the kiosk hut's door side
    for x in (8755.2, 8758.2, 8761.2):
        add("furniture/bollard", x, -3488.6)

    # shrubs at the lake corners and by the hall
    for x, y in ((8751.5, -3559.0), (8786.5, -3555.0), (8754.0, -3531.0), (8786.0, -3533.0), (8684.0, -3540.0), (8697.0, -3512.0)):
        add("trees/shrub_b", x, y, r.uniform(0, 360), r.uniform(.85, 1.2))

    return iter(out)