"""Yards and shortcuts of c04_15: the two 16-storey EPK towers (bl. 227, 28А),
the 8-storey panel bl. 250, the brick block and the warehouse belt south of them.

What the shared modules leave empty here:
  - worn footpaths: tower doors to the service road and the paved walks,
    the shortcut to the playground, the garage apron, and a dirt track
    between the warehouse doors,
  - benches, steel bins and bike racks where people actually linger:
    by the tower doors, at the playground edge, by the stops.
All sizes in metres; lod 0 only (lod 1 stays empty)."""
import math
import numpy as np
import shapely
from shapely.geometry import Point, LineString
from ks import D, ground, rng, surfaces
from ks import roads as R

PATH_DZ = 0.09        # worn path 9 cm above the terrain (grass/yard surface = 6 cm)
PATH_W = 1.2
Z_DZ = {"pavement": .13, "path_paved": .13, "grass": .06, "yard": .06, "bare": .02, "industrial": .02}
BLOCK = ("building", "carriageway", "tram_bed")     # a footpath may never cross these
SPOT_OK = ("pavement", "path_paved", "grass", "yard")

# worn footpaths, drawn as draped gravel ribbons (verified against the surfaces map)
WALKS = [
    [(-874, 1580), (-868, 1578), (-862, 1574), (-859, 1570)],      # bl. 28А door -> paved walk
    [(-834, 1550), (-833, 1556), (-832, 1562), (-831, 1565)],      # bl. 227 north door -> walk to playground
    [(-829, 1561), (-825, 1565), (-821, 1569), (-817, 1573)],      # the walk on -> playground gate
    [(-837, 1575), (-835, 1569), (-832, 1564)],                    # garage row -> same walk
    [(-940, 1476), (-932, 1470), (-926, 1465)],                    # dirt track between the warehouse doors
    [(-934, 1431), (-936, 1436)],                                  # bl. 250 door -> the yard pocket behind it
]
GARAGE_APRON = [(-846.8, 1578), (-846.8, 1591)]     # worn concrete in front of the garage doors (west, by the service road)


def _prep(sf):
    out = {}
    for k, g in sf.items():
        if g is not None and not g.is_empty:
            shapely.prepare(g); out[k] = g
    return out


def _cls(S, x, y):
    p = Point(x, y)
    for k, g in S.items():
        if shapely.covers(g, p): return k
    return None


def _walk(m, pts, color="#d9d2c2"):
    """One worn footpath: a gravel-soil ribbon draped over the terrain."""
    g = LineString(pts).buffer(PATH_W / 2, cap_style=2, join_style=1)
    m.drape("gravel", g, PATH_DZ, step=1.0, color=color)


def _usable(m, S, pts):
    """A footpath may not cross a building, a carriageway or the tram bed."""
    for i in range(len(pts) - 1):
        a, b = pts[i], pts[i + 1]
        n = max(2, int(math.hypot(b[0] - a[0], b[1] - a[1]) / 1.0))
        for k in range(n + 1):
            t = k / n
            if _cls(S, a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t) in BLOCK: return False
    return True


def build(cell, m, lod):
    if lod != 0: return
    S = _prep(surfaces(cell))
    r = rng(cell, "yard")
    for pts in WALKS:
        if _usable(m, S, pts):
            sway = r.uniform(-.3, .3)
            q = [(x + sway * math.sin(i * 1.7), y + sway * math.cos(i * 2.3)) for i, (x, y) in enumerate(pts)]
            _walk(m, q, color=r.choice(["#c7b69c", "#c0ae94", "#cab9a2"]))
    # the garage apron: a wider, flatter worn patch in front of the doors (above the grass surface)
    if all(_cls(S, x, y) not in BLOCK for x, y in GARAGE_APRON):
        g = LineString(GARAGE_APRON).buffer(2.0, cap_style=2)
        m.drape("concrete", g, .12, step=1.0, color="#b9b4a8")


def place(cell):
    """Benches, bins and bike racks at the places people use."""
    bx = D.cells[cell]["bounds"]
    S = _prep(surfaces(cell))
    out = []

    def spot(x, y, rot, name, scale=1.0):
        if not (bx[0] + 2 <= x <= bx[2] - 2 and bx[1] + 2 <= y <= bx[3] - 2): return
        if R.in_lane(x, y, .4): return
        c = _cls(S, x, y)
        if c not in SPOT_OK: return
        for b in D.in_cell("buildings", cell):          # not inside a wall
            if shapely.covers(b.poly().buffer(-.3), Point(x, y)): return
        out.append((name, x, y, ground(x, y) + Z_DZ.get(c, .06), rot, scale))

    def face(x0, y0, x1, y1):
        return math.degrees(math.atan2(y1 - y0, x1 - x0))

    # the playground edge: two benches looking at the swings, a bin at the gate
    spot(-819, 1573, face(-819, 1573, -815, 1578), "furniture/bench_iron")
    spot(-812, 1581, face(-812, 1581, -817, 1577), "furniture/bench")
    spot(-815, 1574, 0, "furniture/bin_steel")
    # the mapped playground point gets no equipment from the shared modules: a small set
    spot(-819, 1576, 20, "furniture/swing", 0.9)
    spot(-813, 1578, 200, "furniture/slide", 0.9)
    spot(-817, 1582, 90, "furniture/spring_rider", 0.9)
    # bl. 227: bench and bike rack by the north door, bin beside it
    spot(-831, 1552, face(-831, 1552, -834, 1546), "furniture/bench_iron")
    spot(-833, 1551, 90, "furniture/bike_rack")
    spot(-829, 1553, 0, "furniture/bin_steel")
    # bl. 28А: bench and rack on the south side, under the windows
    spot(-874, 1578, face(-874, 1578, -878, 1584), "furniture/bench")
    spot(-870, 1579, 0, "furniture/bike_rack")
    spot(-876, 1577, 0, "furniture/bin_stone")
    # by the stops: a bin on the pavement where the shelter is (the shelter itself is placed by the shared module)
    spot(-839, 1462, 0, "furniture/bin_steel")
    spot(-864, 1464, 0, "furniture/bin_steel")
    return out