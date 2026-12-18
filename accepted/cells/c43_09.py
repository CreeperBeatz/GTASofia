"""c43_09 - Hristo Smirnenski south / Slatina: the old kiosk market between the 1980s slabs.
The kiosk cluster itself is dense; what the generic modules leave empty is around it:
rows of canvas market stalls on the two grass plots west of the cluster, a worn dirt aisle
between them, a guard booth at the parking entrance, and a paved pad with benches at the
"Загиналите за Родината" memorial. Everything is clipped against buildings and lanes."""
import math
import numpy as np
import shapely
from shapely.geometry import Point, LineString, Polygon
from ks import D, ground, rng, surfaces
from ks import roads as R

_DZ = {"pavement": .13, "path_paved": .13, "cycleway": .13, "grass": .06, "yard": .06, "wood": .06,
       "playground": .06, "flowerbed": .06, "path_unpaved": .02, "parking": 0.0, "bare": 0.0}
_SF, _G = {}, {}

def _sf(cell):
    if cell not in _SF: _SF[cell] = surfaces(cell)
    return _SF[cell]

def _class(cell, x, y):
    for k, g in _sf(cell).items():
        if g is not None and g.contains(Point(x, y)): return k
    return None

def _guards(cell):
    """(lane, house) polygons exactly like the check builds them"""
    if cell not in _G:
        bx = D.cells[cell]["bounds"]; near = shapely.box(*bx).buffer(30)
        lane = shapely.union_all([R.line(r).buffer(r["width"] / 2 - .1, cap_style=2)
                                  for r in R.drivable() if not r["tunnel"] and not r["bridge"] and R.line(r).intersects(near)]
                                 or [shapely.Point(1e7, 1e7)])
        hs = shapely.union_all([b.poly().buffer(-.3) for b in D.buildings if b.poly().intersects(near)]
                               or [shapely.Point(1e7, 1e7)])
        shapely.prepare(lane); shapely.prepare(hs)
        _G[cell] = (lane, hs)
    return _G[cell]

def _free(cell, x, y):
    lane, hs = _guards(cell)
    p = Point(x, y)
    return not (hs.contains(p) or lane.contains(p))

def _clip(cell, g):
    """the part of g that is neither inside a building nor on a carriageway"""
    lane, hs = _guards(cell)
    out = g.difference(hs)
    if out.is_empty: return []
    out = out.difference(lane)
    parts = out.geoms if out.geom_type.startswith("Multi") else [out]
    return [p for p in parts if p.area > 1.5]

def _spot(cell, x, y, allow):
    if not _free(cell, x, y): return None
    if _class(cell, x, y) not in allow: return None
    return x, y

def _z(cell, x, y):
    return float(ground(x, y)) + _DZ.get(_class(cell, x, y) or "", 0.0)

def _pad(m, cell, cx, cy, rad, mat="paving_slab", dz=.14, color="#b6b2a9", n=16, jitter=0.0):
    r = rng(cx, cy, "pad")
    ring = []
    for a in np.linspace(0, 2 * math.pi, n + 1)[:-1]:
        rr = rad * (1 + (r.uniform(-jitter, jitter) if jitter else 0))
        ring.append((cx + rr * math.cos(a), cy + rr * math.sin(a)))
    for part in _clip(cell, Polygon(ring)):
        m.drape(mat, part, dz, 3, color)

def _trail(m, cell, pts, width=1.3):
    """worn dirt desire line over the grass"""
    for part in _clip(cell, LineString(pts).buffer(width / 2, cap_style=2, join_style=2)):
        m.drape("soil", part, .09, 3, "#b7a888")

# the dusty tarps of a Sofia market, never bright
_TARPS = ("#7d8a92", "#8f8574", "#9a6a5a", "#6f7d6a", "#8a7f8d", "#a09478")

def _stall(m, cell, x, y, rot, r):
    """one canvas market stall: four steel poles, a sloping tarp, a wooden counter, a couple of crates"""
    a = math.radians(rot); C, S = math.cos(a), math.sin(a)
    def P(u, v):  # local (u along the front, v towards the back) to world
        return (x + u * C - v * S, y + u * S + v * C)
    corners = [P(-1.4, -1.5), P(1.4, -1.5), P(1.4, 1.5), P(-1.4, 1.5)]
    if not all(_free(cell, *c) for c in corners): return
    zs = [float(ground(*c)) for c in corners]
    z0 = sum(zs) / 4
    col = _TARPS[int(r.uniform(0, len(_TARPS))) % len(_TARPS)]
    for i, ((cx, cy), z) in enumerate(zip(corners, zs)):
        h = 2.05 if i < 2 else 2.35          # front poles to the low tarp edge, back poles to the high one
        m.tube("metal_dark", [(cx, cy, z), (cx, cy, z + h)], .035, 5, color="#6b6e72")
    # sloping tarp: front edge a little lower than the back
    f0, f1, b1, b0 = corners[0], corners[1], corners[2], corners[3]
    m.quad("fabric", (f0[0], f0[1], z0 + 2.05), (f1[0], f1[1], z0 + 2.05),
           (b1[0], b1[1], z0 + 2.35), (b0[0], b0[1], z0 + 2.35), color=col)
    # short flap hanging over the front
    m.quad("fabric", (f0[0], f0[1], z0 + 2.05), (f1[0], f1[1], z0 + 2.05),
           (f1[0], f1[1], z0 + 1.8), (f0[0], f0[1], z0 + 1.8), color=col)
    # wooden counter across the front half
    cc = P(0, -.6)
    m.box("wood", (cc[0], cc[1], z0 + .4), (2.2, .6, .8), rot, "#8a7355")
    for du in (-.8, .6):
        q = P(du, .7)
        m.box("wood", (q[0], q[1], z0 + .22), (.6, .5, .44), rot, "#7d6a4e" if r.random() < .5 else "#93805f")

def _booth(m, cell, x, y, rot):
    """the little concrete guard booth at the parking entrance - no arm across the lane"""
    if not all(_free(cell, x + dx, y + dy) for dx in (-1.2, 1.2) for dy in (-1.0, 1.0)): return
    z = float(ground(x, y))
    m.box("plaster", (x, y, z + 1.25), (2.2, 1.8, 2.5), rot, "#c9c4b6")           # walls
    m.box("metal_dark", (x, y, z + 2.58), (2.5, 2.1, .16), rot, "#5d6165")         # flat roof
    a = math.radians(rot); C, S = math.cos(a), math.sin(a)
    wx, wy = x - .91 * S, y + .91 * C                                               # window band on the front face
    m.quad("glass", (wx - 1.0 * C, wy - 1.0 * S, z + 1.9), (wx + 1.0 * C, wy + 1.0 * S, z + 1.9),
           (wx + 1.0 * C, wy + 1.0 * S, z + 1.15), (wx - 1.0 * C, wy - 1.0 * S, z + 1.15), color="#9fb2b8")

def build(cell, m, lod):
    if cell != "c43_09": return
    r = rng(cell, "details")
    if lod > 0:
        return
    # ---- market stalls on the grass plot west of the kiosk cluster, two rows with a dirt aisle between
    for x in (6847, 6851, 6855):
        _stall(m, cell, x, 303.8, 180, r)          # front (counter) faces south, towards the aisle
    for x in (6846, 6850, 6854, 6857):
        _stall(m, cell, x, 308.2, 0, r)            # front faces north, towards the aisle
    _trail(m, cell, [(6844.5, 306), (6850, 306.2), (6856, 305.8), (6861, 303)], 1.6)
    # ---- the smaller plot by the parking entrance: a couple of stalls and a worn link to the alleys
    _stall(m, cell, 6875.2, 298.2, 200, r)
    _stall(m, cell, 6878.4, 299.4, 200, r)
    _trail(m, cell, [(6876, 294), (6877, 297.5), (6877.5, 300.5), (6879, 302)], 1.2)
    # ---- guard booth beside the parking entrance stub (6877.9, 303.4), pushed off the lane
    _booth(m, cell, 6875.6, 300.6, 25)
    # ---- memorial "Загиналите за Родината": paved pad under the statue, worn ring at its foot
    _pad(m, cell, 6828.7, 385, 4.6, jitter=.06, color="#a8a29a")
    _pad(m, cell, 6828.7, 385, 2.2, mat="paving_slab", dz=.15, color="#a9a49a", n=12, jitter=.08)
    # ---- worn patches where the market carts queue on the parking
    _pad(m, cell, 6866, 299, 2.6, mat="soil", dz=.05, color="#b0a184", n=10, jitter=.2)
    _pad(m, cell, 6868.5, 295.5, 2.2, mat="soil", dz=.05, color="#b0a184", n=10, jitter=.2)

def place(cell):
    if cell != "c43_09": return
    allow = ("pavement", "path_paved", "grass", "yard", "wood", "bare", "parking", "path_unpaved")
    spots = [
        # name, x, y, rot (deg, way the piece looks)
        ("furniture/bench_iron", 6826.0, 383.0, 143),   # memorial, looking at the statue
        ("furniture/bench_iron", 6831.0, 383.0, 130),
        ("furniture/bin_steel", 6828.6, 382.0, 0),      # memorial foot
        ("furniture/bench", 6852.5, 306.2, 90),         # market aisle, shade of the stalls
        ("furniture/bin_steel", 6855.5, 306.0, 0),
        ("furniture/bench", 6876.5, 300.8, 200),        # small plot by the parking
        ("furniture/bin_steel", 6879.0, 300.5, 0),
        ("furniture/bollard", 6876.8, 302.6, 0),        # keep cars off the booth corner
        ("furniture/bollard", 6878.6, 305.4, 0),
    ]
    for name, x, y, rot in spots:
        s = _spot(cell, x, y, allow)
        if s is None: continue
        yield name, s[0], s[1], _z(cell, s[0], s[1]), rot, 1.0