"""Streets and courtyards of c18_23: the old quarter between Опълченска, Средна гора,
Св. Св. Кирил и Методий and the canal, plus the Св. Лука school yard and the north-bank kiosk.

What the generic modules leave empty and this file fills:
- worn dirt paths through the 1920s courtyard block (Опълченска 76-84 / Средна гора 125-133)
  and along the north edge of the Св. Лука pitch;
- the school strip: benches under the windows, bike racks, a flag pole on a concrete pad;
- benches on the canal banks by the Опълченска bridge (south and north side);
- the kiosk corner north of the canal: a path from the parking, a bench, flowerbeds;
- a vending machine by the car wash on Шар планина.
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


def _vending(m, x, y, rot=0.0):
    """tall vending machine on a small concrete pad"""
    z = float(ground(x, y))
    m.box("concrete", (x, y, z + .03), (1.1, .9, .06), rot)
    m.box("metal", (x, y, z + .95), (.85, .7, 1.8), rot, "#3f6a8a")
    ca, sa = math.cos(math.radians(rot)), math.sin(math.radians(rot))
    fx, fy = x + ca * .36, y + sa * .36
    m.box("glass", (fx, fy, z + 1.15), (.02, .5, .9), rot, "#2a3a44")
    m.box("plastic", (fx, fy, z + .45), (.02, .4, .25), rot, "#d9d2c0")


def _flagpole(m, x, y, h=6.0):
    """school flag: concrete pad, steel pole, tricolour"""
    z = float(ground(x, y))
    m.box("concrete", (x, y, z + .05), (.7, .7, .1), 0, "#c9c4b8")
    m.tube("metal", [(x, y, z + .1), (x, y, z + h)], .05, 6, "#b9bcc0")
    r = rng(x, y, "flag")
    ph = 0.9
    for i, c in enumerate(("#e8e6e0", "#3a7a4a", "#b83a3a")):      # white, green, red
        zt = z + h - .3 - i * ph / 3
        m.quad("fabric", (x + .05, y - .02, zt), (x + .05 + 1.5, y - .02, zt),
               (x + .05 + 1.5, y - .02, zt - ph / 3), (x + .05, y - .02, zt - ph / 3), c)


# ------------------------------------------------------------------ the build
def build(cell, m, lod):
    sf = _sf(cell)
    dirt = _dirt(cell, sf)

    # ---- worn paths: the 1920s courtyard block between the two streets
    paths = [
        # west gate (Опълченска pavement) across the courtyard to the east side
        ([(1900, 3045), (1910, 3046), (1920, 3048), (1930, 3046), (1940, 3044), (1948, 3043)], 1.6),
        # north from the crossing, stopping before the bakery
        ([(1922, 3048), (1923, 3060), (1924, 3070), (1928, 3074)], 1.3),
        # along the Средна гора side down to the bakery corner
        ([(1948, 3043), (1952, 3052), (1955, 3062), (1957, 3070)], 1.3),
        # Св. Лука: along the north edge of the pitch, up to the school door
        ([(1972, 3044), (1982, 3044), (1992, 3044), (1999, 3044)], 1.5),
        ([(1985, 3044), (1985, 3049)], 1.3),
        # kiosk corner, north bank: from the parking to the kiosk door
        ([(1875, 3185), (1866, 3187), (1858, 3189)], 1.4),
    ]
    for pts, w in paths:
        _worn_path(m, dirt, pts, w)

    if lod >= 1: return                          # far away: only the paths above

    # ---- Св. Лука school strip: flag, flowerbeds by the door
    _flagpole(m, 1983, 3047)
    _flowerbed(m, 1976, 3046, 1.6, .8)
    _flowerbed(m, 1991, 3046, 1.6, .8)

    # ---- kiosk corner: flowerbeds flanking the path
    _flowerbed(m, 1862, 3186, 1.2, .8)
    _flowerbed(m, 1868, 3184, 1.0, .7)

    # ---- canal bank by the bridge: a couple of planted beds on the south strip
    _flowerbed(m, 1884, 3131, 1.4, .8)

    # ---- vending machine by the car wash on Шар планина
    _vending(m, 1816, 3068, 90)


def place(cell):
    g = ground
    # school strip: benches under the windows, bike racks, bins
    yield "furniture/bench", 1978, 3047, g(1978, 3047), 180, 1.0
    yield "furniture/bench", 1988, 3047, g(1988, 3047), 180, 1.0
    yield "furniture/bench", 1996, 3046, g(1996, 3046), 180, 1.0
    yield "furniture/bike_rack", 1992, 3048, g(1992, 3048), 0, 1.0
    yield "furniture/bike_rack", 1995, 3048, g(1995, 3048), 0, 1.0
    yield "furniture/bin_steel", 1981, 3046, g(1981, 3046), 0, 1.0
    # canal banks by the bridge
    yield "furniture/bench", 1882, 3134, g(1882, 3134), 90, 1.0
    yield "furniture/bench", 1887, 3134, g(1887, 3134), 90, 1.0
    yield "furniture/bin_steel", 1885, 3132, g(1885, 3132), 0, 1.0
    yield "furniture/bench", 1928, 3158, g(1928, 3158), 250, 1.0
    yield "furniture/bench", 1934, 3158, g(1934, 3158), 250, 1.0
    # bakery corner
    yield "furniture/bin_steel", 1931, 3093, g(1931, 3093), 0, 1.0
    # kiosk corner
    yield "furniture/bench", 1857, 3189, g(1857, 3189), 0, 1.0
    yield "furniture/bin_steel", 1861, 3188, g(1861, 3188), 0, 1.0