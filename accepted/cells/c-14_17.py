"""Cell c-14_17 (Suhodol East / Суходол-изток, west half): the service yard of the
Tilcom warehouses.  The hall overrides (doors: false) leave blank walls, so this file
hangs the real loading doors on them: surface-mounted roller shutters in concrete
surrounds at local ground level (the terrain here falls ~4 m across one hall), with
concrete aprons and oil stains where a truck can stand.  Worn gravel tracks link
Среброструй to the docks and to the two small stores; the house plots get clothes
lines.  Nothing tall goes near a carriageway or into a building."""
import math
import numpy as np
import shapely
from shapely.geometry import LineString
from ks import Wall, ground, rng, D

CELL = "c-14_17"
BOX = None                      # set on first build (cell bounds, for clipping)

DOORC = ["#8a8f8c", "#77857b", "#8b8274", "#7c8286", "#96897a", "#6e7a72"]
POSTC = ["#a19d93", "#9b978d", "#a8a49a"]
FABRIC = ("#c9c2b4", "#aeb6bd", "#c4b8a8", "#9aa7a0", "#b9a8a0", "#d3cec2")
DIRT_DARK = ("#b0a48e", "#a89c86")
DIRT_LIGHT = ("#cfc4ac", "#d8ceb8")

# hall walls (ring order, outward normal = (dy, -dx) of p->q) and door stations t [m]
DOCKS = [
    # w244089009, north face onto the service road: no apron, the lane starts 0.5 m out
    ((-4468.9, 1960.8), (-4552.9, 1960.8), [8, 20, 32, 44, 56, 68], 3.6, 4.2, 0.0, False),
    # w244089031 (Топдринкс), south-east face
    ((-4521.5, 1808.9), (-4506.0, 1841.9), [6, 14, 22, 30], 3.2, 3.7, 4.5, True),
    # w532768339, south face (the building crosses into c-13_17: keep t <= 36)
    ((-4443.6, 1914.3), (-4394.6, 1911.1), [5, 15, 25, 35], 3.4, 3.7, 5.0, True),
    # w532768342, west face
    ((-4442.8, 1983.9), (-4444.1, 1935.4), [7, 18, 29, 40], 3.4, 3.7, 4.5, True),
    # m1549621903, north face
    ((-4486.2, 1908.5), (-4522.6, 1908.7), [7, 17, 27], 3.2, 3.7, 4.0, True),
]
# gravel pads under the docks (wall line, t0..t1, depth m) - w244089009 has the lane instead
PADS = [
    ((-4521.5, 1808.9), (-4506.0, 1841.9), 1.0, 35.0, 6.5),
    ((-4443.6, 1914.3), (-4394.6, 1911.1), 0.0, 40.0, 6.5),
    ((-4442.8, 1983.9), (-4444.1, 1935.4), 1.0, 45.0, 6.0),
    ((-4486.2, 1908.5), (-4522.6, 1908.7), 1.0, 32.0, 5.5),
]
# worn tracks: polyline, width, material, tint, dz
PATHS = [
    # from Среброструй round the south of the big hall
    ([(-4455.5, 1932), (-4470, 1927), (-4495, 1923), (-4520, 1920), (-4548, 1918)], 3.0, "gravel", "#b7ac95", 0.13),
    # street -> the two small stores (m1552321904 / m1549621903)
    ([(-4456.5, 1904), (-4465, 1903), (-4476, 1901.5)], 2.2, "gravel", "#b3a891", 0.13),
    # store door -> big hall west end
    ([(-4486, 1911), (-4495, 1913), (-4510, 1916)], 2.0, "gravel", "#b0a58e", 0.13),
]
CLOTHESLINES = [
    ((-4449.0, 1806.5), (-4443.0, 1807.2)),   # south garden of the house on Среброструй
    ((-4479.0, 1894.5), (-4474.5, 1895.0)),   # south of m1552321904
]


def _box():
    global BOX
    if BOX is None:
        BOX = shapely.box(*D.cells[CELL]["bounds"])
    return BOX


def _tint(c, f):
    v = [int(c[i:i + 2], 16) for i in (1, 3, 5)]
    return "#%02x%02x%02x" % tuple(min(255, int(x * f)) for x in v)


# ---------------------------------------------------------------- pieces
def _dock(m, p, q, ts, r, lod, wd=3.4, h=3.7, apron=0.0, canopy=False):
    """Surface-mounted roller doors on a hall wall, sills at the local ground."""
    p = np.asarray(p, float); q = np.asarray(q, float)
    d = q - p; d = d / np.hypot(*d)
    n = np.array([d[1], -d[0]])
    for t in ts:
        c = p + d * t
        gz = float(ground(*(c + n * .4)))
        hw = wd / 2
        vs = .45                                       # sill above the wall's z0
        w = Wall(c - d * hw + n * .02, c + d * hw + n * .02, gz - .35, gz + vs + h + .6)
        col = r.choice(DOORC)
        if lod == 0:
            post = r.choice(POSTC)
            m.block("concrete", w, -.17, vs - .06, .17, h + .24, 0., .14, post)
            m.block("concrete", w, wd, vs - .06, .17, h + .24, 0., .14, post)
            m.block("concrete", w, -.17, vs + h, wd + .34, .17, 0., .14, post)
            k = max(4, int(h / .42)); bh = h / k
            m.panel("pvc", w, 0, vs, wd, h, .05, _tint(col, .82))
            for i in range(k):                        # rolled-steel slats
                m.panel("pvc", w, .03, vs + i * bh + bh * .07, wd - .06, bh * .8, .075,
                        _tint(col, 1.15 if i % 2 else .85))
            m.block("metal_dark", w, 0, vs, wd, .11, .06, .11, "#43474a")
            m.block("metal_dark", w, hw - .12, vs + .2, .24, .06, .08, .13, "#3f4245")
            if canopy:
                m.block("concrete", w, -.35, vs + h + .17, wd + .7, .1, 0., .62, "#a5a199")
        else:
            m.panel("pvc", w, 0, vs, wd, h, .03, col)
            for i in range(1, 4):
                m.panel("pvc", w, 0, vs + h * i / 4 - .02, wd, .04, .05, _tint(col, .7))
        if apron > 0:
            a = shapely.Polygon([c - d * (hw + 1.1), c + d * (hw + 1.1),
                                 c + d * (hw + 1.1) + n * apron, c - d * (hw + 1.1) + n * apron]
                                ).intersection(_box())
            if not a.is_empty and a.area > .5:
                m.drape("concrete", a, .12, 2, "#a9a59d")
                if lod == 0:
                    for _ in range(2):                # oil stains, patched pours
                        s = r.uniform(.4, 1.2)
                        q2 = c + d * r.uniform(-hw - .6, hw + .6) + n * r.uniform(.7, max(.8, apron - .4))
                        m.drape("concrete", shapely.box(q2[0] - s, q2[1] - s * .7, q2[0] + s, q2[1] + s * .7),
                                .14, 2, r.choice(("#8f8b83", "#b6b2aa")))


def _pad(m, p, q, t0, t1, depth, mat="gravel", tint="#b3a88f", dz=.08):
    """Worn gravel pad in front of a dock wall."""
    p = np.asarray(p, float); q = np.asarray(q, float)
    d = q - p; d = d / np.hypot(*d)
    n = np.array([d[1], -d[0]])
    a = shapely.Polygon([p + d * t0, p + d * t1, p + d * t1 + n * depth, p + d * t0 + n * depth]).intersection(_box())
    if not a.is_empty and a.area > .5:
        m.drape(mat, a, dz, 4, tint)


def _ribbon(m, pts, w, mat, tint, dz, step, r, patches, patch_cols):
    """A worn path: the ribbon itself, then a few darker / lighter pours on top."""
    line = LineString(pts)
    g = line.buffer(w / 2, cap_style=1, join_style=1).intersection(_box())
    if g.is_empty:
        return
    m.drape(mat, g, dz, step, tint)
    if not patches or g.is_empty:
        return
    for _ in range(max(2, int(line.length / 14))):
        t = r.random()
        p = line.interpolate(t * line.length)
        s = r.uniform(0.9, 2.2)
        a = r.uniform(0, math.pi)
        ca, sa = math.cos(a), math.sin(a)
        q = [(p.x + s * (dx * ca - dy * sa), p.y + s * (dx * sa + dy * ca))
             for dx, dy in ((-0.5, -0.4), (0.5, -0.5), (0.5, 0.45), (-0.45, 0.5))]
        poly = shapely.Polygon(q).intersection(g)
        if poly.is_empty or poly.area < 0.4:
            continue
        m.drape(mat, poly, dz + 0.03, 2, r.choice(patch_cols))


def _clothesline(m, p0, p1, r):
    (x0, y0), (x1, y1) = p0, p1
    L = math.hypot(x1 - x0, y1 - y0)
    if L < 1.5:
        return
    nx, ny = -(y1 - y0) / L, (x1 - x0) / L
    g0, g1 = ground(x0, y0), ground(x1, y1)
    for (x, y, gz) in ((x0, y0, g0), (x1, y1, g1)):
        m.tube("wood", [(x, y, gz - 0.05), (x, y, gz + 1.9)], 0.05, 6, "#8d7d64")
    pts, n = [], 6
    for i in range(n + 1):
        t = i / n
        x, y = x0 + (x1 - x0) * t, y0 + (y1 - y0) * t
        z = g0 + (g1 - g0) * t + 1.86 - 0.24 * math.sin(math.pi * t)
        pts.append((x, y, z))
    m.tube("metal_dark", pts, 0.012, 4, "#71695f")
    for t in sorted(r.uniform(0.28, 0.72) for _ in range(2)):
        i = min(n - 1, max(0, int(t * n)))
        a, b = pts[i], pts[i + 1]
        f = t * n - i
        top0 = tuple(a[k] + (b[k] - a[k]) * f for k in range(3))
        top1 = tuple(top0[k] + (b[k] - a[k]) * 0.55 for k in range(3))
        drop = r.uniform(0.9, 1.15)
        sway = r.uniform(-0.15, 0.15)
        bot0 = (top0[0] + nx * sway, top0[1] + ny * sway, top0[2] - drop)
        bot1 = (top1[0] + nx * sway, top1[1] + ny * sway, top1[2] - drop + r.uniform(-0.06, 0.06))
        col = r.choice(FABRIC)
        for off in (0.015, -0.015):                  # two faces 3 cm apart, no flicker
            ox, oy = nx * off, ny * off
            m.quad("fabric",
                   (top0[0] + ox, top0[1] + oy, top0[2]),
                   (top1[0] + ox, top1[1] + oy, top1[2]),
                   (bot1[0] + ox, bot1[1] + oy, bot1[2]),
                   (bot0[0] + ox, bot0[1] + oy, bot0[2]), col)


# ---------------------------------------------------------------- build
def build(cell, m, lod):
    if lod > 1:
        return
    r = rng(cell, "yard")
    step = 4 if lod == 0 else 16
    fine = lod == 0
    for p, q, ts, wd, h, apron, canopy in DOCKS:
        _dock(m, p, q, ts, r, lod, wd, h, apron, canopy)
    if fine:
        for p, q, t0, t1, depth in PADS:
            _pad(m, p, q, t0, t1, depth)
    for pts, w, mat, tint, dz in PATHS:
        _ribbon(m, pts, w, mat, tint, dz, step, r, fine, DIRT_DARK + DIRT_LIGHT)
    if fine:
        for p0, p1 in CLOTHESLINES:
            _clothesline(m, p0, p1, r)


# ---------------------------------------------------------------- place
def place(cell):
    r = rng(cell, "place")
    out = []
    # street lamps on the east pavement of Среброструй (arms over the road, west)
    for x, y in ((-4448.6, 2005), (-4449.3, 1960), (-4449.9, 1915), (-4450.6, 1868), (-4455.7, 1812)):
        out.append(("lights/lamp_steel", x, y, ground(x, y) + .13, 180 + r.uniform(-5, 5), 1.0))
    # a van at the big hall's dock, one at the small store
    out.append(("vehicles/ducato", -4520.0, 1962.6, ground(-4520, 1962.6), 180 + r.uniform(-4, 4), 1.0))
    out.append(("vehicles/minivan", -4503.0, 1912.5, ground(-4503, 1912.5), 90 + r.uniform(-6, 6), 1.0))
    # waste by the house and the store
    out.append(("furniture/bin_steel", -4454.8, 1814.2, ground(-4454.8, 1814.2) + .13, 0 + r.uniform(-10, 10), 1.0))
    out.append(("furniture/bin_steel", -4477.0, 1896.3, ground(-4477, 1896.3) + .06, 90 + r.uniform(-10, 10), 1.0))
    # container by the big hall's south-west corner
    out.append(("furniture/container", -4549.0, 1917.5, ground(-4549, 1917.5) + .06, 10 + r.uniform(-6, 6), 1.0))
    # bollards flanking the docks where a truck could swing wide
    for x, y in ((-4518.8, 1811.5), (-4506.5, 1837.7),      # w244089031
                 (-4444.1, 1980.0), (-4445.1, 1940.9),      # w532768342
                 (-4490.2, 1910.0), (-4516.2, 1910.2),      # m1549621903
                 (-4441.2, 1912.7), (-4406.3, 1910.4)):     # w532768339
        out.append(("furniture/bollard", x, y, ground(x, y) + .06, 0, 1.0))
    for n, x, y, z, rot, s in out:
        yield n, x, y, z, rot, s * (0.97 + 0.06 * r.random())