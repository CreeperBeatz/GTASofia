"""c31_-25 Simeonovo North: the new low-floor quarter rising on the bare plot.

Rows of 3-4 floor houses and small blocks follow the compacted track that climbs the
hillside; between and behind them the landuse=construction plot is still bare earth.
Place details added here: worn gravel access strips from the track to each new house,
a lay-down pad with blocks and pipes on the bare side, a site container, four lamps
(the quarter has none yet) and a few shrubs. Heights follow ground(x, y)."""
import math
from shapely.ops import nearest_points
from shapely.geometry import LineString, Point, Polygon
from ks import D, ground, rng

LAYDOWN = (4500, -6482)


def _blocks(m, x, y, rot):
    z = ground(x, y)
    for i in range(2):
        m.box("concrete", (x + i * 0.12, y - i * 0.1, z + 0.14), (1.1, 0.8, 0.28), rot=rot + i * 4,
              color=["#b0aca0", "#a5a196", "#b6b2a6"][i % 3])
    m.box("concrete", (x + 0.15, y + 0.05, z + 0.42), (1.0, 0.7, 0.28), rot=rot + 90, color="#9d9a92")


def _pipes(m, x, y, rot, n=4, ln=2.4):
    z = ground(x, y)
    a = math.radians(rot)
    dx, dy = math.cos(a), math.sin(a)
    for i in range(n):
        ox, oy = (i % 2) * 0.36 * dy, -(i % 2) * 0.36 * dx
        oz = z + 0.17 + (i // 2) * 0.34
        m.tube("concrete", [(x + ox, y + oy, oz), (x + ox + ln * dx, y + oy + ln * dy, oz)], 0.17, 6,
               color=["#9d9a92", "#a8a49a", "#94918a"][i % 3])


def _access(m, cell):
    """Worn gravel strip from the track to every new house near it."""
    tracks = [LineString(r["pts"]) for r in D.in_cell("roads", cell) if r["kind"] == "track"]
    for b in D.in_cell("buildings", cell):
        poly = Polygon(b.ring)
        for t in tracks:
            d = t.distance(poly)
            if not (4.0 < d < 30.0):
                continue
            a, c = nearest_points(poly, t)  # a on the building, c on the track
            ux, uy = a.x - c.x, a.y - c.y
            n = math.hypot(ux, uy) or 1.0
            ux, uy = ux / n, uy / n
            p0 = (c.x + ux * 1.7, c.y + uy * 1.7)   # start outside the traffic lane
            p1 = (a.x + ux * 0.3, a.y + uy * 0.3)
            strip = LineString([p0, p1]).buffer(1.0, cap_style=2, join_style=2)
            m.drape("gravel", strip, 0.03, step=2.0)


def build(cell, m, lod):
    if lod > 0:
        return
    r = rng(cell, "details")
    _access(m, cell)
    x, y = LAYDOWN
    m.drape("gravel", Point(x, y).buffer(3.2, 12), 0.04, step=2.0)
    _blocks(m, x - 1.2, y + 0.4, 15)
    _pipes(m, x + 0.6, y - 0.6, 70, n=4)


def place(cell):
    g = ground
    # lamps: the new quarter has none yet; four along the track, on the bare side
    yield "lights/lamp_conc", 4430.0, -6545.0, g(4430, -6545), 130, 1.0
    yield "lights/lamp_conc", 4400.0, -6560.0, g(4400, -6560), 150, 1.0
    yield "lights/lamp_conc", 4466.0, -6497.0, g(4466, -6497), 120, 1.0
    yield "lights/lamp_conc", 4545.0, -6468.0, g(4545, -6468), 30, 1.0
    # site office, wastes, shrubs around the two-floor buildings
    yield "furniture/container", 4516.0, -6506.0, g(4516, -6506), 60, 1.0
    yield "furniture/trashbag", 4508.0, -6488.0, g(4508, -6488), 0, 1.0
    yield "trees/shrub", 4470.0, -6495.0, g(4470, -6495), 0, 1.0
    yield "trees/shrub", 4445.0, -6530.0, g(4445, -6530), 0, 0.9
    yield "trees/shrub", 4585.0, -6480.0, g(4585, -6480), 0, 1.0
    yield "trees/shrub_b", 4410.0, -6568.0, g(4410, -6568), 0, 1.0
    # a bench for the two-floor block at the south end of the row
    yield "furniture/bench", 4560.0, -6480.0, g(4560, -6480), 90, 1.0