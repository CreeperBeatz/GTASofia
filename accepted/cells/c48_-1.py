"""c48_-1  Mladost 1 south-east edge: the warehouse and garage belt north of Михаил Тенев.

What is here: one big sawtooth warehouse (w224203502), a long row of garages (w224203427),
a three-storey office (w166110412), two sheds in a little garden (m2791418301 + m2792118308)
and four 4 m service roads. The ground module leaves all of it bare gravel and grass:
this module adds the worn paths the lorries actually use, the paved forecourt in front of
the office, the garden fence and the street furniture the service roads never got
(no light_pole points are mapped here at all).
"""
import math
import shapely
from shapely.geometry import LineString, Point, box as sbox
from ks import D, ground, rng, roads as R

# ------------------------------------------------------------------ helpers
def _box(cell, pad=0.0):
    return sbox(*D.cells[cell]["bounds"]).buffer(pad)

def _lane(cell, extra=0.6):
    """drivable lanes a bit wider than the checker uses, so nothing lands on asphalt"""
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
    """posts + rails along pts; runs that fall in a lane or a building are skipped"""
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
    """points every `step` m along pts, offset `off` m to the left; rot faces the line"""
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
CELL = "c48_-1"
OFFICE = [(7995.3, -1678.8), (7970.2, -1655.8)]          # facade edge facing w15241971
HALL_SW = [(7776, -1719), (7781, -1724), (7786, -1729)]  # worn path to the warehouse door
GARDEN = [(7909, -1700), (7912, -1694), (7916, -1690), (7922, -1686),
          (7927, -1690), (7928, -1695), (7924, -1699), (7919, -1702), (7915, -1704), (7909, -1700)]
LAMPS = [(((7853, -1638), (7911, -1694), (7915, -1695)), 30, 3.0, "lights/lamp_conc"),
         (((7915, -1695), (7923, -1692), (7966, -1644)), 30, 3.0, "lights/lamp_conc"),
         (((7897, -1592), (7853, -1638), (7775, -1721)), 32, 3.0, "lights/lamp_conc"),
         (((8030, -1705), (8020, -1696), (7966, -1644), (7912, -1591)), 34, 3.2, "lights/lamp_steel"),
         (((7968, -1770), (7975, -1777), (7997, -1800)), 26, 3.2, "lights/lamp_steel"),
         (((7905, -1836), (7968, -1770), (8030, -1705)), 36, 4.6, "lights/lamp_steel")]


def build(cell, m, lod):
    if lod >= 2:
        return
    lane, bld = _lane(cell), _bld(cell)
    if lod == 0:
        # worn gravel where the wheels go, paved forecourt in front of the office
        _path(m, cell, lane, bld, HALL_SW, 3.0, "gravel", .02)
        _path(m, cell, lane, bld, [(7962, -1766), (7948, -1752), (7934, -1739)], 2.6, "gravel", .02)
        # worn path from the glass tower's north-west facade to the service road
        _path(m, cell, lane, bld, [(7986.5, -1750), (7991, -1756), (7996, -1762)], 2.4, "gravel", .02)
        p, q = OFFICE
        d = (q[0] - p[0], q[1] - p[1])
        L = math.hypot(*d)
        u = (d[0] / L, d[1] / L)
        n = (u[1], -u[0])
        a = (p[0] + n[0] * 2.0, p[1] + n[1] * 2.0)
        b = (q[0] + n[0] * 2.0, q[1] + n[1] * 2.0)
        g = LineString([a, b]).buffer(2.0, cap_style=2).difference(bld).difference(lane).intersection(_box(cell))
        if not g.is_empty:
            m.drape("paving", g, .13, 2)
        # garden fence round the two sheds (the service road cuts through: runs skip it)
        _fence(m, lane, bld, GARDEN, h=1.5)
        # transformer box by the sheds
        x, y = 7936, -1682
        if not lane.contains(Point(x, y)) and not bld.contains(Point(x, y)):
            z = ground(x, y)
            m.box("concrete", (x, y, z + 1.1), (2.2, 1.6, 2.2), 45)
            m.tube("metal", [(x, y, z + 2.2), (x, y, z + 2.5)], .05, 6)
    else:
        _path(m, cell, lane, bld, HALL_SW, 3.0, "gravel", .02, 4)
        _path(m, cell, lane, bld, [(7962, -1766), (7948, -1752), (7934, -1739)], 2.6, "gravel", .02, 4)
        _path(m, cell, lane, bld, [(7986.5, -1750), (7991, -1756), (7996, -1762)], 2.4, "gravel", .02, 4)


def place(cell):
    box, lane, bld = _box(cell), _lane(cell), _bld(cell)
    r = rng(cell, "a9")
    out = []
    for pts, step, off, kind in LAMPS:
        for x, y, rot in _row(pts, step, off):
            _put(out, box, lane, bld, kind, x, y, rot)
    # forecourt life in front of the office
    p, q = OFFICE
    d = (q[0] - p[0], q[1] - p[1])
    L = math.hypot(*d)
    u = (d[0] / L, d[1] / L)
    n = (u[1], -u[0])
    for t, off, kind in ((.30, 1.2, "furniture/bench_iron"), (.68, 1.2, "furniture/bench"),
                         (.48, 1.6, "furniture/bin_steel"), (.10, 1.4, "furniture/bike_rack")):
        x, y = p[0] + u[0] * L * t + n[0] * off, p[1] + u[1] * L * t + n[1] * off
        _put(out, box, lane, bld, kind, x, y, math.degrees(math.atan2(n[1], n[0])), .13)
    # waste containers by the warehouse and the office
    for x, y, kind in ((7944, -1702, "furniture/container"), (7947.5, -1699, "furniture/container_green"),
                       (7978, -1648, "furniture/container")):
        _put(out, box, lane, bld, kind, x, y, 45 + r.uniform(-6, 6))
    _put(out, box, lane, bld, "furniture/hydrant", 7930, -1680, 0)
    return out