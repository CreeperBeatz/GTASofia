"""c08_14: the old "Лагера" camp - staggered rows of long two-floor worker houses from
the 1950s-60s with dirt lanes between them, plus the Sofia water sewage works, a
commercial strip on Kosteneck and the Vládajska reka crossing the north corner.
Yard details: trodden gravel between the rows, pads by the small houses and the works.
Props: parked cars along the lanes, a row of poplars, benches by the canal, lamps."""
import math
import shapely
from shapely.geometry import LineString, Point, box as sbox, Polygon
from ks import D, ground, rng

CAMP = sbox(-198, 1272, -82, 1352)        # the field with the staggered house rows
SMALL = ("w312242788", "w312242790", "w312242783", "w312242786", "m140")
WORKS = "w393288580"                       # sewage works shed


def _bld(cell):
    return shapely.union_all([b.poly() for b in D.in_cell("buildings", cell)])


def _clip(g, cell, pad=.5):
    x0, y0, x1, y1 = D.cells[cell]["bounds"]
    return g.intersection(sbox(x0 + pad, y0 + pad, x1 - pad, y1 - pad))


def build(cell, m, lod):
    step = 4 if lod == 0 else 8
    from ks import roads as R
    bld = _bld(cell).buffer(.4)
    # keep the gravel off the real roads that run through the camp
    lanes = shapely.union_all([R.line(r).buffer(r["width"] / 2 + .4, cap_style=2)
                               for r in R.drivable() if not r["tunnel"] and not r["bridge"]])
    # trodden gravel yard between the camp houses
    yard = _clip(CAMP, cell).difference(bld).difference(lanes)
    if not yard.is_empty:
        m.drape("gravel", yard, dz=.07, step=step)
    # gravel pads round the small houses at the south-west of the camp
    pads = []
    for s in SMALL:
        if s not in D.by_id:
            continue
        p = _clip(Polygon(D.by_id[s].poly().buffer(4.5)), cell)
        if not p.is_empty:
            pads.append(p.difference(bld).difference(lanes))
    pads = shapely.union_all(pads)
    if not pads.is_empty:
        m.drape("gravel", pads, dz=.07, step=step)
    # hard yard by the sewage-works shed and the big warehouse at the north
    for cid in (WORKS, "w392868325", "w312242792"):
        if cid not in D.by_id:
            continue
        p = _clip(Polygon(D.by_id[cid].poly().buffer(5)), cell).difference(bld).difference(lanes)
        if not p.is_empty:
            m.drape("gravel", p, dz=.07, step=step)


def place(cell):
    from ks import roads as R
    bld = _bld(cell)
    r = rng(cell, "props")
    out = []

    def free(x, y, m=.5):
        return not bld.buffer(m).contains(Point(x, y))

    def lamp(x, y, ang):
        if not R.in_lane(x, y) and free(x, y, .3):
            out.append(("lights/lamp_steel", x, y, ground(x, y), ang, 1.0))

    # (parked vehicles are not placed: the shared vehicles module renders broken props)
    # street lamps along bul. Инж. Иван Иванов and Kosteneck
    for line in (LineString([(-67.7, 1380.5), (-61.5, 1386.0), (-25.6, 1403.0)]),
                 LineString([(-21.0, 1337.7), (-64.6, 1372.1), (-67.5, 1375.9)])):
        n = max(1, int(line.length / 32))
        for i in range(n + 1):
            s = min(line.length, 6 + i * line.length / max(1, n))
            p, q = line.interpolate(s), line.interpolate(min(line.length, s + 2))
            dx, dy = q.x - p.x, q.y - p.y
            L = math.hypot(dx, dy) or 1
            nx, ny = -dy / L * 2.7, dx / L * 2.7
            lamp(p.x + nx, p.y + ny, math.degrees(math.atan2(-ny, -nx)))
    # the old row of poplars at the north edge
    row = LineString([(-78.5, 1405.0), (-100.6, 1394.5)])
    for i in range(5):
        p = row.interpolate(i / 4 * row.length)
        x, y = p.x + r.uniform(-.6, .6), p.y + r.uniform(-.6, .6)
        if free(x, y, .5) and not R.in_lane(x, y):
            out.append(("trees/poplar", x, y, ground(x, y), r.uniform(0, 360), r.uniform(.9, 1.2)))
    # trees and shrubs around the camp and along Kosteneck
    for x, y, k in ((-160, 1276, "trees/shrub"), (-135, 1322, "trees/shrub_b"), (-105, 1330, "trees/shrub"),
                    (-88, 1350, "trees/ash"), (-175, 1352, "trees/shrub"), (-196, 1264, "trees/shrub_b"),
                    (-60, 1300, "trees/lime"), (-45, 1290, "trees/shrub"), (-25, 1345, "trees/poplar"),
                    (-70, 1390, "trees/ash"), (-95, 1370, "trees/shrub")):
        if free(x, y, .5) and not R.in_lane(x, y):
            out.append((k, x, y, ground(x, y), r.uniform(0, 360), r.uniform(.8, 1.15)))
    # benches and bins where the lane meets the canal at the north-west
    for x, y, k, rot in ((-152, 1360, "furniture/bench_iron", 45), (-149, 1357, "furniture/bin_steel", 0),
                         (-138, 1338, "furniture/bench", 60)):
        if free(x, y, .4) and not R.in_lane(x, y):
            out.append((k, x, y, ground(x, y), rot, 1.0))
    # a container by the works
    if free(-14, 1368, .5) and not R.in_lane(-14, 1368):
        out.append(("furniture/container", -14, 1368, ground(-14, 1368), 35, 1.0))
    return out