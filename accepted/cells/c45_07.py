"""c45_07 - the logistics strip south of Кривина: warehouse halls with gravel yards,
the little park by Кривина 21 and one village house at the west edge.

What the cell adds: worn paths through the park, benches / bins / a picnic table the
map data leaves out, gravel aprons and bollards at the loading docks.
All sizes in metres; everything sits on ground(x, y)."""
import math

import numpy as np
import shapely
from ks import D, ground, rng

PATH_DZ = .09
PATH_W = 1.6
SOIL = "#8a7c64"
_surfaces = {}


def _dock_pts(b):
    """World xy + outward normal + edge direction of the mapped loading docks."""
    out = []
    for e in (b.pois or []):
        if e.get("kind") != "amenity=loading_dock" or "edge" not in e:
            continue
        R = b.ring
        i = e["edge"]
        p, q = np.array(R[i], float), np.array(R[(i + 1) % len(R)], float)
        d = (q - p) / (np.linalg.norm(q - p) or 1)
        n = np.array(e.get("normal") or next((ed["normal"] for ed in b.edges if ed["i"] == i), d), float)
        out.append((p + d * e["at"], n, d))
    return out


def _ribbon(m, pts, w, dz, color):
    z = [ground(x, y) + dz for x, y in pts]
    m.ribbon("soil", pts, w, z, color)


def _park_paths(m, bx):
    """Worn links across the park lawn between the mapped footpath and the benches."""
    g = _surfaces.get("path_unpaved")
    if g is None or g.is_empty:
        return
    park = shapely.box(7205, -69, 7254, -20)
    for (x0, y0, x1, y1) in ((7212, -30, 7226, -38), (7230, -44, 7242, -52), (7240, -26, 7249, -34)):
        a, b = shapely.geometry.Point(x0, y0), shapely.geometry.Point(x1, y1)
        for p in (a, b):
            if not park.contains(p):
                continue
            na = shapely.ops.nearest_points(p, g)[1]
            if a.distance(na) > 25:
                continue
            r = rng(round(x0), round(y0), "parkpath")
            A = np.array([a.x, a.y])
            N = np.array([na.x, na.y])
            mid = tuple((A + N) / 2 + np.array([r.uniform(-1, 1), r.uniform(-1, 1)]))
            _ribbon(m, [(A[0], A[1]), mid, (N[0], N[1])], PATH_W + r.uniform(-.2, .3), PATH_DZ, SOIL)


def build(cell, m, lod):
    if lod > 0:
        return
    bx = D.cells[cell]["bounds"]
    global _surfaces
    from ks import surfaces as _sf
    _surfaces = _sf(cell)
    _park_paths(m, bx)
    # gravel loading aprons at the warehouse docks
    for b in D.in_cell("buildings", cell):
        for (pt, n, d) in _dock_pts(b):
            q = [pt + n * .2 - d * 6, pt + n * 6.5 - d * 6, pt + n * 6.5 + d * 6, pt + n * .2 + d * 6]
            if all(bx[0] < p[0] < bx[2] and bx[1] < p[1] < bx[3] for p in q):
                m.drape("gravel", shapely.geometry.Polygon(q), .05, 3.0)
    # a worn track between the halls where the yard is bare soil
    r = rng(cell, "track")
    for (x0, y0, x1, y1) in ((7262, -8, 7292, -14), (7300, -18, 7330, -12), (7352, -30, 7378, -26)):
        a, b = np.array([x0, y0]), np.array([x1, y1])
        mid = (a + b) / 2 + np.full(2, r.uniform(-2, 2))
        pts = [tuple(a), tuple(mid), tuple(b)]
        z = [ground(x, y) + .05 for x, y in pts]
        m.ribbon("gravel", pts, 4.5 + r.uniform(-.6, .6), z, None)


def place(cell):
    z = lambda x, y: ground(x, y) + .06
    # park furniture along the footpath
    yield "furniture/bench", 7214.0, -33.5, z(7214.0, -33.5), 20, 1.0
    yield "furniture/bench", 7238.0, -49.0, z(7238.0, -49.0), 110, 1.0
    yield "furniture/bin_steel", 7222.0, -36.0, z(7222.0, -36.0), 0, 1.0
    yield "furniture/bin_steel", 7244.0, -52.0, z(7244.0, -52.0), 0, 1.0
    yield "furniture/picnic_table", 7230.0, -40.0, z(7230.0, -40.0), 30, 1.0
    # bollards in front of every loading dock
    for b in D.in_cell("buildings", cell):
        for (pt, n, d) in _dock_pts(b):
            for o in (-3.4, 0.0, 3.4):
                x, y = pt + n * 2.6 + d * o
                yield "furniture/bollard", x, y, ground(x, y) + .05, 0, 1.0