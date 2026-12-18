"""c10_34 — the ШКОДА forecourt, the worn path to the playground, dirt shoulders.

Visible parts (from renders + map):
  * w166920090 ШКОДА Център, 78 m facade facing Хан Кубрат, 17 m behind the kerb:
    a gravel forecourt with a row of parked cars parallel to the facade.
  * a worn dirt footpath from the zebra crossing at (288.6, 5300.9) north to the
    playground at (278-293, 5371-5386).
  * villa yards (w427396448/433/461) with clotheslines.
Colours: faded gravel #a8977c, worn path gravel #b6b0a6, weathered wood poles.
"""
import math
from shapely.geometry import LineString, Point, Polygon
from ks import D, ground, rng
from ks import roads as R

SKODA_EDGE = ((304.9, 5250.7), (246.2, 5302.1))   # the long facade facing Хан Кубрат
ROAD_PT = (290.0, 5286.0)                          # a point of Хан Кубрат in front of it
PATH = [(288.6, 5300.9), (285.5, 5315.0), (283.5, 5332.0), (284.0, 5350.0), (285.0, 5371.0)]
CARS = ["punto", "hatch", "wagon", "compact", "logan", "hatch5", "suzuki", "merc", "tucson", "minivan", "saloon", "q7"]


def _free(x, y, polys, gap=0.8):
    """Not in a traffic lane and not inside any building."""
    if R.in_lane(x, y):
        return False
    p = Point(x, y)
    return not any(q.buffer(gap).contains(p) for q in polys)


def _clothesline(m, x, y, rot, ln):
    """Two weathered poles and three lines; the yard fixture every Sofia villa has."""
    c, s = math.cos(math.radians(rot)), math.sin(math.radians(rot))
    z = ground(x, y)
    for u in (-ln / 2, ln / 2):
        px, py = x + u * c, y + u * s
        m.tube("wood", [(px, py, z - 0.3), (px, py, z + 1.9)], 0.045, 6, "#8a7458")
    for v in (1.0, 1.4, 1.8):
        m.tube("metal_dark", [(x - ln / 2 * c, y - ln / 2 * s, z + v), (x + ln / 2 * c, y + ln / 2 * s, z + v)], 0.008, 4, "#b9bdc0")


def build(cell, m, lod):
    polys = [Polygon(b["ring"]) for b in D.in_cell("buildings", cell)]
    # worn dirt footpath, zebra crossing -> playground (dusty grey-brown, like the
    # gravel tints of the ground module, not a saturated red)
    m.drape("gravel", LineString(PATH).buffer(1.2, cap_style=2), 0.08, 2, "#b6b0a6")
    # gravel forecourt between the ШКОДА facade and the kerb
    (px, py), (qx, qy) = SKODA_EDGE
    dx, dy = qx - px, qy - py
    L = math.hypot(dx, dy)
    ux, uy = dx / L, dy / L
    nx, ny = -uy, ux
    mx, my = (px + qx) / 2, (py + qy) / 2
    if (mx + nx - ROAD_PT[0]) ** 2 + (my + ny - ROAD_PT[1]) ** 2 > (mx - nx - ROAD_PT[0]) ** 2 + (my - ny - ROAD_PT[1]) ** 2:
        nx, ny = -nx, -ny
    off = 12.0
    m.drape("gravel", Polygon([(px, py), (qx, qy), (qx + nx * off, qy + ny * off), (px + nx * off, py + ny * off)]), 0.05, 4, "#a8977c")
    # clotheslines in the villa yards, north side of each house
    r = rng(cell, "yards")
    for b in D.in_cell("buildings", cell):
        if b["kind"] != "house" or b["area"] < 60:
            continue
        if r.random() > 0.7:
            continue
        ys = [p[1] for p in b["ring"]]
        x, y = b["centre"][0], max(ys) + 3.5
        if not _free(x, y, polys):
            continue
        _clothesline(m, x, y, r.choice([0, 90]), 5.0 + r.uniform(-1.0, 2.0))


def place(cell):
    r = rng(cell, "cars")
    out = []
    (px, py), (qx, qy) = SKODA_EDGE
    dx, dy = qx - px, qy - py
    L = math.hypot(dx, dy)
    ux, uy = dx / L, dy / L
    nx, ny = -uy, ux
    mx, my = (px + qx) / 2, (py + qy) / 2
    if (mx + nx - ROAD_PT[0]) ** 2 + (my + ny - ROAD_PT[1]) ** 2 > (mx - nx - ROAD_PT[0]) ** 2 + (my - ny - ROAD_PT[1]) ** 2:
        nx, ny = -nx, -ny
    rot = math.degrees(math.atan2(uy, ux))
    t, i = -30.0, 0
    while t <= 30.0:
        x, y = mx + ux * t + nx * 9.0, my + uy * t + ny * 9.0
        if not R.in_lane(x, y):
            n = CARS[r.randrange(len(CARS))]
            out.append(("vehicles/" + n, x, y, ground(x, y) + 0.02, rot + (0 if r.random() < 0.5 else 180), 1.0))
        t += 5.0 + r.uniform(-0.7, 0.7)
        i += 1
    # benches and a bin at the playground end of the path
    for x, y, rot2 in [(282.5, 5368.0, 0), (288.0, 5368.0, 0)]:
        out.append(("furniture/bench", x, y, ground(x, y) + 0.06, rot2, 1.0))
    out.append(("furniture/bin_steel", 280.5, 5370.0, ground(280.5, 5370.0) + 0.06, 0, 1.0))
    return out