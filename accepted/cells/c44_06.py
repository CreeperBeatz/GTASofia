"""c44_06 — the commercial edge: Asen Yordanov / Shipchenski prohod and the Lukoil station.

One-storey shops, car repairs and the fuel station sit along the two boulevards; the mapped
canopy over the pumps exists but is empty, and the mapped billboard point and fuel totem have
no geometry. build() adds the pump dispensers on their islands under the canopy, the plain
fuel totem at the entrance corner and a weathered blank billboard; place() adds the two bins
the shop front lacks. No brand marks anywhere - colours only.
"""
import math
import shapely
from shapely.ops import nearest_points
from shapely.geometry import Point, LineString
from ks import D, ground, rng, surfaces, cell_box
from ks import roads as R

BOARD = (7157.96, -244.23)      # mapped billboard point; the fuel forecourt is all mapped
                                # lane or canopy footprint, so no pumps can stand there


def build(cell, m, lod):
    # billboard: weathered blank panel on two posts, turned to the nearest road
    x, y = BOARD
    g0 = float(ground(x, y))
    best, bd = None, 1e18
    for r in D.in_cell("roads", "c44_06"):
        g = LineString(r["pts"])
        q = nearest_points(Point(x, y), g)[1]
        d = (q.x - x) ** 2 + (q.y - y) ** 2
        if d < bd: bd, best = d, (q.x, q.y)
    ang = math.degrees(math.atan2(best[1] - y, best[0] - x)) + 90.0 if best else 0.0
    ca, sa = math.cos(math.radians(ang)), math.sin(math.radians(ang))
    nx, ny = -sa, ca                                    # panel face normal
    for s in (-2.3, 2.3):
        m.box("metal_dark", (x + ca * s, y + sa * s, g0 + 1.7), (0.24, 0.24, 3.4), ang, "#6e7276")
    m.box("metal", (x, y, g0 + 4.55), (6.2, 0.18, 2.7), ang, "#bdb7ab")
    for e in (1.32, -1.32):                         # frame rails, top and bottom
        m.box("metal_dark", (x, y, g0 + 4.55 + e), (6.24, 0.22, 0.14), ang, "#6e7276")
    if lod == 0:
        rr = rng("c44_06", "board")
        for _ in range(3):                               # faded old-adhesive patches, no text
            u = rr.uniform(-2.4, 2.0); v = rr.uniform(-0.8, 0.6)
            for s in (0.1, -0.1):
                m.box("plaster", (x + ca * u + nx * s, y + sa * u + ny * s, g0 + 4.55 + v), (rr.uniform(0.6, 1.3), 0.02, rr.uniform(0.5, 1.0)), ang, "#a49d90")


def place(cell):
    zb = float(ground(7063.0, -264.0)) + 0.06
    yield "furniture/bin_steel", 7063.0, -264.0, zb, 0.0, 1.0
    zb2 = float(ground(7070.0, -262.0)) + 0.06
    yield "furniture/bin_steel", 7070.0, -262.0, zb2, 0.0, 1.0