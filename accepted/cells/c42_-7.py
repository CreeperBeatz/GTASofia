"""c42_-7 - Mladost 1, "Детска приказка" area: the fenced diamond is the ДГ №109
„Зорница" kindergarten yard (built by arch/public + barriers). What this file adds:
  - worn soil footpaths from every staircase door of бл.79 and бл.78 to the
    pavement / service road (walked out until the traffic lane stops them),
  - a worn link from the service road to the waste + recycling corner by the
    parking lot at (6633,-2859),
  - two benches on the pavement strip east of the kindergarten fence and a
    bike rack by the 3rd staircase of бл.79.
Waste containers / recycling bells are placed automatically by props/furniture
from the D.points; nothing here duplicates them.
"""
import math
import shapely
from shapely.geometry import Polygon, LineString, Point
from ks import ground
from ks import roads as R
from ks.data import D, surfaces

SOIL_DZ = 0.15           # worn path: 2 cm above the 0.13 pavement drape of ground/paths
SOIL_C = "#a49778"       # dry worn earth, muted
STUB_W = 1.9             # width of a door footpath
MAX_REACH = 8.0          # never walk a stub further than this from the door


def build(cell, m, lod):
    if lod > 1:
        return
    box = shapely.box(*D.cells[cell]["bounds"])     # keep geometry inside the cell
    # --- footpaths from the staircase doors of the two 8-floor slabs -----------
    for bid in ("w166112186", "w166112171"):        # бл.79, бл.78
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
            nx, ny = ey, -ex                          # outward for a CCW ring
            if poly.contains(Point(dx + nx * 0.6, dy + ny * 0.6)):
                nx, ny = -nx, -ny                     # safety: point away from walls
            _worn(m, dx, dy, nx, ny, MAX_REACH, STUB_W * 0.5, box)

    # --- waste + recycling corner by the parking: worn link to the service road
    _worn(m, 6633.6, -2859.8, 0.62, -0.78, 6.0, 1.15, box)   # toward (6637,-2863) road
    # small worn apron between the two containers and the parking edge
    apron = Point(6633.6, -2859.8).buffer(2.4, 16)
    road = surfaces(cell).get("carriageway")
    if road is not None:
        apron = apron.difference(road)
    m.drape("soil", apron, SOIL_DZ, 4, color=SOIL_C)


def place(cell):
    z = lambda x, y: float(ground(x, y)) + 0.13       # pavement
    zg = lambda x, y: float(ground(x, y)) + 0.06      # grass
    # benches on the pavement strip between the street and the kindergarten fence
    yield "furniture/bench", 6706.8, -2869.9, z(6706.8, -2869.9), 46.0, 1.0
    yield "furniture/bench", 6642.3, -2812.5, z(6642.3, -2812.5), 130.0, 1.0
    # bike rack beside the 3rd staircase of бл.79 (door 6719.5,-2960.3, out to grass)
    yield "furniture/bike_rack", 6716.6, -2957.4, zg(6716.6, -2957.4), -44.0, 1.0


def _worn(m, x0, y0, nx, ny, max_len, half_w, box=None):
    """A worn soil footpath starting at (x0,y0), walking along the unit vector
    (nx,ny) until it would enter a traffic lane or max_len is reached."""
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