"""c-17_12: the water-reservoir yard on the Lozishte slope.

A 4-storey pump house ("Резервоар Лозище"), a long warehouse, a couple of
sheds and three village houses, all met by the residential road that wraps
around the west and south of the group. What the place collects: worn drives
from the road to the reservoir and to the warehouse, a clothes line by the
little house, firewood against the warehouse wall, a fenced vegetable plot
behind the cream house, and a concrete transformer kiosk (ТП) by the roadside.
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
    m.drape("soil", sbox(x0, y0, x1, y1), .12, 2.0)
    _fence(m, [(x0, y0), (x1, y0), (x1, y1), (x0, y1)], gate=0)

def _apron(m, ring, d=2.0, dz=.12, step=2.0):
    """Worn dirt around a building: walls never stand on clean grass."""
    m.drape("soil", Polygon(ring).buffer(d, join_style=1), dz, step)

def _tp(m, x, y, rot=0):
    """Roadside transformer kiosk: concrete box, louvred door, warning plate, gravel pad."""
    z = ground(x, y)
    m.drape("gravel", sbox(x - 1.5, y - 1.2, x + 1.5, y + 1.4), .08, 2.0)
    m.box("concrete", (x, y, z + .1), (2.0, 1.4, .2), rot, "#a8a59c")
    m.box("concrete", (x, y, z + 1.2), (1.8, 1.2, 2.2), rot, "#b6b3aa")
    m.box("concrete", (x, y, z + 2.36), (2.0, 1.5, .12), rot, "#9b988f")
    # door on the +y (road) face, 3 cm proud so it never flickers with the wall
    m.box("metal_dark", (x, y + .615, z + 1.0), (.7, .03, 1.7), rot, "#6a675f")
    for k in range(4):
        m.box("metal_dark", (x, y + .64, z + .55 + k * .3), (.6, .05, .06), rot, "#57544d")
    m.box("sign", (x, y + .645, z + 1.62), (.3, .02, .3), rot, "#c9b23a")

# ---- the place
def build(cell, m, lod):
    r = rng(cell, "c17_12")
    if lod > 1: return
    # worn dirt aprons: the shed group and the houses never stand on clean grass
    _apron(m, [[-5056.67, 849.68], [-5049.02, 840.55], [-5029.42, 856.88], [-5037.08, 866.01]], 2.2)
    _apron(m, [[-5063.48, 838.44], [-5059.3, 834.5], [-5054.69, 839.37], [-5058.87, 843.31]], 1.8)
    _apron(m, [[-5093.6, 861.75], [-5086.53, 851.64], [-5074.48, 859.98], [-5081.55, 870.11]], 1.6)
    _apron(m, [[-5024.49, 930.11], [-5018.73, 933.96], [-5022.18, 939.09], [-5027.94, 935.24]], 1.4)
    # worn drive: residential road -> north face of the reservoir
    _drape_path(m, [(-5044.0, 968.2), (-5043.6, 958.0), (-5043.0, 944.0)], width=3.0, dz=.10, step=2.5 if lod else 1.6)
    # worn drive: road -> north face of the warehouse
    _drape_path(m, [(-5043.0, 892.0), (-5043.0, 880.0), (-5043.0, 867.0)], width=3.0, dz=.10, step=2.5 if lod else 1.6)
    if lod == 0:
        _clothes(m, (-5021.5, 927.5), (-5014.5, 929.5), r)
        _woodstack(m, (-5059.0, 852.0), 90, r)
        _woodstack(m, (-5058.2, 848.5), 0, r, logs=3)
        _garden(m, -5090.0, 842.0, -5081.0, 849.0, r)
        _tp(m, -5047.5, 889.5)
    return

def place(cell):
    yield "furniture/bench", -5046.5, 946.5, ground(-5046.5, 946.5) + .05, 270, 1.0
    yield "furniture/bench", -5072.5, 857.0, ground(-5072.5, 857.0) + .05, 180, 1.0
    yield "furniture/picnic_table", -5044.5, 988.0, ground(-5044.5, 988.0) + .05, 20, 1.0
    yield "furniture/bin_steel", -5040.0, 868.0, ground(-5040.0, 868.0) + .05, 0, 1.0
    yield "furniture/bin_steel", -5016.0, 933.0, ground(-5016.0, 933.0) + .05, 90, 1.0