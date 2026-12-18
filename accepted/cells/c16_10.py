"""c16_10 - the "Св. Георги Софийски 3" hospital campus: worn soil paths across the
park „Здраве" and the campus yard, a paved entrance court with flowerbeds at the
lift gate, benches by the crossing on Хан Пресиян, bike rack and info board."""
import math
import shapely
from shapely.geometry import Point, LineString, box as sbox
from ks import D, ground, rng, surfaces, cell_box
from ground.areas import clump, FLOWERS

# ---- the shapes of the cell, in metres (world frame)
CROSS = (1446.6, 423.3)               # uncontrolled crossing on Хан Пресиян
GATE = (1500.8, 447.3)                # lift gate, main campus entrance
PATHS = [                             # worn shortcuts people actually walk
    [CROSS, (1452, 431), (1462, 440), (1476, 446)],
    [GATE, (1512, 452), (1526, 456), (1543, 452)],
    [(1418, 429), (1432, 437), (1448, 443)],
    [(1560, 470), (1548, 480), (1536, 486)],
]
PLAZA = sbox(1494, 442.5, 1508, 452.5)        # entrance court around the gate
BEDS = [sbox(1494.5, 443.0, 1499.5, 445.0), sbox(1502.5, 449.5, 1507.5, 451.5)]
BENCHES = [(1447.0, 419.0, 78.0), (1443.6, 418.2, 100.0)]   # x, y, facing (deg), towards the crossing
RACK, BOARD = (1506.0, 448.0), (1497.0, 445.3)


def _guards(cell):
    """traffic lanes and building footprints - the two things nothing may stand in"""
    near = shapely.box(*D.cells[cell]["bounds"]).buffer(30)
    from ks import roads as RO
    lanes = [RO.line(r).buffer(r["width"] / 2 - .1, cap_style=2) for r in RO.drivable()
             if not r["tunnel"] and not r["bridge"] and RO.line(r).intersects(near)]
    lane = shapely.union_all(lanes or [shapely.Point(1e7, 1e7)])
    hs = shapely.union_all([b.poly().buffer(-.3) for b in D.buildings
                            if b.cell == cell and b.poly().intersects(near)] or [shapely.Point(1e7, 1e7)])
    return lane, hs


def _worn(m, sf, poly, mat="soil", dz=.08, step=2.0):
    """a path polygon laid only where the ground is soft: grass .06, yard 0, wood .06"""
    for k, z in (("grass", dz), ("yard", dz - .06), ("wood", dz)):
        g = sf.get(k)
        if g is None or g.is_empty: continue
        q = poly.intersection(g)
        if not q.is_empty and q.area > .5: m.drape(mat, q, z, step)


def build(cell, m, lod):
    sf = surfaces(cell)
    r = rng(cell, "campus")
    step = 2.0 if lod == 0 else 4.0
    lane, hs = _guards(cell)

    # worn soil paths across the park and the yard
    for pts in PATHS:
        poly = LineString(pts).buffer(.9 if lod == 0 else .7, cap_style=2, join_style=2)
        _worn(m, sf, poly.difference(lane.union(hs)), step=step)

    # paved entrance court at the lift gate (never over pavement that already exists)
    pav = shapely.union_all([sf[k] for k in ("pavement", "path_paved", "carriageway")
                             if sf.get(k) is not None and not sf[k].is_empty])
    beds = shapely.union_all(BEDS)
    court = PLAZA.difference(pav).difference(beds).difference(lane).difference(hs)
    if not court.is_empty and court.area > 2:
        m.drape("paving_slab", court, .13, step)

    # two flowerbeds flanking the gate: soil and flower clumps (nothing tall near lanes)
    for bed in BEDS:
        q = bed.difference(pav).difference(lane.union(hs))
        if q.is_empty or q.area < 2: continue
        m.drape("soil", q, .10, step)
        if lod == 0:
            x0, y0, x1, y1 = q.bounds
            for i in range(max(4, int(q.area * 1.2))):
                x = r.uniform(x0 + .4, x1 - .4); y = r.uniform(y0 + .3, y1 - .3)
                if not q.contains(Point(x, y)): continue
                clump(m, x, y, ground(x, y) + .10, r.uniform(.45, .8), r.uniform(.2, .38), r.choice(FLOWERS))


def place(cell):
    lane, hs = _guards(cell)
    sf = surfaces(cell)
    BLOCK = ("building", "cut", "carriageway", "tram_bed", "water")
    DZ = {"pavement": .13, "path_paved": .13, "cycleway": .13, "grass": .06, "yard": 0.0,
          "wood": .06, "path_unpaved": .02, "parking": 0.0}

    def cls(x, y):
        for k, g in sf.items():
            if g is not None and not g.is_empty and g.covers(Point(x, y)): return k
        return None

    def ok(x, y):
        p = Point(x, y)
        return not lane.contains(p) and not hs.contains(p) and cls(x, y) not in BLOCK

    for x, y, rot in BENCHES:
        if not ok(x, y): continue
        k = cls(x, y)
        yield "furniture/bench", x, y, ground(x, y) + DZ.get(k, 0.0), rot, .95 + .1 * rng(x, y, "b").random()
    for x, y, rot, name in [(*RACK, 0.0, "furniture/bike_rack"), (*BOARD, 90.0, "furniture/info_board")]:
        if not ok(x, y): continue
        k = cls(x, y)
        yield name, x, y, ground(x, y) + DZ.get(k, 0.0), rot, 1.0