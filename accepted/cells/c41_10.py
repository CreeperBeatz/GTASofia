"""c41_10 - Hemus/Geo Milev side: the little BuLneft fuel station gets its canopy,
pump islands and price totem on the service-road stub west of the shop; the garage
court north of it gets a concrete slab, a clothesline and a bench.

Stands alone (no imports from other gen/cells files).
"""
import math
import shapely
from shapely.geometry import Point
from ks import ground, rng, surfaces, roads

_G = lambda x, y: float(ground(x, y))

_DZ = {"pavement": .13, "path_paved": .13, "cycleway": .13, "steps": .13,
       "grass": .06, "wood": .06, "playground": .06, "pitch": .06, "flowerbed": .06}
_BLOCK = ("building", "cut", "carriageway", "tram_bed", "water")

# ---- the fuel forecourt: canopy and pump row on the wedge at the mouth of the
# service-road stub; everything that stands on the ground stays clear of the lane
FC = (6546.0, 525.0)          # canopy centre
FC_ROT = 151.7                # long axis, along the stub
FC_L, FC_W = 9.0, 5.5         # canopy footprint
ISLANDS = ((6545.5, 526.0), (6547.5, 527.3))
FCPAD = (6546.2, 525.2, 9.0, 5.0)     # poured refuelling pad: cx, cy, len, wid
CAN_Z0, CAN_Z1 = 4.30, 5.00   # slab above local ground
CANOPY = "#e3e0d7"            # sun-white canopy, grey band
CAN_BAND = "#b9b6ad"
STEEL = "#8f8d86"
PUMP = "#9a968e"
PUMP_RED = "#a53f35"
PAD = "#9b978e"               # worn refuelling pad


def _cls(sf, x, y):
    pt = Point(x, y)
    for k in _BLOCK:
        g = sf.get(k)
        if g is not None and shapely.covers(g, pt): return k
    for k, g in sf.items():
        if k not in _BLOCK and g is not None and shapely.covers(g, pt): return k
    return None


def _frame(cx, cy, rot):
    d = (math.cos(math.radians(rot)), math.sin(math.radians(rot)))
    return d, (-d[1], d[0])


def _rect(cx, cy, rot, L, W):
    d, n = _frame(cx, cy, rot)
    E = (cx + d[0] * L / 2, cy + d[1] * L / 2)
    Wp = (cx - d[0] * L / 2, cy - d[1] * L / 2)
    q = [(E[0] + n[0] * W / 2, E[1] + n[1] * W / 2), (E[0] - n[0] * W / 2, E[1] - n[1] * W / 2),
         (Wp[0] - n[0] * W / 2, Wp[1] - n[1] * W / 2), (Wp[0] + n[0] * W / 2, Wp[1] + n[1] * W / 2)]
    if (q[1][0] - q[0][0]) * (q[2][1] - q[1][1]) - (q[1][1] - q[0][1]) * (q[2][0] - q[1][0]) < 0:
        q = [q[0], q[3], q[2], q[1]]
    return q


def _clothesline(m, a, b, r):
    za, zb = _G(*a), _G(*b)
    H = 1.9
    for p, z0 in ((a, za), (b, zb)):
        m.box("metal_dark", (p[0], p[1], z0 + H / 2), (.07, .07, H), color="#6f6d66")
    dx, dy = b[0] - a[0], b[1] - a[1]
    L = math.hypot(dx, dy)
    ux, uy = dx / L, dy / L
    sag = .16
    def top(t):
        return za + (zb - za) * t + H - sag * math.sin(math.pi * t)
    m.tube("metal_dark", [(a[0] + dx * t, a[1] + dy * t, top(t)) for t in (0, .25, .5, .75, 1)],
           .012, 4, color="#55534e")
    for i in range(3):
        t = .22 + .28 * i + r.uniform(-.04, .04)
        px, py = a[0] + dx * t, a[1] + dy * t
        z = top(t) - .02
        w, h = r.uniform(.45, .7), r.uniform(.5, .8)
        col = r.choice(("#d8d3c8", "#8a9ab0", "#b04a3a", "#c8c2b4", "#5a6a7a", "#a8b0a0", "#c9a13b"))
        for ax, ay in ((ux, uy), (-uy, ux)):
            m.tri("plastic", [(px - ax * w / 2, py - ay * w / 2, z), (px + ax * w / 2, py + ay * w / 2, z),
                              (px + ax * w / 2, py + ay * w / 2, z - h), (px - ax * w / 2, py - ay * w / 2, z),
                              (px - ax * w / 2, py - ay * w / 2, z), (px + ax * w / 2, py + ay * w / 2, z - h),
                              (px - ax * w / 2, py - ay * w / 2, z), (px + ax * w / 2, py + ay * w / 2, z),
                              (px + ax * w / 2, py + ay * w / 2, z - h)], None, col)


def build(cell, m, lod):
    r = rng("c41_10", "cells")
    gz = _G(*FC)
    d, n = _frame(*FC, FC_ROT)

    # ---- refuelling pad: a poured slab over the old yard asphalt
    m.drape("concrete", shapely.Polygon(_rect(*FCPAD, FC_ROT)), .08, 4, PAD)

    # ---- canopy: slab band on two steel posts (the shop wall stays clear of it)
    ring = _rect(*FC, FC_ROT, FC_L, FC_W)
    m.prism("metal_dark", ring, gz + CAN_Z0, gz + CAN_Z1, top=True, color=CAN_BAND, top_color=CANOPY)
    cx, cy = FC
    for c in (ring[2], ring[3]):                       # the two west corners
        ux, uy = cx - c[0], cy - c[1]
        L = math.hypot(ux, uy)
        px, py = c[0] + ux / L * .55, c[1] + uy / L * .55
        z0 = _G(px, py) - .1
        m.box("metal", (px, py, (z0 + gz + CAN_Z0) / 2), (.3, .3, gz + CAN_Z0 - z0), color=STEEL)

    if lod: return

    # ---- two pump islands on the stub, four pumps
    for ic in ISLANDS:
        m.box("concrete", (ic[0], ic[1], _G(*ic) + .075), (5.0, .7, .15), FC_ROT, "#b7b3a9")
        for t in (1.5, -1.5):
            px, py = ic[0] + d[0] * t, ic[1] + d[1] * t
            zb = _G(px, py) + .15
            m.box("metal", (px, py, zb + .8), (.5, .42, 1.6), FC_ROT, PUMP)
            m.box("metal", (px, py, zb + 1.72), (.56, .48, .24), FC_ROT, PUMP_RED)

    # ---- price totem at the mouth of the stub, no brand lettering
    tx, ty = 6539.8, 528.2
    zt = _G(tx, ty)
    m.box("metal", (tx, ty, zt + 1.35), (.26, .85, 2.7), -28, CANOPY)
    m.box("metal", (tx, ty, zt + 2.85), (.30, .92, .42), -28, PUMP_RED)

    # ---- worn footpath across the big grass between the Hemus blocks
    m.ribbon("gravel", [(6482, 498), (6510, 480), (6536, 462)],
             1.6, lambda xs, ys: ground(xs, ys) + .125, "#a89e8e")

    # ---- clothesline in the open strip south of the low apartments, by the garages
    _clothesline(m, (6438, 562), (6452, 561), r)


_ITEMS = [                                              # name, x, y, rot
    ("bike_rack",  6549.5, 514.5,  30),
    ("bench",      6470.0, 582.0, 180),
    ("bin_steel",  6489.0, 546.0,   0),
    ("bin_steel",  6545.5, 527.5,   0),
]


def place(cell):
    sf = surfaces(cell)
    for name, x, y, rot in _ITEMS:
        c = _cls(sf, x, y)
        if c in _BLOCK: continue
        if roads.in_lane(x, y, .3):
            q = roads.push_out(x, y, .55)
            if q is None or math.dist(q, (x, y)) > 4: continue
            x, y = q
            c = _cls(sf, x, y)
            if c in _BLOCK: continue
        yield "furniture/" + name, x, y, _G(x, y) + _DZ.get(c, .08), rot, 1.0