"""c24_23 - Vazrazhdane East: the old low quarter between bul. Slivnitsa and the
Rodopi street. Pre-war houses with front gardens, small co-op blocks, a kindergarten
and the parking behind the Slivnitsa shops. The generic modules build walls, roads and
trees; this file adds what only a person who walks here knows:

- worn dirt footpaths from the pavement to each house front door
- clothes lines with laundry in the side yards
- the kindergarten playground: metal fence, sandbox, flower beds
- benches under the trees of Timok street and by the bus stop
- bins by the Slivnitsa shop doors, bike racks by the kindergarten and the shops

lod 0 only; far levels get none of it.
"""
import math
import shapely
from shapely.geometry import Point, LineString, Polygon
from shapely.ops import nearest_points
from ks import D, ground, surfaces, rng
from ks import roads as R

CELL = "c24_23"

# ---------------------------------------------------------------- helpers
def _sf():
    return surfaces(CELL)


def _cls(sf, x, y):
    p = Point(x, y)
    for k in ("building", "cut", "carriageway", "water"):
        g = sf.get(k)
        if g is not None and shapely.covers(g, p):
            return k
    for k, g in sf.items():
        if g is not None and shapely.covers(g, p):
            return k
    return None


_DZ = {"pavement": .13, "path_paved": .13, "grass": .06, "yard": .06, "wood": .06,
       "playground": .06, "flowerbed": .06, "path_unpaved": .02, "parking": 0.0}


def _z(x, y, sf):
    return float(ground(x, y)) + _DZ.get(_cls(sf, x, y), .06)


def _free(x, y, sf, margin=.4):
    """standing spot check: not in a building, not in a traffic lane"""
    if _cls(sf, x, y) in ("building", "cut", "carriageway", "water"):
        return False
    return not R.in_lane(x, y, margin)


def _house(sf, hid):
    """front-door point of a building: middle of its main edge"""
    b = D.by_id[hid]
    e = b.main_edge()
    if not e:
        return None
    Rr = b.ring
    p, q = Rr[e["i"]], Rr[(e["i"] + 1) % len(Rr)]
    return ((p[0] + q[0]) / 2, (p[1] + q[1]) / 2)


def _pav_edge(sf):
    g = sf.get("pavement")
    if g is None:
        return None
    return [LineString(part.exterior.coords) for part in getattr(g, "geoms", [g])
            if part.geom_type == "Polygon"]


# houses that get a worn path from the pavement to the door
PATH_HOUSES = ["w385179435", "w385179404", "w385179418", "w431573727", "w385179425",
               "w385179409", "w385179417", "w385179422", "w385177259", "w385179411",
               "w385179395", "w385179429", "w385176859"]

# clothes lines in side yards (x, y, length, bearing deg)
CLOTHES = [(3020.5, 3156.5, 6.0, 100.0), (3044.0, 3156.0, 5.0, 75.0),
           (3051.5, 3159.5, 6.0, 15.0), (3073.0, 3141.5, 5.5, 105.0)]

# kindergarten playground fence ring (counter-clockwise), gate gap on the south side;
# it keeps clear of the small shed m2304823167 on the west and of Timok 11А on the east
KY_FENCE = [(3039.5, 3176.8), (3073.0, 3183.6), (3075.0, 3164.5), (3042.0, 3161.5)]
KY_SANDBOX = [(3058.0, 3167.5), (3063.0, 3168.5), (3062.4, 3172.0), (3057.4, 3171.0)]
KY_BEDS = [[(3044.0, 3175.4), (3050.0, 3176.7), (3049.6, 3178.2), (3043.6, 3176.9)],
           [(3064.0, 3179.4), (3070.0, 3180.8), (3069.6, 3182.2), (3063.6, 3180.8)]]


# ---------------------------------------------------------------- pieces
def _worn_paths(m, sf, pav):
    """thin dirt strips people actually walk, pavement edge -> front door"""
    if not pav:
        return
    for hid in PATH_HOUSES:
        d = _house(sf, hid)
        if not d:
            continue
        best, bd = None, 1e9
        for L in pav:
            q = nearest_points(Point(*d), L)[1]
            dist = math.hypot(q.x - d[0], q.y - d[1])
            if dist < bd:
                best, bd = (q.x, q.y), dist
        if best is None or not (2.5 < bd < 15.0):
            continue
        # stop half a metre short of the wall so no vertex lands inside the building
        n = math.hypot(best[0] - d[0], best[1] - d[1])
        ex, ey = d[0] + (best[0] - d[0]) / n * .5, d[1] + (best[1] - d[1]) / n * .5
        # a couple of steps of direction noise, so it reads worn and not drawn
        r = rng(hid, "path")
        mx = (best[0] + ex) / 2 + r.uniform(-.8, .8)
        my = (best[1] + ey) / 2 + r.uniform(-.8, .8)
        m.ribbon("soil", [best, (mx, my), (ex, ey)], .9,
                 lambda xs, ys: ground(xs, ys) + .02, "#a99e88")


def _fence_run(m, p0, p1, h=1.0, post="concrete", gate=None, r=None):
    """line of posts with two wire rails; gate = (u0, u1) fraction of the run left open"""
    L = math.hypot(p1[0] - p0[0], p1[1] - p0[1])
    if L < .5:
        return
    n = max(2, int(round(L / 2.4)))
    u = [i / n for i in range(n + 1)]
    if gate:
        u = [t for t in u if not (gate[0] <= t <= gate[1])]
    prev = None
    for t in u:
        x, y = p0[0] + (p1[0] - p0[0]) * t, p0[1] + (p1[1] - p0[1]) * t
        z = float(ground(x, y))
        if post == "concrete":
            m.box("concrete", (x, y, z + h / 2), (.1, .1, h), rot=math.degrees(math.atan2(p1[1] - p0[1], p1[0] - p0[0])), color="#b0aca0")
        else:
            m.tube("metal", [(x, y, z), (x, y, z + h)], .028, 5, "#6e7a72")
        if prev is not None:
            for hh in (.35, .62, .9):
                m.tube("metal_dark", [(prev[0], prev[1], prev[2] + h * hh), (x, y, z + h * hh)], .006, 4, "#57554f")
        prev = (x, y, z)


def _clothes_lines(m):
    """two wooden posts and a sagging line, a few pieces of laundry"""
    for i, (x, y, L, ang) in enumerate(CLOTHES):
        if not _free(x, y, _sf_cache, .2):
            continue
        r = rng("cloth", i)
        ca, sa = math.cos(math.radians(ang)), math.sin(math.radians(ang))
        x1, y1 = x + ca * L, y + sa * L
        z0, z1 = float(ground(x, y)), float(ground(x1, y1))
        for (px, py, pz) in ((x, y, z0), (x1, y1, z1)):
            m.tube("wood", [(px, py, pz), (px, py, pz + 2.2)], .035, 5, "#86643f")
        mx, my = (x + x1) / 2, (y + y1) / 2
        mz = (z0 + z1) / 2 + 2.02
        m.tube("metal_dark", [(x, y, z0 + 2.18), (mx, my, mz), (x1, y1, z1 + 2.18)], .008, 4, "#3f3e3a")
        for k in range(r.randint(2, 4)):            # laundry: plain hanging cloths
            t = .2 + .6 * r.random()
            lx, ly = x + (x1 - x) * t, y + (y1 - y) * t
            lz = z0 + (z1 - z0) * t + 2.18 - .02
            w, h = r.uniform(.5, .9), r.uniform(.6, 1.1)
            col = r.choice(["#c8c2b4", "#9db2c0", "#b8564a", "#d9c9a8", "#7c8894"])
            m.quad("fabric", (lx - w / 2 * sa, ly + w / 2 * ca, lz),
                   (lx + w / 2 * sa, ly - w / 2 * ca, lz),
                   (lx + w / 2 * sa - .05 * ca, ly - w / 2 * sa - .05 * sa, lz - h),
                   (lx - w / 2 * sa - .05 * ca, ly + w / 2 * sa - .05 * sa, lz - h), color=col)


def _kindergarten(m):
    """playground: metal fence with a gate, sandbox with boards, two flower beds"""
    ring = KY_FENCE
    for i in range(len(ring)):
        p, q = ring[i], ring[(i + 1) % len(ring)]
        gate = None
        if i == 2:                                  # south side: the gate
            gate = (.38, .62)
        _fence_run(m, p, q, h=1.9, post="metal", gate=gate)
    m.shape("sand", Polygon(KY_SANDBOX), z=lambda xs, ys: ground(xs, ys) + .07)
    n = len(KY_SANDBOX)
    for i in range(n):
        p, q = KY_SANDBOX[i], KY_SANDBOX[(i + 1) % n]
        L = math.hypot(q[0] - p[0], q[1] - p[1])
        m.box("wood", ((p[0] + q[0]) / 2, (p[1] + q[1]) / 2,
                       float(ground((p[0] + q[0]) / 2, (p[1] + q[1]) / 2)) + .16),
              (L, .12, .22), rot=math.degrees(math.atan2(q[1] - p[1], q[0] - p[0])), color="#86643f")
    for bed in KY_BEDS:
        m.shape("soil", Polygon(bed), z=lambda xs, ys: ground(xs, ys) + .09)
        m.shape("grass", Polygon(bed).buffer(-.3), z=lambda xs, ys: ground(xs, ys) + .13)
        r = rng("bed", tuple(bed[0]))
        for _ in range(24):                       # a few flowers over the soil
            t, s = r.random(), r.random()
            x = bed[0][0] + (bed[1][0] - bed[0][0]) * t + (bed[3][0] - bed[0][0]) * s
            y = bed[0][1] + (bed[1][1] - bed[0][1]) * t + (bed[3][1] - bed[0][1]) * s
            z = float(ground(x, y)) + .13
            h = r.uniform(.15, .3)
            col = r.choice(["#b8564a", "#c8a03c", "#8a5f96", "#c07890", "#d0d0c8"])
            m.quad("flat", (x - .09, y, z), (x + .09, y, z), (x + .06, y, z + h), (x - .06, y, z + h), color=col)


def build(cell, m, lod):
    if lod > 0 or cell != CELL:
        return
    global _sf_cache
    _sf_cache = _sf()
    _worn_paths(m, _sf_cache, _pav_edge(_sf_cache))
    _clothes_lines(m)
    _kindergarten(m)


_sf_cache = {}


# ---------------------------------------------------------------- props
def place(cell):
    if cell != CELL:
        return
    sf = _sf()
    r = rng(CELL, "place")

    # kindergarten playground equipment, on the sand and grass inside the fence
    for name, x, y, rot in (("furniture/slide", 3048.0, 3174.5, 200.0),
                            ("furniture/swing", 3062.0, 3175.5, 160.0),
                            ("furniture/climbing_frame", 3069.0, 3178.5, 250.0),
                            ("furniture/spring_rider", 3054.0, 3175.0, 90.0),
                            ("furniture/seesaw", 3066.0, 3172.0, 115.0)):
        if _free(x, y, sf):
            yield name, x, y, _z(x, y, sf), rot, 1.0

    # benches: under the trees of Timok street, on the pavement
    pav = _pav_edge(sf) or []
    spots = []
    for L in pav:
        for s in range(0, int(L.length), 4):
            q = L.interpolate(s)
            if 3010 < q.x < 3135 and 3138 < q.y < 3162 and _free(q.x, q.y, sf, .3):
                spots.append((q.x, q.y))
    for i, (x, y) in enumerate(spots[::3][:6]):
        yield "furniture/bench_iron", x, y, _z(x, y, sf), r.uniform(0, 360), .95 + .1 * r.random()

    # one bench by the bus stop (пл. Лъвов мост), a few metres east of the sign
    bx, by = 3034.0, 3065.0
    if _free(bx, by, sf):
        yield "furniture/bench_iron", bx, by, _z(bx, by, sf), 265.0, 1.0

    # bins by the Slivnitsa shop doors
    for hid in ("w385179432", "w385179433", "w385179419"):
        d = _house(sf, hid)
        if not d:
            continue
        best = None
        for L in pav:
            q = nearest_points(Point(*d), L)[1]
            if best is None or math.hypot(q.x - d[0], q.y - d[1]) < math.hypot(best[0] - d[0], best[1] - d[1]):
                best = (q.x, q.y)
        if best:
            x = best[0] + (d[0] - best[0]) * .45
            y = best[1] + (d[1] - best[1]) * .45
            if _free(x, y, sf):
                yield "furniture/bin_steel", x, y, _z(x, y, sf), r.uniform(0, 360), 1.0

    # bike racks: kindergarten gate and the shops
    for x, y, rot in ((3058.5, 3162.0, 0.0), (3031.0, 3083.5, 90.0)):
        if _free(x, y, sf):
            yield "furniture/bike_rack", x, y, _z(x, y, sf), rot, 1.0