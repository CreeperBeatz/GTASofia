"""c56_-22 - villa quarter, Gorublyane South: Люляк / Борис Рангелов / Детелина.

Old village plots turned into a mixed quarter: single-storey lime-wash houses with
tile roofs, 3-5 floor infill blocks (Б. Рангелов 25/25А, Самоковско шосе 74), a
row of garages and sheds along the Detelina side, two warehouses and a workshop.
What this cell file adds on top of the ground modules:

* worn dirt paths from every house door to the kerb (soil, 9 cm above the yard,
  they simply stop where the pavement starts);
* gravel / concrete aprons in front of the garages, sheds and warehouses;
* three clothes lines stretched between neighbouring houses, with laundry on them;
* two small fenced vegetable plots in the south-east yards;
* place(): benches on the pavement by the 4-5 floor blocks, two green waste
  containers and trash bags by the blocks and the garage cluster, three parked
  vans on the aprons.
"""
import math
import numpy as np
import shapely
from shapely import affinity
from shapely.geometry import Point, box as sbox
from ks import D, ground, rng, surfaces

# ---------------------------------------------------------------- constants
PATH_DZ = 0.09            # worn dirt above the yard (yard 0.06, pavement 0.13)
APRON_DZ = 0.10           # gravel / concrete apron, still under the pavement
PATH_MIN_YARD = 2.0       # no path when the door is already at the pavement
PATH_MAX_YARD = 12.5      # no path across a whole block

# garage / shed / warehouse fronts that get a hard apron: id -> (material, width m)
APRONS = {
    "m2947114059": ("gravel", 3.0), "w1491227890": ("gravel", 3.0),
    "w672919149": ("concrete", 3.5), "w436162932": ("concrete", 3.5),
    "w1491227886": ("gravel", 3.0), "w1491075467": ("gravel", 3.0),
}

# clothes lines between two house walls (nearest points of the two outlines)
LINES = [
    ((9473.1, -5994.4), (9477.6, -5996.1)),   # Люляк 9 <-> Детелина 5
    ((9476.3, -5927.1), (9480.5, -5923.0)),   # Люляк 14 <-> Люляк 12
    ((9553.6, -5910.5), (9550.8, -5907.0)),   # Люляк 3 pair
]
CLOTH = ("#b9b3a6", "#8fa0ad", "#c4b8a0", "#7d8a99", "#a9988a")

# fenced vegetable plots: cx, cy, sx, sy, rot deg
PLOTS = [(9524.5, -5944.5, 5.0, 3.2, 55), (9455.0, -5993.0, 5.0, 3.0, 121)]

# benches on the pavement (door + normal * t, t inside the pavement strip)
BENCHES = [
    (9413.4, -5869.6, 132.0),   # by Б. Рангелов 25А (5 fl)
    (9428.1, -5857.0, 131.0),   # by Б. Рангелов 25 (4 fl)
    (9514.9, -5922.9, 131.0),   # by Люляк 7
    (9416.6, -5986.4, 112.0),   # Люляк x Детелина junction
]


def _open_ground(sf, bs):
    """yard + grass minus buildings and minus the carriageway: free ground."""
    road = shapely.union_all(sf["carriageway"])
    hs = shapely.union_all([b.poly() for b in bs])
    yard = shapely.union_all([sf[k] for k in ("yard", "grass") if k in sf])
    return shapely.difference(yard, hs.buffer(0.3)).difference(road)


def build(cell, m, lod):
    if lod > 0:
        return                                   # far away: the ground modules carry it
    sf = surfaces(cell)
    bs = [b for b in D.buildings if b["cell"] == cell]
    byid = {b["id"]: b for b in bs}
    pave = shapely.union_all(sf["pavement"])
    open_g = _open_ground(sf, bs)

    # ---- worn dirt paths from the doors to the kerb
    for b in bs:
        if b["kind"] not in ("house", "apartments"):
            continue
        e = b.main_edge()
        if not e:
            continue
        ring = b["ring"]
        p0, p1 = ring[e["i"]], ring[(e["i"] + 1) % len(ring)]
        mid = np.array([(p0[0] + p1[0]) / 2, (p0[1] + p1[1]) / 2])
        n = np.array(e["normal"], float)
        n /= np.hypot(*n)
        t0 = None
        for t in np.arange(0.5, PATH_MAX_YARD, 0.5):
            if pave.contains(Point(mid[0] + n[0] * t, mid[1] + n[1] * t)):
                t0 = t
                break
        if t0 is None or t0 < PATH_MIN_YARD:
            continue
        r = rng(b["id"], "path")
        w = 0.9 + 0.5 * r.random()
        end = mid + n * (t0 - 0.7)
        m.ribbon("soil", [tuple(mid), tuple(end)], w, lambda xs, ys: ground(xs, ys) + PATH_DZ)

    # ---- hard aprons in front of the garages, sheds and warehouses
    for bid, (mat, bw) in APRONS.items():
        b = byid.get(bid)
        if not b:
            continue
        g = b.poly().buffer(bw).intersection(open_g)
        if g.is_empty or g.area < 4:
            continue
        m.drape(mat, g, APRON_DZ, 2.0)

    # ---- clothes lines with laundry
    for i, (q1, q2) in enumerate(LINES):
        p1, p2 = Point(*q1), Point(*q2)
        z1 = ground(p1.x, p1.y) + 2.25
        z2 = ground(p2.x, p2.y) + 2.15
        for h in (0.0, 0.35, 0.70):
            m.quad("metal_dark", (p1.x, p1.y, z1 - h), (p1.x, p1.y, z1 - h - 0.05),
                   (p2.x, p2.y, z2 - h - 0.05), (p2.x, p2.y, z2 - h), color="#4d5257")
        r = rng("c56_-22", "line", i)
        d = np.array([p2.x - p1.x, p2.y - p1.y])
        d /= np.hypot(*d)
        wv = np.array([-d[1], d[0]]) * 0.20
        for t in (0.28, 0.55, 0.80):
            x, y = p1.x + (p2.x - p1.x) * t, p1.y + (p2.y - p1.y) * t
            zz = z1 + (z2 - z1) * t - 0.04
            m.quad("fabric",
                   (x - wv[0], y - wv[1], zz), (x + wv[0], y + wv[1], zz),
                   (x + wv[0] + d[0] * .04, y + wv[1] + d[1] * .04, zz - 0.5),
                   (x - wv[0] + d[0] * .04, y - wv[1] + d[1] * .04, zz - 0.5),
                   color=CLOTH[r.randrange(len(CLOTH))])

    # ---- small fenced vegetable plots
    for cx, cy, sx, sy, rot in PLOTS:
        g = affinity.rotate(sbox(-sx / 2, -sy / 2, sx / 2, sy / 2), rot, origin=(0, 0))
        g = affinity.translate(g, cx, cy)
        m.drape("soil", g, 0.08, 1.0)
        ring = list(g.exterior.coords)
        for i in range(len(ring) - 1):
            a, b2 = np.array(ring[i]), np.array(ring[i + 1])
            L = float(np.hypot(*(b2 - a)))
            for k in range(max(1, int(L / 1.2))):
                p = a + (b2 - a) * (k / max(1, int(L / 1.2)))
                m.box("wood", (p[0], p[1], ground(p[0], p[1]) + 0.45), (0.07, 0.07, 0.9),
                      color="#8b765e")
            za, zb = ground(a[0], a[1]), ground(b2[0], b2[1])
            for h in (0.45, 0.85):
                m.quad("metal_dark", (a[0], a[1], za + h), (b2[0], b2[1], zb + h),
                       (b2[0], b2[1], zb + h - 0.03), (a[0], a[1], za + h - 0.03),
                       color="#565b60")


def place(cell):
    for x, y, rot in BENCHES:
        yield "furniture/bench_iron", x, y, ground(x, y) + 0.13, rot, 1.0
    yield "furniture/bin_steel", 9513.8, -5923.9, ground(9513.8, -5923.9) + 0.13, 131.0, 1.0
    # waste containers: behind the 5-fl block on Б. Рангелов and by the Люляк 9 warehouse
    yield "furniture/container_green", 9412.5, -5883.5, ground(9412.5, -5883.5), 42.0, 1.0
    yield "furniture/container_green", 9448.5, -5989.5, ground(9448.5, -5989.5), -29.0, 1.0
    # trash bags by the garage cluster and the warehouse
    for x, y in ((9456.5, -5930.5), (9458.0, -5932.5), (9449.5, -5985.0)):
        yield "furniture/trashbag", x, y, ground(x, y), 0.0, 1.0
    # vans parked on the aprons
    yield "vehicles/ducato", 9449.5, -5984.5, ground(9449.5, -5984.5), 111.0, 1.0
    yield "vehicles/vaz", 9457.0, -5955.5, ground(9457.0, -5955.5), -48.0, 1.0
    yield "vehicles/ducato", 9473.5, -5824.5, ground(9473.5, -5824.5), -49.0, 1.0