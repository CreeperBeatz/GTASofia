"""c12_23: the south end of zh.k. Sveta Troitsa (bl. 203/204, 323/324/325), two kindergartens,
shops on Tsar Simeon. The courtyards between the blocks are bare lawn in the data; the life of
this place is the worn shortcuts the residents actually walk across it, benches by the blocks
and the tram stop, and the playground the map marks at 697,3171 but has no equipment for."""
import math
from ks import ground, surfaces, rng
from ks import roads as R
from shapely.geometry import Point

# ---- sizes (m) ------------------------------------------------------------------
PATH_W = 1.3           # worn shortcut, wide enough for two to pass
PATH_DZ = 0.085        # worn earth sits a hair above the grass drape (grass at +0.06)
SOIL_TINTS = ("#c4baa6", "#b8ae9a", "#ccc2ae")   # trodden earth: the soil texture, lightened to a dusty tan
SAND_DZ = 0.085        # the playground sand patch, a hair above the grass
PG = (696.9, 3171.0)   # the mapped playground point

_BLOCK = ("building", "cut", "carriageway", "tram_bed", "water")
_DZ = {"pavement": .13, "path_paved": .13, "cycleway": .13, "steps": .13,
       "path_unpaved": .02, "grass": .06, "wood": .06, "playground": .06,
       "pitch": .06, "flowerbed": .06}


def _site(cell):
    """surface lookup + z helpers, copied pattern from the shared furniture module"""
    sf = surfaces(cell)

    def cls(x, y):
        pt = Point(x, y)
        for k in _BLOCK:
            g = sf.get(k)
            if g is not None and g.covers(pt): return k
        for k, g in sf.items():
            if k not in _BLOCK and g is not None and g.covers(pt): return k
        return None

    def ok(x, y):
        return cls(x, y) not in _BLOCK and not R.in_lane(x, y, .3)

    def z(x, y):
        return float(ground(x, y)) + _DZ.get(cls(x, y), 0.0)
    return cls, ok, z


def build(cell, m, lod):
    """The worn footpaths across the courtyards: from the tram-stop side around bl.204 to its
    north court, from bl.324 up to the playground, from the kindergarten gate west, and two
    short links. All on grass/yard, never on a lane (verified against the surface classes)."""
    if lod > 1: return
    zg = lambda xs, ys: ground(xs, ys) + PATH_DZ
    routes = [
        # tram stop / kindergarten side -> around bl.204 west end -> its north court
        [(766, 3090), (752, 3095), (738, 3100), (726, 3106), (719, 3114), (717, 3122), (724, 3128), (738, 3130), (752, 3130), (764, 3126)],
        # bl.324 yard -> the playground sand
        [(672, 3146), (678, 3153), (683, 3158), (688, 3163)],
        # kindergarten west gate -> the big grass to the west
        [(730, 3046), (718, 3050), (706, 3052), (694, 3052)],
        # bl.325 south face -> the 204 court link
        [(742, 3150), (736, 3142), (730, 3136), (724, 3130)],
        # north residential road -> towards the playground (lod 0 only, the narrow one)
        [(712, 3196), (706, 3188), (703, 3182)],
    ]
    for i, pts in enumerate(routes):
        if lod == 1 and i >= 3: continue
        m.ribbon("soil", pts, PATH_W if i < 2 else PATH_W * .85, zg, color=SOIL_TINTS[i % 3])
    # sand under the playground equipment
    if lod == 0:
        m.drape("sand", Point(*PG).buffer(5.5, quad_segs=10), SAND_DZ, 3.0, color="#cfc3a4")


def place(cell):
    cls, ok, z = _site(cell)
    r = rng(cell, "c12_23")

    # ---- the playground the map names: a small set for the younger kids, on its sand
    pz = float(ground(*PG)) + .09
    for name, dx, dy, rot in (("swing", -3.5, 1.0, 10), ("slide", 3.4, -1.2, 170),
                              ("climbing_frame", 0.8, 4.6, 80), ("seesaw", -2.2, -4.2, 25)):
        x, y = PG[0] + dx, PG[1] + dy
        if ok(x, y): yield "furniture/" + name, x, y, pz, rot, .95

    # ---- benches by the staircases, the tram stop and the blocks; bins beside them
    for x, y, rot in ((742, 3096, 180), (756, 3097, 175),       # bl.204 south face
                      (766, 3091, 150),                          # tram stop side
                      (662, 3141, 10), (610, 3182, 90)):         # bl.324 west, bl.102 corner
        if ok(x, y):
            yield ("furniture/bench_iron" if r.random() < .5 else "furniture/bench"), x, y, z(x, y), rot + r.uniform(-6, 6), 1.0
    for x, y in ((766, 3093), (658, 3140), (738, 3095), (694, 3168), (700, 3175)):
        if ok(x, y): yield "furniture/bin_steel", x, y, z(x, y), r.uniform(0, 360), 1.0

    # ---- shrubs soften the kindergarten fence and the blank corners
    for x, y in ((729, 3044), (729, 3052), (729, 3060), (729, 3068), (728, 3036),
                 (688, 3176), (690, 3160), (706, 3196), (630, 3130)):
        if ok(x, y): yield "trees/shrub", x, y, float(ground(x, y)) + .06, r.uniform(0, 360), .7 + .5 * r.random()