"""c49_-1  Mladost 1 south-east: the business park between Михаил Тенев and the wood.

What is here: the nine-storey glass office w208386810 (Eurotour), the big L-shaped
Polihrom hall r2213287, a row of three small eateries (w405016479/480/477), the
ribbon-window block w336056762 and a shed in its own garden (m2806718392). The ground
module lays the asphalt but nothing else: this module adds the paved entrance court of
the glass office with planters and benches, the worn paths to the hall doors, the
garden fence and the lamps the service roads were never given.
"""
import math
import shapely
from shapely.geometry import LineString, Point, box as sbox
from ks import D, ground, rng, roads as R

# ------------------------------------------------------------------ helpers
def _box(cell, pad=0.0):
    return sbox(*D.cells[cell]["bounds"]).buffer(pad)

def _lane(cell, extra=0.6):
    near = _box(cell, 30)
    u = shapely.union_all([R.line(r).buffer(r["width"] / 2 + extra, cap_style=2)
                           for r in R.drivable() if R.line(r).intersects(near)])
    shapely.prepare(u)
    return u

def _bld(cell):
    near = _box(cell, 12)
    u = shapely.union_all([b.poly() for b in D.buildings if b.poly().intersects(near)])
    shapely.prepare(u)
    return u

def _path(m, cell, lane, bld, pts, w, mat, dz, step=2):
    g = LineString(pts).buffer(w / 2, cap_style=2).difference(bld).difference(lane)
    g = g.intersection(_box(cell))
    if not g.is_empty:
        m.drape(mat, g, dz, step)

def _fence(m, lane, bld, pts, h=1.5, gap=1.0, post="metal_dark", rail="metal_dark",
           pr=.045, rails=(.5, 1.05), step=.6):
    bad = lane.union(bld).buffer(gap)
    ln = LineString(pts)
    n = max(2, int(ln.length / step))
    runs, cur = [], []
    for i in range(n + 1):
        p = ln.interpolate(ln.length * i / n)
        if bad.contains(p):
            if len(cur) > 1:
                runs.append(cur)
            cur = []
        else:
            cur.append((p.x, p.y))
    if len(cur) > 1:
        runs.append(cur)
    for run in runs:
        rl = LineString(run)
        k = max(2, int(rl.length / 2.6) + 1)
        tops = []
        for i in range(k):
            p = rl.interpolate(rl.length * i / (k - 1))
            z = ground(p.x, p.y)
            m.tube(post, [(p.x, p.y, z - .05), (p.x, p.y, z + h)], pr, 6)
            tops.append((p.x, p.y, z))
        for zz in rails:
            m.tube(rail, [(x, y, z + zz) for x, y, z in tops], .04, 6)

def _row(pts, step, off):
    ln = LineString(pts)
    out = []
    s = step * .6
    while s < ln.length - 1:
        p = ln.interpolate(s)
        a = ln.interpolate(max(0., s - 1))
        b = ln.interpolate(min(ln.length, s + 1))
        dx, dy = b.x - a.x, b.y - a.y
        L = math.hypot(dx, dy) or 1
        x, y = p.x - dy / L * off, p.y + dx / L * off
        out.append((x, y, math.degrees(math.atan2(p.y - y, p.x - x))))
        s += step
    return out

def _put(out, box, lane, bld, kind, x, y, rot, pz=0.0, scale=1.0):
    p = Point(x, y)
    if not box.contains(p) or lane.contains(p) or bld.contains(p):
        return
    out.append((kind, x, y, ground(x, y) + pz, rot, scale))

# ------------------------------------------------------------------ the cell
CELL = "c49_-1"
TOWER = [(8003.0, -1799.7), (8023.6, -1756.8)]           # SE facade of w208386810, towards the car park
HALL_B = [(8131, -1691), (8126.5, -1694.7), (8122, -1698.3)]
GARDEN = [(8074.5, -1606.5), (8068, -1600), (8060, -1608.5), (8066, -1615.5), (8074.5, -1606.5)]
LAMPS = [(((8100, -1613), (8063, -1651), (8037, -1679), (8020, -1696)), 30, 3.0, "lights/lamp_conc"),
         (((8030, -1705), (8041, -1707), (8089, -1661)), 30, 3.0, "lights/lamp_conc"),
         (((8089, -1661), (8109, -1668), (8155, -1720)), 30, 3.0, "lights/lamp_conc"),
         (((8037, -1679), (8011, -1653), (8013, -1648), (8052, -1607)), 30, 3.0, "lights/lamp_conc"),
         (((7968, -1770), (8030, -1705)), 36, 4.6, "lights/lamp_steel")]


def build(cell, m, lod):
    if lod >= 2:
        return
    lane, bld = _lane(cell), _bld(cell)
    if lod == 0:
        _path(m, cell, lane, bld, HALL_B, 2.6, "gravel", .02)
        # paved entrance court in front of the glass office
        p, q = TOWER
        d = (q[0] - p[0], q[1] - p[1])
        L = math.hypot(*d)
        u = (d[0] / L, d[1] / L)
        n = (u[1], -u[0])
        a = (p[0] + n[0] * 2.5, p[1] + n[1] * 2.5)
        b = (q[0] + n[0] * 2.5, q[1] + n[1] * 2.5)
        g = LineString([a, b]).buffer(3.0, cap_style=2).difference(bld).difference(lane).intersection(_box(cell))
        if not g.is_empty:
            m.drape("paving", g, .13, 2)
        # planters at the court ends (shrub props go on top from place)
        for t, side in ((.06, 2.6), (.94, 2.6), (.5, 4.6)):
            x, y = p[0] + u[0] * L * t + n[0] * side, p[1] + u[1] * L * t + n[1] * side
            if not lane.contains(Point(x, y)) and not bld.contains(Point(x, y)):
                m.box("concrete", (x, y, ground(x, y) + .30), (1.5, 1.5, .60), 0)
        _fence(m, lane, bld, GARDEN, h=1.4)
    else:
        _path(m, cell, lane, bld, HALL_B, 2.6, "gravel", .02, 4)


def place(cell):
    box, lane, bld = _box(cell), _lane(cell), _bld(cell)
    r = rng(cell, "a9")
    out = []
    for pts, step, off, kind in LAMPS:
        for x, y, rot in _row(pts, step, off):
            _put(out, box, lane, bld, kind, x, y, rot)
    # entrance court: shrubs in the planters, benches and a bin on the paving
    p, q = TOWER
    d = (q[0] - p[0], q[1] - p[1])
    L = math.hypot(*d)
    u = (d[0] / L, d[1] / L)
    n = (u[1], -u[0])
    for t, side in ((.06, 2.6), (.94, 2.6), (.5, 4.6)):
        x, y = p[0] + u[0] * L * t + n[0] * side, p[1] + u[1] * L * t + n[1] * side
        _put(out, box, lane, bld, "trees/shrub", x, y, r.uniform(0, 360), .60, r.uniform(.9, 1.2))
    for t, off, kind in ((.30, 1.6, "furniture/bench_iron"), (.70, 1.6, "furniture/bench"),
                         (.50, 2.0, "furniture/bin_steel"), (.22, 3.4, "furniture/bike_rack")):
        x, y = p[0] + u[0] * L * t + n[0] * off, p[1] + u[1] * L * t + n[1] * off
        _put(out, box, lane, bld, kind, x, y, math.degrees(math.atan2(u[1], u[0])), .13)
    # the eaters' corner: a table and a bin out of the wind on the north side
    for x, y, kind, rot in ((8003, -1666, "furniture/picnic_table", 20),
                            (8005.5, -1668.5, "furniture/bin_steel", 0),
                            (8001.5, -1663.5, "furniture/bench_flat", 110)):
        _put(out, box, lane, bld, kind, x, y, rot)
    for x, y, kind in ((8046, -1726, "furniture/container"), (8049, -1723, "furniture/container_green"),
                       (8126, -1688, "furniture/container")):
        _put(out, box, lane, bld, kind, x, y, 45 + r.uniform(-6, 6))
    # rest stop at the hall's door end of the worn path
    _put(out, box, lane, bld, "furniture/bench_iron", 8120, -1700, 40, .13)
    _put(out, box, lane, bld, "furniture/bin_steel", 8123, -1699, 0)
    _put(out, box, lane, bld, "furniture/hydrant", 8040, -1670, 0)
    return out