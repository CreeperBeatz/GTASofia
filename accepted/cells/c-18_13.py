"""c-18_13: the top of the Podlozishte slope - two sheds and one house.

The residential road touches the cell at the west of the long shed and runs
off south-west; the rest is open hillside with a few trees. What the place
collects: a worn footpath from the east down to the house door, a clothes
line in the notch between house and shed, firewood against the shed's north
wall, and a fenced vegetable plot beside the house. No city furniture here.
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
        col = r.choice(["#d9d4c8", "#b9c4cc", "#cfc0ae", "#e4e0d4"])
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
    m.drape("soil", sbox(x0, y0, x1, y1), .16, 2.0)
    _fence(m, [(x0, y0), (x1, y0), (x1, y1), (x0, y1)], gate=0)

def _apron(m, ring, d=2.0, dz=.12, step=2.0):
    """Worn dirt around a building: walls never stand on clean grass."""
    m.drape("soil", Polygon(ring).buffer(d, join_style=1), dz, step)

# ---- the place
def build(cell, m, lod):
    r = rng(cell, "c18_13")
    if lod > 1: return
    # worn dirt aprons around the sheds and the house
    _apron(m, [[-5361.85, 1098.18], [-5360.76, 1101.41], [-5354.23, 1099.24], [-5352.48, 1104.48], [-5369.0, 1109.98], [-5371.84, 1101.5]], 2.0)
    _apron(m, [[-5376.76, 1115.32], [-5389.92, 1120.44], [-5393.03, 1112.53], [-5386.16, 1109.3], [-5385.43, 1111.15], [-5379.33, 1108.78]], 1.6)
    _apron(m, [[-5373.14, 1088.49], [-5377.24, 1089.94], [-5379.8, 1082.73], [-5375.7, 1081.29]], 1.6)
    # worn footpath: open ground in the east -> notch between shed and house -> house door
    _drape_path(m, [(-5340.0, 1122.0), (-5356.0, 1116.0), (-5367.0, 1112.0), (-5376.0, 1109.8), (-5379.0, 1108.0)],
                width=2.2, dz=.10, step=2.5 if lod else 1.6)
    if lod == 0:
        _clothes(m, (-5373.5, 1105.5), (-5378.0, 1106.5), r)
        _woodstack(m, (-5360.0, 1112.0), 0, r)
        _woodstack(m, (-5357.8, 1111.8), 0, r, logs=3)
        _garden(m, -5376.0, 1114.0, -5368.0, 1121.0, r)
    return

def place(cell):
    yield "furniture/bench", -5340.5, 1119.0, ground(-5340.5, 1119.0) + .05, 160, 1.0
    yield "furniture/bench", -5374.5, 1123.0, ground(-5374.5, 1123.0) + .05, 180, 1.0
    yield "furniture/bin_steel", -5367.5, 1112.5, ground(-5367.5, 1112.5) + .05, 0, 1.0