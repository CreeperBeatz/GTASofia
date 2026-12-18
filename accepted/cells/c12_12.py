"""Cell c12_12 - the Lagera blocks 44-51 south of bul. Цар Борис III: apartment
slabs and towers around open yards, the tram stops "ж.к. Лагера", the tree grove with
the playground at (729, 972), the little footway park strip along the west pavement.
What we add: worn tracks across the yards and the grass triangle, clotheslines in the
courtyards, benches and bins by the playground and the container yards, park lamps
on the footway strip."""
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

BENCH_SCALE = (0.95, 1.08)


def _clothesline(m, x, y, rot, r):
    """two steel poles + three wires across a courtyard, one sheet of laundry"""
    a = math.radians(rot)
    u = (math.cos(a), math.sin(a))
    L = 11.0
    p0 = (x - u[0] * L / 2, y - u[1] * L / 2)
    p1 = (x + u[0] * L / 2, y + u[1] * L / 2)
    z0 = float(ground(x, y)) + 0.06
    for p in (p0, p1):
        m.tube("metal_dark", [(p[0], p[1], z0), (p[0], p[1], z0 + 1.9)], 0.035, 5, "#6b6f72", caps=False)
    for h, sag in ((1.75, 0.10), (1.45, 0.13), (1.15, 0.10)):
        pts = []
        for t in (0.0, 0.25, 0.5, 0.75, 1.0):
            px, py = p0[0] + (p1[0] - p0[0]) * t, p0[1] + (p1[1] - p0[1]) * t
            pts.append((px, py, z0 + h - sag * math.sin(math.pi * t)))
        m.tube("metal", pts, 0.008, 3, "#8d9094", caps=False)
    if r.random() < 0.75:                                  # a sheet or two hanging
        for t0, col in ((0.3 + r.uniform(-.08, .08), "#c9c4b8"), (0.62 + r.uniform(-.08, .08), "#aeb6bd")):
            px, py = p0[0] + (p1[0] - p0[0]) * t0, p0[1] + (p1[1] - p0[1]) * t0
            m.quad("fabric", (px - u[1] * .5, py + u[0] * .5, z0 + 1.42), (px + u[1] * .5, py - u[0] * .5, z0 + 1.42),
                   (px + u[1] * .5, py - u[0] * .5, z0 + .75), (px - u[1] * .5, py + u[0] * .5, z0 + .75), col)


def build(cell, m, lod):
    if lod:
        return
    S = Site(cell)
    r = rng(cell, "cell")
    # ---- worn tracks: from the tram stops into the blocks, to the playground,
    # across the little grass triangle by the traffic lights
    worn(cell, m, [
        [(645, 821), (652, 830), (660, 840)],
        [(681, 843), (688, 852), (695, 862)],
        [(712, 806), (719, 814), (727, 824), (732, 831)],
        [(716, 804), (723, 812), (731, 820)],
    ], width=1.4, dz=0.09)
    worn_yard(cell, m, [
        [(729, 962), (729, 968)],                          # pavement -> playground
        [(726, 868), (730, 876), (735, 884)],              # container yard -> block door
        [(633, 956), (639, 962), (645, 968)],
        [(676, 966), (681, 972), (686, 978)],
        [(748, 900), (754, 906), (760, 912)],
    ], width=1.7, dz=0.09)
    # ---- clotheslines in the courtyards between the blocks
    for (x, y, rot) in ((650, 916, 30), (708, 945, 80), (748, 851, 15), (656, 880, 120)):
        if S.ok(x, y, allow=("yard",)):
            _clothesline(m, x, y, rot, r)


def place(cell):
    S = Site(cell)
    r = rng(cell, "cellp")
    out = []

    def bench(x, y, fx, fy, name="furniture/bench"):
        if not S.ok(x, y, allow=("yard", "grass", "playground", "wood")):
            return
        out.append((name, round(x, 2), round(y, 2), round(S.z(x, y), 2),
                    round(S.face(x, y, fx, fy), 1), round(r.uniform(*BENCH_SCALE), 3)))

    def bin_(x, y):
        if S.ok(x, y, allow=("yard", "grass", "playground")):
            out.append(("furniture/bin_steel", round(x, 2), round(y, 2), round(S.z(x, y), 2),
                        round(r.uniform(0, 360), 1), 1.0))

    # ---- playground grove: two benches facing the equipment, a bin, a bike rack
    bench(716, 962, 729, 973)
    bench(742, 963, 729, 973)
    bin_(724, 960)
    if S.ok(720, 957, allow=("yard", "playground", "grass")):
        out.append(("furniture/bike_rack", 720.0, 957.0, round(S.z(720, 957), 2), 10.0, 1.0))

    # ---- footway park strip along the west pavement (trees at 603-661, 859-900)
    bench(641, 866, 660, 856)
    bench(654, 880, 668, 872)
    bin_(648, 872)
    if S.ok(650, 876, allow=("pavement", "yard", "grass")):
        out.append(("lights/lamp_park", 650.0, 876.0, round(S.z(650, 876), 2), 0.0, 1.0))

    # ---- container yards: a bike rack and a bench where the doors are
    for (x, y, fx, fy) in ((724, 862, 735, 872), (629, 949, 640, 958), (672, 960, 682, 970)):
        bench(x, y, fx, fy)
        if S.ok(x + 2, y + 1, allow=("yard", "parking")):
            out.append(("furniture/bike_rack", round(x + 2, 2), round(y + 1, 2), round(S.z(x + 2, y + 1), 2),
                        round(r.uniform(0, 40), 1), 1.0))
    bin_(784, 901)
    bin_(745, 809)

    # ---- tram stop "ж.к. Лагера": bin by the shelter
    bin_(646, 822)
    bin_(683, 843)

    return iter(out)