"""c25_29 - the forested slope above the station: a lattice of unpaved service
tracks through young wood. No buildings of its own except one small shed (see
overrides); the place details are the few rests a walker needs where two tracks
meet: benches, bins and an info board at the junctions.

Place details the generic modules leave empty:
  - bench + bin on the verge at track junction A (3250,4266),
  - info board + bench at junction B (3291,4335),
  - bench + bin on the verge at junction C (3343,4266).
"""
import math
import shapely
from shapely.geometry import Point
from ks import D, ground, rng, surfaces
from ks import roads as R

_DZ = {"pavement": .13, "path_paved": .13, "cycleway": .13, "path_unpaved": .02,
       "grass": .06, "wood": .06, "yard": .06, "bare": .0, "pitch": .06, "parking": .0}
_BLOCK = ("building", "cut", "carriageway", "tram_bed", "water")
_OK = ("grass", "yard", "bare", "path_paved", "pavement", "path_unpaved", "pitch", "parking")
CELL = (3200.0, 4200.0, 3400.0, 4400.0)


class _S:
    def __init__(self, cell):
        self.sf = surfaces(cell)
        for g in self.sf.values():
            if g is not None: shapely.prepare(g)
        self.trees = [(p["x"], p["y"]) for p in D.points.get("tree", ()) if p.get("cell") == cell]

    def cls(self, x, y):
        p = Point(x, y)
        for k in _BLOCK:
            g = self.sf.get(k)
            if g is not None and g.covers(p): return k
        for k, g in self.sf.items():
            if k not in _BLOCK and g is not None and g.covers(p): return k
        return None

    def z(self, x, y, c=None):
        return float(ground(x, y)) + _DZ.get(c or self.cls(x, y), .06)

    def free(self, x, y, tree_gap=1.2):
        if not (CELL[0] < x < CELL[2] and CELL[1] < y < CELL[3]): return False
        if self.cls(x, y) not in _OK or R.in_lane(x, y, .35): return False
        for tx, ty in self.trees:
            if (tx - x) ** 2 + (ty - y) ** 2 < tree_gap * tree_gap: return False
        return True

    def grass_side(self, cx, cy, ang, side=1, step=.5, n=12):
        """Walk from a road centreline point along the perpendicular until the
        ground is grass/wood; returns (x, y) of the verge or None."""
        dx, dy = math.cos(math.radians(ang)), math.sin(math.radians(ang))
        nx, ny = -dy * side, dx * side
        for i in range(1, n + 1):
            x, y = cx + nx * step * i, cy + ny * step * i
            if self.cls(x, y) in ("grass", "wood"): return x, y
        return None


def build(cell, m, lod):
    return                      # the forest slope needs no built geometry here


def place(cell):
    S = _S(cell)
    r = rng(cell, "kit")
    out = []

    def put(name, x, y, rot, sc=1.0):
        if not S.free(x, y): return
        out.append(("furniture/" + name, x, y, S.z(x, y), rot + r.uniform(-5, 5), round(sc * r.uniform(.95, 1.05), 3)))

    def verge(cx, cy, ang):
        for side in (1, -1):
            g = S.grass_side(cx, cy, ang, side)
            if g: return g[0], g[1]
        return None

    def rest(cx, cy, ang, board=False):
        g = verge(cx, cy, ang)
        if not g: return
        gx, gy = g
        dx, dy = math.cos(math.radians(ang)), math.sin(math.radians(ang))
        face = math.degrees(math.atan2(cy - gy, cx - gx))     # towards the track
        if board:
            put("info_board", gx, gy, face)
            put("bench", gx + dx * 2.4, gy + dy * 2.4, face)
        else:
            put("bench", gx, gy, face)
            put("bin_steel", gx + dx * 1.7, gy + dy * 1.7, 0)

    rest(3250.5, 4266.7, 154.1)                 # junction A
    rest(3290.9, 4334.9, -26.1, board=True)     # junction B
    rest(3343.3, 4266.3, -25.9)                 # junction C
    return out