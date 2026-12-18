"""c35_18 (кв. Подуяне, между бул. Мадрид и Черковна): courtyard life.

Worn gravel paths between the 1930-70 brick rows, clotheslines in two courtyards,
a bench and a bin at each. The tram stop, shops and trees are handled by the
shared modules; here only what the map data does not carry.
"""
import math
import numpy as np
from shapely.geometry import LineString, Point
from ks import ground, rng, surfaces, cell_box

PATH_W = 2.2            # worn courtyard path, m
PATH_DZ = 0.09          # yard is 0.06: stay 3 cm above, no flicker
POLE_H = 2.1            # clothesline pole
POLE_R = 0.028
LINE_R = 0.006

# Courtyard polylines (x, y), drawn from the yard pockets between the rows:
#   A: the N-S corridor between the Буная-side row and the panel block
#   B: the gap between w299101346 and w299101359, east of Богдан
#   C: north courtyard behind w1493930797
PATHS = [
    [(5288, 2012), (5288, 2100)],                        # A, N-S corridor
    [(5320, 2047), (5351, 2047)],                        # B, west part
    [(5366, 2047), (5379, 2047)],                        # B, east of w299101357
    [(5246, 2192), (5276, 2192)],                        # C
]
CLOTHESLINES = [((5286.0, 2050.0), (5294.0, 2050.0)),    # corridor A, E-W
                ((5324.0, 2047.2), (5336.0, 2047.2))]    # courtyard B, E-W

BENCHES = [(5286.5, 2060.0, 270.0), (5340.0, 2046.0, 0.0)]
BINS = [(5290.0, 2062.0), (5348.0, 2046.0)]


def _free(g, S):
    """Cut away everything that is not open ground (buildings, roads, pavement, tram, play)."""
    cb = cell_box(S["_cell"])
    g = g.intersection(cb)
    for cls in ("building", "carriageway", "pavement", "path_paved", "path_unpaved",
                "tram_bed", "playground", "steps", "cut", "water", "wood"):
        geom = S.get(cls)
        if geom is not None and not geom.is_empty:
            g = g.difference(geom.buffer(0.12))
    return g


def build(cell, m, lod):
    if lod > 0:
        return
    S = dict(surfaces(cell)); S["_cell"] = cell
    r = rng(cell, "paths")

    # ---- worn gravel paths
    for pts in PATHS:
        line = LineString(pts)
        g = _free(line.buffer(PATH_W / 2, cap_style=2, join_style=2), S)
        if g.is_empty or g.area < 2:
            continue
        tone = r.uniform(-0.04, 0.04)
        m.drape("gravel", g, PATH_DZ, 3.0, "#%02x%02x%02x" % (
            int(150 + 24 * tone), int(142 + 24 * tone), int(128 + 24 * tone)))

    # ---- clotheslines: two poles + three sagging lines each
    for (a, b) in CLOTHESLINES:
        ax, ay = a; bx, by = b
        za = ground(ax, ay) + PATH_DZ; zb = ground(bx, by) + PATH_DZ
        m.tube("metal_dark", [(ax, ay, za), (ax, ay, za + POLE_H)], POLE_R, color="#454442")
        m.tube("metal_dark", [(bx, by, zb), (bx, by, zb + POLE_H)], POLE_R, color="#454442")
        for h in (POLE_H, POLE_H - 0.18, POLE_H - 0.36):
            pts = []
            n = 8
            for i in range(n + 1):
                t = i / n
                sag = -0.07 * math.sin(math.pi * t)
                pts.append((ax + (bx - ax) * t, ay + (by - ay) * t,
                            za + (zb - za) * t + h + sag))
            m.tube("metal", pts, LINE_R, sides=4)
        # one sheet of laundry now and then (muted, not a flag)
        if r.random() < 0.7:
            t0 = r.uniform(0.2, 0.6); wdt = 0.9
            t1 = min(t0 + wdt / max(1e-6, math.dist(a, b)), 0.95)
            col = r.choice(["#c8c2b4", "#aeb6ba", "#b9a98f"])
            za2 = za + POLE_H - 0.02
            m.quad("fabric",
                   (ax + (bx - ax) * t0, ay + (by - ay) * t0, za2),
                   (ax + (bx - ax) * t1, ay + (by - ay) * t1, za2),
                   (ax + (bx - ax) * t1, ay + (by - ay) * t1 - 0.02, za2 - 0.75),
                   (ax + (bx - ax) * t0, ay + (by - ay) * t0 - 0.02, za2 - 0.75),
                   color=col)


def place(cell):
    z = lambda x, y: ground(x, y) + PATH_DZ
    for x, y, rot in BENCHES:
        yield "furniture/bench", x, y, z(x, y), rot, 1.0
    for x, y in BINS:
        yield "furniture/bin_steel", x, y, z(x, y), (x * 37 + y * 13) % 360, 1.0