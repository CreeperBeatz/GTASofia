"""c29_13 - the park south-east of the stadium: the pond, the children's playground
with the Слончето and Костенурката sculptures, the writers' memorials in the trees
and the little kiosk at (4186, 1174.6).

What the shared modules leave empty here, and what this file adds:
  - flower beds (soil + shrubs) edging the playground and flanking the kiosk door,
    so the playground stops ending in a bare grass margin;
  - worn gravel discs and small concrete pads under the mapped memorials, busts and
    sculptures scattered through the wood - the statues currently stand on nothing;
  - dry-grass mottling in the open lawn between pond and playground.
The playground equipment, benches, bins and the sculptures themselves are placed by
the shared furniture module from the same points; this file only dresses the ground.
Nothing stands in a traffic lane or inside a building.
"""
import math
import shapely
import numpy as np
from shapely.geometry import Point, box as shbox
from ks import D, ground, rng, surfaces, cell_box
from ks import roads as R

CELL = "c29_13"
X0, Y0, X1, Y1 = 4000, 1000, 4200, 1200

_BLOCK = ("building", "cut", "carriageway", "tram_bed", "water")
_DZ = {"pavement": .13, "path_paved": .13, "cycleway": .13, "steps": .13,
       "path_unpaved": .02, "grass": .06, "wood": .06, "playground": .06,
       "pitch": .06, "flowerbed": .06, "parking": .00, "yard": .06}


class Site:
    def __init__(self, cell):
        self.sf = surfaces(cell)
        self.buildings = [(b, shapely.Polygon(b.ring)) for b in D.in_cell("buildings", cell)]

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

    def free(self, x, y, want=("grass", "yard", "wood")):
        if not (X0 + 3 < x < X1 - 3 and Y0 + 3 < y < Y1 - 3): return False
        if self.cls(x, y) not in want: return False
        return not R.in_lane(x, y, .4)

    def off_buildings(self, x, y, gap=2.0):
        for b, poly in self.buildings:
            if poly.buffer(gap).contains(Point(x, y)): return False
        return True


def _blob(cx, cy, rx, ry, ang, r, wob=.25, n=14):
    pts = []
    for i in range(n):
        a = 2 * math.pi * i / n
        f = 1 + r.uniform(-wob, wob)
        u, v = math.cos(a) * rx * f, math.sin(a) * ry * f
        ca, sa = math.cos(ang), math.sin(ang)
        pts.append((cx + u * ca - v * sa, cy + u * sa + v * ca))
    return shapely.Polygon(pts)


def build(cell, m, lod):
    if lod > 0: return
    S = Site(cell)

    # ---- flower beds edging the playground ---------------------------------------------
    play = S.sf.get("playground")
    if play is not None and not play.is_empty:
        g = shapely.union_all([p.intersection(shbox(X0, Y0, X1, Y1)) for p in getattr(play, "geoms", [play])
                               if not p.intersection(shbox(X0, Y0, X1, Y1)).is_empty])
        r = rng(CELL, "beds")
        ring = shapely.LineString(max(g.geoms, key=lambda q: q.area).exterior.coords)
        nbed = 0
        for s in np.arange(0, ring.length, 9.0):
            if nbed >= 7: break
            if r.random() < .45: continue
            p = ring.interpolate(s)
            out = np.array([p.x - g.centroid.x, p.y - g.centroid.y])
            out /= (np.linalg.norm(out) or 1)
            bx, by = p.x + out[0] * 1.6, p.y + out[1] * 1.6
            if S.cls(bx, by) not in ("grass", "yard"): continue
            if not S.off_buildings(bx, by, 1.0): continue
            bed = _blob(bx, by, r.uniform(1.8, 3.0), r.uniform(1.1, 1.8),
                        math.atan2(out[1], out[0]) + math.pi / 2, r, wob=.18)
            bed = bed.difference(g).intersection(shbox(X0 + 1, Y0 + 1, X1 - 1, Y1 - 1))
            if bed.is_empty or bed.area < 2: continue
            m.drape("soil", bed, .10, 2, "#7d6a52")
            # a kerb ring around the bed keeps the soil off the path
            m.drape("kerb", bed.buffer(.22).difference(bed), .115, 2, "#b1aa9a")
            nbed += 1

    # ---- the kiosk apron and its two flower boxes ---------------------------------------
    k = shbox(4179.5, 1168.5, 4192.5, 1181.5)
    if S.cls(4186, 1166.5) in ("grass", "path_paved", "pavement", None):
        m.drape("paving", shbox(4181.0, 1165.5, 4191.0, 1169.2), .15, 2, "#c6bfaf")
        for bx in (4182.2, 4189.8):
            m.box("concrete", (bx, 1167.3, float(ground(bx, 1167.3)) + .28), (1.6, .9, .4), color="#a89f8d")
            m.drape("soil", shbox(bx - .7, 1166.95, bx + .7, 1167.65), .5, 2, "#7d6a52")

    # ---- concrete pads under the memorials, busts and sculptures ------------------------
    for kind in ("memorial", "artwork"):
        for p in D.points.get(kind, []):
            if p.get("cell") != CELL: continue
            x, y = p["x"], p["y"]
            c = S.cls(x, y)
            if c not in ("grass", "wood", "yard", "path_paved"): continue
            dz = .15 if c == "path_paved" else .11
            m.drape("concrete", _blob(x, y, .95, .75, rng(x, y, "mp").uniform(0, 3.14), rng(x, y, "mq"), wob=.08),
                    dz, 2, "#b5b0a4")

    # ---- dry-grass mottling in the open lawn --------------------------------------------
    r = rng(CELL, "mottle")
    n = 0
    for _ in range(120):
        if n >= 10: break
        x, y = r.uniform(X0 + 6, X1 - 6), r.uniform(Y0 + 6, Y1 - 6)
        if S.cls(x, y) not in ("grass", "wood"): continue
        if not S.off_buildings(x, y, 3.0) or R.in_lane(x, y, .5): continue
        p = _blob(x, y, r.uniform(3.0, 7.0), r.uniform(2.0, 4.5), r.uniform(0, 3.14), r, wob=.3)
        p = p.intersection(shbox(X0 + 1, Y0 + 1, X1 - 1, Y1 - 1))
        if p.area < 8: continue
        m.drape("grass_dry", p, .09, 4, r.choice(("#b9ad84", "#c2b48c", "#a89f78")))
        n += 1


def place(cell):
    S = Site(cell)
    r = rng(CELL, "shrub")
    n = 0
    play = S.sf.get("playground")
    # a loose shrub ring just outside the playground edge
    if play is not None and not play.is_empty:
        geoms = [p.intersection(shbox(X0, Y0, X1, Y1)) for p in getattr(play, "geoms", [play])]
        geoms = [q for q in geoms if not q.is_empty]
        g = max(geoms, key=lambda q: q.area)
        ring = shapely.LineString(g.exterior.coords)
        for s in np.arange(0, ring.length, 3.2):
            if n >= 60: break
            if r.random() < .4: continue
            p = ring.interpolate(s)
            out = np.array([p.x - g.centroid.x, p.y - g.centroid.y])
            out /= (np.linalg.norm(out) or 1)
            bx, by = p.x + out[0] * r.uniform(2.6, 4.5), p.y + out[1] * r.uniform(2.6, 4.5)
            if not (X0 + 3 < bx < X1 - 3 and Y0 + 3 < by < Y1 - 3): continue
            c = S.cls(bx, by)
            if c not in ("grass", "yard", "wood"): continue
            if R.in_lane(bx, by, .4) or not S.off_buildings(bx, by, 2.0): continue
            name = "trees/shrub" if r.random() < .6 else "trees/shrub_b"
            yield name, bx, by, S.z(bx, by, c), r.uniform(0, 360), r.uniform(.8, 1.3)
            n += 1
    # and a few scattered in the wood
    for _ in range(400):
        if n >= 100: break
        x, y = r.uniform(X0 + 4, X1 - 4), r.uniform(Y0 + 4, Y1 - 4)
        if not S.free(x, y, want=("grass", "wood")): continue
        if not S.off_buildings(x, y, 2.5): continue
        c = S.cls(x, y)
        name = "trees/shrub" if r.random() < .6 else "trees/shrub_b"
        yield name, x, y, S.z(x, y, c), r.uniform(0, 360), r.uniform(.8, 1.3)
        n += 1