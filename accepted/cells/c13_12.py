"""Cell c13_12 - Lagera east: the round park with its two circular footways at
(801-841, 803-842), the garage yards between Ами Буе and Феликс Каниц, the office
frontages on bul. Цар Борис III and the long grass strip on the east edge.
What we add: benches around the round park and on the east strip, worn tracks
across the grass and the garage yards, park lamps, bins by the park entrances."""
import math
from shapely.geometry import Point
from ks import D, ground, rng, surfaces, cell_box
# ================================================================= helpers (were in cells/_shared.py)
import functools
import shapely
from shapely.geometry import LineString, Point
from shapely.ops import unary_union
from ks import roads as RO

# how high each ground surface is draped over the terrain (docs/CONTRACT.md)
_DZ = {"pavement": .13, "path_paved": .13, "cycleway": .13, "steps": .13,
       "path_unpaved": .02, "bare": .02,
       "grass": .06, "yard": .06, "wood": .06, "playground": .06, "pitch": .06, "flowerbed": .06}
_NEVER = {"building", "carriageway", "tram_bed", "water", "cut", "industrial", "cycleway"}


@functools.lru_cache(None)
def _ctx(cell):
    """Ground surfaces, the cell box and the traffic lanes around it."""
    sf = surfaces(cell)
    bx = cell_box(cell)
    near = bx.buffer(30)
    lane = unary_union([RO.line(r).buffer(r["width"] / 2 - .1, cap_style=2)
                        for r in RO.drivable() if not r["tunnel"] and not r["bridge"]
                        and RO.line(r).intersects(near)] or [Point(1e7, 1e7)])
    return sf, bx, lane


class Site:
    """Free spots of a cell for props and paths: out of the buildings, out of the
    driving lanes. ok(x, y, allow=...) - can something stand here; z(x, y) - the
    ground under its feet (terrain + the surface's drape height); face(x, y, fx, fy)
    - rotation in degrees to look from (x, y) towards (fx, fy); trees(kind) - the
    mapped trees standing on the given surface class."""

    def __init__(self, cell):
        self.sf, self.bx, self.lane = _ctx(cell)
        self.hs = self.sf.get("building")
        self._trees = {}

    def kind_at(self, x, y):
        p = Point(x, y)
        for k, g in self.sf.items():
            if g is not None and not g.is_empty and g.covers(p):
                return k
        return None

    def ok(self, x, y, allow=None):
        p = Point(x, y)
        if not self.bx.contains(p) or self.lane.contains(p):
            return False
        if self.hs is not None and self.hs.contains(p):
            return False
        k = self.kind_at(x, y)
        if allow is not None:
            return k in allow
        return k is not None and k not in _NEVER

    def z(self, x, y):
        return float(ground(x, y)) + _DZ.get(self.kind_at(x, y), 0.0)

    @staticmethod
    def face(x, y, fx, fy):
        return math.degrees(math.atan2(fy - y, fx - x)) % 360.0

    def trees(self, kind):
        if kind not in self._trees:
            g = self.sf.get(kind)
            self._trees[kind] = [t for t in D.points.get("tree", [])
                                 if self.bx.contains(Point(t["x"], t["y"]))
                                 and (g is None or g.covers(Point(t["x"], t["y"])))]
        return self._trees[kind]


def _strips(paths, width, r):
    """Every leg of every path buffered with a slightly different width: worn, organic edges."""
    return unary_union([LineString([a, b]).buffer(width * .5 * r.uniform(.75, 1.2), cap_style=1)
                        for pts in paths for a, b in zip(pts, pts[1:])])


def _worn(cell, m, paths, width, dz, on):
    """Worn dirt draped a few cm above the ground, kept only on the surfaces named in `on`."""
    sf, bx, lane = _ctx(cell)
    free = [sf[k] for k in on if k in sf and not sf[k].is_empty]
    if not free:
        return
    piece = _strips(paths, width, rng(cell, "worn")).intersection(unary_union(free))
    hs = sf.get("building")
    if hs is not None:
        piece = piece.difference(hs)
    piece = piece.difference(lane).intersection(bx)
    if piece.is_empty or piece.area < 2:
        return
    m.drape("soil", piece, dz, 2.0, "#c4b7a6")   # mute the orange: dusty grey-brown


def worn(cell, m, paths, width=1.4, dz=0.09):
    """Desire lines over open ground: the dirt people have worn into grass and yards."""
    _worn(cell, m, paths, width, dz, ("grass", "yard", "bare", "wood", "playground", "pitch", "flowerbed", "path_unpaved"))


def worn_yard(cell, m, paths, width=1.7, dz=0.09):
    """The same worn dirt, but only inside the courtyards between the blocks."""
    _worn(cell, m, paths, width, dz, ("yard", "bare"))


def worn_wood(cell, m, paths, width=1.7, dz=0.09):
    """Trails through the wood and meadow, worn into the leaf litter and soil."""
    _worn(cell, m, paths, width, dz, ("wood", "grass", "bare"))

PARK = (821.5, 822.0)                                    # centre of the round park
BENCH_SCALE = (0.95, 1.08)


def build(cell, m, lod):
    if lod:
        return
    # ---- worn tracks: pavement -> park entrance (the steps at 821,839), around
    # the park, across the east grass strip, through the garage yards
    worn(cell, m, [
        [(821, 843), (821, 850), (820, 858)],              # north of the park
        [(806, 807), (798, 812), (790, 818)],              # SW corner towards the stops
        [(944, 880), (952, 895), (958, 910), (962, 925)],  # east grass strip
        [(950, 940), (958, 955), (964, 970)],
        [(975, 890), (968, 905), (962, 918)],
    ], width=1.4, dz=0.09)
    worn_yard(cell, m, [
        [(860, 826), (868, 834), (876, 842)],              # garage yards
        [(880, 860), (888, 868), (896, 876)],
        [(845, 955), (852, 962), (860, 968)],
    ], width=1.7, dz=0.09)


def place(cell):
    S = Site(cell)
    r = rng(cell, "cellp")
    out = []
    cx, cy = PARK

    def bench(x, y, fx, fy):
        if not S.ok(x, y, allow=("yard", "grass", "path_paved")):
            return
        out.append(("furniture/bench", round(x, 2), round(y, 2), round(S.z(x, y), 2),
                    round(S.face(x, y, fx, fy), 1), round(r.uniform(*BENCH_SCALE), 3)))

    def bin_(x, y):
        if S.ok(x, y, allow=("yard", "grass", "path_paved", "pavement")):
            out.append(("furniture/bin_steel", round(x, 2), round(y, 2), round(S.z(x, y), 2),
                        round(r.uniform(0, 360), 1), 1.0))

    # ---- benches around the round park, on the grass between the two circles,
    # facing the centre; gaps left at the three path entrances (N, NE, S)
    for a in (35, 80, 130, 175, 225, 270, 315):
        t = math.radians(a)
        x, y = cx + math.cos(t) * 7.6, cy + math.sin(t) * 7.6
        bench(x, y, cx, cy)
    # two more under the park trees on the west side
    bench(806, 830, 818, 824)
    bench(809, 812, 820, 820)
    bin_(818, 838)                                       # by the entrance steps
    bin_(833, 806)

    # ---- east grass strip: benches under the trees
    for (x, y) in ((952, 902), (960, 940), (968, 962)):
        bench(x, y, x - 6, y + 2)
    bin_(956, 918)

    # ---- garage yards: bins and a bike rack at the doors
    bin_(862, 830)
    bin_(884, 862)
    if S.ok(856, 822, allow=("yard",)):
        out.append(("furniture/bike_rack", 856.0, 822.0, round(S.z(856, 822), 2), 25.0, 1.0))

    # ---- park lamps: at the ring entrance and along the east strip
    for (x, y) in ((817, 840), (826, 803), (950, 890), (962, 950)):
        if S.ok(x, y, allow=("yard", "grass")):
            out.append(("lights/lamp_park", round(x, 2), round(y, 2), round(S.z(x, y), 2), 0.0, 1.0))

    return iter(out)