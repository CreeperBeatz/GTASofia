"""c28_13 - the sports-hall block west of the stadium: the hall, the brick house at
(3970, 1059), the parking lot to its east and the pitch to the south.

What the shared modules leave empty here, and what this file adds:
  - the mapped mast at (3948.8, 1105.8) on the grass between hall and parking:
    a flagpole with the Bulgarian tricolour hanging from the top (the other mapped
    mast stands in the carriageway and is left alone);
  - wheel stops and a gravel apron where the parking lot meets the grass, so the
    lot edge stops dissolving into lawn;
  - dry-grass mottling in the big pitch-side lawn and worn discs under the mapped
    bench cluster along the hall.
The tilted concrete slabs that cross the parking lot around y 1130-1157 are the
shared "steps" road flight of ground/paths.py - reported in review.json, not mine
to fix. Nothing stands in a traffic lane or inside a building.
"""
import math
import shapely
import numpy as np
from shapely.geometry import Point, box as shbox
from ks import D, ground, rng, surfaces, cell_box
from ks import roads as R

CELL = "c28_13"
X0, Y0, X1, Y1 = 3800, 1000, 4000, 1200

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


# the flag: white / green / red, hung from the top of the pole, 2.3 m wide
FLAG_W = 2.3
STRIPE = 1.55


def _flagpole(m, x, y, h=8.6):
    z = float(ground(x, y))
    m.box("concrete", (x, y, z + .1), (.7, .7, .3), color="#b3ac9e")        # base block
    m.tube("metal", [[x, y, z], [x, y, z + h]], .07, 8, "#c8c9c6")          # mast
    m.quad("metal_dark", (x - .05, y - .05, z + h), (x + .05, y - .05, z + h),
           (x + .05, y + .05, z + h + .18), (x - .05, y + .05, z + h + .18), "#8f9490")
    # the tricolour hangs from the top on the +x side, stripes stacked downward
    top = z + h - .25
    x0, x1 = x + .1, x + .1 + FLAG_W
    for i, col in enumerate(("#e8e6e0", "#3f7a4e", "#b6493c")):
        za, zb = top - i * STRIPE, top - (i + 1) * STRIPE
        m.quad("fabric", (x0, y - .02, za), (x1, y - .02, za), (x1, y - .02, zb), (x0, y - .02, zb), col)
        m.quad("fabric", (x1, y + .02, za), (x0, y + .02, za), (x0, y + .02, zb), (x1, y + .02, zb), col)


def build(cell, m, lod):
    if lod > 0: return
    S = Site(cell)

    # ---- the flagpole between hall and parking -----------------------------------------
    _flagpole(m, 3948.79, 1105.81)

    # ---- parking-lot edge: wheel stops + gravel apron -----------------------------------
    park = S.sf.get("parking")
    if park is not None and not park.is_empty:
        g = park.intersection(shbox(X0, Y0, X1, Y1))
        # a gravel apron strip where the lot meets the surrounding grass
        apron = g.buffer(.8).difference(g).intersection(shbox(X0, Y0, X1, Y1))
        if not apron.is_empty:
            m.drape("gravel", apron, .09, 4, "#9c947e")
        # wheel stops along the straight south edge of the lot, where the bays head in
        bx0, by0, bx1, by1 = g.bounds
        south = by0 + 0.9
        r = rng(CELL, "stops")
        for x in np.arange(bx0 + 3.0, bx1 - 2.0, 5.4):
            if r.random() < .3: continue
            y = south + r.uniform(-.2, .2)
            if not g.contains(Point(x, y - 1.2)): continue
            m.box("kerb", (x, y, float(ground(x, y)) + .1), (1.5, .22, .14), color="#a9a294")

    # ---- mottling in the pitch-side lawn ------------------------------------------------
    r = rng(CELL, "mottle")
    n = 0
    for _ in range(120):
        if n >= 10: break
        x, y = r.uniform(X0 + 6, X1 - 6), r.uniform(Y0 + 6, Y1 - 6)
        if S.cls(x, y) not in ("grass",): continue
        if not S.off_buildings(x, y, 3.0) or R.in_lane(x, y, .5): continue
        p = _blob(x, y, r.uniform(3.0, 7.0), r.uniform(2.0, 4.5), r.uniform(0, 3.14), r, wob=.3)
        p = p.intersection(shbox(X0 + 1, Y0 + 1, X1 - 1, Y1 - 1))
        if p.area < 8: continue
        m.drape("grass_dry", p, .09, 4, r.choice(("#b9ad84", "#c2b48c", "#a89f78")))
        n += 1
    # worn gravel discs under the mapped bench / bin cluster along the hall
    for kind in ("bench", "waste_basket"):
        for p in D.points.get(kind, []):
            if p.get("cell") != CELL: continue
            x, y = p["x"], p["y"]
            c = S.cls(x, y)
            if c not in ("grass", "wood", "path_paved", "pavement"): continue
            if not S.off_buildings(x, y, 1.0): continue
            dz = .15 if c in ("pavement", "path_paved") else .10
            m.drape("gravel", _blob(x, y, 1.5, 1.1, rng(x, y, "disc").uniform(0, 3.14), rng(x, y, "d2"), wob=.2),
                    dz, 2, "#b0a184")


def place(cell):
    S = Site(cell)
    r = rng(CELL, "shrub")
    n = 0
    for _ in range(500):
        if n >= 46: break
        x, y = r.uniform(X0 + 4, X1 - 4), r.uniform(Y0 + 4, Y1 - 4)
        if not S.free(x, y): continue
        if not S.off_buildings(x, y, 2.5): continue
        c = S.cls(x, y)
        name = "trees/shrub" if r.random() < .5 else "trees/shrub_b"
        yield name, x, y, S.z(x, y, c), r.uniform(0, 360), r.uniform(.8, 1.3)
        n += 1