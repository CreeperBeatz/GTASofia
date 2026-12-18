"""c38_16 - streets and courtyards around Велчо Атанасов / Марагидик / Рибарица (Poduyane).

Worn dirt paths from the panel and brick blocks to the pavements (desire lines),
clothes lines in the old-house yards, low garden fences along Острец, benches and
playground sets where the blocks meet the green.
Standalone file: helpers are copied in, nothing imported from other cells.
"""
import math
import shapely
from shapely.geometry import LineString, Point, Polygon, box as sbox
from ks import D, ground, rng, surfaces, cell_box
from ks import roads as R

CELL = "c38_16"
BOX = cell_box(CELL)

PATH_DZ = 0.075          # worn dirt a little above yard/grass (0.06), below pavement (0.13)
PATH_W = 1.9             # typical worn width
LINE_H = 1.9             # clothes-line height

# buildings whose doors need a worn path to the pavement
PATH_TARGETS = ["w166204693", "w166204017", "w166205471", "w166203635",
                "w246923156", "w246923157", "w249483429", "w246782613",
                "w249482529", "w249480911", "w166204368", "w245981583"]


def _poly(g):
    return g.geom_type == "Polygon" and g.area > 1e-4


def _pieces(g):
    if _poly(g):
        return [g]
    return [q for q in getattr(g, "geoms", []) if _poly(q)]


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
    """Worn earth from each entrance side of the big blocks towards the nearest pavement."""
    sf = surfaces(cell)
    pave = shapely.union_all([sf[k] for k in ("pavement", "path_paved") if k in sf and not sf[k].is_empty]) \
        if any(k in sf for k in ("pavement", "path_paved")) else None
    if pave is None:
        return
    shapely.prepare(pave)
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
            s = pave.exterior if pave.geom_type == "Polygon" else None
            near = pave.distance(Point(ex, ey))
            if near > 45 or near < 1:
                continue
            # nearest point on the pavement
            best, bp = 1e9, None
            polys = [pave] if pave.geom_type == "Polygon" else list(pave.geoms)
            for g in polys:
                for ring in [g.exterior, *g.interiors]:
                    d = ring.project(Point(ex, ey))
                    q2 = ring.interpolate(d)
                    if q2.distance(Point(ex, ey)) < best:
                        best, bp = q2.distance(Point(ex, ey)), q2
            if bp is None or best > 45:
                continue
            w = PATH_W * r.uniform(.8, 1.15)
            _strip(m, (ex, ey), (bp.x, bp.y), w, "soil", PATH_DZ,
                   "#e3ded2" if r.random() < .5 else "#d9d3c6", bld)


def _pole(m, x, y, h, mat="wood", w=.07):
    z = ground(x, y)
    m.box(mat, (x, y, z + h / 2), (w, w, h), 0, None)


def _clothesline(m, a, b, bld=None):
    """Two wooden poles with a sagging wire between; a real yard fixture."""
    (x0, y0), (x1, y1) = a, b
    if R.in_lane(x0, y0, .4) or R.in_lane(x1, y1, .4):
        return
    if bld is not None and (bld.covers(Point(x0, y0)) or bld.covers(Point(x1, y1))):
        return
    z0, z1 = ground(x0, y0), ground(x1, y1)
    for (x, y, z) in ((x0, y0, z0), (x1, y1, z1)):
        m.box("wood", (x, y, z + LINE_H / 2), (.08, .08, LINE_H), 0, "#7a6a52")
    n = 4
    for i in range(n):                                   # sagging wire in 4 chords
        t0, t1 = i / n, (i + 1) / n
        sag = lambda t: -0.22 * math.sin(math.pi * t)
        ax, ay, az = x0 + (x1 - x0) * t0, y0 + (y1 - y0) * t0, z0 + (z1 - z0) * t0 + LINE_H + sag(t0)
        bx, by, bz = x0 + (x1 - x0) * t1, y0 + (y1 - y0) * t1, z0 + (z1 - z0) * t1 + LINE_H + sag(t1)
        m.quad("metal_dark", (ax, ay, az), (bx, by, bz), (bx, by, bz - .03), (ax, ay, az - .03))


def _garden_fence(m, a, b, h=1.05, bld=None):
    """Low wooden plank fence with posts, along a front garden edge."""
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
    for k, (zz, hh) in enumerate(((.35, .12), (.75, .12))):
        # two rails, split where a post was skipped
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


def _rail(m, a, b, zz, hh, ang):
    (x0, y0), (x1, y1) = a, b
    L = math.hypot(x1 - x0, y1 - y0)
    if L < .2:
        return
    zm = (ground(x0, y0) + ground(x1, y1)) / 2
    m.box("wood", ((x0 + x1) / 2, (y0 + y1) / 2, zm + zz), (L, .05, hh), ang, "#94826a")


def build(cell, m, lod):
    if lod > 1:
        return
    _desire_paths(m, cell)
    sf = surfaces(cell)
    bld = sf.get("building")

    # clothes lines in the old yards south of Марагидик (Марагидик 52-56)
    for (a, b) in (((5919, 1647), (5928, 1646)), ((5934, 1644), (5938, 1644)),
                   ((5925, 1655), (5931, 1653))):
        _clothesline(m, a, b, bld)

    # low garden fences along Острец, in front of the old houses (gap for the drives)
    _garden_fence(m, (5903, 1626), (5909, 1624), bld=bld)
    _garden_fence(m, (5917, 1622), (5925, 1619), bld=bld)
    _garden_fence(m, (5895, 1627), (5899, 1625), bld=bld)

    # a few worn spots at the playground and the parking, where people cut corners
    for (a, b) in (((5848, 1676), (5843, 1683)), ((5902, 1776), (5894, 1772))):
        _strip(m, a, b, 2.4, "gravel", PATH_DZ, "#e0dbd0", bld)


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

    # benches: at the slabs, by the big block, at the playground
    for (x, y, rot) in ((5845, 1679, 300), (5869, 1712, 180), (5890, 1730, 20),
                        (5837, 1762, 120), (5996, 1669, 90), (5876, 1738, 250)):
        q = ok(x, y)
        if q:
            yield "furniture/bench_iron", q[0], q[1], z(q[0], q[1], .13), rot + r.uniform(-5, 5), 1.0

    # bins by the benches
    for (x, y) in ((5838, 1763), (5846, 1681), (5892, 1731)):
        q = ok(x, y)
        if q:
            yield "furniture/bin_steel", q[0], q[1], z(q[0], q[1], .13), r.uniform(0, 360), 1.0

    # playground sets (the areas are mapped; the equipment is not)
    q = ok(5846, 1673)
    if q:
        yield "furniture/slide", q[0], q[1], z(q[0], q[1], .06), 205, 1.0
    q = ok(5852, 1678)
    if q:
        yield "furniture/swing", q[0], q[1], z(q[0], q[1], .06), 25, 1.0
    q = ok(5994, 1673)
    if q:
        yield "furniture/spring_rider", q[0], q[1], z(q[0], q[1], .06), 140, 1.0

    # shrubs at the block corners, planted rows
    for (x, y) in ((5880, 1700), (5870, 1670), (5900, 1680), (5830, 1730), (5960, 1770), (5980, 1760)):
        q = ok(x, y)
        if q:
            yield "trees/shrub", q[0], q[1], z(q[0], q[1], .06), r.uniform(0, 360), r.uniform(.85, 1.2)