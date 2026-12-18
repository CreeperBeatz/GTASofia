"""c15_30: the rail-side store bases (складове) south of the flats: three freight sidings cross the
cell diagonally, warehouses and sheds around them, a service road loop, open grass and tree rows.
What the generic modules leave empty here: the tracks themselves (ballast + rails), a worn footpath
from the Ivan Josifov street into the depot yard, bins and bollards at the depot wall."""
import math
import shapely
from shapely.geometry import LineString
from ks import D, ground, rng
from ks import roads as R

# the three rail_rail ways of the map data (coords copied from D.in_cell("roads", "c15_30")),
# clipped to this cell's box so the seams meet the neighbours' pieces exactly
RAILS = [
    [(1181.8, 4634.4), (1196.3, 4630.0), (1229.2, 4617.1), (1566.1, 4455.5), (1613.4, 4428.9)],
    [(1177.5, 4630.3), (1201.7, 4620.3), (1543.5, 4455.6), (1573.2, 4439.4)],
    [(1639.7, 4417.0), (1605.1, 4426.6), (1556.8, 4441.2), (1524.8, 4452.3), (1259.8, 4581.9),
     (1232.5, 4596.9), (1206.1, 4615.1), (1177.5, 4630.3), (1143.6, 4648.1)],
]

GAUGE = 0.75          # half gauge, rail centre lines either side of the track axis
BED_W = 2.0           # ballast shoulder half width
BED_Z = 0.17          # ballast top above terrain (the corridor's industrial pads sit at +0.02..0.04)
SLEEP_L = 2.4         # sleeper length across the track
SLEEP_W = 0.24        # sleeper width along the track
SLEEP_H = 0.15        # sleeper thickness
SLEEP_STEP = 1.7      # spacing of sleepers (lod 0 only)
RAIL_R = 0.045        # rail head radius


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
    """A worn footpath: flat gravel strip above the ground, pushed out of traffic lanes.
    +0.09 keeps it over the grass drapes (which sit at +0.06) without poking through pavements (+0.13)."""
    p = [R.push_out(x, y, 0.4) for x, y in pts]
    m.ribbon("gravel", p, w, lambda xs, ys: ground(xs, ys) + 0.09, color="#d8d4cc")


def build(cell, m, lod):
    x0, y0, x1, y1 = D.cells[cell]["bounds"]
    from shapely.geometry import box as sbox
    box = sbox(x0, y0, x1, y1)
    _tracks(m, lod, box)
    if lod > 1:
        return
    r = rng(cell, "paths")
    # footpath from the end of the Ivan Josifov street, along the warehouses to the depot yard
    _path(m, [(1211.5, 4491.0), (1232.0, 4486.0 + r.uniform(-1, 1)), (1258.0, 4479.0), (1284.0, 4467.0), (1302.0, 4457.0), (1316.0, 4451.0)])
    # a short link from the service road to the sheds at the west
    _path(m, [(1209.0, 4482.0), (1210.0, 4472.0), (1210.5, 4468.5)], 1.1)


def place(cell):
    x0, y0, x1, y1 = D.cells[cell]["bounds"]
    from shapely.geometry import box as sbox
    box = sbox(x0, y0, x1, y1)
    r = rng(cell, "props")
    # waste bins by the depot wall, between wall and service road
    for x in (1332.0, 1336.5, 1341.0):
        yield "furniture/bin_steel", x, 4443.0, ground(x, 4443.0), r.uniform(0, 360), 1.0
    # a green container further east where the service road bends
    yield "furniture/container_green", 1386.0, 4447.5, ground(1386.0, 4447.5), 8.0, 1.0
    # bollards in front of the depot doors so trucks do not scrape the wall
    for x in (1350.0, 1355.0, 1360.0, 1365.0, 1370.0):
        yield "furniture/bollard", x, 4443.6, ground(x, 4443.6), 0.0, 1.0