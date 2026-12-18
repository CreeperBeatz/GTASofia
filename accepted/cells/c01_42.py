"""c01_42 - the former construction-brigade barracks (Бивша казарма на Строителни
войски), Krasno Selo. Three identical 4-storey barracks bars (N-S, 13 x 57 m) with
a 5-storey block to the south, a 1986 dormitory on the west side, single-storey
warehouses/halls, and four civilian houses in the notch north of the fence line.

The base is fenced along its mapped landuse boundary: concrete posts with three
rails and a low kick plate, a gate where the gravel service road crosses at
y ~= 6893.5, and a guard hut beside the gate. Details (lod 0): the fence, gravel
yard paths between the barracks, aprons in front of the warehouses and the
dormitory. place(): bins and a bench by the dormitory, a container by the hall.
"""
import math
import shapely
from shapely.geometry import Point
from ks import D, ground, rng

POST_STEP = 3.0
PATH_W = 5.0


def _fence(m, x0, y0, x1, y1, post_h=2.4):
    """Military perimeter: concrete posts every 3 m, three steel rails, low sheet kick-plate."""
    L = math.hypot(x1 - x0, y1 - y0)
    n = max(1, round(L / POST_STEP))
    for i in range(n + 1):
        t = i / n
        px, py = x0 + (x1 - x0) * t, y0 + (y1 - y0) * t
        z = ground(px, py)
        m.box("concrete", (px, py, z + post_h / 2 - 0.25), (0.14, 0.14, post_h))
    ang = math.degrees(math.atan2(y1 - y0, x1 - x0))
    for i in range(n):
        t0, t1 = i / n, (i + 1) / n
        ax, ay = x0 + (x1 - x0) * t0, y0 + (y1 - y0) * t0
        bx, by = x0 + (x1 - x0) * t1, y0 + (y1 - y0) * t1
        za, zb = ground(ax, ay), ground(bx, by)
        zm = (za + zb) / 2
        seg = math.hypot(bx - ax, by - ay)
        cx, cy = (ax + bx) / 2, (ay + by) / 2
        for vz in (0.5, 1.2, 1.9):
            m.box("metal_dark", (cx, cy, zm + vz), (seg, 0.05, 0.07), rot=ang, color="#4b5350")
        m.box("metal", (cx, cy, zm + 0.38), (seg, 0.04, 0.55), rot=ang, color="#7e868c")


def _perimeter(cell, m):
    """Fence along the military-ground boundary inside this cell.
    Ring (from areas.json w312086174): ... (-1604.5, 6893.3) -> (-1574.2, 6893.5)
    -> (-1574.7, 6966.7) -> (-1516.5, 6966.8) -> (-1516.7, 7015.5) ...
    The service road (x ~= -1597.7) crosses the y=6893.5 leg: leave a 5 m gate."""
    _fence(m, -1595.2, 6893.5, -1574.3, 6893.52)     # south leg, east of the gate
    _fence(m, -1574.4, 6893.52, -1574.7, 6966.7)     # west leg going north
    _fence(m, -1574.7, 6966.75, -1516.6, 6966.8)     # north leg going east
    _fence(m, -1516.6, 6966.8, -1516.7, 7000.0)      # clipped at the cell edge
    # gate posts, a little heavier, and the guard hut east of the road
    for gx in (-1600.1, -1595.3):
        z = ground(gx, 6893.5)
        m.box("concrete", (gx, 6893.5, z + 1.35), (0.22, 0.22, 2.9))
    hx, hy = -1592.6, 6890.6
    z = ground(hx, hy)
    m.box("plaster", (hx, hy, z + 1.35), (2.6, 2.2, 2.7), rot=90, color="#c9c2b0")
    m.box("roof_bitumen", (hx, hy, z + 2.76), (2.9, 2.5, 0.14), rot=90)
    m.box("glass", (hx + 1.12, hy, z + 1.7), (0.06, 1.4, 1.0), rot=90)   # window to the road


def _path(m, x0, y0, x1, y1, w=PATH_W, mat="gravel", dz=0.03):
    """A gravel path as a draped rectangle (follows the terrain)."""
    L = math.hypot(x1 - x0, y1 - y0)
    if L < 0.5:
        return
    ux, uy = (x1 - x0) / L, (y1 - y0) / L
    nx, ny = -uy, ux
    hw = w / 2
    from shapely.geometry import Polygon
    p = Polygon([(x0 + nx * hw, y0 + ny * hw), (x1 + nx * hw, y1 + ny * hw),
                 (x1 - nx * hw, y1 - ny * hw), (x0 - nx * hw, y0 - ny * hw)])
    m.drape(mat, p, dz, step=1.5)


def _yard(cell, m):
    """Gravel paths between the barracks bars, aprons at the halls and the dormitory."""
    # between the three N-S barracks bars (bars at x ~ -1491 / -1457 / -1423, y 6865..6922)
    _path(m, -1474.0, 6858.0, -1474.0, 6930.0)
    _path(m, -1439.8, 6858.0, -1439.8, 6930.0)
    # east-west lane south of the bars, linking gate road to the 5-storey block
    _path(m, -1502.0, 6856.0, -1414.0, 6856.0, w=4.0)
    # apron in front of the 5-storey block (its north side)
    _path(m, -1497.0, 6848.0, -1454.0, 6848.0, w=6.0)
    # from the gate north along the service road to the dormitory door
    _path(m, -1590.6, 6914.0, -1597.4, 6914.0, w=3.0)
    # dormitory south apron and the hall doors on the west
    _path(m, -1588.0, 6891.8, -1577.0, 6891.8, w=3.0)
    _path(m, -1572.8, 6868.0, -1572.8, 6882.0, w=3.0)      # hall w546687419 east door
    _path(m, -1572.8, 6834.0, -1560.0, 6834.0, w=3.0)      # hall w546687480 south-east


def build(cell, m, lod):
    if lod != 0:
        return
    _perimeter(cell, m)
    _yard(cell, m)


def place(cell):
    """Bins, bench and a container where the base lives (no points mapped for these)."""
    z = lambda x, y: ground(x, y) + 0.05
    # dormitory entrance (west wall at x=-1590.4): bins and a bench beside the door path
    for y in (6912.0, 6916.0):
        yield "furniture/bin_steel", -1591.8, y, z(-1591.8, y), 0.0, 1.0
    yield "furniture/bench", -1592.6, 6922.0, z(-1592.6, 6922.0), 0.0, 1.0
    # container by the south hall
    yield "furniture/container_green", -1568.0, 6828.0, z(-1568.0, 6828.0), 0.0, 1.0
    # bin pair at the barracks courtyard lane
    for x, y in ((-1476.0, 6862.0), (-1442.0, 6926.0)):
        yield "furniture/bin_steel", x, y, z(x, y), 0.0, 1.0