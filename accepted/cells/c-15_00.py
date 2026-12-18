"""c-15_00 - the sanatorium annex: two institutional blocks on a wooded slope.
What the map does not carry: the concrete apron that ties each block to its grounds (the map
has yard and pavement patches but no ring around the buildings), the entrance walk from the
kerb to the main facade, and the courtyard furniture (benches, bins, bike racks) that makes
the place read as a public institution instead of two office sheds.
lod 1 keeps only the entrance walks; the apron drapes are lod 0."""
import math
import numpy as np
import shapely
from shapely.geometry import Point, box as sbox
from ks import D, ground, rng, surfaces
from ks import roads as R

CACHE = {}
APRON_W = 4.5          # concrete ring around each block, metres
WALK_W = 3.0           # entrance walk width
WALK_DZ = .16          # 3 cm over the .13 pavement, 10 cm over grass


def _ctx(cell):
    if cell in CACHE:
        return CACHE[cell]
    bx = D.cells[cell]["bounds"]
    near = sbox(*bx).buffer(40)
    c = dict(bx=bx, clip=sbox(*bx).buffer(1.5), near=near, sf=surfaces(cell))
    c["cell_blds"] = [b for b in D.buildings if b["cell"] == cell and (b["area"] or 0) >= 300]
    c["blds"] = shapely.union_all([b.poly() for b in D.buildings if b.poly().intersects(near)])
    shapely.prepare(c["blds"])
    hard = [c["sf"].get(k) for k in ("carriageway", "pavement", "yard", "path_paved",
                                     "path_unpaved", "parking", "water", "cut", "tram_bed")]
    hard = [g for g in hard if g is not None]
    c["hard"] = shapely.union_all(hard) if hard else None
    if c["hard"] is not None:
        shapely.prepare(c["hard"])
    roads = [(R.line(r), r["width"]) for r in R.drivable()
             if not r["tunnel"] and not r["bridge"] and R.line(r).intersects(near)]
    c["roads"] = roads
    c["lane"] = shapely.union_all([l.buffer(w / 2 + .2, cap_style=2) for l, w in roads]) \
        if roads else None
    if c["lane"] is not None:
        shapely.prepare(c["lane"])
    CACHE[cell] = c
    return c


def _in_box(c, x, y, m=1.0):
    bx = c["bx"]
    return bx[0] + m <= x <= bx[2] - m and bx[1] + m <= y <= bx[3] - m


def _aprons(c, m):
    """Concrete ring around each block: 4.5 m wide, clipped to the cell, clear of roads."""
    for b in c["cell_blds"]:
        poly = b.poly()
        ring = poly.buffer(APRON_W) - poly
        if c["hard"] is not None:
            ring = ring - c["hard"]
        if c["lane"] is not None:
            ring = ring - c["lane"]
        ring = ring - c["blds"]
        ring = ring.intersection(c["clip"])
        if ring.is_empty or ring.area < 25:
            continue
        m.drape("paving", ring, .13, step=2.0)


def _walk(c, b):
    """Kerb -> main facade: (start, end, direction) or None."""
    poly = b.poly()
    best = None
    for line, w in c["roads"]:
        d = poly.distance(line)
        if d < 70 and (best is None or d < best[0]):
            best = (d, line, w)
    if best is None:
        return None
    d, line, w = best
    E = min(poly.exterior.coords, key=lambda p: line.distance(Point(p)))
    E = np.asarray(E, float)
    proj = np.asarray(line.interpolate(line.project(Point(E))).coords[0], float)
    u = E - proj
    L = float(np.hypot(*u))
    if L < 4.0:
        return None
    u /= L
    S = proj + u * (w / 2 + .15)
    return S, E, u


def _resample(pts, step=2.0):
    p = np.asarray(pts, float)
    s = np.r_[0, np.cumsum(np.hypot(*np.diff(p, axis=0).T))]
    n = max(1, int(s[-1] / step))
    t = np.linspace(0, s[-1], n + 1)
    return np.stack([np.interp(t, s, p[:, 0]), np.interp(t, s, p[:, 1])], 1)


def _zf():
    def f(xs, ys):
        return np.asarray(ground(xs, ys), float) + WALK_DZ
    return f


def _walks(c, m):
    """Entrance walk from the kerb to the facade, with a small jog at mid-length.
    Trimmed to the cell: the roads here belong to neighbouring cells."""
    zf = _zf()
    from shapely.geometry import LineString
    for b in c["cell_blds"]:
        r = rng(b["id"], "walk")
        got = _walk(c, b)
        if got is None:
            continue
        S, E, u = got
        if not sbox(*c["bx"]).buffer(-1.0).contains(Point(E)):
            continue                                             # facade lies in the next cell
        mid = (S + E) / 2 + np.array([-u[1], u[0]]) * r.uniform(-1.2, 1.2)
        ls = LineString([S, mid, E])
        # trim against a box shrunk by half the walk width: ribbon edges stay inside the cell
        part = ls.intersection(sbox(*c["bx"]).buffer(-WALK_W / 2 - .1))
        parts = list(getattr(part, "geoms", [part]))
        parts = [p for p in parts if p.geom_type == "LineString" and p.length > 1.0]
        if not parts:
            continue
        # keep the piece that reaches the facade
        q = max(parts, key=lambda p: min(np.hypot(*(np.asarray(p.coords[-1]) - E)),
                                         np.hypot(*(np.asarray(p.coords[0]) - E))))
        pts = [np.asarray(q.coords)[:,:2][i] for i in range(len(q.coords))]
        m.ribbon("paving", _resample(np.asarray(pts)), WALK_W, zf)


def build(cell, m, lod):
    c = _ctx(cell)
    if not c["cell_blds"]:
        return
    if not lod:
        _aprons(c, m)
    _walks(c, m)


def place(cell):
    """Benches and bins on the apron by each entrance, bike racks, benches under trees."""
    c = _ctx(cell)
    r = rng(cell, "place")

    def z(x, y):
        return float(ground(x, y)) + .13

    def ok(x, y, gap=1.2):
        if not _in_box(c, x, y, .8):
            return False
        if c["lane"] is not None and c["lane"].contains(Point(x, y)):
            return False
        if c["blds"].buffer(gap).contains(Point(x, y)):
            return False
        return True

    for b in c["cell_blds"]:
        got = _walk(c, b)
        if got is None:
            continue
        S, E, u = got
        perp = np.array([-u[1], u[0]])
        for sgn, which in ((1, "bench"), (-1, "bin")):
            p = E + perp * (3.2 * sgn) + u * 1.0
            x, y = float(p[0]), float(p[1])
            if not ok(x, y):
                continue
            if which == "bench":
                rot = math.degrees(math.atan2(E[1] - y, E[0] - x))
                yield "furniture/bench", x, y, z(x, y), rot, 1.0
                p2 = E + perp * (5.0 * sgn) + u * 1.0
                x2, y2 = float(p2[0]), float(p2[1])
                if ok(x2, y2):
                    yield "furniture/bin_steel", x2, y2, z(x2, y2), r.uniform(0, 360), 1.0
            else:
                yield "furniture/bin_steel", x, y, z(x, y), r.uniform(0, 360), 1.0
        p = E + perp * 6.5 + u * 2.0
        x, y = float(p[0]), float(p[1])
        if ok(x, y, 1.5):
            yield "furniture/bike_rack", x, y, z(x, y), math.degrees(math.atan2(u[1], u[0])) + 90, 1.0

    trees = [t for t in D.points.get("tree", []) if t.get("cell") == cell]
    nb = 0
    for t in trees:
        if nb >= 3:
            break
        if r.random() > .06:
            continue
        x, y = t["x"] + r.uniform(-4, 4), t["y"] + r.uniform(-4, 4)
        if not ok(x, y, 2.0):
            continue
        tx, ty = t["x"], t["y"]
        rot = math.degrees(math.atan2(ty - y, tx - x))
        yield "furniture/bench", x, y, float(ground(x, y)) + .06, rot, 1.0
        nb += 1