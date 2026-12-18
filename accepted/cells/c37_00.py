"""c37_00 - the OMV station corner and the metro box: the concrete forecourt,
a price totem at the entry side, the ticket machine by the metro and a bench
and bin on the metro plaza.

The pumps themselves cannot stand here: the canopy (w435213666) is a building
in the data and the cell rules keep geometry out of building footprints, so the
forecourt stays open like the one at c25_28 on бул. История Славянобългарска.
What a station still reads without pumps is the paved apron, the totem and the
shop, and what the metro corner is missing is anything at all: one ticket
machine, one bench, one bin.
"""
import math
import shapely
from shapely.geometry import Point
from ks import D, ground, rng, surfaces

# ---------------------------------------------------------------- sizes
APRON_DZ = 0.09           # concrete slab above the yard sheet (0.06), below the 0.2 check
APRON_GROW = 1.2          # how far the slab runs past the canopy and shop
TOTEM = (5706.0, -1578.0)         # price totem, west of the canopy, off the lanes
TICKET = (5627.2, -1564.6)        # ticket machine, on the pavement east of the metro box
BENCH = (5632.0, -1566.5)         # metro plaza
BIN = (5630.5, -1570.0)

APRON = "#a7a29a"        # worn station concrete
TOTEM_BODY = "#e9e7e1"
TOTEM_BAND = "#a3282c"   # the one saturated colour here, and it is signage
SCREEN = "#14171b"
METAL = "#565b60"
METAL_TOP = "#3f4448"

_TOTEM_H = 2.30          # post height
_TOTEM_HEAD = 0.95       # head with the price board
_MACH_D, _MACH_W, _MACH_H = 0.60, 1.00, 1.98
_DZ = {"pavement": .13, "path_paved": .13, "cycleway": .13, "steps": .13,
       "path_unpaved": .02, "grass": .06, "wood": .06, "playground": .06,
       "pitch": .06, "flowerbed": .06, "yard": .06, "parking": .0, "bare": .0,
       "industrial": .0, "building": .0}
_BLOCK = ("building", "cut", "carriageway", "tram_bed", "water")


def _dz(cell, x, y):
    sf = surfaces(cell)
    pt = Point(x, y)
    for k in _BLOCK:
        g = sf.get(k)
        if g is not None and not g.is_empty and shapely.covers(g, pt): return 0.0
    for k, g in sf.items():
        if k not in _BLOCK and g is not None and not g.is_empty and shapely.covers(g, pt):
            return _DZ.get(k, 0.0)
    return 0.0


def _totem(m, x, y, zg, lod):
    m.box("metal", (x, y, zg + _TOTEM_H / 2), (0.28, 0.28, _TOTEM_H), color=METAL)
    hz = zg + _TOTEM_H + _TOTEM_HEAD / 2
    m.box("plastic", (x, y, hz), (0.34, 1.15, _TOTEM_HEAD), color=TOTEM_BODY)
    m.box("plastic", (x, y, zg + _TOTEM_H + _TOTEM_HEAD - 0.09), (0.36, 1.17, 0.18), color=TOTEM_BAND)
    if lod: return
    m.box("metal_dark", (x - 0.18, y, hz - 0.08), (0.03, 0.95, 0.55), color=SCREEN)      # price board
    m.box("metal_dark", (x - 0.18, y, zg + 1.15), (0.03, 0.22, 0.30), color=METAL_TOP)   # card reader


def _machine(m, x, y, zg, lod):
    m.box("metal", (x, y, zg + _MACH_H / 2), (_MACH_D, _MACH_W, _MACH_H), color=METAL)
    m.box("metal", (x, y, zg + _MACH_H + 0.04), (_MACH_D + 0.10, _MACH_W + 0.08, 0.08), color=METAL_TOP)
    if lod: return
    xf = x - _MACH_D / 2
    m.box("metal_dark", (xf - 0.015, y, zg + 1.42), (0.03, 0.62, 0.46), color=SCREEN)     # screen
    m.box("metal_dark", (xf - 0.015, y, zg + 1.02), (0.03, 0.40, 0.10), color=METAL_TOP)  # slot
    m.box("metal_dark", (xf - 0.015, y, zg + 0.55), (0.03, 0.50, 0.24), color=METAL_TOP)  # printer


def build(cell, m, lod):
    can = D.by_id["w435213666"].poly()
    shop = D.by_id["w166110289"].poly()
    m.drape("concrete", shapely.union_all([can, shop]).buffer(APRON_GROW), APRON_DZ, step=2.0, color=APRON)
    x, y = TOTEM
    _totem(m, x, y, ground(x, y), lod)
    x, y = TICKET
    _machine(m, x, y, ground(x, y), lod)


def place(cell):
    x, y = BENCH
    yield "furniture/bench", x, y, ground(x, y) + _dz(cell, x, y), 180.0, 1.0
    x, y = BIN
    yield "furniture/bin_steel", x, y, ground(x, y) + _dz(cell, x, y), 0.0, 1.0