"""c-11_-10: top of the hill where Belovodski road crosses Stara Belovodski road.
One house on a plot marked "under construction", a shed at the end of a service
drive, and the trail head where the steep footpath ("лифта") and the cycleway come
down to the old road. Details added: worn path house -> road, low fence and material
piles on the construction plot, clothes line, picnic table, wood pile by the shed,
bench / bin / trail board at the junction, a car parked off the service drive.
"""
import math
import numpy as np
import shapely
from shapely.geometry import LineString
from ks import ground, rng

PATH_W = 1.3
PATH_DZ = 0.02

PATHS = [
    # house m1609516550 south corner down to Stara Belovodski road
    [(-3905.5, -3458.0), (-3903.0, -3470.0), (-3901.5, -3480.0), (-3901.0, -3489.5)],
]

CLOTH = ("#a8503f", "#4f6d84", "#c8b45a", "#7a8a5c")


def _path(m, pts, w=PATH_W, dz=PATH_DZ):
    g = LineString(pts).buffer(w / 2, resolution=3, cap_style=2)
    m.drape("soil", g, dz=dz, step=2)


def _pole(m, x, y, h, r=.03, mat="metal_dark", color=None):
    z = ground(x, y)
    m.tube(mat, [(x, y, z - .05), (x, y, z + h)], r, 6, color)


def _clothesline(m, p, q, r):
    za, zb = ground(*p), ground(*q)
    for (x, y), z in ((p, za), (q, zb)):
        _pole(m, x, y, 2.1, .025)
    mid = ((p[0] + q[0]) / 2, (p[1] + q[1]) / 2)
    zm = (za + zb) / 2 - .14
    m.tube("metal_dark", [(p[0], p[1], za + 2.0), (mid[0], mid[1], zm), (q[0], q[1], zb + 2.0)], .008, 4, "#43484b")
    for k in range(2):
        t = .3 + .4 * k
        x = p[0] + (q[0] - p[0]) * t; y = p[1] + (q[1] - p[1]) * t
        ztop = za + (zb - za) * t + (2.0 - .14)
        wd, hgt = .55 + .1 * r.random(), .6 + .25 * r.random()
        c = CLOTH[int(r.random() * len(CLOTH))]
        a, b = (x - wd / 2, y, ztop), (x + wd / 2, y, ztop)
        cc, d = (x + wd / 2, y, ztop - hgt), (x - wd / 2, y, ztop - hgt)
        m.quad("fabric", a, b, cc, d, c)
        m.quad("fabric", d, cc, b, a, c)


def _fence(m, ring, gap=None, h=1.2, spacing=2.4, sheets=()):
    """ring: open polyline (or closed if closed=True); gap=(i,t) leaves one spot open;
    sheets=(i,t0,t1) rusty sheet hoarding on segment i."""
    post = []
    segs = range(len(ring) - 1)
    for i in segs:
        p, q = np.array(ring[i]), np.array(ring[i + 1])
        L = float(np.hypot(*(q - p))); n = max(1, int(round(L / spacing)))
        for k in range(n):
            t = k / n
            if gap and gap[0] == i and abs(t - gap[1]) < .5 / n * 2:
                continue
            post.append(p + (q - p) * t)
    for x, y in post:
        z = ground(x, y)
        m.box("metal_dark", (x, y, z + h / 2 - .05), (.05, .05, h + .1), color="#5a5f63")
    for v in (.45, .85, 1.15):
        pts = [(x, y, ground(x, y) + v) for x, y in post]
        if len(pts) > 1:
            m.tube("metal_dark", pts, .010, 4, "#43484b")
    for i, t0, t1 in sheets:
        p, q = np.array(ring[i]), np.array(ring[i + 1])
        a, b = p + (q - p) * t0, p + (q - p) * t1
        za, zb = ground(*a), ground(*b)
        m.quad("metal", (a[0], a[1], za + .05), (b[0], b[1], zb + .05), (b[0], b[1], zb + 1.25), (a[0], a[1], za + 1.25), "#7c6a54")
        m.quad("metal", (b[0], b[1], zb + .05), (a[0], a[1], za + .05), (a[0], a[1], za + 1.25), (b[0], b[1], zb + 1.25), "#7c6a54")


def _woodpile(m, x, y, rot=0.0, n=5):
    """logs each stand on their own ground point: the pile follows the slope"""
    r = rng((round(x, 1), round(y, 1)))
    ca, sa = math.cos(math.radians(rot)), math.sin(math.radians(rot))
    for row in range(3):
        for k in range(n - row):
            u = (k - (n - row - 1) / 2) * .21
            cx, cy = x + ca * u, y + sa * u
            L = 1.7 + .3 * r.random()
            px, py = cx - ca * L / 2, cy - sa * L / 2
            qx, qy = cx + ca * L / 2, cy + sa * L / 2
            pz = ground(px, py) + .07 + row * .19
            qz = ground(qx, qy) + .07 + row * .19   # ends follow the slope, no floating tips
            p = (px, py, pz); q = (qx, qy, qz)
            m.tube("wood", [p, q], .095, 6, "#8a6a48" if r.random() < .7 else "#7a6248")


def _mat_pile(m, x, y):
    """brick pallet + sand heap + cement bags on a building plot"""
    r = rng((round(x, 1), round(y, 1)))
    z = ground(x, y)
    m.box("wood", (x, y, z + .06), (1.2, .9, .12), rot=15, color="#7d6a4e")            # pallet
    for k in range(3):                                                                   # bricks
        m.box("brick", (x, y - .2 + .2 * k, z + .18 + .0), (1.0, .18, .12), rot=15, color="#a07860")
    for k in range(2):
        m.box("brick", (x - .25 + .5 * k, y, z + .36), (.9, .5, .12), rot=15, color="#96705a")
    g = shapely.Point(x + 1.6, y + .4).buffer(.9, resolution=4)                         # sand heap
    m.drape("sand", g, dz=.0, step=1)
    m.drape("sand", shapely.Point(x + 1.6, y + .4).buffer(.55, resolution=4), dz=.30, step=1)
    for k in range(3):                                                                   # cement bags
        m.box("flat", (x - 1.5, y + .6 + .35 * k, z + .09), (.55, .3, .18), rot=8 * k, color="#b9b5aa")


def build(cell, m, lod):
    if lod: return
    r = rng(cell)
    for pts in PATHS:
        _path(m, pts)
    # fence around the construction plot (west, south, east - the north side is the
    # house's own back wall), gate where the house path leaves south
    ring = [(-3914.8, -3447.3), (-3911.8, -3461.3), (-3892.6, -3456.7), (-3895.5, -3443.1)]
    _fence(m, ring, gap=(1, .5), sheets=((1, .12, .30), (2, .62, .82)))
    # material piles inside, near the south-east corner
    _mat_pile(m, -3898.5, -3454.5)
    # clothes line east of the house
    _clothesline(m, (-3898.5, -3449.0), (-3898.0, -3454.0), r)
    # wood pile and a drum by the shed at the end of the service drive
    _woodpile(m, -3799.2, -3446.5, rot=90, n=4)
    zb = ground(-3802.0, -3446.2)
    m.tube("metal", [(-3802.0, -3446.2, zb - .02), (-3802.0, -3446.2, zb + .58)], .29, 10, "#7c6a54")


def place(cell):
    g = ground
    # trail-head junction where the footpath and cycleway meet the old road
    yield "furniture/bench_iron", -3911.0, -3511.0, g(-3911.0, -3511.0), 124, 1.0
    yield "furniture/bin_steel", -3905.5, -3511.5, g(-3905.5, -3511.5), 0, 1.0
    yield "furniture/info_board", -3903.5, -3511.0, g(-3903.5, -3511.0), 150, 1.0
    # car parked at the end of the service drive, beside the shed
    yield "vehicles/hatch", -3803.0, -3441.0, g(-3803.0, -3441.0), -90, 1.0