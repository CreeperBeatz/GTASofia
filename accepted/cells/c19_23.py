"""Streets and courtyards of c19_23: the Ломоносов school yard, the courtyard of the 2000s
blocks on Отец Паисий, the pre-war houses of Екзарх Антим I and the front gardens along
бул. Сливница north of the canal.

What the generic modules leave empty and this file fills:
- worn dirt paths through the Ломоносов yard (gate from the south, along the gym, round to
  the main school) with benches, a flag pole and bike racks by the gym;
- the courtyard between Отец Паисий 96-102 and Екзарх Антим 103: path, benches, bins, beds;
- front gardens of the old houses: short paths to the doors, flowerbeds, a clothes line;
- the garden strip in front of the Сливница 179-189 row: beds and a bench to the boulevard;
- one bench on the north canal bank east of the bridge.
Nothing on carriageways or inside buildings; every height from ground(x, y).
"""
import math
import numpy as np
import shapely
from shapely.geometry import Point, Polygon, LineString
from ks import D, ground, rng, surfaces, cell_box, kit

DIRT_DZ = 0.075        # worn paths sit above the grass/yard sheet (0.06) - no z-fight, no lip
PATH_W = 1.5

FLOWERS = ["#9a5a4a", "#b09a5a", "#8a6a8f", "#6a5a7f", "#b07a5a", "#9a4a5a"]


# ------------------------------------------------------------------ helpers
def _sf(cell):
    return surfaces(cell)


def _dirt(cell, sf=None):
    """surfaces a worn path may cross: grass and yard only"""
    sf = sf or _sf(cell)
    gs = [sf[k] for k in ("grass", "yard") if sf.get(k) is not None and not sf[k].is_empty]
    g = shapely.union_all(gs) if gs else None
    if g is not None: shapely.prepare(g)
    return g


def _worn_path(m, dirt, pts, w=PATH_W, dz=DIRT_DZ):
    """a worn dirt path along pts, clipped so it never touches pavement or buildings"""
    g = LineString(pts).buffer(w / 2, cap_style=2, join_style=2)
    if dirt is not None: g = g.intersection(dirt)
    if g.is_empty: return
    parts = [g] if g.geom_type == "Polygon" else list(g.geoms)
    for q in parts:
        if q.geom_type != "Polygon" or q.area < 0.5: continue
        m.drape("soil", q, dz, 4, "#b7a98f")


def _flowerbed(m, x, y, rx, ry, rot=0.0, n=None):
    """oval soil bed with a low kerb ring and shrub clumps (lod 0 detail)"""
    z = float(ground(x, y))
    r = rng(x, y, "bed")
    ring = []
    for a in np.linspace(0, 2 * math.pi, 14, endpoint=False):
        u, v = math.cos(a) * rx, math.sin(a) * ry
        ring.append((x + math.cos(rot) * u - math.sin(rot) * v, y + math.sin(rot) * u + math.cos(rot) * v))
    poly = Polygon(ring)
    m.drape("soil", poly, 0.03, 2)
    m.sweep("kerb", [(-.05, 0), (.05, 0), (.05, .2), (-.05, .2)], ring, closed=True,
            z=lambda xs, ys: ground(xs, ys) + .02, caps=False)
    # a clipped hedge ring: the kit's leaf-textured body, closed around the bed
    hh = r.uniform(.3, .42)
    P = ring + [ring[0]]
    zz = [float(ground(px, py)) + .02 for px, py in P]
    kit.hedge(m, P, zz, hh, 0, r, half=r.uniform(.26, .34))
    for _ in range(int(r.uniform(4, 9))):         # a few flowers poking out of the top
        cx, cy = r.uniform(x - rx, x + rx), r.uniform(y - ry, y + ry)
        if not poly.contains(Point(cx, cy)): continue
        m.box("plastic", (cx, cy, float(ground(cx, cy)) + hh * .92), (.1, .1, .07), 0, r.choice(FLOWERS))


def _flagpole(m, x, y, h=6.0):
    """school flag: concrete pad, steel pole, tricolour"""
    z = float(ground(x, y))
    m.box("concrete", (x, y, z + .05), (.7, .7, .1), 0, "#c9c4b8")
    m.tube("metal", [(x, y, z + .1), (x, y, z + h)], .05, 6, "#b9bcc0")
    ph = 0.9
    for i, c in enumerate(("#e8e6e0", "#3a7a4a", "#b83a3a")):      # white, green, red
        zt = z + h - .3 - i * ph / 3
        m.quad("fabric", (x + .05, y - .02, zt), (x + .05 + 1.5, y - .02, zt),
               (x + .05 + 1.5, y - .02, zt - ph / 3), (x + .05, y - .02, zt - ph / 3), c)


def _clothesline(m, x, y, dx, dy, n=2):
    """two poles with a wire and a few hanging cloths"""
    z0 = float(ground(x, y)); z1 = float(ground(x + dx, y + dy))
    L = math.hypot(dx, dy)
    for (px, py, pz) in ((x, y, z0), (x + dx, y + dy, z1)):
        m.tube("metal_dark", [(px, py, pz), (px, py, pz + 2.1)], .03, 5)
    for k in range(n):
        o = (k + 1) / (n + 1)
        m.tube("metal", [(x + dx * o, y + dy * o, z0 + (z1 - z0) * o + 1.95),
                         (x + dx * (o + .45 / L), y + dy * (o + .45 / L), z0 + (z1 - z0) * (o + .45 / L) + 1.9)], .006, 3)
    r = rng(x, y, "cloth")
    cols = ["#b8b4a8", "#7a8894", "#b06a5a", "#c9c2b0", "#5f7465"]
    for k in range(3):
        o = r.uniform(.1, .8)
        cx, cy = x + dx * o, y + dy * o
        cz = z0 + (z1 - z0) * o + 1.9
        h = r.uniform(.7, 1.1)
        m.quad("fabric", (cx - .35, cy, cz), (cx + .35, cy, cz), (cx + .35, cy, cz - h), (cx - .35, cy, cz - h), r.choice(cols))


# ------------------------------------------------------------------ the build
def build(cell, m, lod):
    sf = _sf(cell)
    dirt = _dirt(cell, sf)

    # ---- worn paths
    paths = [
        # Ломоносов: gate from the south up the west side of the gym ...
        ([(2038, 3001), (2040, 3010), (2043, 3025), (2045, 3040), (2045, 3055), (2046, 3065)], 1.6),
        # ... then east along the north side of the main school
        ([(2046, 3065), (2055, 3080), (2065, 3088), (2080, 3088), (2095, 3088), (2105, 3088)], 1.5),
        # Отец Паисий courtyard between the 2000s blocks and Антим 103
        ([(2151, 3037), (2157, 3042), (2163, 3048)], 1.3),
        # old houses: short path to the door of Антим 99 and along the side yard
        ([(2171, 3007), (2164, 3007), (2158, 3006)], 1.1),
        ([(2176, 3060), (2170, 3060), (2165, 3061)], 1.1),
    ]
    for pts, w in paths:
        _worn_path(m, dirt, pts, w)

    if lod >= 1: return                          # far away: only the paths above

    # ---- Ломоносов: flag by the gym door, beds along the main school
    _flagpole(m, 2043, 3047)
    _flowerbed(m, 2085, 3089, 1.5, .8)
    _flowerbed(m, 2100, 3089, 1.5, .8)

    # ---- Отец Паисий courtyard: beds at the two ends of the path
    _flowerbed(m, 2152, 3040, 1.1, .8)
    _flowerbed(m, 2164, 3046, 1.1, .8)

    # ---- old-house front gardens along Екзарх Антим I
    _flowerbed(m, 2162, 3009, 1.0, .7)
    _flowerbed(m, 2167, 3059, .8, .6)
    _clothesline(m, 2170, 3007, 0, 4.5)

    # ---- garden strip in front of the Сливница 179-189 row
    _flowerbed(m, 2050, 3165, 1.2, .8)
    _flowerbed(m, 2060, 3166, 1.2, .8)
    _flowerbed(m, 2070, 3167, 1.2, .8)
    _flowerbed(m, 2080, 3168, 1.0, .7)


def place(cell):
    g = ground
    # Ломоносов yard: benches by the main school, bikes and bins by the gym
    yield "furniture/bench", 2044, 3053, g(2044, 3053), 180, 1.0
    yield "furniture/bench", 2044, 3062, g(2044, 3062), 180, 1.0
    yield "furniture/bench", 2075, 3087, g(2075, 3087), 0, 1.0
    yield "furniture/bench", 2092, 3087, g(2092, 3087), 0, 1.0
    yield "furniture/bike_rack", 2050, 3004, g(2050, 3004), 0, 1.0
    yield "furniture/bike_rack", 2053, 3004, g(2053, 3004), 0, 1.0
    yield "furniture/bin_steel", 2049, 3020, g(2049, 3020), 0, 1.0
    yield "furniture/bin_steel", 2046, 3037, g(2046, 3037), 0, 1.0
    # Отец Паисий courtyard
    yield "furniture/bench", 2155, 3045, g(2155, 3045), 315, 1.0
    yield "furniture/bench", 2160, 3040, g(2160, 3040), 135, 1.0
    yield "furniture/bin_steel", 2158, 3044, g(2158, 3044), 0, 1.0
    # north canal bank east of the bridge
    yield "furniture/bench", 2162, 3155, g(2162, 3155), 200, 1.0
    # Сливница row: bench to the boulevard
    yield "furniture/bench", 2055, 3168, g(2055, 3168), 90, 1.0