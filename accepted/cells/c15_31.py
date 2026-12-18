"""c15_31: the tail of the freight siding runs through the south-west corner of this cell (a turnout
by the switch points), then the landuse=railway strip turns into the garage co-op and the small
houses of Nikola Petrov street. What the generic modules leave empty: the track stub (ballast +
rails), a worn footpath from the street down to the garages, bins at the garage row."""
import math
import shapely
from shapely.geometry import LineString
from ks import D, ground, rng
from ks import roads as R

# the three rail_rail ways that belong to the next cell but cross this corner (coords from the map data)
RAILS = [
    [(1181.8, 4634.4), (1196.3, 4630.0), (1229.2, 4617.1), (1566.1, 4455.5), (1613.4, 4428.9)],
    [(1177.5, 4630.3), (1201.7, 4620.3), (1543.5, 4455.6), (1573.2, 4439.4)],
    [(1639.7, 4417.0), (1605.1, 4426.6), (1556.8, 4441.2), (1524.8, 4452.3), (1259.8, 4581.9),
     (1232.5, 4596.9), (1206.1, 4615.1), (1177.5, 4630.3), (1143.6, 4648.1)],
]

GAUGE = 0.75
BED_W = 2.0
BED_Z = 0.17          # ballast top above terrain (the corridor's industrial pads sit at +0.02..0.04)
SLEEP_L = 2.4
SLEEP_W = 0.24
SLEEP_H = 0.15
SLEEP_STEP = 1.7
RAIL_R = 0.045


def _tracks(m, lod, box):
    rail_z = BED_Z + SLEEP_H + RAIL_R - 0.01
    for pts in RAILS:
        out = LineString(pts).intersection(box)
        for part in getattr(out, "geoms", [out]):
            if part.is_empty or part.geom_type != "LineString" or part.length < 1.0:
                continue
            g = part.buffer(BED_W, cap_style=2)
            if not g.is_empty:
                m.drape("ballast", g, BED_Z, 2.0 if lod == 0 else 4.0, color="#87817a")  # dark tint: the bed must read against the pale industrial pads
            if lod == 0:   # sleepers: only up close, the count would blow the far-lod budget
                ns = max(1, int(part.length / SLEEP_STEP))
                for i in range(ns):
                    p = part.interpolate((i + 0.5) / ns, normalized=True)
                    q = part.interpolate(min(1.0, (i + 1.5) / ns), normalized=True)
                    a2 = part.interpolate(max(0.0, (i - 0.5) / ns), normalized=True)
                    ang = math.degrees(math.atan2(q.y - a2.y, q.x - a2.x))
                    m.box("concrete", (p.x, p.y, ground(p.x, p.y) + BED_Z + SLEEP_H / 2),
                          (SLEEP_W, SLEEP_L, SLEEP_H), ang + 90.0, "#6e675c", bottom=False)
            if lod > 1:
                continue
            step = 4.0 if lod == 0 else 8.0
            n = max(2, int(part.length / step))
            P = [part.interpolate(i / n, normalized=True) for i in range(n + 1)]
            for s in (GAUGE, -GAUGE):
                row = []
                for i, p in enumerate(P):
                    a, b = P[max(0, i - 1)], P[min(n, i + 1)]
                    dx, dy = b.x - a.x, b.y - a.y
                    L = math.hypot(dx, dy) or 1.0
                    x, y = p.x - dy / L * s, p.y + dx / L * s
                    row.append((x, y, ground(x, y) + rail_z))
                m.tube("rail", row, RAIL_R, sides=4, color="#6e6a63")


def _path(m, pts, w=1.3):
    # +0.09 keeps the strip over the grass drapes (+0.06) without poking through pavements (+0.13)
    p = [R.push_out(x, y, 0.4) for x, y in pts]
    m.ribbon("gravel", p, w, lambda xs, ys: ground(xs, ys) + 0.09, color="#d8d4cc")


def build(cell, m, lod):
    x0, y0, x1, y1 = D.cells[cell]["bounds"]
    from shapely.geometry import box as sbox
    box = sbox(x0, y0, x1, y1)
    _tracks(m, lod, box)
    if lod > 1:
        return
    # footpath from the head of Nikola Petrov street down to the garage co-op yard
    _path(m, [(1341.0, 4741.5), (1351.0, 4730.0), (1360.0, 4717.0), (1368.0, 4705.0), (1373.0, 4699.5)], 1.4)


def place(cell):
    r = rng(cell, "props")
    # bins at the north end of the garage row, by the path
    for x in (1369.0, 1373.0):
        yield "furniture/bin_steel", x, 4678.5, ground(x, 4678.5), r.uniform(0, 360), 1.0
    # a bench where the path meets the street, under the trees
    yield "furniture/bench_iron", 1344.0, 4743.5, ground(1344.0, 4743.5) + 0.13, 250.0, 1.0