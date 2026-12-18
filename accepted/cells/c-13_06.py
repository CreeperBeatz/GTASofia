"""Cell c-13_06, Горна баня – североизток: the village park and the worn yard edges.

The mapped park "Парк Горна баня" is a bare lawn in the data: this module lays its
gravel ring walk (south leg along Вечерница, north leg through the trees, an east
loop closing the ring), a gravel plaza where the legs meet with a round flowerbed
in the middle, benches and bins around the plaza and along the south leg, stone
bollards across the north-west trail mouth, and an info board at the south-east
entry by the footway. Between the houses the module adds clothes lines in four
yards, kept out of lanes and footprints (no invented dirt paths: the synthesised
garden fence has no gap for them).
All heights follow ground(x, y); overlays sit 2-4 cm above the grass they cover.
"""
import math
import numpy as np
import shapely
from shapely.geometry import LineString, Point, Polygon
from ks import D, ground, rng

CELL = "c-13_06"
# ---------------------------------------------------------------- park walk (metres, x/y)
PATH_W = 2.4            # gravel ring walk, full width
PLAZA_C = (-4244.5, -290.2)
PLAZA_R = 2.8
# south leg: from the footway entry by Вечерница to the north-west trail mouth
LEG_S = [(-4211.8, -304.8), (-4218.0, -301.5), (-4226.0, -298.2), (-4234.0, -294.6),
         (-4242.0, -291.2), PLAZA_C, (-4252.0, -286.6), (-4258.0, -283.6), (-4263.0, -281.0)]
# north leg: from the plaza up through the trees to the north-east corner
LEG_N = [PLAZA_C, (-4240.0, -278.0), (-4234.0, -266.0), (-4226.0, -256.0), (-4218.0, -249.5), (-4216.5, -248.0)]
# east loop: closes the ring, stays west of the mapped footway strip
LEG_E = [(-4222.0, -299.6), (-4219.5, -290.0), (-4218.0, -278.0), (-4217.5, -266.0), (-4217.0, -256.0), (-4216.5, -250.0)]
# round flowerbed in the middle of the plaza; second bed beside the south leg
BED_C, BED_R = PLAZA_C, 1.6
BED2_C, BED2_R = (-4237.5, -298.3), (2.2, 1.5)
# stone bollards across the north-west trail mouth, 1.4 m apart
BOLLARDS = [(-4264.0, -280.4), (-4262.9, -281.5), (-4261.8, -282.6)]
# benches: three round the plaza (facing it), four along the south leg
BENCH_PLAZA_A = (20.0, 140.0, 260.0)
BENCH_LEG = [(-4228.5, -299.3, 70.0), (-4238.0, -295.2, 70.0), (-4252.0, -288.4, 70.0), (-4260.5, -284.2, 70.0)]
BINS = [(-4242.2, -288.6), (-4214.5, -301.5), (-4264.0, -284.5)]
INFO_BOARD = (-4214.6, -303.5, 315.0)
PICNIC = (-4231.5, -259.0)
# yards whose gate gets a clothes line: id -> road name it faces
YARDS = {"w175071293": "Вечерница", "w175071170": "Равнище", "w175071254": "Вечерница", "w175071205": "Планиница"}
CLOTH = ["#d8d4c6", "#b9c4ae", "#8fa0ad"]          # sun-bleached linen, one dusty green, one faded blue

_DZ_GRASS = .06                                   # what the ground modules lay on grass
OVER = .03                                        # our overlays sit this much above it


def _lane():
    """traffic lanes touching the cell: props and posts must stay out of them"""
    from ks.data import cell_box
    g = cell_box(CELL).buffer(40)
    return shapely.union_all([LineString([p[:2] for p in r["pts"]]).buffer(r["width"] / 2 - .1, cap_style=2)
                              for r in D.roads if not r["tunnel"] and not r["bridge"]
                              and LineString([p[:2] for p in r["pts"]]).intersects(g)])


def _houses():
    from ks.data import cell_box
    g = cell_box(CELL).buffer(40)
    return shapely.union_all([b.poly().buffer(-.3) for b in D.buildings if b.poly().intersects(g)])


def _free(lane, hs, x, y, m=0.0):
    """standing spot allowed: out of lanes, out of footprints, clear of mapped trees"""
    if lane.contains(Point(x, y)) or hs.contains(Point(x, y)): return False
    for t in D.points.get("tree", ()):
        if t["cell"] == CELL and (t["x"] - x) ** 2 + (t["y"] - y) ** 2 < (1.3 + m) ** 2: return False
    return True


def _bed(m, cx, cy, rx, ry):
    """stone kerb ring with soil inside, on the terrain"""
    ell = [(rx * math.cos(a), ry * math.sin(a)) for a in np.linspace(0, 2 * math.pi, 14, endpoint=False)]
    outer = [(cx + px * 1.22, cy + py * 1.22) for px, py in ell]
    inner = [(cx + px, cy + py) for px, py in ell]
    zg = ground(cx, cy)
    m.prism("stone", outer, zg - .05, zg + .16, holes=[inner], top=True, color="#a29b91")
    m.drape("soil", Polygon(inner), .10, 2)


def _paths(m, lod):
    """the gravel ring walk + plaza, draped on the terrain"""
    legs = shapely.union_all([LineString(p).buffer(PATH_W / 2, cap_style=1) for p in (LEG_S, LEG_N, LEG_E)])
    g = shapely.union_all([legs, Point(*PLAZA_C).buffer(PLAZA_R)])
    m.drape("gravel", g, _DZ_GRASS + OVER, 2 if lod == 0 else 4, color="#b7b1a5")
    _bed(m, *BED_C, BED_R, BED_R)
    if lod == 0: _bed(m, *BED2_C, *BED2_R)


def _gate(m, lane, hs, wid, road, lod):
    """a clothes line in the yard beside the gate; no worn path - the synthesised
    garden fence only leaves gate gaps where a mapped path crosses, so an invented
    dirt ribbon would run straight through the fence bars"""
    b = D.by_id.get(wid)
    if b is None: return
    e = [e for e in b["edges"] if e.get("road") == road and e["party"] < .5 and e.get("road_dist", 99) >= 8]
    if not e: return
    e = max(e, key=lambda e: e["len"])
    p, q = b["ring"][e["i"]], b["ring"][(e["i"] + 1) % len(b["ring"])]
    mx, my = (p[0] + q[0]) / 2, (p[1] + q[1]) / 2
    nx, ny = e["normal"]
    d = e["road_dist"]
    a = (mx + nx * 1.2, my + ny * 1.2)                      # gate, just off the wall
    z = (mx + nx * (d - 3.4), my + ny * (d - 3.4))          # kerb side, out of the lane
    if not _free(lane, hs, *z, .5) or not _free(lane, hs, *a): return
    if lod: return
    # clothes line: two posts and a sagging line, turned to lie across the path
    ux, uy = z[0] - a[0], z[1] - a[1]
    L = math.hypot(ux, uy) or 1.0
    ux, uy = ux / L, uy / L
    cx, cy = a[0] + ux * L * .62 - uy * 2.6, a[1] + uy * L * .62 + ux * 2.6
    if not _free(lane, hs, cx, cy, 1.0): return
    r = rng(wid, "line")
    px, py = -uy, ux
    ends = []
    for s in (1, -1):
        x, y = cx + px * s * 1.5, cy + py * s * 1.5
        if not _free(lane, hs, x, y, .3): return
        ends.append((x, y, ground(x, y) + _DZ_GRASS))
    (x0, y0, z0), (x1, y1, z1) = ends[0], ends[1]
    for x, y, zg in ends:
        m.tube("metal_dark", [(x, y, zg), (x, y, zg + 1.9)], .035, 6, color="#6f6a64")
    m.tube("metal_dark", [(x0, y0, z0 + 1.86), ((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2 + 1.76), (x1, y1, z1 + 1.86)],
           .012, 4, color="#8a857c")
    for k in range(2):                                     # two sheets of laundry on the line
        t = .3 + .4 * k
        x, y = x0 + (x1 - x0) * t, y0 + (y1 - y0) * t
        zt = z0 + (z1 - z0) * t + 1.86 - .10 * math.sin(math.pi * t)
        m.quad("fabric", (x - px * .35, y - py * .35, zt), (x + px * .35, y + py * .35, zt),
               (x + px * .30, y + py * .30, zt - .8), (x - px * .30, y - py * .30, zt - .82),
               color=CLOTH[r.randrange(3)])


def build(cell, m, lod):
    lane, hs = _lane(), _houses()
    _paths(m, lod)
    for wid, road in YARDS.items(): _gate(m, lane, hs, wid, road, lod)


def place(cell):
    lane, hs = _lane(), _houses()
    r = rng(CELL, "park")
    for a in BENCH_PLAZA_A:
        x = PLAZA_C[0] + 2.7 * math.cos(math.radians(a))
        y = PLAZA_C[1] + 2.7 * math.sin(math.radians(a))
        if not _free(lane, hs, x, y): continue
        yield "furniture/bench_iron", x, y, ground(x, y) + _DZ_GRASS, a + 180.0, .95 + .1 * r.random()
    for x, y, rot in BENCH_LEG:
        if not _free(lane, hs, x, y): continue
        yield "furniture/bench_iron", x, y, ground(x, y) + _DZ_GRASS, rot, .95 + .1 * r.random()
    for x, y in BINS:
        if not _free(lane, hs, x, y): continue
        yield "furniture/bin_steel", x, y, ground(x, y) + _DZ_GRASS, r.uniform(0, 360), 1.0
    for x, y in BOLLARDS:
        if not _free(lane, hs, x, y): continue
        yield "furniture/bollard", x, y, ground(x, y) + _DZ_GRASS, 0.0, 1.0
    x, y, rot = INFO_BOARD
    if _free(lane, hs, x, y):
        yield "furniture/info_board", x, y, ground(x, y) + _DZ_GRASS, rot, 1.0
    x, y = PICNIC
    if _free(lane, hs, x, y):
        yield "furniture/picnic_table", x, y, ground(x, y) + _DZ_GRASS, r.uniform(0, 90), 1.0