"""Cell c13_13 - the Dragshanska / Lagera north edge: 1980s slabs along Dragshanska,
the tram line on bul. Цар Борис III, and the big wood + grass wedge in the north-east
corner (44 trees, no benches anywhere in this cell on the map). What we add:
worn desire paths through the wood and across the grass, benches and bins in the
wood, bike racks at the container yards and stops, a few park lamps on the paths."""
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


def build(cell, m, lod):
    if lod:                                   # far view: nothing of ours
        return
    sf = surfaces(cell)
    # ---- desire paths: pavement at (915,1124) into the wood, trails between the trees
    worn(cell, m, [
        [(917, 1120), (925, 1132), (935, 1148), (940, 1165)],
        [(868, 1130), (880, 1145), (900, 1160), (925, 1175), (960, 1185)],
    ], width=1.5, dz=0.09)
    worn_wood(cell, m, [
        [(925, 1130), (945, 1150), (960, 1172), (975, 1192)],
        [(880, 1140), (905, 1155), (930, 1165), (955, 1180)],
        [(905, 1120), (920, 1140), (940, 1158)],
    ], width=1.7, dz=0.09)
    # small worn patch where people cut across the grass by the bus stop
    worn(cell, m, [
        [(874, 1012), (880, 1022), (890, 1032)],
        [(914, 1012), (918, 1024), (924, 1035)],
    ], width=1.3, dz=0.09)


def place(cell):
    S = Site(cell)
    r = rng(cell, "cell")
    out = []

    # ---- benches in the wood: under trees, facing the nearest opening, 18 m apart
    wood = surfaces(cell).get("wood")
    placed = []
    trees = S.trees("wood")
    for t in trees:
        if len(placed) >= 8:
            break
        rr = rng(t["x"], t["y"], "woodbench")
        a = rr.uniform(0, 2 * math.pi)
        d = 2.6 + rr.random() * 1.6
        x, y = t["x"] + math.cos(a) * d, t["y"] + math.sin(a) * d
        if not S.ok(x, y, allow=("wood", "grass")):
            continue
        if wood is not None and not wood.buffer(3).covers(Point(x, y)):
            continue
        if any(math.dist((x, y), p) < 18 for p in placed):
            continue
        # face away from the trunk, towards open ground if there is any nearby
        tx, ty = x + math.cos(a) * 6, y + math.sin(a) * 6
        rot = S.face(x, y, tx, ty)
        placed.append((x, y))
        out.append(("furniture/bench", round(x, 2), round(y, 2), round(S.z(x, y), 2), round(rot, 1),
                    round(rr.uniform(*BENCH_SCALE), 3)))
        if len(placed) % 2 == 0:
            bx, by = x + math.cos(a + 1.2) * 1.6, y + math.sin(a + 1.2) * 1.6
            if S.ok(bx, by, allow=("wood", "grass")):
                out.append(("furniture/bin_steel", round(bx, 2), round(by, 2), round(S.z(bx, by), 2),
                            round(rr.uniform(0, 360), 1), 1.0))

    # ---- two picnic tables in a clearing of the wood
    for (px, py) in ((938, 1152), (908, 1148)):
        x, y = px + r.uniform(-3, 3), py + r.uniform(-3, 3)
        if S.ok(x, y, allow=("wood", "grass")):
            out.append(("furniture/picnic_table", round(x, 2), round(y, 2), round(S.z(x, y), 2),
                        round(r.uniform(0, 360), 1), 1.0))

    # ---- bike racks + bins at the container yard and the two stops
    for (x, y) in ((855, 1111), (872, 1009), (916, 1106), (912, 1008)):
        if S.ok(x, y):
            out.append(("furniture/bike_rack", round(x, 2), round(y, 2), round(S.z(x, y), 2),
                        round(r.uniform(0, 30), 1), 1.0))
    for (x, y) in ((876, 1010), (911, 1011)):
        if S.ok(x, y):
            out.append(("furniture/bin_steel", round(x, 2), round(y, 2), round(S.z(x, y), 2),
                        round(r.uniform(0, 360), 1), 1.0))

    # ---- park lamps where the wood paths meet the pavement
    for (x, y) in ((918, 1123), (930, 1140), (878, 1136)):
        if S.ok(x, y, allow=("wood", "grass")):
            out.append(("lights/lamp_park", round(x, 2), round(y, 2), round(S.z(x, y), 2), 0.0, 1.0))

    return iter(out)