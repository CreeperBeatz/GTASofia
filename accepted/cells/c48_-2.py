"""c48_-2  Mladost 1 south-east: the 26-floor glass tower, the BNB cash centre and the
old houses by Боян Дамянов.

What is here: the tower w191143864, the stone BNB w208386712, four ribbon office blocks,
the football pitch, the mapped car park and three grass verges along the streets. The
ground module draws road, pitch and car park; this module adds the pitch fence with its
gate, the secure fence of the BNB, the paved entrance court of the tower with planters,
the shrub rows in the verges, the garden fences of the two little houses and the lamps
and bins the streets never got.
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
           pr=.045, rails=(.5, 1.05), step=.6, clip=None):
    bad = lane.union(bld).buffer(gap)
    ln = LineString(pts)
    n = max(2, int(ln.length / step))
    runs, cur = [], []
    for i in range(n + 1):
        p = ln.interpolate(ln.length * i / n)
        if bad.contains(p) or (clip is not None and not clip.contains(p)):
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
CELL = "c48_-2"
PITCH = [[(7869.32, -1967.05), (7878.27, -1974.73), (7886.2, -1965.3)],
         [(7890.2, -1961.3), (7898.08, -1951.82), (7889.12, -1944.14), (7869.32, -1967.05)]]
BNB = [(8006.6, -1892.6), (7962.5, -1853.1), (7993.8, -1820.6)]
TOWER = [(7835.9, -1935.0), (7868.4, -1963.7)]           # SW facade of w191143864
GARDEN_A = [(7872.5, -1967.5), (7880, -1973), (7885, -1966), (7877, -1961), (7872.5, -1967.5)]
GARDEN_B = [(7834.5, -1946), (7840, -1939), (7835, -1934), (7838, -1931),
            (7832, -1925.5), (7827.5, -1930), (7828.5, -1931), (7822.5, -1937), (7834.5, -1946)]
VERGES = [[(7794.1, -1939.4), (7826.7, -1905.1)],
          [(7832.75, -1898.7), (7865.65, -1864.1)],
          [(7872.2, -1857.2), (7882.9, -1845.9)]]
LAMPS = [(((7889, -2061), (7924, -2025), (7984, -1963), (8002, -1945), (8009, -1937), (8059, -1884)), 36, 4.6, "lights/lamp_steel"),
         (((7835, -1911), (7878, -1863), (7897, -1844), (7905, -1836)), 36, 4.6, "lights/lamp_steel"),
         (((7848, -1785), (7808, -1812), (7740, -1748)), 36, 4.6, "lights/lamp_steel"),
         (((7878, -1863), (7886, -1871), (7954, -1935), (7984, -1963)), 30, 3.0, "lights/lamp_conc"),
         (((7879, -1987), (7824, -1937), (7816, -1930)), 30, 3.0, "lights/lamp_conc"),
         (((7879, -1987), (7882, -1978), (7891, -1967), (7930, -1936)), 30, 3.0, "lights/lamp_conc")]


def build(cell, m, lod):
    if lod >= 2:
        return
    lane, bld = _lane(cell), _bld(cell)
    if lod == 0:
        _path(m, cell, lane, bld, [(7900, -1970), (7915, -1955), (7928, -1942)], 2.6, "gravel", .02)
        # paved entrance court on the SW side of the tower
        p, q = TOWER
        d = (q[0] - p[0], q[1] - p[1])
        L = math.hypot(*d)
        u = (d[0] / L, d[1] / L)
        n = (u[1], -u[0])
        a = (p[0] + n[0] * 2.5, p[1] + n[1] * 2.5)
        b = (q[0] + n[0] * 2.5, q[1] + n[1] * 2.5)
        g = LineString([a, b]).buffer(2.5, cap_style=2).difference(bld).difference(lane).intersection(_box(cell))
        if not g.is_empty:
            m.drape("paving", g, .13, 2)
        for t, side in ((.08, 2.8), (.92, 2.8), (.5, 4.4)):
            x, y = p[0] + u[0] * L * t + n[0] * side, p[1] + u[1] * L * t + n[1] * side
            if not lane.contains(Point(x, y)) and not bld.contains(Point(x, y)):
                m.box("concrete", (x, y, ground(x, y) + .30), (1.5, 1.5, .60), 0)
        # fences: pitch (gate on the SE side), BNB, two gardens
        for pts in PITCH:
            _fence(m, lane, bld, pts, h=1.2, rails=(.4, .85), pr=.04)
        _fence(m, lane, bld, BNB, h=1.8, rails=(.6, 1.2, 1.75), pr=.05, clip=_box(CELL, -.3))
        _fence(m, lane, bld, GARDEN_A, h=1.4)
        _fence(m, lane, bld, GARDEN_B, h=1.4)
    else:
        _path(m, cell, lane, bld, [(7900, -1970), (7915, -1955), (7928, -1942)], 2.6, "gravel", .02, 4)


def place(cell):
    box, lane, bld = _box(cell), _lane(cell), _bld(cell)
    r = rng(cell, "a9")
    out = []
    for pts, step, off, kind in LAMPS:
        for x, y, rot in _row(pts, step, off):
            _put(out, box, lane, bld, kind, x, y, rot)
    # tower court: shrubs in the planters, benches, bin, bike rack
    p, q = TOWER
    d = (q[0] - p[0], q[1] - p[1])
    L = math.hypot(*d)
    u = (d[0] / L, d[1] / L)
    n = (u[1], -u[0])
    for t, side in ((.08, 2.8), (.92, 2.8), (.5, 4.4)):
        x, y = p[0] + u[0] * L * t + n[0] * side, p[1] + u[1] * L * t + n[1] * side
        _put(out, box, lane, bld, "trees/shrub", x, y, r.uniform(0, 360), .60, r.uniform(.9, 1.2))
    for t, off, kind in ((.28, 1.4, "furniture/bench_iron"), (.72, 1.4, "furniture/bench"),
                         (.50, 1.8, "furniture/bin_steel"), (.40, 3.6, "furniture/bike_rack")):
        x, y = p[0] + u[0] * L * t + n[0] * off, p[1] + u[1] * L * t + n[1] * off
        _put(out, box, lane, bld, kind, x, y, math.degrees(math.atan2(u[1], u[0])), .13)
    # shrub rows in the grass verges along the streets
    for line in VERGES:
        for x, y, rot in _row(line, 4.5, 0.0):
            _put(out, box, lane, bld, r.choice(["trees/shrub", "trees/thuja", "trees/shrub_b"]),
                 x, y, rot, 0.0, r.uniform(.8, 1.25))
    # life at the mapped bike racks and by the old houses
    for x, y, kind in ((7843, -1900, "furniture/bin_steel"), (7928, -1901, "furniture/bin_steel"),
                       (7845, -1955, "furniture/bench_iron"), (7900, -1900, "furniture/bench")):
        _put(out, box, lane, bld, kind, x, y, r.uniform(0, 360), .13)
    for x, y, kind in ((7860, -1950, "furniture/container"), (7940, -1900, "furniture/container_green")):
        _put(out, box, lane, bld, kind, x, y, 45 + r.uniform(-6, 6))
    # rest stop on the BNB forecourt, outside the secure fence
    _put(out, box, lane, bld, "furniture/bench_iron", 7957, -1855, 45, .13)
    _put(out, box, lane, bld, "furniture/bin_steel", 7959.5, -1857.5, 0)
    _put(out, box, lane, bld, "furniture/hydrant", 7850, -1930, 0)
    return out