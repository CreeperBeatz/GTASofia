"""c59_14: the open cargo apron. West 2/3 is paved service yard with a long warehouse;
east: the round 4-storey airport building (2012) on a grass island, paths to its north.
Details: worn desire lines over the grass/yard where staff walk between the apron road
and the round building. The grass island is already fenced by mapped fence lines,
so no bollards are placed."""
from shapely.geometry import LineString


def _wish(m, pts, w=1.3):
    m.drape("soil", LineString(pts).buffer(w / 2.0, cap_style=1), .02, 2.0)


def build(cell, m, lod):
    if lod >= 1:
        return
    # desire line: north path -> round building (grass island)
    _wish(m, [(10179.0, 1266.0), (10175.0, 1258.0), (10172.0, 1252.0)])
    # staff walk between warehouse side and the round building, over yard and grass
    _wish(m, [(10163.0, 1290.0), (10155.0, 1276.0), (10149.0, 1264.0), (10146.0, 1252.0)], w=1.1)


# no place(): the grass island is enclosed by the mapped fence lines (c59_14 lines),
# so cars already stay off it - bollards would be redundant clutter.