"""Cell c-4_11 - the metro end of the quarter: two subway entrances ("88 СУ Димитър
Попниколов" and "кв. Бузема") with their lifts, Алера 1 and the brick slab, the hall,
and a big fenced construction site to the north-west.

Hand-made details:
  build()  the site fence around the construction plot: steel posts every 2.5 m, a top
           rail, and grey-blue hoarding boards on part of the runs; worn gravel links
           between the two entrance pavilions and their lifts, and a footpath from
           the north face of Алера 1 to the mapped footway.
  place()  benches, bins, a bike rack and an info board around the two entrances,
           container groups by the brick slab.
"""
import math
import shapely
from shapely.geometry import Point, LineString, box as sbox
from shapely.ops import unary_union
from ks import D, ground, rng, surfaces, cell_box
from ks import roads as RO

FENCE_H = 2.0           # site fence height
POST_EVERY = 2.5        # post spacing
BOARD_P = 0.45          # share of runs closed with hoarding boards
WALK_DZ = 0.10

HOARD = "#5e6e78"       # faded blue-grey site boards
HOARD2 = "#6b7a80"
POST_C = "#767c80"

_DZ = {"pavement": 0.13, "path_paved": 0.13, "cycleway": 0.13, "steps": 0.13,
       "path_unpaved": 0.02, "grass": 0.06, "wood": 0.06, "playground": 0.06,
       "pitch": 0.06, "flowerbed": 0.06}
_BLOCK = ("building", "carriageway", "tram_bed", "water")
_NO_stand = _BLOCK + ("pitch", "playground")


def _parts(g):
    if g is None or g.is_empty:
        return
    if g.geom_type == "Polygon":
        yield g
    else:
        for q in getattr(g, "geoms", []):
            yield from _parts(q)


def _drape(m, g, mat, dz, color, step):
    for q in _parts(g):
        if q.area < 0.8:
            continue
        m.drape(mat, q, dz, step, color)


def _lane_union(cell):
    near = sbox(*cell_box(cell).bounds).buffer(60)
    gs = []
    for r in RO.drivable():
        if r.get("tunnel") or r.get("bridge"):
            continue
        ln = RO.line(r)
        if ln.intersects(near):
            gs.append(ln.buffer(r["width"] / 2 + 0.25, cap_style=2))
    return unary_union(gs) if gs else Point(1e9, 1e9)


def _construction_ring(cell):
    for a in D.in_cell("areas", cell):
        if a["kind"] == "landuse=construction":
            return a["ring"]
    return None


def build(cell, m, lod):
    step = 8 if lod == 0 else 16
    bx = cell_box(cell).bounds
    keep = sbox(bx[0] - 1.5, bx[1] - 1.5, bx[2] + 1.5, bx[3] + 1.5)
    sf = surfaces(cell)
    clip = _lane_union(cell)
    for k in ("building", "water"):
        g = sf.get(k)
        if g is not None:
            clip = unary_union([clip, g.buffer(0.25)])
    soft = [g for k in ("pavement", "path_paved", "cycleway", "steps") if (g := sf.get(k)) is not None]
    if soft:
        clip = unary_union([clip, unary_union(soft).buffer(0.15)])

    r = rng(cell, "cellpaths")

    # ---- worn gravel links around the two metro entrances and their lifts,
    #      and a footpath from the north face of Алера 1 to the mapped footway
    for row in (
        [(-2491.8, 743.5), (-2498, 744), (-2506.5, 741), 1.5],
        [(-2487.6, 712.5), (-2491, 709), (-2495, 706.5), 1.5],
        [(-2466, 691), (-2464.5, 699), (-2462, 706), 1.4],
    ):
        g = LineString(row[:-1]).buffer(row[-1] / 2, cap_style=2, join_style=2)
        _drape(m, g.intersection(keep).difference(clip), "gravel", WALK_DZ, "#b6b0a4", step)

    # ---- the construction site fence
    ring = _construction_ring(cell)
    if ring:
        poly = shapely.Polygon(ring).intersection(keep)
        loops = []
        for g in _parts(poly):
            loops.append(list(g.exterior.coords))
        if poly.geom_type in ("LineString", "MultiLineString"):
            loops = [list(g.coords) for g in shapely.get_parts(poly)]
        for loop in loops:
            _fence(m, loop, r, lod)


def _fence(m, loop, r, lod):
    """posts, top rail and hoarding boards along one fence line"""
    every = POST_EVERY if lod == 0 else 5.0
    closed = len(loop) > 2 and math.dist(loop[0], loop[-1]) < 1e-6
    pts = loop[:-1] if closed else loop
    n = len(pts)
    carry = 0.0
    for i in range(n if closed else n - 1):
        a, b = pts[i], pts[(i + 1) % n]
        L = math.dist(a, b)
        if L < 0.2:
            continue
        ux, uy = (b[0] - a[0]) / L, (b[1] - a[1]) / L
        ang = math.degrees(math.atan2(uy, ux))
        za, zb = float(ground(*a)), float(ground(*b))
        s = carry
        while s < L:
            e = min(s + every, L)
            x0, y0 = a[0] + ux * s, a[1] + uy * s
            x1, y1 = a[0] + ux * e, a[1] + uy * e
            z0, z1 = za + (zb - za) * s / L, za + (zb - za) * e / L
            if lod == 0:                                   # post
                m.tube("metal", [(x0, y0, z0), (x0, y0, z0 + FENCE_H)], 0.03, 5, POST_C)
            else:
                m.box("metal", (x0, y0, z0 + FENCE_H / 2), (0.06, 0.06, FENCE_H), rot=ang, color=POST_C)
            seg = math.dist((x0, y0), (x1, y1))
            zm = (z0 + z1) / 2
            if lod == 0:                                   # top rail + one mid rail
                m.tube("metal", [(x0, y0, z0 + FENCE_H - 0.03), (x1, y1, z1 + FENCE_H - 0.03)], 0.02, 4, POST_C)
                m.tube("metal", [(x0, y0, zm + 0.6), (x1, y1, zm + 0.6)], 0.014, 4, POST_C)
            else:
                m.box("metal", ((x0 + x1) / 2, (y0 + y1) / 2, zm + FENCE_H - 0.03),
                      (seg, 0.05, 0.06), rot=ang, color=POST_C)
            if r.random() < (BOARD_P if lod == 0 else BOARD_P * 0.7):     # hoarding board
                m.box("metal", ((x0 + x1) / 2 + ux * 0.02, (y0 + y1) / 2 + uy * 0.02, zm + 0.85),
                      (seg - 0.06, 0.03, 1.7), rot=ang, color=r.choice((HOARD, HOARD2)))
            s = e
        carry = s - L


def _cls(sf, x, y):
    pt = Point(x, y)
    for k in _BLOCK:
        g = sf.get(k)
        if g is not None and shapely.covers(g, pt):
            return k
    for k, g in sf.items():
        if k not in _BLOCK and g is not None and shapely.covers(g, pt):
            return k
    return None


def place(cell):
    sf = surfaces(cell)
    r = rng(cell, "furn")
    out = []

    def put(name, x, y, rot, scale=1.0, allow=None):
        c = _cls(sf, x, y)
        bad = _NO_stand if allow is None else allow
        if c in bad or c is None or RO.in_lane(x, y, 0.35):
            return
        out.append((name, x, y, float(ground(x, y)) + _DZ.get(c, 0.0), rot, scale))

    # ---- entrance 1 "88 СУ": benches, bin, info board on the plaza side
    put("furniture/info_board", -2495.5, 743.5, 105.0)
    put("furniture/bench_iron", -2487.5, 744.5, 180.0)
    put("furniture/bench", -2488.5, 738.0, 200.0)
    put("furniture/bin_steel", -2489.5, 741.5, 0.0)
    put("furniture/bin_steel", -2494.0, 738.0, 90.0)

    # ---- entrance 2 "кв. Бузема": benches, bin, bike rack
    put("furniture/bench_iron", -2483.0, 712.0, 180.0)
    put("furniture/bench", -2484.0, 706.5, 160.0)
    put("furniture/bin_steel", -2485.0, 709.5, 0.0)
    put("furniture/bike_rack", -2482.5, 708.0, 90.0)

    # ---- bins by the two lifts on the west side
    put("furniture/bin_steel", -2505.5, 737.5, 0.0)
    put("furniture/bin_stone", -2513.5, 712.0, 0.0)

    # ---- container groups by the brick slab (north side, out of the lane)
    for (cx, cy), ang in (((-2545, 728.5), 100), ((-2568, 723), 100), ((-2592, 719.5), 100)):
        n = 2 if r.random() < 0.7 else 3
        ox, oy = math.cos(math.radians(ang + 90)), math.sin(math.radians(ang + 90))
        for i in range(n):
            put("furniture/container" if r.random() < 0.8 else "furniture/container_green",
                cx + ox * 1.6 * i, cy + oy * 1.6 * i, ang + r.uniform(-5, 5),
                allow=("building", "carriageway", "water"))
        if r.random() < 0.5:
            put("furniture/trashbag", cx + r.uniform(-1.2, 1.2), cy + r.uniform(-0.8, 0.8),
                r.uniform(0, 360), r.uniform(0.8, 1.1), allow=("building", "carriageway", "water"))

    return out