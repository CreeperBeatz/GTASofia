"""c52_-9: the garage cooperative and street-food row beside the big parking lot.
The cell file adds what the map points ask for but no module builds:
the row of 10 flagpoles on the grass strip, 4 street lamps on points the lights
module ignores, a ticket-vending cabinet, benches and bins by the shops and the
food kiosk, worn dirt footpaths across the grass, entrance bollards and shrubs.
Nothing here invents a landmark; the flagpoles stay bare (no flags, no logos)."""
import math
import shapely
from shapely.ops import nearest_points
from shapely.geometry import Point
from ks import D, ground, rng, surfaces, roads

# ------------------------------------------------------------------ constants
POLE_H = 11.0                 # flagpole height, m
POLE_R = .055
BASE_R, BASE_H = .30, .16     # concrete foot
FIN_R = .085                  # finial ball
STEEL = "#c6c9cd"             # galvanised steel
CONC = "#a9a59d"
PATH_W = 1.4                  # worn path width
GRAVEL_T = "#ded6c6"          # dusty compacted gravel: the worn look of these lots
SOIL_T = "#cfc6b2"            # very light tint over the soil texture: worn, dry

_DZ = {"pavement": .13, "path_paved": .13, "cycleway": .13, "steps": .13,
       "path_unpaved": .02, "grass": .06, "yard": .06, "wood": .06,
       "flowerbed": .06, "parking": .0, "carriageway": .0, "tram_bed": .0,
       "industrial": .0, "bare": .0, "water": -.6}
_STAND = ("pavement", "path_paved", "grass", "yard", "wood", "bare", "flowerbed")


class _Site:
    """surface lookup, standing height and nearest road for one cell"""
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
        """nearest point of a mapped line and its direction (deg, math frame)"""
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


def _subpaths(pts, step=.7):
    """A polyline split into pieces that never stand in a traffic lane."""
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


def _worn(m, pts, w=PATH_W, lift=.10, mat="gravel", tint=GRAVEL_T):
    """A worn footpath: dusty gravel ribbon just above the grass."""
    for seg in _subpaths(pts):
        m.ribbon(mat, seg, w, lambda xs, ys: ground(xs, ys) + lift, color=tint)


def _flagpole(m, x, y, z, lod):
    if lod >= 1:
        m.box("metal", (x, y, z + POLE_H / 2), (POLE_R * 2.4, POLE_R * 2.4, POLE_H), color=STEEL)
        m.box("concrete", (x, y, z + BASE_H / 2 - .05), (BASE_R * 2, BASE_R * 2, BASE_H + .1), color=CONC)
        return
    m.tube("metal", [(x, y, z - .3), (x, y, z + POLE_H)], POLE_R, sides=8, color=STEEL)
    m.revolve("concrete", [(BASE_R, 0), (BASE_R, BASE_H), (0, BASE_H)], (x, y, z - .04), sides=10, color=CONC)
    m.revolve("metal", [(0, 0), (FIN_R, .05), (FIN_R * .7, .13), (0, .17)], (x, y, z + POLE_H - .03), sides=8, color=STEEL)


# ------------------------------------------------------------------ geometry
def build(cell, m, lod):
    if cell != "c52_-9": return
    r = rng(cell, "cell")

    # the flagpole row: 10 bare steel poles on the grass strip between the roads
    for p in D.points.get("flagpole", ()):
        if p["cell"] != cell: continue
        _flagpole(m, p["x"], p["y"], float(ground(p["x"], p["y"])), lod)

    # worn footpaths where people actually walk:
    # parallel to the flagpole row (with a little wander), kiosk -> parking, yard by the shops
    poles = [(p["x"], p["y"]) for p in D.points.get("flagpole", ()) if p["cell"] == cell]
    if len(poles) > 1:
        (x0, y0), (x1, y1) = poles[0], poles[-1]
        L = math.hypot(x1 - x0, y1 - y0) or 1.0
        nx, ny = (y1 - y0) / L, -(x1 - x0) / L          # normal, to the south-west
        row = []
        for i in range(5):                                # 5 points with a little wander
            t = i / 4
            off = 3.0 + r.uniform(-.45, .45)
            row.append((x0 + (x1 - x0) * t + off * nx, y0 + (y1 - y0) * t + off * ny))
        _worn(m, row)
        xm, ym = (x0 + x1) / 2, (y0 + y1) / 2                      # stub crossing the row mid-way
        _worn(m, [(xm + 4.5 * nx, ym + 4.5 * ny), (xm - 3.0 * nx, ym - 3.0 * ny)], w=1.3)
    _worn(m, [(8720.5, -3301.0), (8709.0, -3294.5), (8699.0, -3289.0)])          # food kiosk -> lot
    _worn(m, [(8725.0, -3308.0), (8724.0, -3314.0), (8722.0, -3319.0)], w=1.3)   # kiosk -> south bays
    _worn(m, [(8617.0, -3243.0), (8623.0, -3237.0), (8630.0, -3231.0), (8636.0, -3226.0)], w=1.3)   # shop yard
    _worn(m, [(8626.9, -3260.6), (8626.9, -3256.0)], w=1.2)                      # vending -> north

    # dry soil patch under the vending machine and by the recycling bells
    for cx, cy, rad in ((8626.9, -3262.6, 2.2), (8643.0, -3351.2, 2.6)):
        ring = [(cx + rad * math.cos(a), cy + rad * math.sin(a)) for a in [i * math.pi / 6 for i in range(12)]]
        m.drape("soil", shapely.Polygon(ring), dz=.08, step=1.0, color=SOIL_T)


# ------------------------------------------------------------------ props
def place(cell):
    if cell != "c52_-9": return iter(())
    S = _Site(cell)
    r = rng(cell, "props")
    out = []
    POLE = [(p["x"], p["y"]) for p in D.points.get("light_pole", ()) if p["cell"] == cell]

    def add(name, x, y, rot=0.0, k=1.0, want=_STAND):
        """a free standing spot: right surface, out of the lane"""
        if roads.in_lane(x, y, .25):
            q = roads.push_out(x, y, .5)
            if q is None or math.dist(q, (x, y)) > 4: return
            x, y = q
        if S.cls(x, y) not in want: return
        out.append((name, x, y, S.z(x, y), rot, k))

    # street lamps on the 4 points the lights module does not read; the other
    # 3 street_lamp points sit right on a tall light pole and are skipped
    for p in D.points.get("street_lamp", ()):
        if p["cell"] != cell: continue
        x, y = p["x"], p["y"]
        if any(math.hypot(x - a, y - b) < 8 for a, b in POLE): continue
        near, bang = S.road_near(x, y)
        rot = math.degrees(math.atan2(near[1] - y, near[0] - x)) + 180.0 if near else 0.0
        add("lights/lamp_steel", x, y, rot, want=("parking", "pavement", "path_paved", "grass", "yard"))

    # ticket machine at the vending point, facing the parking rows to the west
    add("furniture/cabinet_s", 8626.93, -3262.56, 180.0, want=("parking", "pavement", "grass", "yard", "bare"))

    # benches and bins on the footway by the middle of the flagpole row,
    # and one by the food kiosk end of the same footway
    add("furniture/bench", 8700.7, -3244.4, 235.0, want=("pavement", "path_paved"))
    add("furniture/bin_steel", 8702.2, -3243.2, want=("pavement", "path_paved"))
    add("furniture/bench", 8715.7, -3294.8, 327.0, want=("pavement", "path_paved"))
    add("furniture/bin_steel", 8717.0, -3293.9, want=("pavement", "path_paved"))

    # entrance bollards flanking the two parking entrances
    for ex, ey in ((8736.34, -3267.91), (8781.23, -3233.09)):
        near, bang = S.road_near(ex, ey)
        perp = math.radians(bang + 90)
        for s in (-1.5, 1.5):
            add("furniture/bollard", ex + s * math.cos(perp), ey + s * math.sin(perp))

    # shrubs dotted along the grass strip and the shop corner
    for x, y in ((8676.5, -3226.0), (8689.0, -3221.5), (8701.0, -3229.0), (8671.0, -3243.5), (8716.5, -3252.0), (8620.5, -3219.0)):
        add("trees/shrub_b", x, y, r.uniform(0, 360), r.uniform(.85, 1.15), want=("grass", "yard", "bare"))

    return iter(out)