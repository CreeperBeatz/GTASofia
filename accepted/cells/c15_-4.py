"""Ground of c15_-4 (Krastova vada NW): villa plots south of bul. Тодор Каблешков,
a gravel parking by Мичман Тодор Саев and the bus stop on Младежки проход.

What the generic modules leave empty and we add here (lod 0 only, lod 1 stays empty):
  - gravel drives from the houses and garages to the nearest street
  - worn desire-lines: the plots to the parking bays, and on to the bus stop
  - clothes lines in three gardens
  - a bench, a bin and a bus sign at the open bus stop; a bench and a bin by the footpath
Nothing stands in a traffic lane or inside a building; heights come from ground(x, y).
"""
import math
import shapely
from shapely.geometry import LineString, Point, box as sbox
from shapely.ops import unary_union, nearest_points
from ks import D, ground, surfaces
from ks import roads as R

DRIVE_W = 3.0         # gravel drive width, m
LINE_W = 2.2          # worn desire-line width
DRIVE_MAX = 55.0      # no drive longer than this

GRAVEL = "#c9c5bd"

# worn lines: (from, to)
WORN = [
    ((1226, -2315), (1230, -2298)),
    ((1248, -2320), (1248, -2300)),
    ((1207, -2262), (1204.5, -2240)),
]
# clothes lines: x, y, angle deg, length
LINES = [
    (1250, -2352, 20, 4.5),
    (1222, -2320, -30, 4.0),
    (1240, -2318, 75, 4.5),
]


def _base(cell):
    """Ground a path may be laid on: never roads, never building footprints."""
    sf = surfaces(cell)
    parts = [sf[k] for k in ("yard", "grass", "bare", "parking") if sf.get(k) is not None]
    return unary_union(parts) if parts else shapely.Polygon()


def _roads(cell):
    parts = []
    for r in D.in_cell("roads", cell):
        if r["kind"] in ("residential", "service", "track", "path"):
            parts.append(LineString([p[:2] for p in r["pts"]]))
    return unary_union(parts) if parts else shapely.Polygon()


def _clothesline(m, x, y, ang, length):
    """Two wooden posts and a wire between them."""
    ca, sa = math.cos(math.radians(ang)), math.sin(math.radians(ang))
    tops = []
    for s in (-0.5, 0.5):
        px, py = x + s * length * ca, y + s * length * sa
        pz = ground(px, py)
        m.box("wood", (px, py, pz + 0.95), (0.07, 0.07, 1.9), ang, "#8a7a62")
        tops.append((px, py, pz + 1.82))
    (x0, y0, z0), (x1, y1, z1) = tops
    zm = (z0 + z1) / 2
    m.box("metal_dark", ((x0 + x1) / 2, (y0 + y1) / 2, zm),
          (math.hypot(x1 - x0, y1 - y0), 0.014, 0.014), ang, "#555049")


def build(cell, m, lod):
    if lod != 0:
        return
    cb = sbox(*D.cells[cell]["bounds"])
    base = _base(cell)
    roads = _roads(cell)

    # gravel drives from each small building to the nearest street (not the boulevard)
    for b in D.in_cell("buildings", cell):
        if b["area"] > 260:
            continue
        c = Point(b["centre"])
        if roads.is_empty:
            break
        near = nearest_points(roads, c)[0]
        d = c.distance(near)
        if not (4.0 < d < DRIVE_MAX):
            continue
        g = LineString([(c.x, c.y), (near.x, near.y)]).buffer(DRIVE_W / 2, cap_style=2)
        g = g.intersection(base).intersection(cb)
        if g.area > 4:
            m.drape("gravel", g, 0.03, 2, GRAVEL)

    for (p, q) in WORN:
        g = LineString([p, q]).buffer(LINE_W / 2, cap_style=2).intersection(base).intersection(cb)
        if g.area > 3:
            m.drape("gravel", g, 0.035, 2, GRAVEL)

    for (x, y, ang, ln) in LINES:
        _clothesline(m, x, y, ang, ln)


def place(cell):
    zp = lambda x, y: ground(x, y) + 0.13          # on pavement / paved path
    # the open bus stop on Младежки проход: bench and sign, no shelter in the map
    yield "furniture/bench", 1205.5, -2230.0, zp(1205.5, -2230.0), -26, 1.0
    yield "furniture/bus_sign", 1204.4, -2228.6, zp(1204.4, -2228.6), 154, 1.0
    # by the footpath under the trees east of the plots
    yield "furniture/bench", 1292.0, -2288.0, zp(1292, -2288), 90, 1.0
    yield "furniture/bin_steel", 1296.0, -2286.5, zp(1296, -2286.5), 0, 1.0