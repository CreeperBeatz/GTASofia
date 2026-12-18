"""c27_-3 (Софийски зоопарк, югозапад: Примати, ветеринарна клиника): ground detail.

The map already carries the asphalt footways, the enclosure fences and the halls;
what is missing is the worn ground around them. build() drapes:

  * a fringe of trodden dirt along the paved footways that cross the cell
    (a soil ribbon half a metre wider than the path, laid under its edges and
    above the grass - the classic desire-line border),
  * gravel aprons 1.4 m wide around the four livestock / exhibit halls, so the
    walls stand on something instead of meeting grass,
  * dirt pads where visitors gather: the steps down to Зала "Примати" 3 and the
    west gate by Зала "Примати" 2.

place(): a bin by the primates-3 steps and a drinking fountain by the mapped
information board on the main path. Nothing sits in a lane or inside a building.
"""
import math

import shapely
from ks import D, ground, rng

SOIL = "#a5977a"          # trodden dirt, dusty, a shade off the grass
SOIL2 = "#9c8f74"
GRAVEL = "#b2ab9c"        # gravel apron under the animal halls
FRINGE_W = .55            # how far the worn fringe sticks out past the path edge


# ---- helpers (copied into every cell file; they must stand alone) ----
def _path(m, pts, w=1.5, dz=.09, color=SOIL, mat="soil"):
    """Worn desire-line: a dirt ribbon draped on the terrain, a hair above grass."""
    g = shapely.LineString(pts).buffer(w / 2, cap_style=2, join_style=2)
    m.drape(mat, g, dz, 2, color)


def _fringe(m, r, box, color):
    """Worn dirt border along one mapped paved footway, clipped to the cell."""
    tags = r.get("tags") or {}
    if tags.get("bridge") or tags.get("tunnel"):
        return
    surf = (tags.get("surface") or "").lower()
    if surf and surf not in ("asphalt", "paving_stones", "concrete", "sett", "paved"):
        return                                        # unpaved paths carry their own dirt
    g = shapely.LineString(r["pts"]).buffer(r["width"] / 2 + FRINGE_W, cap_style=1, join_style=1)
    g = g.intersection(box.buffer(1.0))
    if g.is_empty:
        return
    m.drape("soil", g, .08, 2, color)


def _apron(m, poly, w=1.4, dz=.07, color=GRAVEL, box=None):
    """Gravel ring around a building outline, so the wall meets ground, not grass."""
    ring = poly.buffer(w, join_style=1).difference(poly.buffer(-.2))
    if box is not None:
        ring = ring.intersection(box.buffer(1.5))
    for q in getattr(ring, "geoms", [ring]):
        if q.geom_type != "Polygon" or q.area < 1:
            continue
        m.drape("gravel", q, dz, 3, color)


def _pad(m, x, y, rad, color=SOIL, sx=1.0, dz=.075):
    """An irregular dirt pad where people stand: an ellipse, slightly rotated."""
    e = shapely.Point(x, y).buffer(rad, resolution=10)
    m.drape("soil", e, dz, 2, color)


def _paved_roads(cell, box):
    out = []
    for r in D.roads:
        if r.get("kind") not in ("footway", "path", "pedestrian"):
            continue
        try:
            ls = shapely.LineString(r["pts"])
        except Exception:
            continue
        if ls.intersects(box):
            out.append(r)
    return out


def build(cell, m, lod):
    if lod:
        return                                      # far view: the ground modules carry it
    r = rng(cell, "zoo")
    box = shapely.box(*D.cells[cell]["bounds"])

    # worn borders along every paved footway crossing the cell
    for rd in _paved_roads(cell, box):
        _fringe(m, rd, box, r.choice([SOIL, SOIL, SOIL2]))

    # gravel aprons around the exhibit halls (keepers' doors, feeding, visitors)
    for bid in ("w231914827", "w231914828", "w231914907", "w1319010404"):
        b = D.by_id.get(bid)
        if b is None or b["cell"] != cell:
            continue
        _apron(m, shapely.Polygon(b["ring"]), w=1.4, dz=.07, box=box,
               color=r.choice([GRAVEL, "#ada695", "#b6afa1"]))

    # dirt where visitors gather: steps down to Примати 3, west gate of Примати 2
    _pad(m, 3739, -2166, 2.6, sx=1.2)
    _pad(m, 3691.5, -2191.5, 2.2)
    # and a trodden strip between the two, along the footway bends
    _path(m, [(3694, -2189), (3706, -2183), (3720, -2176), (3733, -2170)], w=1.3, dz=.07)


def place(cell):
    r = rng(cell, "props")
    g = ground
    # bin by the primates-3 steps (bench row is mapped there, no bin is)
    yield "furniture/bin_steel", 3742.0, -2164.0, g(3742.0, -2164.0) + .06, r.uniform(0, 360), 1.0
    # drinking fountain beside the mapped information board on the main path
    yield "furniture/drinking_fountain", 3727.4, -2064.4, g(3727.4, -2064.4) + .06, 205, 1.0