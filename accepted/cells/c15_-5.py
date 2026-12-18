"""Ground of c15_-5 (Krastova vada NW): villa plots and garages off Мичман Тодор Саев,
a gravel parking in the north-east and the edge of the wood.

What the generic modules leave empty and we add here (lod 0 only, lod 1 stays empty):
  - gravel drives from every house / garage to the nearest street
  - worn desire-lines: the house cluster to the footpath through the wood, and on to the parking
  - a bench and a bin at the wood edge, a bench and a bin by the parking
Nothing stands in a traffic lane or inside a building; heights come from ground(x, y).
"""
import shapely
from shapely.geometry import LineString, Point, box as sbox
from shapely.ops import unary_union, nearest_points
from ks import D, ground, surfaces
from ks import roads as R

DRIVE_W = 3.0         # gravel drive width, m
LINE_W = 2.2          # worn desire-line width
DRIVE_MAX = 60.0      # no drive longer than this

GRAVEL = "#c9c5bd"
WOOD = "#8a7a5e"

# worn lines: (from x, from y, to x, to y) - house cluster -> footpath -> parking
WORN = [
    ((1292, -2502), (1302, -2472)),
    ((1302, -2472), (1325, -2444)),
    ((1325, -2444), (1352, -2436)),
]


def _base(cell, wood=False):
    """Ground a path may be laid on: never roads, never building footprints."""
    sf = surfaces(cell)
    keys = ("yard", "grass", "bare", "parking") + (("wood",) if wood else ())
    parts = [sf[k] for k in keys if sf.get(k) is not None]
    return unary_union(parts) if parts else shapely.Polygon()


def _roads(cell):
    parts = []
    for r in D.in_cell("roads", cell):
        if r["kind"] in ("residential", "service", "track", "path"):
            parts.append(LineString([p[:2] for p in r["pts"]]))
    return unary_union(parts) if parts else shapely.Polygon()


def build(cell, m, lod):
    if lod != 0:
        return
    cb = sbox(*D.cells[cell]["bounds"])
    base = _base(cell)
    woodbase = _base(cell, wood=True)
    roads = _roads(cell)

    # gravel drives from each small building to the nearest street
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

    # worn desire-lines (may cross the wood floor)
    for (p, q) in WORN:
        g = LineString([p, q]).buffer(LINE_W / 2, cap_style=2).intersection(woodbase).intersection(cb)
        if g.area > 3:
            m.drape("gravel", g, 0.035, 2, GRAVEL)


def place(cell):
    z = lambda x, y: ground(x, y) + 0.05
    yield "furniture/bench", 1266.0, -2412.0, z(1266, -2412), 100, 1.0
    yield "furniture/bin_steel", 1268.5, -2414.5, z(1268.5, -2414.5), 20, 1.0
    yield "furniture/bench", 1370.0, -2418.0, ground(1370, -2418), 180, 1.0
    yield "furniture/bin_steel", 1372.5, -2419.5, ground(1372.5, -2419.5), 90, 1.0