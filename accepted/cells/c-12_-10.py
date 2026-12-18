"""c-12_-10: the wooded hillside above Stara Belovodski road - village houses and sheds
among pines, one gravel track and the old asphalt road winding along the slope.
What the generic modules leave empty here: the worn footpaths the residents actually
walk from each house down to the road, small fenced kitchen-gardens, clothes lines,
wood piles by the sheds, a signpost and a bench where the track meets the road.
"""
import math
import numpy as np
import shapely
from shapely.geometry import LineString
from ks import ground, rng

PATH_W = 1.3          # worn footpath width, m
PATH_DZ = 0.02        # unpaved path above terrain (contract)

# worn footpaths: house -> nearest road (polyline of x,y)
PATHS = [
    # villa w1511469171, east side, down to the track head
    [(-4179.5, -3564.0), (-4176.0, -3578.0), (-4175.5, -3590.0), (-4176.5, -3598.5)],
    # w1156535559 north-east corner to the old road bend
    [(-4090.5, -3531.0), (-4098.0, -3520.0), (-4100.0, -3513.5)],
    # w1156535427 (long 3-flr house): two doors, both down to the road
    [(-4088.0, -3518.0), (-4088.2, -3508.0), (-4088.0, -3498.0)],
    [(-4066.0, -3510.0), (-4065.8, -3496.0), (-4065.5, -3482.0)],
    # w489162326, long winding path to the old road
    [(-4056.5, -3569.0), (-4070.0, -3560.0), (-4085.0, -3548.0), (-4100.0, -3537.0), (-4112.0, -3535.5)],
    # w489162311, straight down the slope
    [(-4051.5, -3524.0), (-4052.0, -3510.0), (-4053.5, -3495.0), (-4054.5, -3481.0), (-4054.0, -3477.0)],
    # w489162304, south corner down to the road
    [(-4025.5, -3514.0), (-4022.0, -3500.0), (-4019.0, -3487.0), (-4017.0, -3476.0)],
    # w489162298, round the east side of the house to the road
    [(-4051.0, -3453.5), (-4049.5, -3462.0), (-4052.5, -3469.0)],
]


def _path(m, pts, w=PATH_W, dz=PATH_DZ):
    g = LineString(pts).buffer(w / 2, resolution=3, cap_style=2)
    m.drape("soil", g, dz=dz, step=2)


def _pole(m, x, y, h, r=.03, mat="metal_dark", color=None):
    z = ground(x, y)
    m.tube(mat, [(x, y, z - .05), (x, y, z + h)], r, 6, color)


# ---- clothes line: two steel poles, sagging wire, a couple of faded cloths -------
CLOTH = ("#a8503f", "#4f6d84", "#c8b45a", "#7a8a5c")


def _clothesline(m, p, q, r):
    za, zb = ground(*p), ground(*q)
    for (x, y), z in ((p, za), (q, zb)):
        _pole(m, x, y, 2.1, .025)
    # sagging wire in three segments
    mid = ((p[0] + q[0]) / 2, (p[1] + q[1]) / 2)
    zm = (za + zb) / 2 - .14
    m.tube("metal_dark", [(p[0], p[1], za + 2.0), (mid[0], mid[1], zm), (q[0], q[1], zb + 2.0)], .008, 4, "#43484b")
    # two cloths hanging (double-sided quads)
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


# ---- low garden fence: wooden posts, two wires of wire, one gap -----------------
def _fence(m, ring, gap=None, h=1.1, spacing=2.2):
    """ring: list of points, closed; gap: (i, t) point on segment i..i+1 left open."""
    post = []
    for i in range(len(ring)):
        p, q = np.array(ring[i]), np.array(ring[(i + 1) % len(ring)])
        L = float(np.hypot(*(q - p))); n = max(1, int(round(L / spacing)))
        for k in range(n):
            post.append(p + (q - p) * (k / n))
    for x, y in post:
        z = ground(x, y)
        m.box("wood", (x, y, z + h / 2 - .05), (.07, .07, h + .1), color="#6e5a40")
    for v in (.45, .95):
        pts = [(x, y, ground(x, y) + v) for x, y in post]
        m.tube("metal_dark", pts + [pts[0]], .010, 4, "#43484b")


# ---- firewood stack: rows of sawn logs ------------------------------------------
def _woodpile(m, x, y, rot=0.0, n=5):
    r = rng((round(x, 1), round(y, 1)))
    ca, sa = math.cos(math.radians(rot)), math.sin(math.radians(rot))
    rows = 3
    for row in range(rows):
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


# ---- wooden signpost at a junction ----------------------------------------------
def _signpost(m, x, y, rot=0.0):
    z = ground(x, y)
    m.box("wood", (x, y, z + .75), (.11, .11, 1.6), rot=rot, color="#6e5a40")
    m.box("wood", (x, y, z + 1.38), (.9, .06, .20), rot=rot, color="#7d6a4e")
    m.box("wood", (x, y, z + 1.10), (.7, .06, .16), rot=rot + 90, color="#75634a")


def build(cell, m, lod):
    if lod: return                      # far away: the forest reads fine without footprints
    r = rng(cell)
    for pts in PATHS:
        _path(m, pts)
    # clothes lines by three houses
    _clothesline(m, (-4048.0, -3524.0), (-4048.5, -3529.0), r)
    _clothesline(m, (-4053.0, -3566.0), (-4053.5, -3571.0), r)
    _clothesline(m, (-4047.0, -3457.0), (-4046.5, -3462.0), r)
    # small fenced kitchen garden east of w489162298
    _fence(m, [(-4051.2, -3452.8), (-4043.8, -3454.2), (-4043.2, -3462.5), (-4050.8, -3463.8)])
    # firewood by the two sheds
    _woodpile(m, -4026.8, -3546.2, rot=149, n=5)   # open grass SE of the shed, along its wall
    _woodpile(m, -4063.5, -3469.0, rot=105, n=4)   # in the gap shed-house, clear of the pine trunk at -4061.9,-3471.2
    # signpost where the gravel track meets the old road
    _signpost(m, -4093.5, -3489.0, rot=37)


def place(cell):
    g = ground
    # bench and bin on the flat shoulder where the track meets the road
    yield "furniture/bench_iron", -4091.0, -3491.5, g(-4091.0, -3491.5), -50, 1.0
    yield "furniture/bin_steel", -4092.0, -3488.0, g(-4092.0, -3488.0), 0, 1.0
    # a car parked on the dirt shoulder by the house of the long block
    yield "vehicles/wagon", -4060.0, -3471.0, g(-4060.0, -3471.0), 0, 1.0