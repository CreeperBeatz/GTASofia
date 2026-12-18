"""c37_13 - the south-west end of the Geo Milev ravine: a wooded park with a paved path and a
small lawn, the open-air pitch at the east, the public parking by Kalimanzi 22, and the edge
blocks of Edison 1 / 5-7 / 6 along the south.

What the generic ground already has: the wood, the paths, the parking, the pitch with its lines
and goals, two benches by the east edge, street trees and lamps.  What this file adds:
  - park benches under the trees beside the paved path, bins, two picnic tables on the lawn
  - worn gravel shortcuts: parking -> park path, parking -> pitch, blocks -> path
  - a bench + bin at the pitch corner where the mapped benches are 90 m away
  - shrubs and a young tree or two softening the parking edge and the block corners
Nothing at lod 1; place() adds the props.
"""
import math
import numpy as np
import shapely
from shapely.geometry import LineString, Point, Polygon
from shapely.ops import nearest_points

from ks import D, ground, rng, surfaces, kit
from ks import roads as R

CELL = "c37_13"

PATH_W = 1.3

_DZR = (("pavement", .13), ("path_paved", .13), ("steps", .13), ("carriageway", .0),
        ("grass", .06), ("yard", .06), ("wood", .06), ("playground", .06), ("soil", .06),
        ("bare", .0), ("path_unpaved", .02), ("parking", .0), ("pitch", .0))


def _unit(v):
    n = math.hypot(v[0], v[1])
    return (v[0] / n, v[1] / n) if n > 1e-9 else (1.0, 0.0)


def _zrow_factory(sf):
    cache = []
    for k, dz in _DZR:
        g = sf.get(k)
        if g is not None and not g.is_empty:
            cache.append((g, dz + .02))

    def zrow(xs, ys):
        xs = np.atleast_1d(np.asarray(xs, float)); ys = np.atleast_1d(np.asarray(ys, float))
        out = np.empty(len(xs))
        for i, (x, y) in enumerate(zip(xs, ys)):
            p = Point(float(x), float(y)); zz = ground(float(x), float(y)) + .07
            for g, dz in cache:
                if g.contains(p):
                    zz = ground(float(x), float(y)) + dz
                    break
            out[i] = zz
        return out
    return zrow


def _guards(cell, margin=.25):
    bx = shapely.box(*D.cells[cell]["bounds"])
    near30 = bx.buffer(30)
    lane = shapely.union_all([R.line(r).buffer(r["width"] / 2 + margin, cap_style=2)
                              for r in R.drivable()
                              if not r["tunnel"] and not r["bridge"] and R.line(r).intersects(near30)])
    hs = shapely.union_all([b.poly() for b in D.buildings if b.poly().intersects(near30)])
    shapely.prepare(lane); shapely.prepare(hs)
    return bx, lane, hs


def build(cell, m, lod):
    if lod:
        return
    sf = surfaces(cell)
    zrow = _zrow_factory(sf)
    bx, lane, hs = _guards(cell)
    safe = bx.buffer(1.5)
    pav = sf.get("pavement")
    pp = sf.get("path_paved")
    pu = sf.get("path_unpaved")
    pk = sf.get("parking")
    tgt = shapely.union_all([g for g in (pav, pp, pu, pk) if g is not None and not g.is_empty])

    def clear(x, y):
        p = Point(x, y)
        return safe.contains(p) and not lane.contains(p) and not hs.contains(p)

    # ---- worn paths from the edge blocks to the paved path / parking they face
    n_paths = 0
    for b in D.in_cell("buildings", cell):
        if n_paths >= 6:
            break
        lv = b.levels or 1
        if b.kind not in ("apartments", "house", "yes", "detached") or lv > 6:
            continue
        r = rng(b.id, "c13rp")
        if r.random() < .2:
            continue
        poly = b.poly()
        d = poly.distance(tgt)
        if not (2.5 < d < 24):
            continue
        a, bq = nearest_points(poly, tgt)
        n = max(2, int(d / 3))
        pts = []
        ok = True
        for i in range(n + 1):
            t = i / n
            x = a.x + (bq.x - a.x) * t + (r.uniform(-.6, .6) if 0 < i < n else 0)
            y = a.y + (bq.y - a.y) * t + (r.uniform(-.6, .6) if 0 < i < n else 0)
            if not safe.contains(Point(x, y)) or hs.contains(Point(x, y)):
                ok = False
                break
            pts.append((x, y))
        if not ok or len(pts) < 2:
            continue
        mat = "paving_slab" if r.random() < .4 else "gravel"
        m.ribbon(mat, pts, PATH_W * r.uniform(.9, 1.1), zrow)
        n_paths += 1

    # ---- parking -> pitch: one well-trodden gravel line across the grass
    if pk is not None and not pk.is_empty:
        r = rng("c13pitch", cell)
        g = pk.geoms[0] if hasattr(pk, "geoms") else pk
        pitch = sf.get("pitch")
        if pitch is not None and not pitch.is_empty:
            a, bq = nearest_points(g, pitch)
            n = max(3, int(a.distance(bq) / 4))
            pts = []
            ok = True
            for i in range(n + 1):
                t = i / n
                x = a.x + (bq.x - a.x) * t + (r.uniform(-1.0, 1.0) if 0 < i < n else 0)
                y = a.y + (bq.y - a.y) * t + (r.uniform(-1.0, 1.0) if 0 < i < n else 0)
                if not safe.contains(Point(x, y)) or hs.contains(Point(x, y)) or lane.contains(Point(x, y)):
                    ok = False
                    break
                pts.append((x, y))
            if ok and len(pts) >= 2:
                m.ribbon("gravel", pts, 1.5, zrow)


def place(cell):
    """Park benches under the trees by the paved path, bins, picnic tables, a bench + bin at the
    pitch corner, shrubs softening the parking and block edges."""
    bx, lane, hs = _guards(cell, -.1)
    safe = bx.buffer(1.5)
    sf = surfaces(cell)
    placed = []

    def free(x, y):
        p = Point(x, y)
        return safe.contains(p) and not lane.contains(p) and not hs.contains(p) and \
            not any(math.hypot(x - px, y - py) < 1.2 for px, py in placed)

    pp = sf.get("path_paved")
    trees = [p for p in D.points["tree"] if bx.contains(Point(p["x"], p["y"]))]

    # ---- park benches under the trees beside the paved path (>=15 m apart)
    if pp is not None and not pp.is_empty:
        r = rng("c13rbench", cell)
        cand = []
        for t in trees:
            p = Point(t["x"], t["y"])
            d = pp.distance(p)
            if 1.5 < d < 9:
                a, bq = nearest_points(p, pp)
                cand.append((d, a.x, a.y, bq.x, bq.y, t))
        cand.sort(key=lambda t: r.random())
        n_bench = 0
        for d, tx, ty, px_, py_, t in cand:
            if n_bench >= 6:
                break
            u = _unit((px_ - tx, py_ - ty))
            x, y = t["x"] + u[0] * 2.3, t["y"] + u[1] * 2.3
            if not free(x, y):
                continue
            if any(math.hypot(x - px, y - py) < 15 for px, py in placed):
                continue
            rot = math.degrees(math.atan2(py_ - y, px_ - x)) - 90
            yield "furniture/bench", x, y, ground(x, y) + .08, rot + r.uniform(-8, 8), 1.0
            placed.append((x, y))
            n_bench += 1

    # ---- two picnic tables on the wide part of the path / lawn beside it
    if pp is not None and not pp.is_empty:
        r = rng("c13rpic", cell)
        parts = pp.geoms if hasattr(pp, "geoms") else [pp]
        big = max(parts, key=lambda g: g.area)
        got = 0
        for g in (big.geoms if hasattr(big, "geoms") else [big]):
            if got >= 2:
                break
            c = g.centroid
            for dx, dy in ((0, 0), (9, -5), (-8, 6)):
                x, y = c.x + dx, c.y + dy
                if g.contains(Point(x, y)) and free(x, y):
                    yield "furniture/picnic_table", x, y, ground(x, y) + .13, r.uniform(0, 360), 1.0
                    placed.append((x, y))
                    got += 1
                    break

    # ---- bins: two by the path, one at the parking entrance
    if pp is not None and not pp.is_empty:
        r = rng("c13rbin", cell)
        parts = pp.geoms if hasattr(pp, "geoms") else [pp]
        big = max(parts, key=lambda g: g.area)
        g = big.geoms[0] if hasattr(big, "geoms") else big
        coords = shapely.get_coordinates(g.exterior)
        n = len(coords)
        got = 0
        for i in range(2, n - 2, max(2, n // 5)):
            if got >= 2:
                break
            x, y = coords[i, 0], coords[i, 1]
            if free(x, y):
                yield "furniture/bin_steel", x, y, ground(x, y) + .13, r.uniform(0, 360), 1.0
                placed.append((x, y))
                got += 1
    pk = sf.get("parking")
    if pk is not None and not pk.is_empty:
        g = pk.geoms[0] if hasattr(pk, "geoms") else pk
        c = g.centroid
        x, y = c.x - 6.5, c.y - 4
        if free(x, y):
            yield "furniture/bin_steel", x, y, ground(x, y) + .06, 0, 1.0
            placed.append((x, y))

    # ---- bench + bin at the pitch corner (the mapped benches are far to the south)
    pitch = sf.get("pitch")
    if pitch is not None and not pitch.is_empty:
        r = rng("c13rpitch", cell)
        g = pitch.geoms[0] if hasattr(pitch, "geoms") else pitch
        c = g.centroid
        for dx, dy in ((0, -8), (5, -7), (-5, -7)):
            x, y = c.x + dx, c.y + dy
            if free(x, y):
                rot = math.degrees(math.atan2(c.y - y, c.x - x)) - 90
                yield "furniture/bench", x, y, ground(x, y) + .06, rot + r.uniform(-5, 5), 1.0
                placed.append((x, y))
                break
        x, y = c.x, c.y - 8
        if free(x, y + .5):
            yield "furniture/bin_steel", x, y + .5, ground(x, y + .5) + .06, r.uniform(0, 360), 1.0

    # ---- shrubs softening the parking edge and a couple of young trees in the grass
    r = rng("c13rshrub", cell)
    n_shrub = 0
    if pk is not None and not pk.is_empty:
        g = pk.geoms[0] if hasattr(pk, "geoms") else pk
        coords = shapely.get_coordinates(g.exterior)
        n = len(coords)
        for i in range(0, n, 2):
            if n_shrub >= 7:
                break
            x, y = coords[i, 0], coords[i, 1]
            x2, y2 = x - 1.2, y - 1.2
            if free(x2, y2) and all(math.hypot(x2 - px, y2 - py) > 2.2 for px, py in placed):
                nm = "trees/shrub" if r.random() < .7 else "trees/shrub_b"
                yield nm, x2, y2, ground(x2, y2) + .06, r.uniform(0, 360), r.uniform(.85, 1.2)
                placed.append((x2, y2))
                n_shrub += 1