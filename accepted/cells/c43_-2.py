"""Cell c43_-2 — the УМБАЛ „Св. Анна“ hospital block.

The map carries the buildings, the steps and the pavement; what it does not
carry is the everyday layer of a hospital forecourt: the worn desire-lines
from the zebra crossings and the south parking to the three entrances, the
red-cross pylons that say "entrance" from the street, the flagpole at the
main entrance, the planters flanking the doors, and the benches / bins /
bike racks a hospital always has. Nothing here touches a traffic lane or
stands inside a building.
"""
import math

import shapely
from shapely.geometry import LineString, Point
from shapely.ops import unary_union

from ks import D, ground, rng, roads, surfaces

# ------------------------------------------------------------------ constants
PATH_DZ = 0.09          # worn dirt: yard sits at 0.06, so 3 cm clear
PATH_W = 1.35           # half-width of the worn ribbon
PYLON_H = 2.30          # concrete post height
PANEL_Z = 2.30          # red-cross panel bottom
FLAG_H = 8.0            # flagpole at the main entrance
PLANTER = (1.5, 0.6, 0.55)

# mapped entrances of r8848965: (x, y, outward normal)
MAIN = (6845.1, -1907.9, 0.671, 0.742)
NORTH = (6899.2, -1898.6, -0.739, 0.673)
SE = (6969.4, -1908.4, 0.739, -0.673)

# worn desire-lines: (points, width multiplier)
PATHS = [
    # zebra on Чомаков -> fence gate -> north entrance
    ([(6885.6, -1869.2), (6888.6, -1866.6), (6891.8, -1863.2)], 0.9),
    ([(6891.8, -1863.2), (6894.0, -1872.0), (6896.6, -1884.0), (6898.6, -1894.0), (6899.2, -1898.0)], 1.0),
    # east zebra -> south-east entrance
    ([(6977.6, -1886.6), (6975.4, -1893.0), (6972.0, -1901.0), (6969.6, -1907.8)], 1.0),
    # south parking -> south-east entrance, along the ward wings
    ([(6936.0, -1954.0), (6946.0, -1945.0), (6955.0, -1934.0), (6962.0, -1922.0), (6967.0, -1913.0), (6969.2, -1908.6)], 0.9),
    # north entrance -> main entrance along the north facade
    ([(6897.0, -1900.0), (6888.0, -1902.0), (6876.0, -1904.0), (6864.0, -1905.5), (6852.0, -1906.8), (6846.5, -1907.6)], 0.8),
]

# red-cross pylons: (x, y, facing deg) — filtered against buildings/lanes
PYLONS = [
    (6901.6, -1896.0, 137.7),     # north entrance, east of the steps
    (6967.0, -1911.0, -42.3),     # south-east entrance, left of the door
    (6853.8, -1908.0, 47.9),      # main entrance, east of the steps, in the open forecourt
]
FLAG = (6839.6, -1903.0)          # west of the main-entrance steps, clear of the utility building
PLANTERS = [                      # (x, y, long-axis deg)
    (6843.2, -1906.2, 135.0), (6847.0, -1909.6, 135.0),        # flank the main steps
    (6971.0, -1906.6, 45.0), (6967.8, -1910.2, 45.0),          # flank the SE door
]

# place(): (name, x, y, rot, scale)
PROPS = [
    ("furniture/bench", 6896.6, -1895.6, 137, 0.95),
    ("furniture/bench", 6901.8, -1894.6, 137, 0.95),
    ("furniture/bench", 6842.6, -1901.6, 48, 0.95),
    ("furniture/bench", 6846.0, -1900.4, 48, 0.95),
    ("furniture/bench", 6966.4, -1905.6, -42, 0.95),
    ("furniture/bin_steel", 6898.6, -1895.0, 0, 1.0),
    ("furniture/bin_steel", 6844.6, -1900.2, 0, 1.0),
    ("furniture/bin_steel", 6968.2, -1904.8, 0, 1.0),
    ("furniture/bin_steel", 6944.0, -1956.0, 20, 1.0),
    ("furniture/bike_rack", 6903.0, -1896.8, 227, 1.0),
    ("furniture/bike_rack", 6841.0, -1899.6, 138, 1.0),
    ("furniture/bike_rack", 6970.6, -1904.6, 48, 1.0),
    ("furniture/info_board", 6897.4, -1894.2, 137, 1.0),
    ("furniture/info_board", 6848.4, -1899.0, 48, 1.0),
    ("trees/shrub", 6897.7, -1897.0, 0, 0.9),
    ("trees/shrub", 6900.7, -1900.2, 0, 0.9),
    ("trees/shrub", 6905.0, -1893.0, 0, 1.0),
    ("trees/shrub", 6843.0, -1902.6, 0, 1.0),
    ("trees/shrub", 6966.0, -1903.0, 0, 1.0),
    ("trees/shrub_b", 6972.5, -1903.5, 0, 1.0),
]

_ZDZ = (("pavement", .13), ("path_paved", .13), ("steps", .13),
        ("yard", .06), ("grass", .06), ("wood", .06), ("path_unpaved", .02))


def _sf_ok(sf, x, y, rad):
    """A disc that stays out of buildings, lanes, parking, steps and water."""
    p = Point(x, y)
    for k in ("building", "carriageway", "parking", "water", "steps"):
        g = sf.get(k)
        if g is not None and not g.is_empty and shapely.intersects(g, p.buffer(rad)):
            return False
    return True


def _on_ground(sf, x, y):
    for k, _ in _ZDZ:
        g = sf.get(k)
        if g is not None and not g.is_empty and shapely.contains(g, Point(x, y)):
            return True
    return False


def _z(sf, x, y):
    z = ground(x, y)
    for k, dz in _ZDZ:
        g = sf.get(k)
        if g is not None and not g.is_empty and shapely.contains(g, Point(x, y)):
            return z + dz
    return z


def _pylon(m, x, y, a):
    """Concrete post, white panel, red cross — the way a hospital says entrance."""
    z = ground(x, y)
    fx, fy = math.cos(math.radians(a)), math.sin(math.radians(a))
    m.box("concrete", (x, y, z + PYLON_H / 2), (0.22, 0.22, PYLON_H), rot=a, color="#b9b4a8")
    zp = z + PANEL_Z + 0.42
    m.box("flat", (x, y, zp), (0.10, 1.15, 0.84), rot=a, color="#eceae2")
    m.box("flat", (x + fx * 0.06, y + fy * 0.06, zp), (0.03, 0.24, 0.66), rot=a, color="#c03a2e")
    m.box("flat", (x + fx * 0.06, y + fy * 0.06, zp), (0.03, 0.66, 0.24), rot=a, color="#c03a2e")


def _flagpole(m, x, y):
    z = ground(x, y)
    m.tube("metal", [(x, y, z - 0.1), (x, y, z + FLAG_H)], 0.06, 8, "#c9c6bd")
    a = math.radians(24)
    fx, fy = math.cos(a), math.sin(a)
    for i, col in enumerate(("#e8e6df", "#3e7a4e", "#b23a30")):      # white, green, red
        m.box("fabric", (x + fx * 0.8, y + fy * 0.8, z + FLAG_H - 0.25 - i * 0.34),
              (1.6, 0.02, 0.34), rot=24, color=col, bottom=False)


def _planter(m, x, y, a):
    L, W, H = PLANTER
    z = ground(x, y)
    m.box("concrete", (x, y, z + H / 2 - 0.05), (L, W, H), rot=a, color="#b6b0a4")
    ca, sa = math.cos(math.radians(a)), math.sin(math.radians(a))
    ring = [(x + ca * dx - sa * dy, y + sa * dx + ca * dy) for dx, dy in
            ((-L / 2 + .08, -W / 2 + .08), (L / 2 - .08, -W / 2 + .08),
             (L / 2 - .08, W / 2 - .08), (-L / 2 + .08, W / 2 - .08))]
    m.polygon("soil", ring, z + H - 0.10, color="#6b5844")


def build(cell, m, lod):
    sf = surfaces(cell)
    r = rng(cell, "hospital")
    base = unary_union([sf[k] for k in ("yard", "grass") if sf.get(k) is not None and not sf[k].is_empty])
    cut = unary_union([sf[k] for k in ("building", "pavement", "path_paved", "steps",
                                       "carriageway", "parking", "water")
                       if sf.get(k) is not None and not sf[k].is_empty])
    base = base.difference(cut)

    # ---- worn desire-lines, draped 3 cm over the yard
    for pts, wm in PATHS:
        worn = LineString(pts).buffer(PATH_W * wm, cap_style=2, join_style=2).intersection(base)
        if worn.is_empty or worn.area < 4:
            continue
        mat = "gravel" if r.random() < 0.55 else "soil"
        tint = "#c9c2b4" if mat == "gravel" else "#b7a894"   # always muted: shadow makes raw soil read as a mud hole
        m.drape(mat, worn, PATH_DZ, 3 if lod == 0 else 8, tint)

    if lod:                       # lod 1: paths only
        return

    for x, y, a in PYLONS:
        if _sf_ok(sf, x, y, 0.6) and not roads.in_lane(x, y, 0.8):
            _pylon(m, x, y, a)
    if _sf_ok(sf, *FLAG, 0.6) and not roads.in_lane(*FLAG, 0.8):
        _flagpole(m, *FLAG)
    for x, y, a in PLANTERS:
        if _sf_ok(sf, x, y, 0.9):
            _planter(m, x, y, a)


def place(cell):
    sf = surfaces(cell)
    for name, x, y, rot, sc in PROPS:
        if not _sf_ok(sf, x, y, 0.45) or not _on_ground(sf, x, y):
            continue
        if roads.in_lane(x, y, 0.25):
            q = roads.push_out(x, y, 0.55)
            if q is None or math.dist(q, (x, y)) > 4:
                continue
            x, y = q
        if roads.prop_blocks_lane(name, x, y, rot, sc):
            continue
        yield name, x, y, _z(sf, x, y), rot, sc