"""c45_08 - the old village quarter (Ханово / Кривина / Даскал Никита) with brick bl.71,
panel bl.70 and the logistics sheds along the south: worn paths, loading aprons, a bus-stop bench.

All sizes in metres; everything sits on ground(x, y)."""
import math

import numpy as np
import shapely
from ks import D, ground, rng

PATH_DZ = .09                       # above grass (0.06), under pavement (0.13)
PATH_W = 1.5
SOIL = "#8a7c64"
_surfaces = {}


def _lane(bx):
    """Drivable-lane polygons, same buffers as the checker (ks/cli.py)."""
    import shapely
    from ks import roads as RO
    near = shapely.box(*bx).buffer(30)
    g = shapely.union_all([RO.line(r).buffer(r["width"] / 2 - .1, cap_style=2)
                           for r in RO.drivable()
                           if not r["tunnel"] and not r["bridge"] and RO.line(r).intersects(near)]
                          or [shapely.Point(1e7, 1e7)])
    shapely.prepare(g)
    return g


def _ent_pts(b, kinds=("staircase",)):
    """World xy + outward normal + edge direction of mapped entrances / docks / shop doors."""
    out = []
    for e in (b.entrances or []) + (b.pois or []):
        if "edge" not in e:
            continue
        if kinds and not (e.get("kind") in kinds or (kinds == (None,) and e["kind"].startswith("shop="))):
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


def _worn_paths(m, cell, bx):
    paved = None
    for k in ("pavement", "path_paved", "path_unpaved", "parking"):
        g = _surfaces.get(k)
        if g is not None and not g.is_empty:
            paved = g if paved is None else paved.union(g)
    if paved is None:
        return
    for b in D.in_cell("buildings", cell):
        for (pt, n, d) in _ent_pts(b):
            x, y = pt + n * 1.1
            if not (bx[0] < x < bx[2] and bx[1] < y < bx[3]):
                continue
            a = shapely.geometry.Point(x, y)
            near = shapely.ops.nearest_points(a, paved)[1]
            L = a.distance(near)
            if L < 2.5 or L > 40:
                continue
            r = rng(b.id, round(x, 1), round(y, 1), "path")
            A = np.array([a.x, a.y])
            N = np.array([near.x, near.y])
            mid = [tuple(A + (N - A) * f + np.array([r.uniform(-1.2, 1.2), r.uniform(-1.2, 1.2)]))
                   for f in (.35, .7)]
            pts = [(A[0], A[1])] + mid + [(N[0], N[1])]
            _ribbon(m, pts, PATH_W + r.uniform(-.2, .3), PATH_DZ, SOIL)


def _front_line(m, b, r, hung, bx, lane_m):
    """A clothes line in the yard in front of a village house."""
    e = b.main_edge()
    R = b.ring
    i = e["i"]
    p, q = np.array(R[i], float), np.array(R[(i + 1) % len(R)], float)
    d = (q - p) / (np.linalg.norm(q - p) or 1)
    n = np.array(e["normal"], float)
    c = (p + q) / 2 + n * r.uniform(5, 7.5)
    a, b2 = c - d * r.uniform(7, 10), c + d * r.uniform(7, 10)
    if not all(bx[0] + 1.5 < p[0] < bx[2] - 1.5 and bx[1] + 1.5 < p[1] < bx[3] - 1.5 for p in (a, b2)):
        return
    if any(lane_m.contains(shapely.geometry.Point(p2[0], p2[1])) for p2 in (a, c, b2)):
        return
    _line(m, a, b2, r, hung)


def _line(m, a, b, r, hung):
    ga, gb = ground(*a), ground(*b)
    for (x, y), gz in ((a, ga), (b, gb)):
        m.tube("metal_dark", [(x, y, gz - .05), (x, y, gz + 2.3)], .045, 5, "#8b8781")
    for zt in (2.24, 1.92):
        pts = []
        for i in range(5):
            f = i / 4
            x = a[0] + (b[0] - a[0]) * f
            y = a[1] + (b[1] - a[1]) * f
            pts.append((x, y, ga + (gb - ga) * f + zt - .16 * math.sin(math.pi * f)))
        m.tube("metal_dark", pts, .012, 3, "#6d6a66", caps=False)
        for k in range(r.randint(3, 5)):
            f = r.uniform(.12, .88)
            if any(abs(f - q) < .13 for q in hung):
                continue
            i = min(3, int(f * 4))
            p0, p1 = pts[i], pts[i + 1]
            u = np.array(p1) - np.array(p0)
            u[2] = 0
            u = u / (np.linalg.norm(u) or 1)
            ang = math.degrees(math.atan2(u[1], u[0]))
            cz = (p0[2] + p1[2]) / 2 - r.uniform(.5, .62)
            col = r.choice(("#d8d5cc", "#b9c4cf", "#c9b8a8", "#8fa0a8", "#d3c9b0", "#a8b0a0"))
            m.box("fabric", ((p0[0] + p1[0]) / 2, (p0[1] + p1[1]) / 2, cz),
                  (r.uniform(.7, 1.15), .03, r.uniform(.9, 1.2)), ang, col)
            hung.append(f)


def _apron(m, q):
    """Gravel loading apron: drape the rectangle q on the ground."""
    m.drape("gravel", shapely.geometry.Polygon(q), .05, 3.0)


def build(cell, m, lod):
    if lod > 0:
        return
    bx = D.cells[cell]["bounds"]
    global _surfaces
    from ks import surfaces as _sf
    _surfaces = _sf(cell)
    _worn_paths(m, cell, bx)
    r = rng(cell, "yard")
    lane_m = _lane(bx).buffer(.4)
    # clothes lines in the village-house yards
    hung = []
    n = 0
    for b in D.in_cell("buildings", cell):
        if b["levels"] and b["levels"] <= 2 and n < 4:
            _front_line(m, b, rng(b.id, "line"), hung, bx, lane_m)
            n += 1
    # gravel loading aprons at the warehouse docks
    for b in D.in_cell("buildings", cell):
        for (pt, nn, d) in _ent_pts(b, kinds=("amenity=loading_dock",)):
            q = [pt + nn * .2 - d * 6, pt + nn * 6.5 - d * 6, pt + nn * 6.5 + d * 6, pt + nn * .2 + d * 6]
            if all(bx[0] < p[0] < bx[2] and bx[1] < p[1] < bx[3] for p in q):
                _apron(m, q)
    # concrete pad in front of the Кривина 12 shop door
    b = D.by_id.get("w305855184")
    if b:
        for (pt, n2, d) in _ent_pts(b, kinds=(None,)):
            q = [pt + n2 * .1 - d * 4, pt + n2 * 3.5 - d * 4, pt + n2 * 3.5 + d * 4, pt + n2 * .1 + d * 4]
            if all(bx[0] < p[0] < bx[2] and bx[1] < p[1] < bx[3] for p in q):
                m.drape("concrete", shapely.geometry.Polygon(q), .10, 2.0)
            break


def place(cell):
    z = lambda x, y: ground(x, y) + .13
    yield "furniture/bench", 7377.8, 173.2, z(7377.8, 173.2), 65, 1.0
    yield "furniture/bin_steel", 7372.6, 173.6, z(7372.6, 173.6), 210, 1.0
    # bollards in front of every loading dock so trucks cannot park on them
    lane = _lane(D.cells[cell]["bounds"])
    for b in D.in_cell("buildings", cell):
        for (pt, n, d) in _ent_pts(b, kinds=("amenity=loading_dock",)):
            for o in (-3.4, 0.0, 3.4):
                x, y = pt + n * 2.6 + d * o
                if lane.contains(shapely.geometry.Point(x, y)):
                    continue
                yield "furniture/bollard", x, y, ground(x, y) + .05, 0, 1.0