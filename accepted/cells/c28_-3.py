"""Cell c28_-3 (the Hotel ZOO / tower / St. Lazar hospital block between
Simeonovsko shose and Loven park): two faded pole billboards on the boulevard,
a galvanised hoarding along the construction site's street edge, a hospital
forecourt with benches, bins and bollards, and the oil drums and tyre stacks
of the auto-repair strip on the park edge."""
import math
import shapely
from shapely.geometry import Polygon, Point
from ks import ground, rng
from ks import roads as R

# ------------------------------------------------------------------ billboards (D.points billboard, support=pole)
# (x, y, angle of the panel's long side deg, side of the panel that faces the road)
BBS = ((3919.78, -2197.31, 86.0, 1), (3954.89, -2188.17, 85.0, -1))
BB_L, BB_H = 6.0, 2.5         # panel size
BB_CZ = 4.85                  # panel centre above ground
BB_POST = 1.7                 # post offset from centre along the panel
BB_BEHIND = .22               # posts stand this far behind the panel


def _billboard(m, lod, r, x0, y0, rot, side):
    z0 = float(ground(x0, y0))
    a = math.radians(rot)
    ux, uy = math.cos(a), math.sin(a)          # along the panel
    nx, ny = side * uy, -side * ux             # front normal (towards the road)
    px, py = -nx * BB_BEHIND, -ny * BB_BEHIND  # post line offset
    sides = 6 if not lod else 4
    for s in (-BB_POST, BB_POST):
        qx, qy = x0 + s * ux + px, y0 + s * uy + py
        m.tube("metal_dark", [(qx, qy, z0 - .2), (qx, qy, z0 + BB_CZ + .15)], .1, sides, "#6d7073")
        m.box("concrete", (qx, qy, z0 + .1), (.5, .5, .32), rot, "#9d998f", bottom=False)
    m.box("metal", (x0, y0, z0 + BB_CZ), (BB_L, .1, BB_H), rot, "#a5a094")
    if not lod:
        for h in (BB_CZ - .85, BB_CZ + .85):   # struts between the posts
            m.tube("metal_dark", [(x0 - BB_POST * ux + px, y0 - BB_POST * uy + py, z0 + h),
                                  (x0 + BB_POST * ux + px, y0 + BB_POST * uy + py, z0 + h)], .04, 4, "#6d7073")
        # faded remnants of old advertisements, no logos, no text
        for u, v, w, h, col in ((-1.55, .12, 2.5, 1.7, "#7c4a3c"),
                                (1.35, -.15, 1.9, 2.0, "#42565e"),
                                (-.2, -1.02, 5.4, .4, "#c6c1b2"),
                                (2.2, .8, 1.1, .8, "#8a8574")):
            m.box("flat", (x0 + u * ux + nx * .065, y0 + u * uy + ny * .065, z0 + BB_CZ + v),
                  (w, .02, h), rot, col)
    m.cover("billboard-%.0f" % x0)


# ------------------------------------------------------------------ hoarding along the construction site's street edge
HA, HB = (3916.3, -2189.6), (3926.5, -2118.8)   # the site's south-east edge, facing the boulevard
HO_PW, HO_PH = 2.4, 2.0                          # panel width / height
HO_COLS = ("#9aa0a0", "#93999a", "#a2a6a2", "#8d9494")
HO_ADS = ("#7e8a86", "#8a8272", "#6e7a80")


def _hoarding(m, lod, r):
    ax, ay = HA; bx, by = HB
    L = math.hypot(bx - ax, by - ay)
    ux, uy = (bx - ax) / L, (by - ay) / L
    ang = math.degrees(math.atan2(by - ay, bx - ax))
    t0, t1 = .035 * L, .93 * L                   # keep clear of the two trees at the corners
    n = int((t1 - t0) / HO_PW)
    sides = 4 if lod else 6
    joints = []
    for i in range(n + 1):                       # posts on every joint
        d = t0 + i * HO_PW
        qx, qy = ax + d * ux, ay + d * uy
        z = float(ground(qx, qy))
        m.tube("metal_dark", [(qx, qy, z - .15), (qx, qy, z + HO_PH + .1)], .045, sides, "#63666a")
        joints.append((qx, qy, z))
    for i in range(n):                           # corrugated sheets between the posts
        d = t0 + (i + .5) * HO_PW
        qx, qy = ax + d * ux, ay + d * uy
        z = float(ground(qx, qy))
        m.box("metal", (qx, qy, z + HO_PH / 2 + .03), (HO_PW - .05, .06, HO_PH), ang, r.choice(HO_COLS))
        if not lod and r.random() < .3:          # a faded old ad on some sheets
            m.box("flat", (qx + uy * .065, qy - ux * .065, z + HO_PH / 2 + .05),
                  (HO_PW * .68, .02, HO_PH * .58), ang, r.choice(HO_ADS))
    for (x1, y1, z1), (x2, y2, z2) in zip(joints, joints[1:]):   # top rail
        m.tube("metal_dark", [(x1, y1, z1 + HO_PH + .04), (x2, y2, z2 + HO_PH + .04)], .03, 4, "#5d6064")
    m.cover("hoarding-c28_-3")


# ------------------------------------------------------------------ oil drums and tyre stacks by the repair strip
DRUM_COLS = ("#5a6a72", "#7a4636", "#5c6650", "#8a8578")


def _drum(m, x, y, z, col, lod):
    m.revolve("metal", [(0, 0), (.29, 0), (.29, .85), (.24, .87), (0, .87)],
              (x, y, z), 6 if lod else 10, col, smooth=not lod)


def _tyrestack(m, x, y, z, n, r, lod):
    for k in range(n):
        m.revolve("rubber", [(0, 0), (.35, 0), (.35, .19), (0, .19)],
                  (x + r.uniform(-.05, .05), y + r.uniform(-.05, .05), z + k * .19),
                  6 if lod else 10, "#26261f", smooth=False)


def _strip_clutter(m, lod, r):
    if lod: return
    # cluster 1: south end of the repair strip, in the dirt by the kiosks
    x, y = 3953.2, -2156.6
    z = float(ground(x, y))
    for dx, dy in ((-.7, .3), (.1, -.4), (.8, .5), (-.2, 1.0)):
        _drum(m, x + dx, y + dy, z, r.choice(DRUM_COLS), lod)
    _drum(m, x + .1, y - .4, z + .87, r.choice(DRUM_COLS), lod)      # one stacked on another
    _tyrestack(m, x + 1.7, y - .6, z, 4, r, lod)
    # cluster 2: by the hall north of it
    x, y = 3955.2, -2078.6
    z = float(ground(x, y))
    for dx, dy in ((-.6, -.3), (.3, .2), (-.1, .9)):
        _drum(m, x + dx, y + dy, z, r.choice(DRUM_COLS), lod)
    _tyrestack(m, x + 1.2, y - .8, z, 5, r, lod)
    m.cover("strip-clutter-c28_-3")


# ------------------------------------------------------------------ cell entry points
def build(cell, m, lod):
    r = rng(cell, "strip")
    for x, y, rot, side in BBS:
        _billboard(m, lod, r, x, y, rot, side)
    _hoarding(m, lod, r)
    _strip_clutter(m, lod, r)


def place(cell):
    r = rng(cell, "place")
    # hospital forecourt: benches by the wall, bins at the ends, bollards at the kerb line
    for x, y, rot in ((3936.2, -2016.0, 4), (3936.2, -2008.5, -6)):
        yield "furniture/bench_iron", x, y, float(ground(x, y)) + .05, rot, 1.0
    for x, y in ((3936.8, -2019.5), (3936.6, -2005.0)):
        yield "furniture/bin_steel", x, y, float(ground(x, y)), r.uniform(0, 180), 1.0
    for y in (-2019.0, -2014.5, -2010.0, -2005.5, -2001.0):
        yield "furniture/bollard", 3939.0, y, float(ground(3939.0, y)), 0, 1.0
    # two cars left in the dirt south of the repair shops (far from any kerb)
    for x, y in ((3951.5, -2158.5), (3953.8, -2160.2)):
        q = R.push_out(x, y, 1.0)
        if q: yield "vehicles/logan" if x < 3952 else "vehicles/wagon", q[0], q[1], float(ground(*q)), r.uniform(12, 42), 1.0