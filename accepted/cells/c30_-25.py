"""c30_-25 Simeonovo North: the old villa quarter on the green hillside, and the
edge of the big new construction plot that the Шумако road cuts through.

What lives here (from the map data):
  - the villa cluster west of the road (Шумако 16/19/20/22А, Извор 27, 1985-2000 houses)
  - the little pocket park at (4246, -6462)
  - a 3.3 ha landuse=construction plot covering the south and the south-east of the cell,
    with the new 3-4 floor blocks rising along the road on its other side
Place details added here: a site fence along the plot's north-west boundary (the line
that separates bare ground from the villa gardens), two lay-down pads with stacked
blocks and pipes, a gravel court and benches in the pocket park, two lamps, shrubs.
All geometry is its own; heights follow ground(x, y)."""
import math
from shapely.geometry import LineString, Point, Polygon
from ks import D, ground, rng

# the plot boundary that faces the villa gardens (from the landuse=construction ring)
FENCE = [(4364, -6450), (4313, -6506), (4281, -6560), (4276, -6580)]
FENCE_COL = ["#8b9498", "#9a8f80", "#7c8286", "#a8a49c", "#8d8578", "#93989a"]   # faded sheet / mesh panels
FENCE_ACC = ["#a86a3a", "#7d8a5f"]                                               # the odd rusty or green panel
POST = "#4a4d50"


def _fence(m, pts, r, h=2.0):
    """Site fence: steel posts every ~3 m, one panel per span, following the slope."""
    for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
        L = math.hypot(x1 - x0, y1 - y0)
        if L < 0.3:
            continue
        n = max(1, round(L / 3.0))
        ang = math.degrees(math.atan2(y1 - y0, x1 - x0))
        for i in range(n):
            ax, ay = x0 + (x1 - x0) * i / n, y0 + (y1 - y0) * i / n
            bx, by = x0 + (x1 - x0) * (i + 1) / n, y0 + (y1 - y0) * (i + 1) / n
            za, zb = ground(ax, ay), ground(bx, by)
            m.box("metal_dark", (ax, ay, za + (h + 0.4) / 2 - 0.4), (0.07, 0.07, h + 0.4), rot=ang, color=POST)
            col = r.choice(FENCE_ACC) if r.random() < 0.12 else r.choice(FENCE_COL)
            m.box("flat", ((ax + bx) / 2, (ay + by) / 2, (za + zb) / 2 + h / 2 - 0.05),
                  (L / n + 0.05, 0.05, h - 0.2), rot=ang, color=col)


def _pad(m, x, y, rad, r):
    """Gravel lay-down pad on bare ground."""
    m.drape("gravel", Point(x, y).buffer(rad, 12), 0.04, step=2.0)


def _blocks(m, x, y, rot):
    """Stack of concrete blocks / pavers."""
    z = ground(x, y)
    for i in range(2):
        m.box("concrete", (x + i * 0.12, y - i * 0.1, z + 0.14 + i * 0.0), (1.1, 0.8, 0.28), rot=rot + i * 4,
              color=["#b0aca0", "#a5a196", "#b6b2a6"][i % 3])
    m.box("concrete", (x + 0.15, y + 0.05, z + 0.42), (1.0, 0.7, 0.28), rot=rot + 90, color="#9d9a92")


def _pipes(m, x, y, rot, n=4, ln=2.4):
    """Stack of concrete pipes lying on the ground."""
    z = ground(x, y)
    a = math.radians(rot)
    dx, dy = math.cos(a), math.sin(a)
    for i in range(n):
        ox, oy = (i % 2) * 0.36 * dy - (i // 2) * 0.0, (i % 2) * -0.36 * dx
        oz = z + 0.17 + (i // 2) * 0.34
        m.tube("concrete", [(x + ox, y + oy, oz), (x + ox + ln * dx, y + oy + ln * dy, oz)], 0.17, 6,
               color=["#9d9a92", "#a8a49a", "#94918a"][i % 3])


def build(cell, m, lod):
    if lod > 0:
        return
    r = rng(cell, "details")
    # site fence along the plot boundary
    _fence(m, FENCE, r)
    # pocket park: gravel court in the middle
    m.drape("gravel", Point(4246.5, -6462.8).buffer(2.2, 10), 0.03, step=2.0)
    # two lay-down areas on the plot, clear of the road and of the villas
    _pad(m, 4296, -6545, 3.5, r)
    _blocks(m, 4294.5, -6546.5, 20)
    _pipes(m, 4297.5, -6543.5, 65, n=4)
    _pad(m, 4300, -6590, 3.0, r)
    _pipes(m, 4299, -6590.5, -30, n=3, ln=2.0)
    _blocks(m, 4302.5, -6588.5, -60)


def place(cell):
    g = ground
    # pocket park: two benches facing each other over the court, a bin, shrubs
    yield "furniture/bench", 4249.0, -6459.0, g(4249, -6459) + 0.03, 160, 1.0
    yield "furniture/bench", 4243.5, -6465.5, g(4243, -6465) + 0.03, -25, 1.0
    yield "furniture/bin_steel", 4247.5, -6461.0, g(4247.5, -6461), 0, 1.0
    yield "trees/shrub", 4250.0, -6466.0, g(4250, -6466), 0, 1.0
    yield "trees/shrub", 4241.0, -6458.0, g(4241, -6458), 0, 0.9
    yield "trees/shrub_b", 4246.0, -6468.0, g(4246, -6468), 0, 1.0
    # lamps where the data has none: at the park and at the plot gate by the roundabout
    yield "lights/lamp_conc", 4253.0, -6456.0, g(4253, -6456), 210, 1.0
    yield "lights/lamp_conc", 4322.0, -6577.0, g(4322, -6577), 40, 1.0
    # site office container and a couple of bagged wastes by the lay-down pads
    yield "furniture/container", 4300.0, -6535.0, g(4300, -6535), 25, 1.0
    yield "furniture/trashbag", 4293.0, -6544.0, g(4293, -6544), 0, 1.0
    yield "furniture/trashbag", 4301.0, -6588.0, g(4301, -6588), 0, 1.0