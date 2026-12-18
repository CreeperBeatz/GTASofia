"""Cell c-14_18 (Suhodol East / Суходол-изток, east half): the Tilcom hall court and the
little village behind it.  The two hall overrides (doors: false) leave blank walls, so this
file hangs the real doors on them: surface-mounted roller shutters in concrete surrounds at
local ground level (the site falls ~1.7 m across w244089070), with concrete aprons, oil
stains and worn gravel pads where a truck can stand.  The south dock of w244089070 gets
three bays - the middle one squeezed beside the attached office w244089037 - and the east
dock of w532768350 one bay onto the court plus two small shutters into the 3.5 m service
alley between the halls.  Car ruts run along Суходолска towards the yard gates; the village
plots get a tube fence with a gate, ruts down to the track and clothes lines."""
import math
import numpy as np
import shapely
from shapely.geometry import LineString
from ks import Wall, ground, rng, D

CELL = "c-14_18"
BOX = None                      # set on first build (cell bounds, for clipping)

DOORC = ["#8a8f8c", "#77857b", "#8b8274", "#7c8286", "#96897a", "#6e7a72"]
POSTC = ["#a19d93", "#9b978d", "#a8a49a"]
FABRIC = ("#c9c2b4", "#aeb6bd", "#c4b8a8", "#9aa7a0", "#b9a8a0", "#d3cec2")
DIRT_DARK = ("#b0a48e", "#a89c86")
DIRT_LIGHT = ("#cfc4ac", "#d8ceb8")

# hall walls (ring order, outward normal = (dy, -dx) of p->q) and door stations t [m]
DOCKS = [
    # w244089070, south face onto the loading court (the lane w1189428889 ends 4 m out)
    ((-4493.9, 2068.4), (-4438.2, 2065.1), [8, 46], 3.6, 4.0, 5.0, True),
    # middle bay: the attached office w244089037 starts 0.8 m further east - no canopy
    ((-4493.9, 2068.4), (-4438.2, 2065.1), [16], 3.4, 3.8, 5.0, False),
    # w532768350, east face: south bay onto the court ...
    ((-4498.0, 2057.8), (-4496.7, 2086.9), [7], 3.2, 3.6, 4.5, False),
    # ... the two north bays face the 3.5 m alley between the halls - small shutters only
    ((-4498.0, 2057.8), (-4496.7, 2086.9), [15, 23], 1.6, 2.3, 0.0, False),
]
# worn gravel pads (wall line, t0..t1, depth m); kept clear of the lane end caps
PADS = [
    ((-4493.9, 2068.4), (-4438.2, 2065.1), 1.0, 19.0, 5.0),
    ((-4493.9, 2068.4), (-4438.2, 2065.1), 39.0, 51.0, 5.5),
    ((-4498.0, 2057.8), (-4496.7, 2086.9), 3.0, 28.0, 6.0),
]
# concrete forecourt in front of the attached office, between it and the lane
FORE = ((-4474.3, 2052.3), (-4457.1, 2051.3), 1.0, 16.0, 2.2)
# car ruts: polyline, width; dirt on the yard and on the village plots
RUTS = [
    # along Суходолска, from the west service road to the yard gate
    ([(-4548, 2038.2), (-4520, 2038), (-4496, 2037.8)], 1.8),
    ([(-4488, 2037.2), (-4460, 2036.5), (-4430, 2036), (-4412, 2035.5)], 1.8),
    # village: from the plots and the fence gate down to the track
    ([(-4536.5, 2169.8), (-4535.5, 2165), (-4534.8, 2161), (-4534.2, 2158.5)], 1.6),
    ([(-4541.6, 2169.0), (-4541, 2163), (-4540.5, 2158)], 1.6),
    ([(-4554.3, 2173.0), (-4554, 2165), (-4553.8, 2157), (-4553.5, 2151)], 1.6),
]
# tube fence south of m1546722174, 1.6 m off its wall, gate gap between t=9.5 and t=12
FENCE = ((-4543.6, 2178.3), (-4530.7, 2163.8), [(6.9, 9.5), (12.0, 19.4)])
CLOTHESLINES = [
    ((-4536, 2186), (-4531, 2183)),       # north garden of the big plot
    ((-4557, 2186), (-4552.5, 2183.5)),   # north of the west house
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


def _fence(m, p, q, segs):
    """Tube fence along p->q: posts every ~2.5 m, three rails, per segment."""
    p = np.asarray(p, float); q = np.asarray(q, float)
    d = q - p; L = float(np.hypot(*d)); d = d / L
    for a, b in segs:
        ts = [a]; t = a
        while t + 2.5 < b - .3:
            t += 2.5; ts.append(t)
        ts.append(b)
        tops = []
        for t in ts:
            c = p + d * t
            gz = float(ground(*c))
            m.tube("metal_dark", [(c[0], c[1], gz - .05), (c[0], c[1], gz + 1.5)], .045, 6, "#565a5c")
            tops.append((c[0], c[1], gz))
        for i in range(len(ts) - 1):
            x0, y0, z0 = tops[i]; x1, y1, z1 = tops[i + 1]
            for hz in (.5, 1.0, 1.42):
                m.tube("metal_dark", [(x0, y0, z0 + hz), (x1, y1, z1 + hz)], .025, 5, "#63676a")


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
        _pad(m, *FORE, mat="concrete", tint="#a9a59d", dz=.12)
        _fence(m, *FENCE)
        for p0, p1 in CLOTHESLINES:
            _clothesline(m, p0, p1, r)
    for pts, w in RUTS:
        _ribbon(m, pts, w, "gravel", "#9c9078", .13, step, r, fine, DIRT_DARK + DIRT_LIGHT)


# ---------------------------------------------------------------- place
def place(cell):
    r = rng(cell, "place")
    out = []
    # street lamps on the north pavement of Суходолска, arms over the road (south)
    for x, y in ((-4575, 2036.5), (-4545, 2035), (-4515, 2034), (-4485, 2032.2)):
        out.append(("lights/lamp_steel", x, y, ground(x, y) + .13, 270 + r.uniform(-5, 5), 1.0))
    # vans at the south dock of w244089070, on the aprons
    out.append(("vehicles/ducato", -4480.5, 2064.9, ground(-4480.5, 2064.9) + .12, -3.4 + r.uniform(-3, 3), 1.0))
    out.append(("vehicles/minivan", -4448.2, 2062.7, ground(-4448.2, 2062.7) + .12, -3.4 + r.uniform(-4, 4), 1.0))
    # waste: village by the gate, the attached office
    out.append(("furniture/bin_steel", -4538.5, 2167.5, ground(-4538.5, 2167.5) + .06, 20 + r.uniform(-10, 10), 1.0))
    out.append(("furniture/bin_steel", -4465.0, 2049.5, ground(-4465, 2049.5) + .06, 90 + r.uniform(-10, 10), 1.0))
    # containers: one in the hall court, one by the west service road
    out.append(("furniture/container", -4480.0, 2046.2, ground(-4480, 2046.2) + .06, 8 + r.uniform(-6, 6), 1.0))
    out.append(("furniture/container", -4580.0, 2047.0, ground(-4580, 2047) + .06, 65 + r.uniform(-6, 6), 1.0))
    # trees around the village plots
    out.append(("trees/shrub", -4550.0, 2182.0, ground(-4550, 2182), 0, 1.0))
    out.append(("trees/shrub", -4528.0, 2189.5, ground(-4528, 2189.5), 0, 1.1))
    out.append(("trees/shrub", -4560.0, 2170.5, ground(-4560, 2170.5), 0, 0.9))
    # bollards flanking the docks where a truck could swing wide
    for x, y in ((-4490.0, 2067.0), (-4444.1, 2064.2),    # w244089070 south dock
                 (-4496.6, 2061.7), (-4495.6, 2083.7)):   # w532768350 east dock
        out.append(("furniture/bollard", x, y, ground(x, y) + .06, 0, 1.0))
    for n, x, y, z, rot, s in out:
        yield n, x, y, z, rot, s * (0.97 + 0.06 * r.random())