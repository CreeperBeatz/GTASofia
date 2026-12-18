"""c36_13 - the Geo Milev ravine: the wooded park between the two 12-floor towers (bl. 204/205),
the old village plots along Kochani / Vinitsa / Hristo Maksimov, and the little playground court
by the tower 204.

What the generic ground already has: the wood, grass, the paved park paths, the playground
surface, street trees and lamps.  What this file adds:
  - park furniture: benches under the trees beside the main path, bins, two picnic tables
  - the playground court next to tower 204 gets its equipment (slide, swings, climbing frame)
  - worn gravel shortcuts across the park grass - village -> path, tower entrances -> path
  - a refuse-container corner on the yard side of each tower (no mapped waste point here)
  - village yards: clothes lines, raised vegetable beds, wood piles, fruit trees, shrubs
Nothing at lod 1; place() adds the props.
"""
import math
import numpy as np
import shapely
from shapely.geometry import LineString, Point, Polygon
from shapely.ops import nearest_points

from ks import D, ground, rng, surfaces, kit
from ks import roads as R

CELL = "c36_13"

PATH_W = 1.3
WOOD = "#6b4a33"
LOG = "#7a6248"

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


def _frames():
    bx = shapely.box(*D.cells[CELL]["bounds"]).buffer(40)
    out = []
    for r in R.drivable():
        g = R.line(r)
        if g.intersects(bx) and g.length > 5:
            out.append((g, r["width"] / 2))
    return out


def _guards(cell, margin=.25):
    """lane + building polygons around this cell, shared by build() and place()."""
    bx = shapely.box(*D.cells[cell]["bounds"])
    near30 = bx.buffer(30)
    lane = shapely.union_all([R.line(r).buffer(r["width"] / 2 + margin, cap_style=2)
                              for r in R.drivable()
                              if not r["tunnel"] and not r["bridge"] and R.line(r).intersects(near30)])
    hs = shapely.union_all([b.poly() for b in D.buildings if b.poly().intersects(near30)])
    shapely.prepare(lane); shapely.prepare(hs)
    return bx, lane, hs


def _clothes_line(m, p0, p1, zm):
    for p in (p0, p1):
        m.box("metal_dark", (p[0], p[1], zm + .85), (.06, .06, 1.9), 0, bottom=False)
    m.tube("metal_dark", [(p0[0], p0[1], zm + 1.72), ((p0[0] + p1[0]) / 2, (p0[1] + p1[1]) / 2, zm + 1.56),
                          (p1[0], p1[1], zm + 1.72)], .012, 4)


def _bed_frame(m, cc, wv, away):
    """Raised-bed boards in short segments so each piece sits on the local ground (yards slope)."""
    for a, b, dvec, ln in ((0, -1.4, wv, 4.4), (0, 1.4, wv, 4.4), (-2.2, 0, away, 2.8), (2.2, 0, away, 2.8)):
        n = max(2, int(ln / .7))
        ang = math.degrees(math.atan2(dvec[1], dvec[0]))
        for i in range(n):
            t = (i + .5) / n - .5
            px = cc[0] + wv[0] * a + away[0] * b + dvec[0] * t * ln
            py = cc[1] + wv[1] * a + away[1] * b + dvec[1] * t * ln
            m.box("wood", (px, py, ground(px, py) + .15), (ln / n + .02, .09, .3), ang, WOOD, bottom=False)


def _wood_pile(m, cc, wv, away):
    """Two logs on the ground, one on top - each log seated on its own spot of ground."""
    ang = math.degrees(math.atan2(away[1], away[0]))
    for du, dz, col in ((-.19, .15, LOG), (.19, .15, LOG), (0, .44, "#8a7256")):
        px = cc[0] + wv[0] * du
        py = cc[1] + wv[1] * du
        m.box("wood", (px, py, ground(px, py) + dz), (1.5, .32, .3), ang, col, bottom=False)


def build(cell, m, lod):
    if lod:
        return
    sf = surfaces(cell)
    zrow = _zrow_factory(sf)
    frames = _frames()
    bx, lane, hs = _guards(cell)
    safe = bx.buffer(1.5)
    pav = sf.get("pavement")
    pp = sf.get("path_paved")
    tgt = shapely.union_all([g for g in (pav, pp) if g is not None and not g.is_empty]) if \
        (pav is not None or pp is not None) else None

    def clear(x, y):
        p = Point(x, y)
        return safe.contains(p) and not lane.contains(p) and not hs.contains(p)

    # ---- worn paths: village houses and small blocks -> the paved park path they face
    if tgt is not None and not tgt.is_empty:
        n_paths = 0
        for b in D.in_cell("buildings", cell):
            if n_paths >= 9:
                break
            lv = b.levels or 1
            if b.kind not in ("apartments", "house", "yes", "detached") or lv > 5:
                continue
            r = rng(b.id, "c13p")
            if r.random() < .25:
                continue
            poly = b.poly()
            d = poly.distance(tgt)
            if not (2.5 < d < 20):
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

    # ---- container corner on the yard side of each tower
    for bid in ("w166205099", "w166205102"):
        b = D.by_id.get(bid)
        if b is None:
            continue
        poly = b.poly()
        c = poly.centroid
        near = min(((poly.distance(fw[0]), fw[0], fw[1]) for fw in frames), key=lambda t: t[0], default=None)
        if near is None:
            continue
        d0, g, hw = near
        q = nearest_points(c, g)[1]
        away = _unit((c.x - q.x, c.y - q.y))
        for t in (-.25, .25, -.12, .12, 0):
            px = c.x + away[0] * 13 + (-away[1]) * t * poly.length
            py = c.y + away[1] * 13 + away[0] * t * poly.length
            if not clear(px, py):
                continue
            m.drape("gravel", Point(px, py).buffer(3.0, resolution=6).intersection(bx), .07, 3)
            break

    # ---- village yards: clothes lines, vegetable beds, wood piles
    for b in D.in_cell("buildings", cell):
        if b.kind not in ("house", "yes", "detached", "apartments") or (b.levels or 1) > 3:
            continue
        r = rng(b.id, "c13y")
        poly = b.poly()
        c = poly.centroid
        near = min(((poly.distance(fw[0]), fw[0], fw[1]) for fw in frames), key=lambda t: t[0], default=None)
        if near is None:
            continue
        d0, g, hw = near
        if d0 > 22:
            continue
        q = nearest_points(c, g)[1]
        away = _unit((c.x - q.x, c.y - q.y))
        wv = (-away[1], away[0])
        ray = LineString([(c.x, c.y), (c.x + away[0] * 60, c.y + away[1] * 60)])
        coords = shapely.get_coordinates(ray.intersection(poly))
        if len(coords) == 0:
            continue
        back = coords[int(np.argmax((coords[:, 0] - c.x) * away[0] + (coords[:, 1] - c.y) * away[1]))]
        if r.random() < .55:                                          # clothes line behind the house
            p0 = (back[0] + wv[0] * 1.5 + away[0] * 2.0, back[1] + wv[1] * 1.5 + away[1] * 2.0)
            p1 = (back[0] - wv[0] * 2.5 + away[0] * 2.0, back[1] - wv[1] * 2.5 + away[1] * 2.0)
            if clear(*p0) and clear(*p1):
                _clothes_line(m, p0, p1, ground(*p0))
        if r.random() < .35:                                          # raised vegetable bed
            cc = (back[0] + wv[0] * r.uniform(-3, 3) + away[0] * r.uniform(3.5, 5.5),
                  back[1] + wv[1] * r.uniform(-3, 3) + away[1] * r.uniform(3.5, 5.5))
            rect = Polygon([(cc[0] + wv[0] * a + away[0] * b2, cc[1] + wv[1] * a + away[1] * b2)
                            for a, b2 in ((-2.2, -1.4), (2.2, -1.4), (2.2, 1.4), (-2.2, 1.4))])
            if bx.contains(rect) and not hs.intersects(rect) and not lane.intersects(rect):
                m.drape("soil", rect, .10, 2)
                _bed_frame(m, cc, wv, away)
        if r.random() < .2:                                           # wood pile against the back wall
            cc = (back[0] + wv[0] * r.uniform(-2.5, 2.5) + away[0] * 1.2,
                  back[1] + wv[1] * r.uniform(-2.5, 2.5) + away[1] * 1.2)
            if all(clear(cc[0] + dx, cc[1] + dy) for dx, dy in ((-.8, 0), (.8, 0), (0, -.5), (0, .5))):
                _wood_pile(m, cc, wv, away)


def place(cell):
    """Park benches under the trees by the main path, bins, picnic tables, playground gear by
    tower 204, containers by the two towers, fruit trees and shrubs in the village."""
    bx, lane, hs = _guards(cell, -.1)
    safe = bx.buffer(1.5)
    sf = surfaces(cell)
    placed = []

    def free(x, y):
        p = Point(x, y)
        return safe.contains(p) and not lane.contains(p) and not hs.contains(p) and \
            not any(math.hypot(x - px, y - py) < 1.2 for px, py in placed)

    # ---- playground court next to tower 204: slide, swings, climbing frame
    pg = sf.get("playground")
    if pg is not None and not pg.is_empty:
        g = pg.geoms[0] if hasattr(pg, "geoms") else pg
        r = rng("c13play", cell)
        x0, y0, x1, y1 = g.bounds
        for nm, fx, fy in (("furniture/slide", .25, .35), ("furniture/swing", .62, .5),
                           ("furniture/climbing_frame", .85, .7)):
            x, y = x0 + (x1 - x0) * fx, y0 + (y1 - y0) * fy
            if free(x, y):
                yield nm, x, y, ground(x, y) + .06, r.uniform(0, 360), r.uniform(.95, 1.05)
                placed.append((x, y))

    # ---- park benches under the trees beside the paved path (>=15 m apart)
    pp = sf.get("path_paved")
    trees = [p for p in D.points["tree"] if bx.contains(Point(p["x"], p["y"]))]
    if pp is not None and not pp.is_empty:
        r = rng("c13bench", cell)
        cand = []
        for t in trees:
            p = Point(t["x"], t["y"])
            d = pp.distance(p)
            if 1.5 < d < 9:
                a, bq = nearest_points(p, pp)      # tree -> path: bench between them
                cand.append((d, a.x, a.y, bq.x, bq.y, t))
        cand.sort(key=lambda t: r.random())
        n_bench = 0
        for d, tx, ty, px_, py_, t in cand:
            if n_bench >= 6:
                break
            u = _unit((px_ - tx, py_ - ty))
            # bench sits 2.3 m from the tree, on the tree->path side, facing the path
            x, y = t["x"] + u[0] * 2.3, t["y"] + u[1] * 2.3
            if not free(x, y):
                continue
            if any(math.hypot(x - px, y - py) < 15 for px, py in placed):
                continue
            rot = math.degrees(math.atan2(py_ - y, px_ - x)) - 90
            yield "furniture/bench", x, y, ground(x, y) + .08, rot + r.uniform(-8, 8), 1.0
            placed.append((x, y))
            n_bench += 1

    # ---- two picnic tables on the wide part of the park path
    if pp is not None and not pp.is_empty:
        r = rng("c13pic", cell)
        parts = pp.geoms if hasattr(pp, "geoms") else [pp]
        big = max(parts, key=lambda g: g.area)
        got = 0
        for g in big.geoms if hasattr(big, "geoms") else [big]:
            if got >= 2:
                break
            c = g.centroid
            for dx, dy in ((0, 0), (8, -6), (-7, 5)):
                x, y = c.x + dx, c.y + dy
                if g.contains(Point(x, y)) and free(x, y):
                    yield "furniture/picnic_table", x, y, ground(x, y) + .13, r.uniform(0, 360), 1.0
                    placed.append((x, y))
                    got += 1
                    break

    # ---- bins by the main path (3) and by the playground
    if pp is not None and not pp.is_empty:
        r = rng("c13bin", cell)
        parts = pp.geoms if hasattr(pp, "geoms") else [pp]
        big = max(parts, key=lambda g: g.area)
        g = big.geoms[0] if hasattr(big, "geoms") else big
        coords = shapely.get_coordinates(g.exterior)
        got = 0
        n = len(coords)
        for i in range(2, n - 2, max(2, n // 6)):
            if got >= 3:
                break
            x, y = coords[i, 0], coords[i, 1]
            if free(x, y):
                yield "furniture/bin_steel", x, y, ground(x, y) + .13, r.uniform(0, 360), 1.0
                placed.append((x, y))
                got += 1
        if pg is not None and not pg.is_empty:
            g2 = pg.geoms[0] if hasattr(pg, "geoms") else pg
            c = g2.centroid
            if free(c.x + 8.5, c.y):
                yield "furniture/bin_steel", c.x + 8.5, c.y, ground(c.x + 8.5, c.y) + .06, r.uniform(0, 360), 1.0

    # ---- containers + a bench on the yard side of each tower
    frames = _frames()
    for bid in ("w166205099", "w166205102"):
        b = D.by_id.get(bid)
        if b is None:
            continue
        poly = b.poly()
        c = poly.centroid
        near = min(((poly.distance(fw[0]), fw[0], fw[1]) for fw in frames), key=lambda t: t[0], default=None)
        if near is None:
            continue
        d0, g, hw = near
        q = nearest_points(c, g)[1]
        away = _unit((c.x - q.x, c.y - q.y))
        r = rng(bid, "c13t")
        for t in (-.25, .25, -.12, .12, 0):
            px = c.x + away[0] * 13 + (-away[1]) * t * poly.length
            py = c.y + away[1] * 13 + away[0] * t * poly.length
            if not free(px, py):
                continue
            ang = math.atan2(away[1], away[0])
            for du, nm in ((-1.8, "furniture/container"), (1.7, "furniture/container_green")):
                x, y = px + du * math.cos(ang + math.pi / 2), py + du * math.sin(ang + math.pi / 2)
                if free(x, y):
                    yield nm, x, y, ground(x, y) + .06, math.degrees(ang) + r.uniform(-4, 4), 1.0
                    placed.append((x, y))
            if free(px - away[0] * 3.5, py - away[1] * 3.5):
                x, y = px - away[0] * 3.5, py - away[1] * 3.5
                yield "furniture/bench", x, y, ground(x, y) + .06, \
                    math.degrees(ang + math.pi) + r.uniform(-5, 5), 1.0
                placed.append((x, y))
            break

    # ---- fruit trees and shrubs in the village backyards
    n_tree = n_shrub = 0
    mt = [(p["x"], p["y"]) for p in D.points["tree"] if bx.contains(Point(p["x"], p["y"]))]
    for b in D.in_cell("buildings", cell):
        if b.kind not in ("house", "yes", "detached") or (b.levels or 1) > 3:
            continue
        r = rng(b.id, "c13t2")
        poly = b.poly()
        c = poly.centroid
        near = min(((poly.distance(fw[0]), fw[0], fw[1]) for fw in frames), key=lambda t: t[0], default=(9e9, None, None))
        if near[1] is None:
            continue
        d0, g, hw = near
        q = nearest_points(c, g)[1]
        away = _unit((c.x - q.x, c.y - q.y))
        wv = (-away[1], away[0])
        if n_tree < 12 and r.random() < .5:
            for _k in range(4):
                x = c.x + away[0] * r.uniform(6, 12) + wv[0] * r.uniform(-5, 5)
                y = c.y + away[1] * r.uniform(6, 12) + wv[1] * r.uniform(-5, 5)
                if free(x, y) and all(math.hypot(x - px, y - py) > 4.0 for px, py in mt):
                    yield "trees/fruit", x, y, ground(x, y) + .06, r.uniform(0, 360), r.uniform(.85, 1.2)
                    placed.append((x, y))
                    n_tree += 1
                    break
        if n_shrub < 8 and r.random() < .35:
            x = c.x + away[0] * r.uniform(3.5, 6) + wv[0] * r.uniform(-4, 4)
            y = c.y + away[1] * r.uniform(3.5, 6) + wv[1] * r.uniform(-4, 4)
            if free(x, y) and all(math.hypot(x - px, y - py) > 2.5 for px, py in mt):
                yield "trees/shrub", x, y, ground(x, y) + .06, 0, r.uniform(.8, 1.15)
                placed.append((x, y))
                n_shrub += 1