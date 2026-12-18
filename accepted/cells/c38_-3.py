"""Cell c38_-3 (the workshop yard behind the hospital and the brick-infill
construction sites): a gravel yard track running south from the service road
past the sheds, dirt links between the warehouse and the sheds, a concrete
apron in front of the warehouse door, and bins where the yard meets the
buildings.  No benches and no clothes lines here: this is a working yard.
Ribbons are cut back from buildings, carriageways and mapped pavements."""
import math

import shapely
from shapely.geometry import LineString

from ks import ground, rng
from ks.data import D, cell_box, surfaces

DIRT_Z = 0.08       # gravel / soil over the yard surface
APRON_Z = 0.12

PATHS = [
    # service road -> along the sheds -> the little yard behind them
    ([(5922, -2106), (5918, -2092), (5915, -2078), (5916, -2062), (5920, -2048), (5926, -2040)], 2.6, "gravel", "#c3b9a3"),
    # warehouse door link to the same track
    ([(5936, -2078), (5934, -2066), (5933, -2054)], 1.6, "soil", "#b5a992"),
]

# concrete apron in front of the warehouse (w166110171), south side
APRONS = [
    ([(5938, -2076), (5950, -2076), (5960, -2075)], 4.0),
]

PATCH_DARK = ("#8f8b83", "#a8a49a")
PATCH_LIGHT = ("#cfc8b8", "#b6b2aa")


def _free(cell):
    sf = surfaces(cell)
    parts = [sf[k] for k in ("carriageway", "pavement", "path_paved",
                             "cycleway", "parking", "steps") if k in sf and not sf[k].is_empty]
    box = cell_box(cell).buffer(6)
    for b in D.buildings:
        p = b.poly()
        if p.intersects(box):
            parts.append(p)
    return shapely.union_all(parts) if parts else shapely.Point(1e9, 1e9)


def _ribbon(m, pts, w, mat, tint, dz, step, r, patches, patch_cols, free):
    g = LineString(pts).buffer(w / 2, cap_style=1, join_style=1).difference(free)
    if g.is_empty or g.area < 0.3:
        return
    m.drape(mat, g, dz, step, tint)
    if not patches or not patch_cols:
        return
    line = LineString(pts)
    for _ in range(max(2, int(line.length / 14))):
        p = line.interpolate(r.random() * line.length)
        s = r.uniform(0.9, 2.2)
        a = r.uniform(0, math.pi)
        ca, sa = math.cos(a), math.sin(a)
        q = [(p.x + s * (dx * ca - dy * sa), p.y + s * (dx * sa + dy * ca))
             for dx, dy in ((-0.5, -0.4), (0.5, -0.5), (0.5, 0.45), (-0.45, 0.5))]
        poly = shapely.Polygon(q).intersection(g)
        if poly.is_empty or poly.area < 0.4:
            continue
        m.drape(mat, poly, dz + 0.02, 2, r.choice(patch_cols))


def build(cell, m, lod):
    if lod > 1:
        return
    r = rng(cell, "yard")
    step = 4 if lod == 0 else 16
    fine = lod == 0
    free = _free(cell)
    for pts, w, mat, tint in PATHS:
        _ribbon(m, pts, w, mat, tint, DIRT_Z, step, r, fine, PATCH_DARK + PATCH_LIGHT, free)
    for pts, w in APRONS:
        _ribbon(m, pts, w, "concrete", "#a9a59d", APRON_Z, step, r, fine,
                ("#8f8b83", "#b6b2aa"), free)


def place(cell):
    r = rng(cell, "place")
    for n, x, y, rot in (
        ("furniture/bin_steel", 5919.5, -2063.0, 90),      # yard track, by the sheds
        ("furniture/bin_steel", 5937.5, -2078.5, 0),       # warehouse apron head
        ("furniture/bin_steel", 5961.0, -2124.5, 180),     # hospital side of w166110492
        ("furniture/bollard", 5936.5, -2079.5, 90),        # apron corner, keeps vans off the track
    ):
        yield n, x, y, ground(x, y), rot + r.uniform(-6, 6), 0.95 + 0.1 * r.random()