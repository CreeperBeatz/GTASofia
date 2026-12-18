"""c42_-6 - Mladost 1 south of "Детска приказка": the 16-floor бл.71 tower, the
71А / 72 / 72А / 73 / 75 / 76 / 77 slabs. This file adds:
  - worn soil footpaths from every mapped staircase door (бл.75 x6, бл.73 x6,
    бл.71А x2) out to the pavement, walked only until the traffic lane stops them,
  - a gravel pad at the waste + recycling corner south-west of бл.71 (the second
    mapped waste point sits in the carriageway and is skipped by the furniture
    module; the containers stand on the pad at (6645,-2725)),
  - a small playground for the mapped playground POINT near (6603,-2643): sand pad,
    swing and slide (furniture only auto-places equipment inside mapped
    leisure=playground AREAS, and this one is a point),
  - three benches: two on the pavement west of бл.72А, one by the lift gate.
"""
import math
import shapely
from shapely.geometry import Polygon, LineString, Point
from ks import ground
from ks import roads as R
from ks.data import D, surfaces

SOIL_DZ = 0.15            # 2 cm above the 0.13 pavement drape of the ground modules
SOIL_C = "#a49778"
GRAVEL_DZ = 0.09
MAX_REACH = 8.0
STUB_HALF = 0.95


def build(cell, m, lod):
    if lod > 1:
        return
    box = shapely.box(*D.cells[cell]["bounds"])     # keep geometry inside the cell
    # --- footpaths from the staircase doors ------------------------------------
    for bid in ("w96072327", "w96072323", "w166112130"):   # 75, 73, 71А
        b = D.by_id.get(bid)
        if b is None:
            continue
        poly = Polygon(b["ring"])
        ring = b["ring"]
        for e in b.get("entrances") or []:
            i = e["edge"]
            p, q = ring[i], ring[(i + 1) % len(ring)]
            L = math.hypot(q[0] - p[0], q[1] - p[1])
            if L < 0.1:
                continue
            t = e["at"] / L
            dx, dy = p[0] + (q[0] - p[0]) * t, p[1] + (q[1] - p[1]) * t
            ex, ey = (q[0] - p[0]) / L, (q[1] - p[1]) / L
            nx, ny = ey, -ex
            if poly.contains(Point(dx + nx * 0.6, dy + ny * 0.6)):
                nx, ny = -nx, -ny
            _worn(m, dx, dy, nx, ny, MAX_REACH, STUB_HALF, box)

    # --- gravel pad at the waste corner SW of бл.71 (kept off the carriageway) --
    road = surfaces(cell).get("carriageway")
    pad = Point(6645.2, -2724.8).buffer(2.6, 16)
    if road is not None:
        pad = pad.difference(road)
    m.drape("gravel", pad, GRAVEL_DZ, 4)

    # --- playground: sand pad for the point-mapped play area --------------------
    swing = (6606.5, -2636.5)
    slide = (6603.0, -2634.8)
    m.drape("sand", LineString([swing, slide]).buffer(2.6, 16), 0.075, 4)


def place(cell):
    z = lambda x, y: float(ground(x, y)) + 0.13           # pavement
    zg = lambda x, y: float(ground(x, y)) + 0.06          # grass / sand
    # benches on the pavement south-west of the 72А / 73 corner
    yield "furniture/bench", 6619.9, -2701.0, z(6619.9, -2701.0), 46.0, 1.0
    yield "furniture/bench", 6655.6, -2735.9, z(6655.6, -2735.9), 46.0, 1.0
    # bench by the lift gate / playground path
    yield "furniture/bench", 6605.0, -2659.0, z(6605.0, -2659.0), 135.0, 1.0
    # the point-mapped playground gets its equipment here (scale like small sets)
    yield "furniture/swing", 6606.5, -2636.5, zg(6606.5, -2636.5), 115.0, 0.82
    yield "furniture/slide", 6603.0, -2634.8, zg(6603.0, -2634.8), -60.0, 0.82


def _worn(m, x0, y0, nx, ny, max_len, half_w, box=None):
    """Worn soil footpath walking along (nx,ny) until a lane blocks it."""
    end = None
    s = 0.8
    while s <= max_len:
        px, py = x0 + nx * s, y0 + ny * s
        if R.in_lane(px, py, 0.3):
            break
        end = (px, py)
        s += 0.5
    if end is None or math.hypot(end[0] - x0, end[1] - y0) < 1.4:
        return
    g = LineString([(x0, y0), end]).buffer(half_w, 6)
    if box is not None:
        g = g.intersection(box)
    if g.is_empty:
        return
    m.drape("soil", g, SOIL_DZ, 4, color=SOIL_C)