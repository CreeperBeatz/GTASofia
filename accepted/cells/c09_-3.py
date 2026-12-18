"""c09_-3 "Flora" new-build district (2015-2023 wave): dirt yard roads between the blocks,
the construction sites of the two steel frames, site containers and material stacks.
The area is the forest edge of the city: new plaster blocks rise out of bare ground and
dirt tracks; nothing is paved yet except the street pavements from the data."""
import math
import shapely
from shapely.geometry import LineString
from ks import D, ground, rng, surfaces

PATH_W = 2.2           # half width of the yard road (4.4 m: a construction site road with car ruts)
UNPAVE_Z = 0.07        # above the terrain's yard patches (0.045-0.06), a track lies on top


def _free(cell):
    """What a new path may not overlap: buildings (any cell) and the mapped ground."""
    bu = [shapely.Polygon(b["ring"], b["holes"] or None) for b in D.buildings
          if shapely.Polygon(b["ring"]).intersects(shapely.box(*D.cells[cell]["bounds"]).buffer(60))]
    bu = shapely.union_all(bu)
    sf = surfaces(cell)
    keep = [sf[k] for k in ("carriageway", "pavement", "path_paved", "path_unpaved", "parking", "steps")
            if sf.get(k) is not None and not sf[k].is_empty]
    return bu, (shapely.union_all(keep) if keep else shapely.Polygon())


def _track(m, pts, bu, busy, w=PATH_W, dz=UNPAVE_Z, mat="gravel", step=4.0, color="#d8d2c4"):
    """A dirt track along pts, trimmed where it would cross a building or a mapped road."""
    g = LineString(pts).buffer(w, cap_style=2, join_style=2).difference(bu).difference(busy)
    for q in shapely.get_parts(g):
        if q.geom_type == "Polygon" and q.area > 2: m.drape(mat, q, dz, step, color)


def build(cell, m, lod):
    bu, busy = _free(cell)
    step = 4.0 if lod == 0 else 16.0
    # yard road: from the Zlatyu Boyadzhiiev bend east past the sheds to the big frame
    _track(m, [(31, -2112), (55, -2117), (80, -2123), (100, -2127), (120, -2125), (129, -2121)], bu, busy, step=step)
    # spur up to the two sheds
    _track(m, [(120, -2125), (126, -2119), (132, -2116)], bu, busy, w=1.4, step=step)
    # track from the Flora street junction to the south wing of Flora 4
    _track(m, [(6, -2078), (20, -2090), (32, -2103)], bu, busy, step=step)
    # work pads in front of the two construction frames (crushed stone, what a site floor is)
    for (cx, cy), r in ((( 84, -2098), 10.0), ((100, -2044), 8.0)):
        pad = shapely.Point(cx, cy).buffer(r).difference(bu).difference(busy)
        for q in shapely.get_parts(pad):
            if q.geom_type == "Polygon" and q.area > 4: m.drape("gravel", q, 0.07, step, "#c9c2b2")


def place(cell):
    g = ground
    r = rng(cell, "a1site")
    # site containers by the big frame, doors towards the yard road
    yield "furniture/container_green", 93, -2131, g(93, -2131), 195 + r.uniform(-6, 6), 1.0
    yield "furniture/container", 100, -2133, g(100, -2133), 190 + r.uniform(-6, 6), 1.0
    # a site van parked off the track
    yield "vehicles/ducato", 108, -2129, g(108, -2129), 205, 1.0
    # material stacks in front of the frame
    for x, y, a in ((70, -2118, 20), (74, -2119, -15), (77.5, -2117, 60)):
        yield "furniture/block", x, y, g(x, y), a, r.uniform(0.9, 1.1)
    # small frame by Flora 3: a cabin and a stack
    yield "furniture/container_green", 116, -2046, g(116, -2046), 90 + r.uniform(-8, 8), 1.0
    yield "furniture/block", 112, -2050, g(112, -2050), 30, 1.0