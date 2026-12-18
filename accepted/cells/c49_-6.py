"""The little park of c49_-6 (between the service roads, south of the 4-storey office):
desire lines across the grass to the water (the pond bank itself is the shared water
module's stone parapet), four soil flower beds with shrubs at the path crossings, and
the mapped statue of Academician Nadzhakov on its plinth. Benches and a bin where
people actually look at the water."""
import math
import numpy as np
import shapely
from shapely.geometry import Point, LineString, Polygon
from shapely.ops import unary_union
from ks import D, ground, rng, surfaces, cell_box
from ks import roads as R

SOIL_TINT = "#a0b8cc"  # cool grey: the soil texture is russet, a tint can only darken
PATH_DZ = 0.085        # above the grass (0.06)
BED = (3.6, 1.4)       # flower bed
SHRUB_H = 0.75


def _sur(cell):
    c = _sur.__dict__.setdefault("c", {})
    if cell not in c:
        sf = surfaces(cell)
        for g in sf.values():
            if g is not None:
                shapely.prepare(g)
        c[cell] = sf
    return c[cell]


def _spread(spots, n, dmin=12.0):
    out = []
    for s in spots:
        if all(math.dist(s, t) >= dmin for t in out):
            out.append(s)
        if len(out) == n:
            break
    return out


def build(cell, m, lod):
    if lod > 0:
        return
    sf = _sur(cell)
    pond = sf.get("water")
    bb = cell_box(cell)
    bld = sf.get("building")
    g = sf.get("grass")
    r = rng(cell, "park")
    # the shared water module already banks the pond with a stone parapet, so no
    # gravel ring here; only the worn desire lines across the grass
    if pond is not None:
        # desire lines: two worn shortcuts from the grass to the water
        for a in (pond.representative_point(), pond.centroid):
            for dx, dy in ((-16, 10), (14, -12)):
                s = Point(a.x + dx, a.y + dy)
                if g is not None and shapely.contains(g, s) and (bld is None or shapely.distance(s, bld) > 4):
                    m.drape("soil", LineString([s, a]).buffer(0.9, cap_style=2).difference(pond).intersection(bb), PATH_DZ, step=2.0, color=SOIL_TINT)
    # flower beds at the path crossings
    beds = []
    if g is not None:
        pave = sf.get("path_paved")
        cand = []
        for x in np.arange(bb.bounds[0] + 6, bb.bounds[2] - 6, 3.0):
            for y in np.arange(bb.bounds[1] + 6, bb.bounds[3] - 6, 3.0):
                pt = Point(x, y)
                if not shapely.contains(g, pt):
                    continue
                if bld is not None and shapely.distance(pt, bld) < 4:
                    continue
                if R.in_lane(x, y, 1.0):
                    continue
                d = pave.distance(pt) if pave is not None else 99
                if d < 5.0:
                    cand.append((x, y, d))
        cand.sort(key=lambda c: c[2])
        beds = _spread([(c[0], c[1]) for c in cand], 4, 18.0)
    for x, y in beds:
        ang = r.uniform(0, math.pi)
        c, s = math.cos(ang), math.sin(ang)
        u, v = np.array([c, s]), np.array([-s, c])
        o = np.array([x, y])
        ring = [o + u * a + v * b for a, b in ((-BED[0] / 2, -BED[1] / 2), (BED[0] / 2, -BED[1] / 2),
                                               (BED[0] / 2, BED[1] / 2), (-BED[0] / 2, BED[1] / 2))]
        z = ground(x, y)
        m.drape("soil", Polygon(ring), 0.085, step=1.5, color=SOIL_TINT)
        for i in range(4):
            p, q = ring[i], ring[(i + 1) % 4]
            m.box("kerb", ((p[0] + q[0]) / 2, (p[1] + q[1]) / 2, z + 0.05),
                  (math.hypot(q[0] - p[0], q[1] - p[1]), 0.10, 0.10),
                  rot=math.degrees(math.atan2(q[1] - p[1], q[0] - p[0])))
        for k in range(4):
            sp = o + u * r.uniform(-BED[0] / 2 + .5, BED[0] / 2 - .5) + v * r.uniform(-.35, .35)
            for a2 in (0.0, math.pi / 2):
                du = np.array([math.cos(a2), math.sin(a2)]) * 0.35
                m.quad("leaf", (sp[0] - du[0], sp[1] - du[1], z + 0.05), (sp[0] + du[0], sp[1] + du[1], z + 0.05),
                       (sp[0] + du[0], sp[1] + du[1], z + SHRUB_H), (sp[0] - du[0], sp[1] - du[1], z + SHRUB_H),
                       uv=((0, 0), (1, 0), (1, 1), (0, 1)))


def place(cell):
    """The mapped statue, and benches/bins turned towards the pond."""
    sf = _sur(cell)
    pond = sf.get("water")
    g = sf.get("grass")
    for p in D.points.get("artwork", ()):
        if p["cell"] != cell or (p.get("tags") or {}).get("artwork_type") != "statue":
            continue
        x, y = p["x"], p["y"]
        yield "furniture/statue", x, y, ground(x, y) + 0.06, rng(x, y, "st").uniform(0, 360), 1.0
    if pond is None:
        return
    c = pond.centroid
    r = rng(cell, "bench")
    n = 0
    for a in np.linspace(0, 2 * math.pi, 8, endpoint=False):
        if n >= 3:
            break
        x, y = c.x + math.cos(a) * 12, c.y + math.sin(a) * 12
        pt = Point(x, y)
        if g is None or not shapely.contains(g, pt) or R.in_lane(x, y, 0.8):
            continue
        d = np.array([c.x - x, c.y - y])
        d /= float(np.hypot(*d)) or 1.0
        yield "furniture/bench", x, y, ground(x, y) + 0.06, math.degrees(math.atan2(d[1], d[0])), 0.95 + 0.1 * r.random()
        n += 1
    x, y = c.x + 9, c.y - 9
    if g is not None and shapely.contains(g, Point(x, y)) and not R.in_lane(x, y, 0.8):
        yield "furniture/bin_steel", x, y, ground(x, y) + 0.06, r.uniform(0, 360), 1.0