"""c25_12, Lozenets - north: the Vlajkovska side of bul. Evlogi i Hristo Georgievi.

What the shared modules leave empty here, and what this file adds:
  - worn footpaths out of the entrances of the low villa houses (Николай Павлович,
    Женева, Проф. Никола Михайлов, Момин кладенец), stepped clear of the walls;
  - iron benches + a bin along the water embankment, benches under trees in the yards;
  - the private car park at Крум Попов 26: entrance booth, barrier arm, wheel stops.
The two "marble" memorial points at (3356.9, 975.3) and (3347.8, 971.2) are wall
plaques inside buildings, so nothing is placed around them on the ground.
Nothing stands in a traffic lane or inside a building; heights come from ground(x, y).
"""
import math
import shapely
import numpy as np
from shapely.geometry import Point, Polygon, LineString
from shapely.ops import nearest_points
from ks import D, ground, rng, surfaces
from ks import roads as R

CELL = "c25_12"
X0, Y0, X1, Y1 = 3200, 800, 3400, 1000          # the cell box; nothing leaves it

_BLOCK = ("building", "cut", "carriageway", "tram_bed", "water")
_DZ = {"pavement": .13, "path_paved": .13, "cycleway": .13, "steps": .13,
       "path_unpaved": .02, "grass": .06, "wood": .06, "playground": .06,
       "pitch": .06, "flowerbed": .06, "parking": .00, "yard": .06}
_PAVE = ("pavement", "path_paved", "cycleway")


class Site:
    """surface lookup for this cell (copy of the furniture helpers, standalone)"""

    def __init__(self, cell):
        self.sf = surfaces(cell)
        self.buildings = [(b, Polygon(b.ring)) for b in D.in_cell("buildings", cell)]

    def cls(self, x, y):
        pt = Point(x, y)
        for k in _BLOCK:
            g = self.sf.get(k)
            if g is not None and shapely.covers(g, pt): return k
        for k, g in self.sf.items():
            if k not in _BLOCK and g is not None and shapely.covers(g, pt): return k
        return None

    def z(self, x, y, c=None):
        c = c or self.cls(x, y)
        return float(ground(x, y)) + _DZ.get(c, .06)

    def free(self, x, y, want=("yard", "grass", "wood")):
        """inside the cell, on one of `want`, not in a traffic lane"""
        if not (X0 + 2 < x < X1 - 2 and Y0 + 2 < y < Y1 - 2): return False
        if self.cls(x, y) not in want: return False
        return not R.in_lane(x, y, .3)

    def off_buildings(self, x, y, gap=2.0):
        for b, poly in self.buildings:
            if poly.buffer(gap).contains(Point(x, y)): return False
        return True


def _walk_out(S, x, y, dx, dy, length, step=1.0, gap=.8):
    """a short worn path: points from (x, y) along (dx, dy), kept while free ground;
    returns the kept polyline or None"""
    pts, run = [], []
    n = max(2, int(length / step))
    for i in range(n + 1):
        px, py = x + dx * length * i / n, y + dy * length * i / n
        if S.free(px, py) and S.off_buildings(px, py, gap):
            run.append((px, py))
        else:
            if len(run) >= 3: pts.extend(run)
            run = []
    if len(run) >= 3: pts.extend(run)
    return LineString(pts) if len(pts) >= 3 else None


def build(cell, m, lod):
    if lod > 0: return
    S = Site(cell)

    # ---- worn paths out of the entrances of the villa houses ------------------------------
    # entrance of a house -> straight out along the wall normal; people wear it in.
    # The start is stepped out until clear of every wall, so the ribbon never touches one.
    n_paths = 0
    for b, poly in sorted(S.buildings, key=lambda t: t[0].id):
        if n_paths >= 8: break
        if (b.levels or 9) > 4: continue                     # only the low villa district
        for e in (b.entrances or []):
            if n_paths >= 8: break
            r = rng(b.id, "path", str(e.get("edge", 0)))
            if r.random() > .6: continue
            k = e.get("edge", 0)
            ring = b.ring
            p, q = np.array(ring[k]), np.array(ring[(k + 1) % len(ring)])
            L = float(np.hypot(*(q - p))) or 1
            at = min(max(e.get("at", L / 2), .5), L - .5)
            d = (q - p) / L
            nrm = np.array([d[1], -d[0]])                    # outline ccw -> outward
            base = p + d * at
            start = None
            for t in np.arange(1.6, 7.0, .4):                # step out clear of the walls
                x, y = base + nrm * t
                if S.off_buildings(x, y, .8): start = (x, y); break
            if start is None: continue
            line = _walk_out(S, start[0], start[1], nrm[0], nrm[1], r.uniform(6, 14))
            if line is None or line.length < 3: continue
            m.ribbon("gravel", [(x, y) for x, y in line.coords], 1.5,
                     lambda xs, ys: ground(xs, ys) + .09, color="#b7a98c")
            n_paths += 1

    # ---- private car park at Крум Попов: booth, barrier, wheel stops ---------------------
    # the service road enters the yard at (3372, 871) -> (3367, 880); the booth stands
    # just inside the yard, left of the entrance, the arm crosses the drive.
    park = S.sf.get("parking")
    if park is not None and not park.is_empty:
        bx, by = 3363.8, 872.6                              # inside the parking, clear of the drive
        if park.contains(Point(bx, by)) and S.off_buildings(bx, by, 1.0):
            zb = float(ground(bx, by))
            m.box("plaster", (bx, by, zb + 1.2), (1.4, 1.4, 2.4), color="#c9c2b2")     # booth
            m.box("glass", (bx, by + .71, zb + 1.7), (1.0, .02, .8), color="#5f6f7c")  # window towards the drive
            m.box("flat", (bx, by, zb + 2.47), (1.7, 1.7, .14), color="#8f8a7c")       # cap
            m.box("metal_dark", (bx + 1.2, by + .5, zb + .47), (.25, .25, .95))        # barrier motor, clear of the drive
            m.tube("metal", [(bx + 1.2, by + .5, zb + .9), (bx + 1.2, by + .5, zb + 4.5)], .05, 6, "#b8452e")  # arm up (open)
        # wheel stops along the slanted south edge of the yard
        stops = [(3349.0, 868.5, 17), (3353.0, 870.0, 17), (3357.0, 871.3, 17)]
        for (sx, sy, ang) in stops:
            if park.contains(Point(sx, sy)):
                m.box("kerb", (sx, sy, float(ground(sx, sy)) + .07), (1.6, .22, .14), rot=ang, color="#a9a294")


def place(cell):
    S = Site(cell)
    water = S.sf.get("water")

    # ---- benches + bins along the water embankment ---------------------------------------
    if water is not None and not water.is_empty:
        ring = LineString(water.exterior.coords)
        cen = water.centroid
        s, tot = 0.0, ring.length
        while s < tot:
            p = ring.interpolate(s)
            out = np.array([p.x - cen.x, p.y - cen.y]); out /= np.linalg.norm(out) or 1
            for gap in (2.6, 4.2):                          # first the paved walk, then the grass
                bx, by = p.x + out[0] * gap, p.y + out[1] * gap
                c = S.cls(bx, by)
                if c in _PAVE or c in ("grass", "yard"):
                    if R.in_lane(bx, by, .4): break
                    if not S.off_buildings(bx, by, 1.2): break
                    q = nearest_points(Point(bx, by), water)[1]
                    rot = math.degrees(math.atan2(q.y - by, q.x - bx))
                    yield "furniture/bench_iron", bx, by, S.z(bx, by, c) + .0, rot, 1.0
                    r = rng(bx, by, "wbfurn")
                    if r.random() < .5:
                        yield "furniture/bin_steel", bx + out[1] * 1.4, by - out[0] * 1.4, S.z(bx, by, c), rot, 1.0
                    break
            s += 26 + rng(s, 3, "wbs").uniform(-4, 6)

    # ---- benches under the yard trees of the villa district ------------------------------
    for p in D.points.get("tree", []):
        if p.get("cell") != CELL: continue
        x, y = p["x"], p["y"]
        if not S.free(x, y): continue
        if not S.off_buildings(x, y, 3.0): continue
        r = rng(x, y, "ydbench")
        if r.random() > .3: continue
        # stand 2 m from the trunk, on the side away from the nearest building
        bd, bp = 1e18, None
        for b, poly in S.buildings:
            d = poly.exterior.distance(Point(x, y))
            if d < bd: bd, bp = d, poly.exterior.interpolate(poly.exterior.project(Point(x, y)))
        dx, dy = (x - bp.x, y - bp.y)
        n = math.hypot(dx, dy) or 1
        bx, by = x + dx / n * 2.0, y + dy / n * 2.0
        if not S.free(bx, by) or not S.off_buildings(bx, by, 1.0): continue
        rot = math.degrees(math.atan2(-dy, -dx))            # back to the trunk, facing out
        yield "furniture/bench_iron", bx, by, S.z(bx, by), rot, 1.0