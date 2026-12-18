"""c56_-6: the SPD (transport depot) hall, its forecourt, the bus stop by
бл. 255 and the worn paths over the grass to the east.

build(): wheel stops in the depot forecourt. place(): a few work vehicles and
street cabinets on the yard, one bench by the bus shelter. Everything is
filtered at run time against buildings, lanes and the cell box."""
import math
import shapely
from shapely.geometry import Point, Polygon
from ks import Mesh, D, ground, rng, surfaces
from ks import roads as R

CELL = "c56_-6"
_DZ = {"pavement": 0.13, "path_paved": 0.13, "cycleway": 0.13, "steps": 0.13,
       "path_unpaved": 0.02, "grass": 0.06, "wood": 0.06, "playground": 0.06,
       "pitch": 0.06, "flowerbed": 0.06, "yard": 0.06, "industrial": 0.02, "parking": 0.0}


class _Ctx:
    def __init__(self, cell):
        self.cell = cell
        self.bx = D.cells[cell]["bounds"]
        self.sf = surfaces(cell)
        self.hs = shapely.union_all([Polygon(b["ring"]).buffer(-0.25)
                                     for b in D.buildings if shapely.box(*self.bx).buffer(40).intersects(Polygon(b["ring"]))])
        shapely.prepare(self.hs)
        near = shapely.box(*self.bx).buffer(30)
        self.lane = shapely.union_all([R.line(r).buffer(r["width"] / 2 - .1, cap_style=2)
                                       for r in R.drivable() if not r["tunnel"] and not r["bridge"]
                                       and R.line(r).intersects(near)] or [Point(1e9, 1e9)])
        shapely.prepare(self.lane)

    def cls(self, x, y):
        p = Point(x, y)
        for k in ("building", "cut", "carriageway", "tram_bed", "water"):
            g = self.sf.get(k)
            if g is not None and g.covers(p): return k
        for k, g in self.sf.items():
            if k not in ("building", "cut", "carriageway", "tram_bed", "water") and g is not None and g.covers(p): return k
        return None

    def free(self, x, y, m=0.3, wants=("path_paved", "pavement", "yard", "grass", "industrial"), rad=None):
        bx = self.bx
        if not (bx[0] + 2.2 < x < bx[2] - 2.2 and bx[1] + 2.2 < y < bx[3] - 2.2): return False
        c = self.cls(x, y)
        if c not in wants: return False
        p = Point(x, y)
        if self.hs.intersects(p.buffer(rad if rad else m)): return False
        if rad:
            for a in range(0, 360, 45):
                q = Point(x + rad * math.cos(math.radians(a)), y + rad * math.sin(math.radians(a)))
                if self.cls(q.x, q.y) not in wants: return False
        if self.lane.contains(p) or R.in_lane(x, y, max(m, rad or 0)): return False
        return True

    def z(self, x, y):
        return float(ground(x, y)) + _DZ.get(self.cls(x, y) or "", 0.02)


def build(cell, m, lod):
    if cell != CELL: return
    K = _Ctx(cell)
    r = rng(cell, "depot")
    if lod == 0:
        # wheel stops along the depot's south wall, where the staff park
        n = 0
        for x in range(9452, 9500, 6):
            y = -2707.5
            if not K.free(x, y, .3, ("yard", "industrial", "parking", "path_paved"), rad=.8): continue
            m.box("concrete", (x, y, K.z(x, y) + .07), (1.6, .22, .14), 0, "#b3ac9c")
            n += 1
            if n >= 6: break
    m.cover()


def place(cell):
    if cell != CELL: return
    K = _Ctx(cell)
    r = rng(cell, "place")
    out = []

    def put(name, x, y, rot, sc=1.0, wants=("path_paved", "pavement", "yard", "grass", "industrial")):
        if not K.free(x, y, .35, wants, rad=1.4): return
        out.append((name, round(x, 2), round(y, 2), round(K.z(x, y), 2), round(rot, 1), sc))

    # work vehicles parked in the forecourt between hall and fence
    n = 0
    for x, y, rot in ((9458.0, -2741.0, 90), (9464.0, -2741.5, 90), (9470.5, -2741.0, 92), (9477.0, -2740.5, 88)):
        if not K.free(x, y, .4, rad=2.2): continue
        out.append(("vehicles/" + ("ducato", "wagon", "hatch", "ducato")[n % 4],
                    round(x, 2), round(y, 2), round(K.z(x, y), 2), round(rot + r.uniform(-2, 2), 1), 1.0))
        n += 1
        if n >= 4: break
    # street cabinets along the hall wall
    put("furniture/cabinet", 9451.0, -2706.0, 180)
    put("furniture/cabinet", 9455.5, -2705.5, 180)
    for it in out: yield it