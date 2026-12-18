"""c24_00 (Lozenets south-west, wood edge): the trail head where the gravel path out of the
parking meets the wood gets a map board, a bench and a bin; the little office on Prof. Mihail
Andreev (w362860520) gets a worn paved forecourt from the pavement to its wall.

Paths are clipped at build time to ground that is free of roads, buildings and water, so
nothing is laid on a traffic lane or inside a building.
"""
import math
import shapely
from shapely.geometry import Point
from ks import ground, surfaces, cell_box

PATH_W = 1.1           # half width of a worn strip

# gravel walk on from the mapped path_unpaved head, and the paved forecourt of the office
_WALKS = [[(3030.0, -1521.0), (3035.0, -1512.0), (3040.0, -1505.0)], "gravel", .05]
_FORECOURT = [[(3103.0, -1404.5), (3107.5, -1408.0), (3111.0, -1411.5)], "paving", .15]


def _polys(g):
    if g is None or g.is_empty: return []
    return list(g.geoms) if g.geom_type.startswith("Multi") else [g]


def _free(cell):
    """ground a person may walk on: yard, grass, bare, paved, minus roads and buildings."""
    sf = surfaces(cell)
    def U(keys):
        gs = [sf[k] for k in keys if sf.get(k) is not None and not sf[k].is_empty]
        return shapely.union_all(gs) if gs else shapely.Polygon()
    blocked = U(("building", "cut", "carriageway", "tram_bed", "water", "pitch", "cycleway"))
    return U(("yard", "grass", "bare", "industrial", "pavement", "path_paved",
              "path_unpaved", "parking", "wood")).difference(blocked).intersection(cell_box(cell))


def _runs(free, pts, minlen=3.5):
    """the longest pieces of the polyline that stay on free ground (>= minlen metres)."""
    ls = shapely.LineString(pts).buffer(PATH_W, cap_style=2)
    out = []
    for g in _polys(ls.intersection(free)):
        if g.area < minlen * PATH_W * 1.2: continue
        x0, y0, x1, y1 = g.bounds
        if math.hypot(x1 - x0, y1 - y0) >= minlen: out.append(g)
    return out


def build(cell, m, lod):
    if lod > 1: return
    free = _free(cell)
    step = 2.0 if lod == 0 else 8.0
    for pts, mat, dz in (_WALKS, _FORECOURT):
        for g2 in _runs(free, pts):
            m.drape(mat, g2, dz, step)


def place(cell):
    """trail head furniture and a bench/bin at the office forecourt."""
    sf = surfaces(cell)
    def z(x, y):
        for k, dz in (("pavement", .13), ("path_paved", .13), ("path_unpaved", .02)):
            g = sf.get(k)
            if g is not None and not g.is_empty and shapely.covers(g, Point(x, y)):
                return float(ground(x, y)) + dz
        return float(ground(x, y)) + .06
    out = [("furniture/info_board", 3034.5, -1524.0, z(3034.5, -1524.0), 90, 1.0),
           ("furniture/bench", 3038.5, -1521.0, z(3038.5, -1521.0), 250, 1.0),
           ("furniture/bin_steel", 3036.0, -1519.5, z(3036.0, -1519.5), 0, 1.0),
           ("furniture/bench", 3031.0, -1552.0, z(3031.0, -1552.0), 90, 1.0),
           ("furniture/bench", 3103.5, -1409.0, z(3103.5, -1409.0), 120, 1.0),
           ("furniture/bin_steel", 3105.8, -1404.8, z(3105.8, -1404.8), 0, 1.0)]
    return out