"""c53_06: the valley under the bul. Брюксел / Христофор Колумб viaducts. Two buildings at the foot:
the retail strip m2882319648 along the boulevard approach and the house m2887119661 squeezed
between the road viaduct and the old rail. An OSM track (grass surface) still runs diagonally
across the valley east of the house and a short spur stub in the north-west: this file lays
ballast, sleepers and rails on both, plus a worn soil footpath from the strip around the house
to its door, and bins at the shop doors. Viaduct piers and decks belong to structures.py."""
import math
import numpy as np
import shapely
from shapely.geometry import LineString, Point, Polygon, box as SBox
from ks import D, ground, rng, surfaces, cell_box

DZ_BALLAST = .14
DZ_PATH = .09
BALLAST_COL = "#9a948a"
PATH_COL = "#c4bdae"    # worn gravel footpath; the soil texture turns mid tints orange
GAUGE2 = .7175
RAIL_R = .055
RAIL_COL = "#7d7469"
SLEEP_COL = "#5f5342"


def _track_ways(cell):
    cb = cell_box(cell)
    out = []
    for r in D.roads:
        if r["kind"] != "track" or len(r["pts"]) < 2: continue
        ln = LineString([p[:2] for p in r["pts"]])
        if not ln.intersects(cb): continue
        g = ln.intersection(cb)
        for q in (g.geoms if hasattr(g, "geoms") else [g]):
            if q.geom_type == "LineString" and q.length > 3: out.append(q)
    return out


def _rails(m, lod, lines):
    step_dz = 2 if lod == 0 else 8               # coarser ground grid far away
    step = 2.0 if lod == 0 else 6.0              # rail sample spacing
    sides = 4 if lod == 0 else 3
    for line in lines:
        m.drape("ballast", line.buffer(1.8, cap_style=2, join_style=2), DZ_BALLAST, step_dz, BALLAST_COL)
        L = line.length
        n = int(L // step) + 1
        xs, ys = [], []
        for t in np.linspace(0, L, n):
            p = line.interpolate(float(t))
            xs.append(p.x); ys.append(p.y)
        xs, ys = np.array(xs), np.array(ys)
        dx, dy = np.gradient(xs), np.gradient(ys)
        l = np.maximum(np.hypot(dx, dy), 1e-9)
        nx, ny = -dy / l, dx / l
        zg = ground(xs, ys)
        for o in (GAUGE2, -GAUGE2):
            pts = [(xs[i] + nx[i] * o, ys[i] + ny[i] * o, float(zg[i]) + DZ_BALLAST + .13 + RAIL_R) for i in range(n)]
            m.tube("rail", pts, RAIL_R, sides, RAIL_COL)
        if lod == 0:
            for i in range(int(L // .8)):
                t = i * .8 + .4
                p = line.interpolate(float(t))
                q = line.interpolate(min(L, float(t) + .3))
                a = math.degrees(math.atan2(q.y - p.y, q.x - p.x)) + 90
                m.box("wood", (p.x, p.y, float(ground(p.x, p.y)) + DZ_BALLAST + .065), (2.3, .26, .13), a, SLEEP_COL)


# worn footpath: along the strip's south-east face, round the house to its door
PATH = [(8817.0, -377.0), (8825.0, -360.0), (8833.0, -343.0), (8840.0, -327.0),
        (8852.0, -331.0), (8860.0, -334.0), (8884.0, -336.5), (8884.0, -341.0),
        (8872.0, -345.2), (8862.0, -344.8)]


def build(cell, m, lod):
    rng(cell, "valley")
    _rails(m, lod, _track_ways(cell))
    line = LineString(PATH)
    m.drape("gravel", line.buffer(1.2, cap_style=2, join_style=1), DZ_PATH, 2 if lod == 0 else 4, PATH_COL)


def place(cell):
    g = lambda x, y: float(ground(x, y))
    # bins at the shop doors, 1.6 m out from the long south-east wall of the strip
    p0, p1 = (8815.9, -378.4), (8840.3, -325.2)
    dx, dy = p1[0] - p0[0], p1[1] - p0[1]
    L = math.hypot(dx, dy); ux, uy = dx / L, dy / L
    nx, ny = uy, -ux                                     # outward, south-east
    for t in (12, 24, 36, 48):
        x, y = p0[0] + ux * t + nx * 1.6, p0[1] + uy * t + ny * 1.6
        yield "furniture/bin_steel", x, y, g(x, y), math.degrees(math.atan2(uy, ux)), 1.0
    yield "furniture/bin_steel", 8864.0, -344.8, g(8864, -344.8), 90, 1.0
    yield "vehicles/hatch", 8845.5, -319.0, g(8845.5, -319), 65, 1.0