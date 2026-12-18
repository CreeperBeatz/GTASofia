"""c57_-11: the school block of zh.k. Dragitsa 2 - OU "Cheornizets Hrabar" yard,
the little playground in the yard between bl. 401A and the service road, and the
park (mapped grove + winding footways) east of Konche Vihrogonche.

Hand-made details on top of the ground modules: rubber playground mat, worn soil
desire lines across the yards, benches under the mapped trees, bins, bike racks.
"""
import math
import shapely
from shapely.geometry import Point, LineString, box as sbox
from shapely.ops import nearest_points
from ks import D, ground, rng, surfaces
from ks import roads as R

# ---- sizes in metres ---------------------------------------------------------
PLAY_BOX = (9704, -3751, 9724, -3733)      # yard patch searched for the playground
PLAY_MIN = 60.0                            # a part of the yard this small is ignored
RUBBER = "#6d8494"                         # dusty blue rubber tiles, sun-faded
SOIL = "#8a7a63"                           # worn earth over grass / yard

_BLOCK = ("building", "cut", "carriageway", "tram_bed", "water")
_DZ = {"pavement": .13, "path_paved": .13, "cycleway": .13, "steps": .13,
       "path_unpaved": .02, "grass": .06, "wood": .06, "playground": .06,
       "pitch": .06, "flowerbed": .06, "yard": .06, "parking": 0.0, "bare": 0.0}


def _cls(sf, x, y):
    p = Point(x, y)
    for k in _BLOCK:
        g = sf.get(k)
        if g is not None and shapely.covers(g, p): return k
    for k, g in sf.items():
        if k in _BLOCK or g is None: continue
        if shapely.covers(g, p): return k
    return None


def _ok(sf, x, y):
    c = _cls(sf, x, y)
    return c is not None and c not in _BLOCK and not R.in_lane(x, y, .25)


def _z(sf, x, y):
    return float(ground(x, y)) + _DZ.get(_cls(sf, x, y), 0.0)


def _play_patch(sf):
    """the biggest free yard part inside PLAY_BOX: the rubber mat of the playground"""
    yard = sf.get("yard")
    if yard is None: return None
    g = yard.intersection(sbox(*PLAY_BOX)).buffer(-0.5)
    parts = [q for q in getattr(g, "geoms", [g]) if q.geom_type == "Polygon" and q.area >= PLAY_MIN]
    if not parts: return None
    return max(parts, key=lambda q: q.area)


def _spots(poly, rad, n, sep, r):
    """n well-spread points at least rad inside poly (copy of the furniture helper)"""
    for rr in (rad, rad * 0.55, rad * 0.25):
        inner = poly.buffer(-rr)
        if inner.is_empty: continue
        x0, y0, x1, y1 = inner.bounds
        step = max(0.7, min(2.0, (x1 - x0) / 10))
        cand = []
        yy = y0 + step / 2
        while yy <= y1:
            xx = x0 + step / 2
            while xx <= x1:
                if inner.contains(Point(xx, yy)): cand.append((xx, yy))
                xx += step
            yy += step
        r.shuffle(cand)
        out = []
        for p in cand:
            if all(math.dist(p, q) > sep for q in out): out.append(p)
            if len(out) == n: break
        if out: return out
    return []


# worn desire lines: yard -> school entrance, service road -> pavilions
_LINES = [LineString([(9724, -3752), (9700, -3742), (9662, -3668), (9652, -3648)]),
          LineString([(9742, -3764), (9724, -3752), (9712, -3744)]),
          LineString([(9652, -3648), (9646, -3636), (9638, -3622)])]

# mapped trees the park benches stand under (wood / grass beside a footway)
_BENCH_TREES = [(9769.0, -3691.9), (9747.8, -3672.5), (9765.2, -3650.0),
                (9731.2, -3631.9), (9767.2, -3698.2)]


def build(cell, m, lod):
    sf = surfaces(cell)
    patch = _play_patch(sf)
    if patch is not None:
        m.drape("rubber", patch, .08, 2.0 if lod == 0 else 4.0, color=RUBBER)
    if lod > 0: return
    # worn earth where people cut across the yards and grass
    for ln in _LINES:
        buf = ln.buffer(1.1)
        for k in ("yard", "grass", "parking", "bare", "path_unpaved"):
            g = sf.get(k)
            if g is None: continue
            cut = buf.intersection(g)
            if cut.is_empty or cut.area < 2: continue
            m.drape("soil", cut, _DZ.get(k, 0.0) + .02, 2.0, color=SOIL)


def place(cell):
    sf = surfaces(cell)
    r = rng("c57_-11", "cell")
    patch = _play_patch(sf)
    if patch is not None:
        sc = 1.0 if patch.area >= 70 else 0.82
        items = [("swing", 0), ("slide", 0)]
        if patch.area >= 70: items.append(("climbing_frame", 0))
        if patch.area >= 55: items.append(("seesaw", 0))
        spots = _spots(patch, 1.7 * sc, len(items), 3.0 * sc, r)
        for (nm, _), (x, y) in zip(items, spots):
            rot = r.uniform(0, 360)
            if nm == "slide":
                ca, sa = math.cos(math.radians(rot)), math.sin(math.radians(rot))
                if not patch.contains(Point(x + ca * 2.2 * sc, y + sa * 2.2 * sc)):
                    rot += 180
            yield "furniture/" + nm, x, y, float(ground(x, y)) + .06, rot, sc
    # school yard: bike racks by the east entrance, bins, one bench
    for x, y in ((9653.0, -3646.0), (9653.0, -3653.0)):
        if _ok(sf, x, y): yield "furniture/bike_rack", x, y, _z(sf, x, y), 0.0, 1.0
    for x, y in ((9651.5, -3643.5), (9651.5, -3656.0)):
        if _ok(sf, x, y): yield "furniture/bin_steel", x, y, _z(sf, x, y), r.uniform(0, 360), 1.0
    if _ok(sf, 9657.0, -3662.0):
        yield "furniture/bench", 9657.0, -3662.0, _z(sf, 9657.0, -3662.0), 180.0, 1.0
    # park: benches under the mapped trees, facing the footway they stand beside
    paved = sf.get("path_paved")
    if paved is not None:
        for tx, ty in _BENCH_TREES:
            q = nearest_points(Point(tx, ty), paved)[1]
            d = math.dist((tx, ty), (q.x, q.y)) or 1.0
            x, y = tx + (q.x - tx) / d * 1.7, ty + (q.y - ty) / d * 1.7
            if not _ok(sf, x, y): continue
            rot = math.degrees(math.atan2(q.y - y, q.x - x))
            yield "furniture/bench", x, y, _z(sf, x, y), rot + r.uniform(-6, 6), 1.0
        for tx, ty in ((9747.8, -3672.5), (9769.0, -3691.9)):
            x, y = tx - 1.6, ty - 1.2
            if _ok(sf, x, y): yield "furniture/bin_steel", x, y, _z(sf, x, y), 0.0, 1.0
    # bike racks by the retail pavilions and by bl. 405
    for x, y, rot in ((9733.0, -3772.0, 0.0), (9754.0, -3766.0, 90.0)):
        if _ok(sf, x, y): yield "furniture/bike_rack", x, y, _z(sf, x, y), rot, 1.0