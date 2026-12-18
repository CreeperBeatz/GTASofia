"""Cell c-13_17 (Suhodol East / Суходол-изток, east half): the long Топдринкс-style
warehouse hall with its diagonal dock onto the open yard, and the six-storey brick
workshop with a paved forecourt.  The hall override (doors: false) leaves a blank
wall, so the roller doors hang here at local ground level (the yard falls ~2 m along
the face), with a gravel working pad, concrete aprons and bollards.  A worn gravel
track links the dock to the workshop forecourt; benches, bins and a bike rack serve
the six-storey."""
import math
import numpy as np
import shapely
from shapely.geometry import LineString
from ks import Wall, ground, rng, D

CELL = "c-13_17"
BOX = None

DOORC = ["#8a8f8c", "#77857b", "#8b8274", "#7c8286", "#96897a", "#6e7a72"]
POSTC = ["#a19d93", "#9b978d", "#a8a49a"]
DIRT_DARK = ("#b0a48e", "#a89c86")
DIRT_LIGHT = ("#cfc4ac", "#d8ceb8")

# w167324636, the long SE face (ring order; the far end crosses into c-12_17: t <= 78)
DOCK = ((-4258.1, 1792.1), (-4175.7, 1880.6), [20, 32, 44, 56, 68, 76], 3.6, 4.0, 5.0, True)
PAD = ((-4258.1, 1792.1), (-4175.7, 1880.6), 12.0, 84.0, 7.0)
# worn track: dock yard -> six-storey forecourt
PATH = ([(-4240, 1855), (-4260, 1880), (-4280, 1910), (-4292, 1935)], 2.6, "gravel", "#a39478", 0.13)
# workshop forecourt: paving along the west face of m1571521968
FORE = ((-4295.7, 1997.4), (-4297.8, 1940.1), 2.0, 55.0, 6.5)


def _box():
    global BOX
    if BOX is None:
        BOX = shapely.box(*D.cells[CELL]["bounds"])
    return BOX


def _tint(c, f):
    v = [int(c[i:i + 2], 16) for i in (1, 3, 5)]
    return "#%02x%02x%02x" % tuple(min(255, int(x * f)) for x in v)


def _dock(m, p, q, ts, r, lod, wd=3.4, h=3.7, apron=0.0, canopy=False):
    """Surface-mounted roller doors on a hall wall, sills at the local ground."""
    p = np.asarray(p, float); q = np.asarray(q, float)
    d = q - p; d = d / np.hypot(*d)
    n = np.array([d[1], -d[0]])
    for t in ts:
        c = p + d * t
        gz = float(ground(*(c + n * .4)))
        hw = wd / 2
        vs = .45
        w = Wall(c - d * hw + n * .02, c + d * hw + n * .02, gz - .35, gz + vs + h + .6)
        col = r.choice(DOORC)
        if lod == 0:
            post = r.choice(POSTC)
            m.block("concrete", w, -.17, vs - .06, .17, h + .24, 0., .14, post)
            m.block("concrete", w, wd, vs - .06, .17, h + .24, 0., .14, post)
            m.block("concrete", w, -.17, vs + h, wd + .34, .17, 0., .14, post)
            k = max(4, int(h / .42)); bh = h / k
            m.panel("pvc", w, 0, vs, wd, h, .05, _tint(col, .82))
            for i in range(k):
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
                    for _ in range(2):
                        s = r.uniform(.4, 1.2)
                        q2 = c + d * r.uniform(-hw - .6, hw + .6) + n * r.uniform(.7, max(.8, apron - .4))
                        m.drape("concrete", shapely.box(q2[0] - s, q2[1] - s * .7, q2[0] + s, q2[1] + s * .7),
                                .14, 2, r.choice(("#8f8b83", "#b6b2aa")))


def _pad(m, p, q, t0, t1, depth, mat="gravel", tint="#b3a88f", dz=.08):
    p = np.asarray(p, float); q = np.asarray(q, float)
    d = q - p; d = d / np.hypot(*d)
    n = np.array([d[1], -d[0]])
    a = shapely.Polygon([p + d * t0, p + d * t1, p + d * t1 + n * depth, p + d * t0 + n * depth]).intersection(_box())
    if not a.is_empty and a.area > .5:
        m.drape(mat, a, dz, 4, tint)


def _ribbon(m, pts, w, mat, tint, dz, step, r, patches, patch_cols):
    line = LineString(pts)
    g = line.buffer(w / 2, cap_style=1, join_style=1).intersection(_box())
    if g.is_empty:
        return
    m.drape(mat, g, dz, step, tint)
    if not patches:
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


# ---------------------------------------------------------------- build
def build(cell, m, lod):
    if lod > 1:
        return
    r = rng(cell, "yard")
    step = 4 if lod == 0 else 16
    fine = lod == 0
    p, q, ts, wd, h, apron, canopy = DOCK
    _dock(m, p, q, ts, r, lod, wd, h, apron, canopy)
    if fine:
        _pad(m, *PAD)
        # worn dirt where the mapped path_unpaved ends, by the hall's SW corner
        m.drape("gravel", shapely.box(-4287, 1800, -4278, 1807), .12, 2, "#b0a58e")
    _ribbon(m, *PATH[:1], PATH[1], PATH[2], PATH[3], PATH[4], step, r, fine, DIRT_DARK + DIRT_LIGHT)
    if fine:
        # paved forecourt of the six-storey workshop (west face)
        pf, qf, t0, t1, depth = FORE
        pf = np.asarray(pf, float); qf = np.asarray(qf, float)
        d = qf - pf; d = d / np.hypot(*d)
        n = np.array([d[1], -d[0]])
        a = shapely.Polygon([pf + d * t0, pf + d * t1, pf + d * t1 + n * depth, pf + d * t0 + n * depth]).intersection(_box())
        if not a.is_empty and a.area > .5:
            m.drape("paving_slab", a, .13, 2, "#c2beb4")
            for _ in range(3):                        # patched pours
                s = r.uniform(.6, 1.5)
                q2 = pf + d * r.uniform(t0, t1) + n * r.uniform(.8, depth - .5)
                m.drape("paving_slab", shapely.box(q2[0] - s, q2[1] - s * .7, q2[0] + s, q2[1] + s * .7),
                        .15, 2, r.choice(("#b4b0a6", "#cfcbc1")))


# ---------------------------------------------------------------- place
def place(cell):
    r = rng(cell, "place")
    out = []
    # park lamps: two on the workshop forecourt, one in the dock yard
    for x, y, rot in ((-4301.0, 1975.0, 90), (-4301.0, 1948.0, 90), (-4232.0, 1848.0, 0)):
        out.append(("lights/lamp_park", x, y, ground(x, y) + .06, rot + r.uniform(-6, 6), 1.0))
    # workshop forecourt furniture (on the paving)
    out.append(("furniture/bench_iron", -4300.5, 1970.0, ground(-4300.5, 1970) + .13, 90 + r.uniform(-6, 6), 1.0))
    out.append(("furniture/bench_iron", -4300.5, 1952.0, ground(-4300.5, 1952) + .13, 90 + r.uniform(-6, 6), 1.0))
    out.append(("furniture/bin_steel", -4299.5, 1961.0, ground(-4299.5, 1961) + .13, 0 + r.uniform(-12, 12), 1.0))
    out.append(("furniture/bike_rack", -4300.0, 1944.0, ground(-4300, 1944) + .13, 90, 1.0))
    # bollards flanking the dock
    out.append(("furniture/bollard", -4246.2, 1802.9, ground(-4246.2, 1802.9) + .06, 0, 1.0))
    out.append(("furniture/bollard", -4203.9, 1848.3, ground(-4203.9, 1848.3) + .06, 0, 1.0))
    # a van at the dock, parallel to the wall
    out.append(("vehicles/ducato", -4228.2, 1819.0, ground(-4228.2, 1819.0), 47 + r.uniform(-4, 4), 1.0))
    for n, x, y, z, rot, s in out:
        yield n, x, y, z, rot, s * (0.97 + 0.06 * r.random())