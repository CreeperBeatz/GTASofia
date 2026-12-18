"""c51_03 - Druzhba NW east: the open marketplace "Дружба 1" at the cell's south-east
corner (gravel floor, three stall canopies with crates), the fuel station price totem
next to the canopy (the canopy itself is w306226848, its pumps would stand inside the
mapped ring so they are left out), benches on the pavement by 5036-та.

All placements checked against roads.in_lane and building footprints at write time.
"""
import math
import shapely
from shapely.geometry import Polygon, box
from ks import D, ground, rng

# ---- sizes in metres ----------------------------------------------------------
MARKET = box(8578.0, -999.0, 8599.0, -976.0)      # marketplace clipped to this cell
STALLS = [(8581.0, -993.0, 0.0, "#8d5a4a"), (8584.0, -989.0, 0.0, "#5a6a7a"),
          (8597.0, -997.0, 90.0, "#77785c")]
STALL_POST, STALL_H, STALL_W = 0.09, 2.5, 3.3     # post section, eave height, canopy width
TOTEM = (8535.0, -891.0)                          # price totem by the fuel canopy
BENCHES = [(8592.0, -982.0, 270.0), (8586.0, -982.0, 270.0), (8440.0, -838.0, 90.0)]
BINS = [(8594.0, -983.0), (8445.0, -840.0)]
CRATE = [(0.46, "#a05038"), (0.44, "#5c6a48"), (0.42, "#b08a2e")]   # crate size, muted produce


def _pyramid(m, x, y, z, w, h, color):
    """Flat-shaded canopy pyramid: four triangles to an apex."""
    a = w / 2
    c = [(x - a, y - a, z), (x + a, y - a, z), (x + a, y + a, z), (x - a, y + a, z)]
    m.tri("fabric", [c[0], c[1], (x, y, z + h)], color=color)
    m.tri("fabric", [c[1], c[2], (x, y, z + h)], color=color)
    m.tri("fabric", [c[2], c[3], (x, y, z + h)], color=color)
    m.tri("fabric", [c[3], c[0], (x, y, z + h)], color=color)


def _stall(m, x, y, rot, cloth):
    c, s = math.cos(math.radians(rot)), math.sin(math.radians(rot))
    gz = ground(x, y)
    h = STALL_W / 2
    for (u, v) in ((-h, -h), (h, -h), (h, h), (-h, h)):
        px, py = x + u * c - v * s, y + u * s + v * c
        m.box("metal", (px, py, gz + STALL_H / 2), (STALL_POST, STALL_POST, STALL_H), color="#6b6e66")
    _pyramid(m, x, y, gz + STALL_H, STALL_W + 0.5, 0.7, cloth)
    m.box("wood", (x, y, gz + 0.42), (2.4, 0.9, 0.84), rot, color="#8a6a42")      # table
    for k, (sz, col) in enumerate(CRATE):                                          # produce crates
        u = -0.8 + 0.8 * k
        cx, cy = x + u * c - 0.0 * s, y + u * s + 0.0 * c
        m.box("plastic", (cx, cy, gz + 0.84 + sz / 2), (sz, sz, sz), rot, color=col)


def build(cell, m, lod):
    # worn gravel floor over the marketplace (terrain leaves it plain "flat")
    m.drape("gravel", MARKET, 0.05, 4 if lod == 0 else 8)
    for (x, y, rot, cloth) in STALLS:
        _stall(m, x, y, rot, cloth)
    # fuel price totem: steel pole, white head with a dusty red band and a dark skirt
    x, y = TOTEM
    gz = ground(x, y)
    m.box("concrete", (x, y, gz + 0.15), (0.7, 0.7, 0.3), color="#a19d92")
    m.box("metal", (x, y, gz + 2.75), (0.22, 0.22, 5.5), color="#79837c")
    m.box("flat", (x, y, gz + 4.2), (1.7, 0.36, 2.4), color="#d8d5cc")
    m.box("flat", (x, y, gz + 4.9), (1.72, 0.4, 0.55), color="#9e4638")
    m.box("metal_dark", (x, y, gz + 3.15), (1.7, 0.4, 0.35), color="#45433d")


def place(cell):
    for (x, y, rot) in BENCHES:
        yield "furniture/bench_iron", x, y, ground(x, y) + 0.06, rot, 1.0
    for (x, y) in BINS:
        yield "furniture/bin_steel", x, y, ground(x, y) + 0.06, rng(x, y, "bin").uniform(0, 360), 1.0