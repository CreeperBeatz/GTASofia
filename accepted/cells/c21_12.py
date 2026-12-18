"""c21_12 - the NDK grounds: lawns between the paved paths and the fountain pools.

The shared modules lay the path network and the lawns, but real park lawns get
cut by desire lines where people shortcut between path ends. Here: worn soil
strikes across the grass between path fragments that are close but not joined,
plus a few benches by the water the map has no points for. Nothing stands in a
traffic lane or inside a building; overlays clear the grass (.06) by >= 2 cm."""
import math
import shapely
from shapely.geometry import Point, LineString
from ks import D, ground, rng, surfaces, cell_box
from ks import roads as R

CELL = "c21_12"
SOIL_DZ = .085                 # worn strike over grass (.06) + 2.5 cm
STRIKE_W = .55                 # half width of the worn strip, m
REACH = 34.0                   # path ends closer than this get a strike between them


def _parts(g):
    return list(getattr(g, "geoms", [g])) if g is not None and not g.is_empty else []


def _footprints(cell):
    """building footprints inside the cell: mapped lawns can run under the eaves"""
    cb = cell_box(cell)
    out = []
    for b in D.buildings:
        c = b.center or shapely.Polygon(b.ring).centroid.coords[0]
        if cb.contains(Point(c[0], c[1])):
            out.append(shapely.Polygon(b.ring, b.holes or []))
    return shapely.union_all(out) if out else None


def build(cell, m, lod):
    if cell != CELL: return
    if lod: return                                    # lod 1: lawns read fine from far
    sf = surfaces(cell)
    cb = cell_box(cell)
    paths = [p.intersection(cb) for p in _parts(sf.get("path_paved"))]
    paths = [p for p in paths if not p.is_empty and p.area > 4]
    grass = shapely.union_all(_parts(sf.get("grass"))).intersection(cb)
    fp = _footprints(cell)
    if fp is not None: grass = grass.difference(fp)
    r = rng(cell, "strikes")
    used = set()
    for i, a in enumerate(paths):
        ca = a.representative_point()
        # nearest few path fragments, walk to their nearest point: a shortcut, not a detour
        cands = sorted(((shapely.distance(a, b), j) for j, b in enumerate(paths) if j != i))[:4]
        for dist, j in cands:
            if dist > REACH or dist < 3 or (i, j) in used: continue
            b = paths[j]
            ln = LineString([ca.coords[0], b.representative_point().coords[0]])
            strike = ln.buffer(STRIKE_W, cap_style=2).intersection(grass)
            if strike.is_empty or strike.area < 3: continue
            used.add((i, j)); used.add((j, i))
            m.drape("soil", strike, SOIL_DZ, 2, "#c6bda6")
            if r.random() < .3: break                 # not every gap gets walked flat


def place(cell):
    """a bench or two by the pools, facing the water; a bin where the paths meet"""
    if cell != CELL: return
    sf = surfaces(cell)
    cb = cell_box(cell)
    waters = [p.intersection(cb) for p in _parts(sf.get("water"))]
    r = rng(cell, "place")
    for w in waters:
        if w.is_empty or w.area < 60: continue
        edge = w.exterior
        pts = [edge.interpolate(t, normalized=True) for t in (.15, .55)]
        for p in pts:
            # step 2.5 m away from the water, onto whatever is there
            for ang in range(0, 360, 45):
                a = math.radians(ang)
                x, y = p.x + math.cos(a) * 2.5, p.y + math.sin(a) * 2.5
                if R.in_lane(x, y, .4): continue
                if any(g is not None and not g.is_empty and g.contains(Point(x, y))
                       for g in _parts(sf.get("path_paved")) + _parts(sf.get("grass"))):
                    rot = math.degrees(math.atan2(p.y - y, p.x - x))   # face the water
                    yield "furniture/bench_iron", x, y, ground(x, y) + .13, rot, 1.0
                    break
    # one bin near the busiest path junction
    paths = [p.intersection(cb) for p in _parts(sf.get("path_paved"))]
    if len(paths) > 2:
        j = max(paths, key=lambda g: g.area).representative_point()
        x, y = j.x + 2.0, j.y - 2.0
        if not R.in_lane(x, y, .4):
            yield "furniture/bin_steel", x, y, ground(x, y) + .13, r.uniform(0, 360), 1.0