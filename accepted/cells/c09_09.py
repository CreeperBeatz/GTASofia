"""Courtyards and open ground of c09_09 (Krasno selo, east of bul. Tsar Boris III:
the Zh. k. Hipodrum panel blocks 134-139, block 138, the Nishava co-ops and the tower).

What the generic modules leave empty and we add here (lod 0 only):
  - concrete walkways around the feet of the big panel blocks and the Nishava co-ops
  - worn desire-lines from the blocks and the car parks to the streets and the playground
  - a path ring around the little playground / recreation ground between 134 and 139A
  - benches and bins by the stairwell entrances of the longest slabs
Nothing stands in a traffic lane or inside a building; heights come from ground(x, y).
"""
import numpy as np
import shapely
from shapely.geometry import LineString, Point
from shapely.ops import unary_union
from ks import D, ground, surfaces, cell_box

WALK_W = 1.8        # concrete walkway around a block, m
WALK_Z = 0.10
SPUR_W = 2.4        # worn desire-line width
PLAY_W = 1.8

# blocks that get a walkway: the Hipodrum slabs, 138, the Nishava row, the tower
BLOCKS = ("w117093549", "w117093557", "w117093561", "w166218086", "w166218099", "w166218107",
          "w444660689", "w244956270", "w444660691", "w1229510061", "w244956267", "w1517144250",
          "w444660679", "w444660687", "w244956273", "w863719336", "w444660681")

CONCRETE = "#b3afa7"
GRAVEL = "#c9c5bd"


def _ground_union(sf):
    parts = [sf[k] for k in ("yard", "grass", "bare", "industrial", "parking", "path_unpaved") if sf.get(k) is not None]
    return unary_union(parts) if parts else shapely.Polygon()


def _road_points(cell):
    pts = []
    for r in D.in_cell("roads", cell):
        if r["kind"] in ("primary", "residential", "service"):
            pts += [tuple(p[:2]) for p in r["pts"]]
    return shapely.MultiPoint(pts)


def _nearest(geom, pt):
    """Closest point on a geometry (shapely 2 has no shapely.nearest here)."""
    from shapely.ops import nearest_points
    return nearest_points(geom, pt)[0]


def _spur(m, b, roads, base):
    c = Point(b["centre"])
    near = _nearest(roads, c)
    if near.distance(c) > 80:
        return
    g = LineString([c, near]).buffer(SPUR_W / 2, cap_style=2).intersection(base)
    if g.area > 6:
        m.drape("gravel", g, 0.035, 2, GRAVEL)


def _walk(m, b, base):
    p = shapely.Polygon(b["ring"])
    ring = p.buffer(WALK_W, join_style=2).difference(p.buffer(0.30, join_style=2))
    g = ring.intersection(base)
    if g.area > 4:
        m.drape("concrete", g, WALK_Z, 2, CONCRETE)


def _playground_path(m, base):
    """Desire-line: south car park -> playground -> between 139V and 139A -> the big car park."""
    segs = [((99, 207), (103, 236)), ((103, 236), (106, 246)), ((106, 246), (112, 268)),
            ((112, 268), (128, 296)), ((128, 296), (140, 322)), ((106, 246), (122, 244)),
            ((99, 207), (60, 205)), ((60, 205), (24, 206))]
    g = unary_union([LineString(s).buffer(PLAY_W / 2, cap_style=2) for s in segs]).intersection(base)
    if not g.is_empty:
        m.drape("gravel", g, 0.035, 2, GRAVEL)


def build(cell, m, lod):
    if lod != 0:
        return
    sf = {k: g for k, g in surfaces(cell).items() if g is not None}
    base = _ground_union(sf)
    roads = _road_points(cell)
    for bid in BLOCKS:
        b = D.by_id[bid]
        _walk(m, b, base)
        _spur(m, b, roads, base)
    _playground_path(m, base)


def place(cell):
    """Benches and bins by the stairwells of the longest slabs and around the playground."""
    z = lambda x, y: ground(x, y) + 0.13
    yield "furniture/bench", 12.0, 240.0, z(12.0, 240.0), 90, 1.0
    yield "furniture/bin_steel", 14.5, 240.5, z(14.5, 240.5), 90, 1.0
    yield "furniture/bench", 108.0, 250.0, z(108.0, 250.0), 0, 1.0
    yield "furniture/bin_steel", 110.0, 238.0, z(110.0, 238.0), 0, 1.0
    yield "furniture/bench", 46.0, 323.5, z(46.0, 323.5), 180, 1.0
    yield "furniture/bin_steel", 49.0, 324.0, z(49.0, 324.0), 180, 1.0
    yield "furniture/bench", 141.0, 300.0, z(141.0, 300.0), 270, 1.0
    yield "furniture/bike_rack", 90.0, 362.0, z(90.0, 362.0), 0, 1.0
    yield "furniture/bin_steel", 94.0, 342.0, z(94.0, 342.0), 0, 1.0