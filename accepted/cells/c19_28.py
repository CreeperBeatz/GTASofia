"""c19_28 - the east end of бул. Княгиня Мария Луиза: metro line, tram stop "Пета градска болница".

Hand-built details the data-driven modules do not cover:
  * the 4 OSM "elevator" points (accessible-lift shafts along the metro line): two of the
    mapped points stand in the tram bed / carriageway, so they are snapped a few m onto the
    nearest pavement / grass strip. Small glass/steel shafts, modest on purpose.
  * the 1 vending machine (public-transport tickets): its point is in the middle of the
    carriageway; moved ~3 m west onto the yard strip between tram bed and buildings.
  * a bench by the tram stop platform and benches + bins round metro entrances 3 and 4.
Standalone: nothing is imported from other gen/cells files.
"""
import math
from shapely.geometry import Point
from ks import Mesh, Wall, D, ground, rng, surfaces

# ------------------------------------------------------------------ constants (m)
LIFT = (2.2, 2.2, 5.2)            # shaft width, depth, glass height
LIFT_POST = 0.07                  # corner post radius
VEND = (0.85, 0.72, 1.95)         # vending cabinet w, d, h
# the 4 OSM lift points; the two east ones (2053.5, 4054.2) and (2058.1, 4063.2) sit in the
# tram bed / carriageway and are snapped to the pavement and the grass median
LIFTS = [(2018.3, 4035.3, 90.0), (2053.5, 4087.9, 270.0),
         (2057.3, 4057.5, 180.0), (2054.4, 4060.5, 0.0)]
VENDING = [(2041.0, 4054.7, 0.0, "tickets")]   # point (2043.2, 4056.7) is in the lane; moved onto the yard
STEEL = "#71777b"
DARK = "#33363a"
GALV = "#90959a"

_DZ = {"pavement": .13, "path_paved": .13, "cycleway": .13, "steps": .13,
       "grass": .06, "yard": .06, "wood": .06, "playground": .06, "flowerbed": .06,
       "bare": .02, "path_unpaved": .02}

def _pad(cell, x, y):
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
    return g + .06

# ------------------------------------------------------------------ pieces
def _lift(m, x, y, rot, lod):
    """Accessible-lift shaft: concrete pad, 4 steel posts, glass walls, dark door, flat cap."""
    w, d, h = LIFT
    z = ground(x, y)
    c, s = math.cos(math.radians(rot)), math.sin(math.radians(rot))
    P = lambda u, v: (x + u * c - v * s, y + u * s + v * c)          # local +u = door side
    if lod:                                  # far: one block, no frame
        m.box("concrete", (*P(0, 0), z + .09), (w + .3, d + .3, .18), rot=rot, color="#a19d92")
        m.box("glass", (*P(0, 0), z + .18 + h / 2), (w - .1, d - .1, h), rot=rot, color="#8fa2ab")
        m.box("metal_dark", (*P(0, 0), z + .18 + h + .06), (w + .24, d + .24, .12), rot=rot, color=DARK)
        return
    m.box("concrete", (*P(0, 0), z + .09), (w + .3, d + .3, .18), rot=rot, color="#a19d92")
    for u, v in ((w / 2, d / 2), (w / 2, -d / 2), (-w / 2, d / 2), (-w / 2, -d / 2)):
        m.tube("metal_dark", [(*P(u, v), z + .18), (*P(u, v), z + .18 + h)], LIFT_POST, 6, DARK)
    q = lambda u0, v0, u1, v1, z0, z1: m.quad("glass", (*P(u0, v0), z + z0), (*P(u1, v1), z + z0),
                                              (*P(u1, v1), z + z1), (*P(u0, v0), z + z1), "#8fa2ab")
    q(w / 2 - .02, -d / 2 + .02, w / 2 - .02, d / 2 - .02, .5, h)             # door side: glass over the door
    q(-w / 2 + .02, -d / 2 + .02, -w / 2 + .02, d / 2 - .02, .3, h)
    q(-w / 2 + .02, d / 2 - .02, w / 2 - .02, d / 2 - .02, .3, h)
    q(-w / 2 + .02, -d / 2 + .02, w / 2 - .02, -d / 2 + .02, .3, h)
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
    m.box("concrete", (x, y, z + .04), (w + .1, d + .1, .08), rot=rot, color="#9d9a92")
    m.box("metal", (x, y, z + .08 + h / 2), (w, d, h), rot=rot, color=col)
    if lod == 0:
        m.quad("glass_shop", P(w / 2 - .30, -d / 2 + .08, z + .55), P(w / 2 - .30, d / 2 - .08, z + .55),
               P(w / 2 - .30, d / 2 - .08, z + h - .25), P(w / 2 - .30, -d / 2 + .08, z + h - .25), "#39434b")
        m.quad("metal_dark", P(w / 2 + .012, -d / 2 + .06, z + .18), P(w / 2 + .012, d / 2 - .06, z + .18),
               P(w / 2 + .012, d / 2 - .06, z + .5), P(w / 2 + .012, -d / 2 + .06, z + .5), DARK)

# ------------------------------------------------------------------ build / place
def build(cell, m, lod):
    for x, y, rot in LIFTS:
        _lift(m, x, y, rot, lod)
    for x, y, rot, kind in VENDING:
        _vending(m, x, y, rot, kind, lod)

def place(cell):
    zt = lambda x, y: _pad(cell, x, y)
    # tram stop "Пета градска болница" (2123.1, 4019.1): a bench on the paved path east of the stop
    yield "furniture/bench_iron", 2128.0, 4020.0, zt(2128.0, 4020.0), 270.0, 1.0
    # metro entrance 4 (бул. Княгиня Мария Луиза, 2079.5, 4074.5)
    yield "furniture/bench_iron", 2082.5, 4072.5, zt(2082.5, 4072.5), 295.0, 1.0
    yield "furniture/bin_steel", 2079.4, 4072.5, zt(2079.4, 4072.5), 0.0, 1.0
    # metro entrance 3 (Пета градска болница, 2043.3, 4021.0): bin on the pavement north of the entrance
    yield "furniture/bin_steel", 2043.3, 4024.0, zt(2043.3, 4024.0), 0.0, 1.0