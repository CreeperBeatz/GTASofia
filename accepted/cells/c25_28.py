"""c25_28 - the fuel-station corner on бул. История Славянобългарска: the canopy
over an empty forecourt (the pumps themselves would stand inside the canopy
building's footprint, which the cell rules do not allow), a plain price totem at
the entry side - no brand signage, the POI is only a service stop - two small
shop pavilions with bins in front, a waste container behind them, and a bench
and a bin where the forest service road leaves the station yard.

Place details the generic modules leave empty:
  - bins at the two pavilions' fronts, a container behind them,
  - a bench and a bin at each bend of the forest road w23061740.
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
CELL = (3200.0, 4000.0, 3400.0, 4200.0)

DARK = "#3a3d40"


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

    def free(self, x, y, tree_gap=1.2, ok=_OK):
        if not (CELL[0] < x < CELL[2] and CELL[1] < y < CELL[3]): return False
        if self.cls(x, y) not in ok or R.in_lane(x, y, .35): return False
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
    if lod > 1: return
    S = _S(cell)
    # ---- plain price totem at the entry side of the canopy (no brand lettering);
    # stands on the yard just outside the canopy footprint, facing arriving cars
    tx, ty = 3241.5, 4077.5
    if S.free(tx, ty, ok=("yard", "grass", "bare", "pavement")):
        zb = S.z(tx, ty)
        m.box("metal_dark", (tx, ty, zb + 1.5), (.12, .12, 3.0), 0, DARK)
        m.box("flat", (tx, ty, zb + 2.35), (.16, 1.15, 1.5), 0, "#d8d6cc")
        for k in range(3):                       # abstract price rows, no letters
            m.box("flat", (tx - .09, ty, zb + 1.95 + k * .42), (.06, .85, .22), 0, "#5a5e63")
            m.box("flat", (tx + .09, ty, zb + 1.95 + k * .42), (.06, .85, .22), 0, "#5a5e63")


def place(cell):
    S = _S(cell)
    r = rng(cell, "kit")
    out = []

    def put(name, x, y, rot, sc=1.0):
        if not S.free(x, y): return
        out.append(("furniture/" + name, x, y, S.z(x, y), rot + r.uniform(-5, 5),
                    round(sc * r.uniform(.95, 1.05), 3)))

    # bins at the two shop pavilions' fronts (edges of w590328892 / w590328893)
    for ax, ay, dx, dy, nx, ny, us in (
            (3217.26, 4093.13, .870, -.492, -.492, -.870, (3, 7)),     # 892 south face
            (3216.47, 4099.96, .976, -.218, -.230, -.973, (5, 11))):   # 893 south face
        for u in us:
            put("bin_steel", ax + dx * u + nx * 1.1, ay + dy * u + ny * 1.1, r.uniform(0, 360))
    # waste container behind the pavilions, long axis along the shop row
    put("container", 3226.0, 4112.0, -12.6)
    # bench + bin at the two bends of the forest service road w23061740
    for cx, cy, ang in ((3279.3, 4106.8, 62.2), (3296.5, 4140.5, 63.9)):
        g = None
        for side in (1, -1):
            g = S.grass_side(cx, cy, ang, side)
            if g: break
        if not g: continue
        gx, gy = g
        dx, dy = math.cos(math.radians(ang)), math.sin(math.radians(ang))
        face = math.degrees(math.atan2(cy - gy, cx - gx))     # towards the track
        put("bench", gx, gy, face)
        put("bin_steel", gx + dx * 1.7, gy + dy * 1.7, 0)
    return out