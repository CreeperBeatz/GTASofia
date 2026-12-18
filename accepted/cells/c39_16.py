"""c39_16 - streets and courtyards: the kv. Poduyane slab yards, the Марагидик green strip,
the playground between the slabs and the old village houses of Погледец / Царичина.

Worn desire paths from the blocks to the pavements, a footpath through the green strip,
clothes lines and low fences in the village yards, benches, play equipment, cars by the garages.
Standalone file: helpers are copied in, nothing imported from other cells.
"""
import math
import shapely
from shapely.geometry import LineString, Point, Polygon, box as sbox
from ks import D, ground, rng, surfaces, cell_box
from ks import roads as R

CELL = "c39_16"
BOX = cell_box(CELL)

PATH_DZ = 0.075          # worn dirt above yard/grass (0.06), below pavement (0.13)
PATH_W = 1.9
LINE_H = 1.9

PATH_TARGETS = ["w247407855", "w166205046", "w166204793", "w247408320",
                "w249547236", "w247424249", "w247228340", "w247228292",
                "w247228291", "w247228376", "w247452817"]


def _poly(g):
    return g.geom_type == "Polygon" and g.area > 1e-4


def _strip(m, a, b, w, mat, dz, color=None, bld=None):
    """One worn strip from a to b, draped on the terrain; skipped where a car drives."""
    n = max(2, int(LineString([a, b]).length / 1.0))
    pts = [LineString([a, b]).interpolate(i / n, normalized=True) for i in range(n + 1)]
    run = []
    for p in pts:
        if R.in_lane(p.x, p.y, .55) or not BOX.contains(p) or (bld is not None and bld.covers(p)):
            if len(run) > 1:
                m.drape(mat, LineString(run).buffer(w / 2, cap_style=2, join_style=2), dz, 2, color)
            run = []
        else:
            run.append((p.x, p.y))
    if len(run) > 1:
        m.drape(mat, LineString(run).buffer(w / 2, cap_style=2, join_style=2), dz, 2, color)


def _desire_paths(m, cell):
    """Worn earth from each entrance side of the blocks towards the nearest pavement."""
    sf = surfaces(cell)
    keys = [k for k in ("pavement", "path_paved") if k in sf and not sf[k].is_empty]
    if not keys:
        return
    pave = shapely.union_all([sf[k] for k in keys])
    shapely.prepare(pave)
    polys = [pave] if pave.geom_type == "Polygon" else list(pave.geoms)
    r = rng(cell, "paths")
    bld = sf.get("building")
    for bid in PATH_TARGETS:
        b = D.by_id.get(bid)
        if not b:
            continue
        cx, cy = b["centre"]
        for e in b["edges"]:
            if e.get("road_dist", 99) > 30 or e["len"] < 6:
                continue
            i = e["i"]
            p, q = b["ring"][i], b["ring"][(i + 1) % len(b["ring"])]
            mx, my = (p[0] + q[0]) / 2, (p[1] + q[1]) / 2
            dx, dy = mx - cx, my - cy
            L = math.hypot(dx, dy) or 1.0
            ex, ey = mx + dx / L * 2.6, my + dy / L * 2.6          # a step out from the wall
            E = Point(ex, ey)
            best, bp = 1e9, None
            for g in polys:
                for ring in [g.exterior, *g.interiors]:
                    q2 = ring.interpolate(ring.project(E))
                    if q2.distance(E) < best:
                        best, bp = q2.distance(E), q2
            if bp is None or best > 45 or best < 1:
                continue
            w = PATH_W * r.uniform(.8, 1.15)
            _strip(m, (ex, ey), (bp.x, bp.y), w, "soil", PATH_DZ,
                   "#e3ded2" if r.random() < .5 else "#d9d3c6", bld)


def _clothesline(m, a, b, bld=None):
    (x0, y0), (x1, y1) = a, b
    if R.in_lane(x0, y0, .4) or R.in_lane(x1, y1, .4):
        return
    if bld is not None and (bld.covers(Point(x0, y0)) or bld.covers(Point(x1, y1))):
        return
    z0, z1 = ground(x0, y0), ground(x1, y1)
    for (x, y, z) in ((x0, y0, z0), (x1, y1, z1)):
        m.box("wood", (x, y, z + LINE_H / 2), (.08, .08, LINE_H), 0, "#7a6a52")
    n = 4
    for i in range(n):
        t0, t1 = i / n, (i + 1) / n
        sag = lambda t: -0.22 * math.sin(math.pi * t)
        ax, ay, az = x0 + (x1 - x0) * t0, y0 + (y1 - y0) * t0, z0 + (z1 - z0) * t0 + LINE_H + sag(t0)
        bx, by, bz = x0 + (x1 - x0) * t1, y0 + (y1 - y0) * t1, z0 + (z1 - z0) * t1 + LINE_H + sag(t1)
        m.quad("metal_dark", (ax, ay, az), (bx, by, bz), (bx, by, bz - .03), (ax, ay, az - .03))


def _rail(m, a, b, zz, hh, ang):
    (x0, y0), (x1, y1) = a, b
    L = math.hypot(x1 - x0, y1 - y0)
    if L < .2:
        return
    zm = (ground(x0, y0) + ground(x1, y1)) / 2
    m.box("wood", ((x0 + x1) / 2, (y0 + y1) / 2, zm + zz), (L, .05, hh), ang, "#94826a")


def _garden_fence(m, a, b, h=1.05, bld=None):
    (x0, y0), (x1, y1) = a, b
    L = math.hypot(x1 - x0, y1 - y0)
    if L < 1 or R.in_lane((x0 + x1) / 2, (y0 + y1) / 2, .4):
        return
    ang = math.degrees(math.atan2(y1 - y0, x1 - x0))
    n = max(2, round(L / 2.4))

    def blocked(x, y):
        return R.in_lane(x, y, .35) or (bld is not None and bld.covers(Point(x, y)))

    for i in range(n + 1):
        t = i / n
        x, y = x0 + (x1 - x0) * t, y0 + (y1 - y0) * t
        if blocked(x, y):
            continue
        m.box("wood", (x, y, ground(x, y) + h / 2), (.09, .09, h), ang, "#8a785e")
    for (zz, hh) in ((.35, .12), (.75, .12)):
        run = []
        for i in range(n + 1):
            t = i / n
            x, y = x0 + (x1 - x0) * t, y0 + (y1 - y0) * t
            if blocked(x, y):
                if run:
                    _rail(m, run[0], run[-1], zz, hh, ang)
                run = []
            else:
                run.append((x, y))
        if run:
            _rail(m, run[0], run[-1], zz, hh, ang)


def build(cell, m, lod):
    if lod > 1:
        return
    _desire_paths(m, cell)
    sf = surfaces(cell)
    bld = sf.get("building")

    # footpath through the Марагидик green strip, worn by feet, with a spur to the park edge
    _strip(m, (5978, 1672), (6050, 1651), 2.6, "gravel", PATH_DZ, "#ddd8cc", bld)
    _strip(m, (6012, 1663), (6016, 1676), 2.0, "gravel", PATH_DZ, "#e2ddd2", bld)

    # worn corners at the playground between the slabs
    for (a, b) in (((6040, 1745), (6034, 1737)), ((6046, 1750), (6052, 1744))):
        _strip(m, a, b, 2.4, "gravel", PATH_DZ, "#e0dbd0", bld)

    # clothes lines in the village yards (Погледец, Царичина)
    for (a, b) in (((6147, 1793), (6147, 1787)), ((6167, 1743), (6173, 1741)),
                   ((6143, 1753), (6149, 1751))):
        _clothesline(m, a, b, bld)

    # low fences in front of the village houses along Погледец
    _garden_fence(m, (6163, 1726), (6169, 1724), bld=bld)
    _garden_fence(m, (6167, 1787), (6171, 1787), bld=bld)
    _garden_fence(m, (6191, 1747), (6195, 1745), bld=bld)


def place(cell):
    r = rng(cell, "props")
    sf = surfaces(cell)
    bld = sf.get("building")

    def ok(x, y):
        """Final placement point, or None if the spot is unusable."""
        p = Point(x, y)
        if not BOX.contains(p):
            return None
        if bld is not None and bld.covers(p):
            return None
        if R.in_lane(x, y, .35):
            return None
        return (x, y)

    def z(x, y, extra=.0):
        return ground(x, y) + extra

    # benches: two on the green strip path, one at the playground, three under the slabs
    for (x, y, rot) in ((6005, 1680, 150), (6030, 1656, 165), (6040, 1741, 210),
                        (6117, 1731, 180), (6017, 1753, 90), (6051, 1720, 0)):
        q = ok(x, y)
        if q:
            yield "furniture/bench_iron", q[0], q[1], z(q[0], q[1], .13), rot + r.uniform(-5, 5), 1.0

    # bins
    for (x, y) in ((6006, 1681), (6041, 1742), (6118, 1732)):
        q = ok(x, y)
        if q:
            yield "furniture/bin_steel", q[0], q[1], z(q[0], q[1], .13), r.uniform(0, 360), 1.0

    # playground set between the slabs (mapped area, no equipment in the data)
    q = ok(6040, 1747)
    if q:
        yield "furniture/climbing_frame", q[0], q[1], z(q[0], q[1], .06), 15, 1.0
    q = ok(6049, 1741)
    if q:
        yield "furniture/slide", q[0], q[1], z(q[0], q[1], .06), 195, 1.0

    # fruit trees and shrubs in the village gardens
    for (x, y) in ((6149, 1791), (6187, 1743), (6183, 1785), (6175, 1785)):
        q = ok(x, y)
        if q and not R.in_lane(q[0], q[1], .6):
            yield "trees/fruit", q[0], q[1], z(q[0], q[1], .06), r.uniform(0, 360), r.uniform(.7, 1.0)
    for (x, y) in ((6140, 1746), (6147, 1767), (6151, 1723), (6015, 1730), (6005, 1690)):
        q = ok(x, y)
        if q and not R.in_lane(q[0], q[1], .6):
            yield "trees/shrub", q[0], q[1], z(q[0], q[1], .06), r.uniform(0, 360), r.uniform(.85, 1.2)

    # cars in front of the garage row, nose-in to the sheds
    for i, (x, y) in enumerate(((6140, 1735), (6140.5, 1743), (6139, 1751))):
        q = ok(x, y)
        if q and not R.prop_blocks_lane("vehicles/hatch", q[0], q[1], 0, 1):
            yield ("vehicles/hatch", "vehicles/logan", "vehicles/wagon")[i], q[0], q[1], z(q[0], q[1]), 90.0 + r.uniform(-3, 3), 1.0