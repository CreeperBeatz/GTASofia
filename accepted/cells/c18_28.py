"""c18_28 - streets and courtyards at the north end of бул. Княгиня Мария Луиза (Banishora).

Hand-built details the data-driven modules do not cover:
  * the 4 OSM "elevator" points (accessible-lift shafts by the metro line): small glass/steel shafts
  * the 2 vending machines (drinks by the kindergarten yard, tickets by the tram stop)
  * the billboard on the grass strip at the cell's west corner: plain weathered panel, no logo
  * two murals on the walls of the kiosk row / service hut (1832, 4156) and (1829.5, 4144.2)
  * the kindergarten (r7734888) courtyard: paved yard, sandpit with timber edge
  * benches and bins on the pavement by the tram stop and the two metro entrances
Standalone: nothing is imported from other gen/cells files.
"""
import math
import shapely
from shapely.geometry import Polygon, Point, box as sbox
from ks import Mesh, Wall, D, ground, rng, surfaces

# ------------------------------------------------------------------ constants (m)
LIFT = (2.2, 2.2, 5.2)            # shaft width, depth, glass height
LIFT_POST = 0.07                  # corner post radius
VEND = (0.85, 0.72, 1.95)         # vending cabinet w, d, h
BOARD = dict(x=1805.7, y=4178.2, face=66.5,   # facing the boulevard (road dir 156.5)
             w=6.4, h=3.2, z0=4.2, post=2.2)  # panel width/height, bottom above ground, post offset
SANDBOX = dict(c=(1818.3, 4006.3), w=4.4, d=3.0, rot=30.0)
KG_YARD = [[1817.07, 4000.27], [1811.11, 4010.63], [1823.25, 4017.57], [1829.2, 4007.21]]   # hole of r7734888
# murals: (wall a->d, outward normal n, t range, z range, base colour, inner colour)
MURALS = [
    dict(a=(1834.46, 4159.26), d=(-4.89, -6.14), n=(-0.782, 0.623), t=(0.26, 0.72), z=(-36.55, -34.75),
         c1="#7d938d", c2="#b39b68", t2=(0.34, 0.64), z2=(-36.20, -35.00)),
    dict(a=(1830.90, 4147.30), d=(-2.13, -4.86), n=(-0.915, 0.401), t=(0.22, 0.78), z=(-36.60, -34.70),
         c1="#6f8391", c2="#c9bfa2", t2=(0.30, 0.70), z2=(-36.25, -35.05)),
]
# the OSM lift points near the tram line sit in the tram bed / carriageway: snapped a few m west onto the yard
LIFTS = [(1983.9, 4121.7, 90.0), (1956.3, 4060.0, 90.0), (1952.6, 4098.7, 180.0), (1956.7, 4107.5, 180.0)]
VENDING = [(1906.2, 4169.5, 90.0, "drinks"), (1965.0, 4103.0, 180.0, "tickets")]   # 2nd one moved off the tram bed onto the yard strip
STEEL = "#71777b"
DARK = "#33363a"
GALV = "#90959a"
WOOD = "#8a6a42"

# ------------------------------------------------------------------ helpers
_DZ = {"pavement": .13, "path_paved": .13, "cycleway": .13, "steps": .13,
       "grass": .06, "yard": .06, "wood": .06, "playground": .06, "flowerbed": .06,
       "bare": .02, "path_unpaved": .02}

def _pad(cell, x, y, on_pave=None):
    """ground(x, y) + the height of the surface sheet it stands on."""
    g = ground(x, y)
    try:
        S = surfaces(cell)
        for k, v in _DZ.items():
            s = S.get(k)
            if s is not None and s.covers(Point(x, y)):
                return g + v
    except Exception:
        pass
    return g + (.13 if on_pave else .06)

# ------------------------------------------------------------------ pieces
def _lift(m, x, y, rot, lod):
    """Accessible-lift shaft: concrete pad, 4 steel posts, glass walls, dark door, flat cap."""
    w, d, h = LIFT
    z = ground(x, y)
    r = rng(x, y, "lift")
    c, s = math.cos(math.radians(rot)), math.sin(math.radians(rot))
    P = lambda u, v: (x + u * c - v * s, y + u * s + v * c)          # local +u = door side
    m.box("concrete", (*P(0, 0), z + .09), (w + .3, d + .3, .18), rot=rot, color="#a19d92")
    for u, v in ((w / 2, d / 2), (w / 2, -d / 2), (-w / 2, d / 2), (-w / 2, -d / 2)):
        m.tube("metal_dark", [(*P(u, v), z + .18), (*P(u, v), z + .18 + h)], LIFT_POST, 6, DARK)
    q = lambda u0, v0, u1, v1, z0, z1: m.quad("glass", (*P(u0, v0), z + z0), (*P(u1, v1), z + z0),
                                              (*P(u1, v1), z + z1), (*P(u0, v0), z + z1), "#8fa2ab")
    q(w / 2 - .02, -d / 2 + .02, w / 2 - .02, d / 2 - .02, .5, h)             # door side: glass over the door
    q(-w / 2 + .02, -d / 2 + .02, -w / 2 + .02, d / 2 - .02, .3, h)
    q(-w / 2 + .02, d / 2 - .02, w / 2 - .02, d / 2 - .02, .3, h)
    q(-w / 2 + .02, -d / 2 + .02, w / 2 - .02, -d / 2 + .02, .3, h)
    if lod == 0:
        m.quad("door", (*P(w / 2 + .01, -.45), z + .2), (*P(w / 2 + .01, .45), z + .2),
               (*P(w / 2 + .01, .45), z + 2.3), (*P(w / 2 + .01, -.45), z + 2.3), "#4a565e")
        m.tube("metal", [(*P(w / 2 + .06, .3), z + 1.0), (*P(w / 2 + .06, .3), z + 1.5)], .02, 4, GALV)
    m.box("metal_dark", (*P(0, 0), z + .18 + h + .06), (w + .24, d + .24, .12), rot=rot, color=DARK)

def _vending(m, x, y, rot, kind, lod):
    """A vending cabinet: metal box, glass front, coin slot, small plinth."""
    w, d, h = VEND
    z = ground(x, y)
    c, s = math.cos(math.radians(rot)), math.sin(math.radians(rot))
    P = lambda u, v, zz: (x + u * c - v * s, y + u * s + v * c, zz)
    col = {"drinks": "#7c4a3e", "tickets": "#4c5a63"}[kind]
    m.box("concrete", (*P(0, 0, 0)[:2], z + .04), (w + .1, d + .1, .08), rot=rot, color="#9d9a92")
    m.box("metal", (*P(0, 0, 0)[:2], z + .08 + h / 2), (w, d, h), rot=rot, color=col)
    if lod == 0:
        m.quad("glass_shop", P(w / 2 - .30, -d / 2 + .08, z + .55), P(w / 2 - .30, d / 2 - .08, z + .55),
               P(w / 2 - .30, d / 2 - .08, z + h - .25), P(w / 2 - .30, -d / 2 + .08, z + h - .25), "#39434b")
        m.quad("metal_dark", P(w / 2 + .012, -d / 2 + .06, z + .18), P(w / 2 + .012, d / 2 - .06, z + .18),
               P(w / 2 + .012, d / 2 - .06, z + .5), P(w / 2 + .012, -d / 2 + .06, z + .5), DARK)

def _billboard(m, lod):
    """Plain weathered billboard on two galv posts, facing the boulevard."""
    b = BOARD
    x, y = b["x"], b["y"]
    z = ground(x, y)
    a = math.radians(b["face"])
    c, s = math.cos(a), math.sin(a)
    P = lambda u, v, zz: (x + u * c - v * s, y + u * s + v * c, zz)     # +u = facing direction
    for v in (-b["post"], b["post"]):
        m.box("concrete", P(0, v, z + .12)[:2] + (z + .12,), (.7, .7, .24), rot=b["face"], color="#a19d92")
        m.tube("metal", [P(0, v, z + .2), P(0, v, z + b["z0"] + b["h"] - .3)], .13, 8, GALV)
    zb, zt = z + b["z0"], z + b["z0"] + b["h"]
    m.box("metal_dark", P(-.02, 0, (zb + zt) / 2)[:2] + ((zb + zt) / 2,), (.16, b["w"], b["h"]),
          rot=b["face"], color="#5c6165")
    m.quad("flat", P(.105, -b["w"] / 2 + .1, zb + .1), P(.105, b["w"] / 2 - .1, zb + .1),
           P(.105, b["w"] / 2 - .1, zt - .1), P(.105, -b["w"] / 2 + .1, zt - .1), "#a9a396")
    m.quad("flat", P(-.105, b["w"] / 2 - .1, zb + .1), P(-.105, -b["w"] / 2 + .1, zb + .1),
           P(-.105, -b["w"] / 2 + .1, zt - .1), P(-.105, b["w"] / 2 - .1, zt - .1), "#8f8a7e")
    if lod == 0:                                   # weather streaks and a rusted frame edge
        m.quad("flat", P(.115, -b["w"] / 2 + .1, zb + .1), P(.115, -.6, zb + .1),
               P(.115, -1.2, zb + 1.6), P(.115, -b["w"] / 2 + .1, zb + 1.1), "#93897a")
        m.quad("flat", P(.115, b["w"] / 2 - 1.4, zt - .1), P(.115, b["w"] / 2 - .1, zt - .1),
               P(.115, b["w"] / 2 - .1, zt - 1.2), P(.115, b["w"] / 2 - 2.0, zt - .7), "#96907f")
        for v in (-b["post"], b["post"]):          # diagonal brace
            m.tube("metal", [P(0, v, z + 2.6), P(0, v * .25, z + b["z0"] + .2)], .05, 5, GALV)

def _mural(m, mu):
    """Two flat colour rectangles 4-7 cm off the wall: a faded mural, no figure."""
    a, d, n = mu["a"], mu["d"], mu["n"]
    L = math.hypot(*d)
    u = (d[0] / L, d[1] / L)
    def pt(t, off):
        return (a[0] + u[0] * t * L + n[0] * off, a[1] + u[1] * t * L + n[1] * off)
    t0, t1 = mu["t"]; z0, z1 = mu["z"]
    p0, p1 = pt(t0, .04), pt(t1, .04)
    m.quad("flat", (*p0, z0), (*p1, z0), (*p1, z1), (*p0, z1), mu["c1"])
    t0, t1 = mu["t2"]; z0, z1 = mu["z2"]
    p0, p1 = pt(t0, .07), pt(t1, .07)
    m.quad("flat", (*p0, z0), (*p1, z0), (*p1, z1), (*p0, z1), mu["c2"])

def _kindergarten(cell, m, lod):
    """Paved yard + sandpit with a timber edge inside the U-plan courtyard of r7734888."""
    yard = Polygon(KG_YARD)
    step = 2 if lod == 0 else 4
    m.drape("paving_slab", yard.buffer(-.5), dz=.13, step=step, color="#b9b4a6")
    sb = SANDBOX
    ca, sa = math.cos(math.radians(sb["rot"])), math.sin(math.radians(sb["rot"]))
    cx, cy = sb["c"]
    rect = [(cx + u * ca - v * sa, cy + u * sa + v * ca)
            for u, v in ((-sb["w"] / 2, -sb["d"] / 2), (sb["w"] / 2, -sb["d"] / 2),
                         (sb["w"] / 2, sb["d"] / 2), (-sb["w"] / 2, sb["d"] / 2))]
    m.drape("sand", Polygon(rect), dz=.10, step=step)
    if lod == 0:                                   # timber edge, sunk a little into the yard
        zs = [ground(*p) for p in rect]
        for i in range(4):
            p, q = rect[i], rect[(i + 1) % 4]
            m.wall("wood", Wall(p, q, min(zs) - .12, max(zs) + .22), color=WOOD)

# ------------------------------------------------------------------ build / place
def build(cell, m, lod):
    for x, y, rot in LIFTS:
        _lift(m, x, y, rot, lod)
    for x, y, rot, kind in VENDING:
        _vending(m, x, y, rot, kind, lod)
    _billboard(m, lod)
    for mu in MURALS:
        _mural(m, mu)
    _kindergarten(cell, m, lod)

def place(cell):
    zt = lambda x, y: _pad(cell, x, y)
    # tram stop "метростанция Княгиня Мария Луиза": benches on the pavement south of the bed, looking at the tram
    yield "furniture/bench_iron", 1840.8, 4116.9, zt(1840.8, 4116.9), 85.0, 1.0
    yield "furniture/bench_iron", 1836.8, 4118.3, zt(1836.8, 4118.3), 55.0, 1.0
    yield "furniture/bin_steel", 1843.9, 4117.6, zt(1843.9, 4117.6), 0.0, 1.0
    # metro entrance 1 (ж.к. Банишора)
    yield "furniture/bench_iron", 1921.5, 4067.0, zt(1921.5, 4067.0), 5.0, 1.0
    yield "furniture/bin_steel", 1924.3, 4064.6, zt(1924.3, 4064.6), 0.0, 1.0
    # metro entrance 2 (Надлез Надежда)
    yield "furniture/bench_iron", 1954.8, 4135.8, zt(1954.8, 4135.8), 343.0, 1.0
    yield "furniture/bin_steel", 1953.0, 4134.2, zt(1953.0, 4134.2), 0.0, 1.0
    # kindergarten courtyard toys (stand on the paved yard, +13 cm)
    k = lambda x, y: ground(x, y) + .13
    yield "furniture/slide", 1822.8, 4012.8, k(1822.8, 4012.8), 210.0, 1.0
    yield "furniture/swing", 1816.4, 4005.4, k(1816.4, 4005.4), 30.0, 1.0
    yield "furniture/spring_rider", 1820.5, 4003.5, k(1820.5, 4003.5), 300.0, 1.0