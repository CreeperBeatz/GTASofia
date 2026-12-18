"""c43_-7 - Mladost 1 along "Методи Андонов": school 10. СУ „Теодор Траянов",
ЧИТАЛИЩЕ МЛАДОСТ, the 16-floor бл.64 tower and the retail row (dm / Рекорд /
Frea Mladost). The playground equipment inside the mapped 162 m2 leisure=playground
area at (6863,-2867) is placed automatically by props/furniture. This file adds:
  - a small paved forecourt in front of the chitalishte (its main door faces the
    street 23 m away, so the forecourt is the meeting spot, not a path to it),
  - worn soil links: chitalishte forecourt -> western path_paved, and the school
    gate area -> the mapped path_unpaved in the school yard,
  - benches by the playground (two, facing it), two on the retail pavement,
    a bike rack and a bin at the school front, a bin by the chitalishte.
"""
import math
import shapely
from shapely.geometry import Polygon, LineString, Point
from ks import ground
from ks import roads as R
from ks.data import D

SOIL_DZ = 0.15           # worn path: 2 cm above the 0.13 pavement drape of ground/paths
SOIL_C = "#a49778"
COURT_DZ = 0.15          # forecourt paving: 2 cm above the pavement drape height
COURT_C = "#b5b1a8"


def build(cell, m, lod):
    if lod > 1:
        return
    box = shapely.box(*D.cells[cell]["bounds"])     # keep geometry inside the cell
    # --- chitalishte forecourt: 11 x 8 m slab in front of edge 1 ---------------
    # edge1 mid (6899.4,-2897.0), outward normal (0.729,-0.685); corners:
    m.drape("paving_slab", Polygon([(6911.2, -2900.5), (6905.4, -2905.1),
                                    (6897.8, -2903.1), (6903.6, -2898.4)]),
            COURT_DZ, 4, color=COURT_C)
    # worn link forecourt -> the pavement of Методи Андонов 11 m to the SE
    _worn(m, 6908.0, -2904.0, 0.55, -0.83, 10.0, 1.0, box)


def place(cell):
    z = lambda x, y: float(ground(x, y)) + 0.13       # pavement
    zg = lambda x, y: float(ground(x, y)) + 0.06      # grass / playground
    # benches facing the playground (6857..6871, -2874..-2858)
    yield "furniture/bench", 6855.0, -2866.0, z(6855, -2866), 0.0, 1.0
    yield "furniture/bench", 6864.0, -2855.5, zg(6864, -2855.5), 180.0, 1.0
    # benches on the retail pavement in front of the mall row
    yield "furniture/bench", 6915.0, -2837.0, z(6915, -2837), 30.0, 1.0
    yield "furniture/bench", 6937.0, -2822.0, z(6937, -2822), 30.0, 1.0
    # bike rack + bin at the school front (pavement side of Методи Андонов)
    yield "furniture/bike_rack", 6882.0, -2960.0, zg(6882, -2960), -43.0, 1.0
    yield "furniture/bin_steel", 6878.5, -2956.5, z(6878.5, -2956.5), -43.0, 1.0
    # bin at the chitalishte forecourt
    yield "furniture/bin_steel", 6906.0, -2903.0, zg(6906, -2903), 137.0, 1.0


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