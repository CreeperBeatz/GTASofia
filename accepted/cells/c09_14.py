"""c09_14: the Lagera west factory strip along Костенец street.

Dirt service street, pavements with young street trees, low industrial halls with
worn yards between them, a renovated hostel on the corner. This module lays the worn
tracks through the yards, gravel aprons at the hall gates, plain company sign boards
(no text the atlas cannot render), and places lamps, bins, benches and parked vans.
"""
import math
from ks import D, ground, rng, surfaces, cell_box
from ks import roads as R


def _track(m, pts, w=1.6, dz=.045, mat="soil", color="#857a66"):
    """A worn dirt track following the terrain."""
    m.ribbon(mat, pts, w, lambda xs, ys: ground(xs, ys) + dz, color)


def _board(m, x, y, rot_deg, w=2.4, h=1.0, post=1.6, color="#33566e"):
    """Plain company sign board on two metal posts: the sign atlas has no company names."""
    z = float(ground(x, y))
    a = math.radians(rot_deg)
    for s in (-1, 1):
        px = x + s * (w / 2 - .25) * math.cos(a); py = y + s * (w / 2 - .25) * math.sin(a)
        m.box("metal", (px, py, z + post / 2), (.09, .09, post), rot_deg, "#63665f")
    m.box("sign", (x, y, z + post + h / 2 - .06), (w, .07, h), rot_deg, color)
    m.box("sign", (x, y, z + post + h / 2 - .06), (w + .02, .09, h + .02), rot_deg, "#b9b7ae")
    m.box("sign", (x, y, z + post + h / 2 - .06), (w - .18, .11, h - .18), rot_deg, color)


def build(cell, m, lod):
    r = rng(cell, "cells")
    # ---- worn tracks north of the street, between the road and the hall row
    _track(m, [(30, 1327), (55, 1330), (90, 1332), (120, 1336), (150, 1341), (160, 1352)], 1.8)
    _track(m, [(90, 1316), (90, 1325)], 1.6)                    # hostel front door
    _track(m, [(44, 1325), (44, 1331)], 1.5)                    # w393288579
    _track(m, [(128, 1341), (128, 1356)], 1.5)                  # Колев и Колев yard
    _track(m, [(151, 1350), (160, 1358), (166, 1362)], 1.6)     # over to w167323957
    # ---- worn tracks south of the street, around the Интрансмаш hall yard
    _track(m, [(6, 1256), (20, 1250), (42, 1238), (60, 1236)], 1.8)
    _track(m, [(60, 1236), (66, 1226), (66, 1210)], 1.6)        # to the hall door
    _track(m, [(66, 1210), (86, 1208), (96, 1216)], 1.5)        # along w389615251
    _track(m, [(49, 1246), (49, 1252), (62, 1256)], 1.4)        # to m223
    if lod == 0:
        # gravel aprons at the two hall gates and the hostel entry
        from shapely.geometry import Point
        for x, y in [(66, 1208), (90, 1314), (128, 1356)]:
            m.drape("gravel", Point(x, y).buffer(2.6, 8), .05, 2.0)
        # company sign boards: Интрансмаш at the yard gate, Софийска вода by their plot
        _board(m, 21, 1249, 215, 2.8, 1.1, 1.7, "#31536b")
        _board(m, 74, 1371, 185, 2.6, 1.0, 1.6, "#4a6b52")


def place(cell):
    # lamps along Костенец street (arm towards the carriageway)
    for x, y, rot in [(8, 1331, -95), (38, 1315, -80), (68, 1315, -85), (98, 1318, -85), (128, 1325, -80)]:
        p = R.push_out(x, y, 1.2)
        if p: yield "lights/lamp_steel", p[0], p[1], ground(p[0], p[1]) + .13, rot, 1.0
    # hostel: bins, a bench, bollards at the entry (all on the pavement: +0.13)
    yield "furniture/bin_steel", 87.5, 1314.2, ground(87.5, 1314.2) + .13, 20, 1.0
    yield "furniture/bin_steel", 88.6, 1314.0, ground(88.6, 1314.0) + .13, 200, 1.0
    yield "furniture/bench_iron", 92.5, 1314.6, ground(92.5, 1314.6) + .13, 180, 1.0
    for x in (90.4, 91.6):
        yield "furniture/bollard", x, 1314.9, ground(x, 1314.9) + .13, 0, 1.0
    # factory yard: waste containers
    # (parked vehicles removed: the whole vehicles/ prop family renders as
    # disjointed geometry — front body section detached, floating roof panels;
    # reported in review.json)
    yield "furniture/container", 60, 1238, ground(60, 1238), 35, 1.0
    yield "furniture/container", 64, 1242, ground(64, 1242), 35, 1.0