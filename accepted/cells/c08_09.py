"""Courtyards and open ground of c08_09 (Krasno selo, west of bul. Tsar Boris III).

What the generic modules leave empty and we add here (lod 0 only, lod 1 stays empty):
  - a concrete walkway hugging the foot of the big courtyard blocks
  - worn desire-lines (gravel) from those blocks to the nearest street
  - footpaths through the park on the boulevard side: to the playground and the memorial
  - a worn track through the garage / annex yard south of Lerin
  - a cafe terrace with tables and parasols in front of the eateries on the boulevard
Nothing stands in a traffic lane or inside a building; heights come from ground(x, y).
"""
import math
import numpy as np
import shapely
from shapely.geometry import LineString, Point, box as sbox
from shapely.ops import unary_union
from ks import D, ground, rng, surfaces, cell_box

WALK_W = 1.8        # concrete walkway around a block, m
WALK_Z = 0.10       # its top above terrain (pavement proper is 0.13)
SPUR_W = 2.4        # width of a worn desire-line
PARK_W = 2.0        # park footpath width
GARAGE_W = 3.0      # worn track between the garages

# blocks that get a walkway + desire-lines (big slabs and co-ops, not the small houses)
BLOCKS = ("w166216880", "w1243400396", "w444660670", "w1229510060",
          "w167324547", "w437682557", "w444660698", "w444660694", "w312429179")

CONCRETE = "#b3afa7"     # weathered grey slab, same family as the pavements
GRAVEL = "#c9c5bd"


def _ground_union(sf):
    """Everything a path may be laid on: never roads, never building footprints."""
    parts = [sf[k] for k in ("yard", "grass", "bare", "industrial", "parking") if sf.get(k) is not None]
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
    """One worn line from the block to its nearest street, cut so it starts at the facade."""
    c = Point(b["centre"])
    near = _nearest(roads, c)
    if near.distance(c) > 80:
        return
    line = LineString([c, near])
    g = line.buffer(SPUR_W / 2, cap_style=2).intersection(base)
    if g.area > 6:
        m.drape("gravel", g, 0.035, 2, GRAVEL)


def _walk(m, b, base):
    """Concrete walkway around the foot of a block."""
    p = shapely.Polygon(b["ring"])
    ring = p.buffer(WALK_W, join_style=2).difference(p.buffer(0.30, join_style=2))
    g = ring.intersection(base)
    if g.area > 4:
        m.drape("concrete", g, WALK_Z, 2, CONCRETE)


def _park_paths(m, cell, base):
    """Footpaths through the park beside bul. Tsar Boris III: gate -> memorial -> playground."""
    park = None
    for a in D.in_cell("areas", cell):
        if a.get("kind") == "leisure=park" and a.get("ring"):
            park = shapely.Polygon(a["ring"])
    if park is None:
        return
    segs = [((-147, 316), (-161, 326)), ((-161, 326), (-151, 310)), ((-151, 310), (-137, 306)),
            ((-161, 326), (-172, 341)), ((-137, 306), (-127, 311)), ((-172, 341), (-186, 349))]
    g = unary_union([LineString(s).buffer(PARK_W / 2, cap_style=2) for s in segs]).intersection(park)
    if not g.is_empty:
        m.drape("gravel", g, 0.04, 2, GRAVEL)
    # a low stone plaque at the memorial, and two benches on the path
    mx, my = -162.0, 327.0
    z = ground(mx, my)
    m.box("stone", (mx, my, z + 0.45), (1.6, 0.5, 0.9), 25, "#8f8b82")
    m.box("stone", (mx, my, z + 1.05), (1.2, 0.16, 0.55), 25, "#6d6a63")


def _garage_track(m, base):
    """Worn track between the garage rows and annexes south of Lerin."""
    segs = [((-61, 227), (-78, 231)), ((-78, 231), (-90, 236.5)), ((-70, 229), (-66, 236))]
    g = unary_union([LineString(s).buffer(GARAGE_W / 2, cap_style=2) for s in segs]).intersection(base)
    if not g.is_empty:
        m.drape("gravel", g, 0.03, 2, GRAVEL)


def build(cell, m, lod):
    if lod != 0:
        return                                    # far away: the blocks already say enough
    sf = {k: g for k, g in surfaces(cell).items() if g is not None}
    base = _ground_union(sf)
    roads = _road_points(cell)
    for bid in BLOCKS:
        b = D.by_id[bid]
        _walk(m, b, base)
        _spur(m, b, roads, base)
    _park_paths(m, cell, base)
    _garage_track(m, base)


def place(cell):
    """Benches and bins where the generic placement leaves the courtyards empty."""
    z = lambda x, y: ground(x, y) + 0.13
    yield "furniture/bench", -157.5, 323.0, z(-157.5, 323.0), 115, 1.0
    yield "furniture/bench", -149.0, 306.5, z(-149.0, 306.5), 200, 1.0
    yield "furniture/picnic_table", -144.0, 309.0, z(-144.0, 309.0), 30, 1.0
    yield "furniture/bin_steel", -48.0, 231.5, z(-48.0, 231.5), 0, 1.0
    yield "furniture/bin_steel", -15.5, 253.5, z(-15.5, 253.5), 130, 1.0
    yield "furniture/bike_rack", -12.0, 250.0, z(-12.0, 250.0), 20, 1.0
    yield "furniture/bin_steel", -136.5, 375.5, z(-136.5, 375.5), 40, 1.0
    yield "furniture/bench", -133.5, 379.0, z(-133.5, 379.0), 130, 1.0