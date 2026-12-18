"""c-17_11: the lone barn on the open hillside above Lozishte.

The map gives one shed (17 x 9.6 m) on a dirt yard, and the only road is the
big earth track crossing the west of the cell about 150 m away. What a place
like this collects around a barn: a worn drive from the track to the yard, a
clothes line on the sunny side, stacks of firewood under the south wall, a
fenced vegetable plot with wire fencing, and a bench in the yard. Nothing
here is city furniture - no kerbs, no paving, no lamps.
"""
import math
from shapely.geometry import LineString, Polygon, box as sbox
from ks import D, ground, rng, surfaces

# ---- helpers (copied into every cell file, never imported across cells)
def _drape_path(m, pts, width=1.8, dz=.07, mat="soil", step=2.0):
    g = LineString(pts).buffer(width / 2, cap_style=2, join_style=1)
    m.drape(mat, g, dz, step)

def _post(m, x, y, h=1.0, s=.07, mat="wood", z=None, color="#7a6a52"):
    z = ground(x, y) if z is None else z
    m.box(mat, (x, y, z + h / 2), (s, s, h), 0, color)

def _rail(m, a, b, z, t=.045, mat="metal_dark", color="#6d6a63"):
    (x0, y0), (x1, y1) = a, b
    L = math.hypot(x1 - x0, y1 - y0)
    if L < .05: return
    m.box(mat, ((x0 + x1) / 2, (y0 + y1) / 2, z), (L, t, t), math.degrees(math.atan2(y1 - y0, x1 - x0)), color)

def _fence(m, ring, z0=None, h=1.0, gate=None):
    """Wire fence: post every ~2.4 m, two rails. gate = index of side to leave open."""
    n = len(ring)
    for i in range(n):
        a, b = ring[i], ring[(i + 1) % n]
        L = math.hypot(b[0] - a[0], b[1] - a[1])
        k = max(1, int(L / 2.4))
        for j in range(k + (0 if i == gate else 1)):
            t = j / k
            _post(m, a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t, h)
        if i != gate:
            za = ground(*a); zb = ground(*b)
            _rail(m, a, b, za + .55); _rail(m, a, b, za + .92)

def _clothes(m, a, b, r, n=3):
    za, zb = ground(*a), ground(*b)
    _post(m, a[0], a[1], 2.1, .08, z=za)
    _post(m, b[0], b[1], 2.1, .08, z=zb)
    for t in (.35, .6, .85):                       # two sagging lines
        za2 = za + 1.95 - .1 * t
        pts = [(a[0], a[1], za2), ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2, za2 - .16), (b[0], b[1], zb + 1.95 - .1 * t)]
        m.tube("metal_dark", pts, .012, 3, "#8b8880")
    for i in range(n):                              # hung sheets, muted
        t = .22 + .28 * i
        x = a[0] + (b[0] - a[0]) * t; y = a[1] + (b[1] - a[1]) * t
        z = za + 1.9 - .12
        w = .45 + .20 * r.random()
        L = math.hypot(b[0] - a[0], b[1] - a[1])
        dx = (b[0] - a[0]) / L; dy = (b[1] - a[1]) / L
        col = r.choice(["#cfc9bc", "#b9c0c6", "#c4b6a4", "#d6d2c6"])
        m.quad("fabric", (x - dx * w / 2, y - dy * w / 2, z), (x + dx * w / 2, y + dy * w / 2, z),
               (x + dx * w / 2, y + dy * w / 2, z - .95), (x - dx * w / 2, y - dy * w / 2, z - .95), col)

def _woodstack(m, p, rot, r, logs=6):
    x, y = p
    z = ground(x, y)
    c = math.cos(math.radians(rot)); s = math.sin(math.radians(rot))
    for i in range(logs):
        row = i // 3; k = i % 3
        u = (k - 1) * .30 + r.uniform(-.02, .02)
        px, py = x + u * c, y + u * s
        m.box("bark", (px, py, z + .15 + row * .29), (1.15, .27, .27), rot, r.choice(["#6b5a48", "#75634e", "#5f5040"]))

def _garden(m, x0, y0, x1, y1, r):
    m.drape("soil", sbox(x0, y0, x1, y1), .09, 2.0)
    _fence(m, [(x0, y0), (x1, y0), (x1, y1), (x0, y1)], gate=0)

# ---- the place
def build(cell, m, lod):
    r = rng(cell, "c17_11")
    if lod > 1: return
    # worn dirt apron around the barn: yards like this are never grass to the wall
    ring = [(-5037.13, 739.57), (-5033.3, 730.71), (-5017.7, 737.39), (-5021.52, 746.24)]
    m.drape("soil", Polygon(ring).buffer(2.2, join_style=1), .12, 2.0)
    # worn drive: from the earth track in the west, up the slope to the barn yard
    _drape_path(m, [(-5170.0, 698.5), (-5140.0, 706.0), (-5110.0, 715.0), (-5080.0, 723.0),
                    (-5055.0, 730.0), (-5038.5, 736.5)], width=3.0, dz=.10, step=2.5 if lod else 1.6)
    # a shorter worn spur from the yard to the south-west, where the old footpath goes down the hill
    if lod == 0:
        _drape_path(m, [(-5036.0, 730.0), (-5050.0, 724.0), (-5064.0, 720.0)], width=1.4, dz=.10)
        _clothes(m, (-5024.0, 726.5), (-5017.0, 727.5), r)
        _woodstack(m, (-5031.0, 728.6), 0, r)
        _woodstack(m, (-5029.4, 728.3), 0, r, logs=3)
        _garden(m, -5047.0, 717.0, -5039.5, 724.0, r)
    return

def place(cell):
    yield "furniture/bench", -5014.5, 736.0, ground(-5014.5, 736.0) + .05, 180, 1.0
    yield "furniture/bin_steel", -5015.5, 744.0, ground(-5015.5, 744.0) + .05, 0, 1.0