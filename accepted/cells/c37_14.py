"""c37_14 - the north end of Geo Milev: post-1995 apartment blocks (5-8 floors) around
Kalimanzi / Popova Shapka / Velcho Atanasov / Yarebichna planina, the 9-floor brick slab of
"Poduyane bl. 102" at the south, and the last plots of the old village (Georgi Minev,
Dimitar Sofiyaneц, Plachkovski Monastir) at the west and north-west.

What the generic ground already has: yards, pavements, the one mapped waste point, trees and
lamps.  What this file adds:
  - worn front paths (slabs or gravel) from every big block to the pavement it faces -
    the short cuts people actually take across the yard grass
  - a refuse-container corner + bench by the two long slabs (bl. 102 and Popova Shapka 20),
    where the mapped waste point is far away
  - the little playground court at Popova Shapka / Dimitar Sofiyaneц: benches round it
  - old-village yards: clothes lines, raised vegetable beds, wood piles
Nothing at lod 1; place() adds the props.
"""
import math
import numpy as np
import shapely
from shapely.geometry import LineString, Point, Polygon
from shapely.ops import nearest_points

from ks import D, ground, rng, surfaces, kit
from ks import roads as R

CELL = "c37_14"

PATH_W = 1.3
METAL = "#5d6266"
WOOD = "#6b4a33"
LOG = "#7a6248"

# surface class -> drape height (gen/ground), so a path sits just above whatever it crosses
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
    bx = shapely.box(*D.cells[cell]["bounds"])
    safe = bx.buffer(1.5)
    near30 = bx.buffer(30)
    lane = shapely.union_all([R.line(r).buffer(r["width"] / 2 + .25, cap_style=2)
                              for r in R.drivable()
                              if not r["tunnel"] and not r["bridge"] and R.line(r).intersects(near30)])
    hs = shapely.union_all([b.poly() for b in D.buildings if b.poly().intersects(near30)])
    shapely.prepare(lane); shapely.prepare(hs)
    pav = sf.get("pavement")
    tgt = shapely.union_all([g for g in (pav, sf.get("path_paved")) if g is not None and not g.is_empty]) \
        if (pav is not None or sf.get("path_paved") is not None) else None

    def clear(x, y):
        p = Point(x, y)
        return safe.contains(p) and not lane.contains(p) and not hs.contains(p)

    # ---- worn paths from the big blocks to the pavement they face
    if tgt is not None and not tgt.is_empty:
        for b in D.in_cell("buildings", cell):
            if b.kind != "apartments" or (b.levels or 0) < 4:
                continue
            r = rng(b.id, "c14p")
            if r.random() < .3:
                continue
            poly = b.poly()
            a, bq = nearest_points(poly, tgt)
            d = poly.distance(tgt)
            if not (2.5 < d < 26):
                continue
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
            mat = "paving_slab" if r.random() < .5 else "gravel"
            m.ribbon(mat, pts, PATH_W * r.uniform(.9, 1.15), zrow)

    # ---- container corner + bench by the two long slabs (mapped waste point is elsewhere)
    for bid, side in (("w166204866", 1), ("w246124417", 1)):
        b = D.by_id.get(bid)
        if b is None:
            continue
        r = rng(bid, "c14c")
        poly = b.poly()
        d0, g, hw = min(((poly.distance(fw[0]), fw[0], fw[1]) for fw in frames), key=lambda t: t[0])
        q = nearest_points(Point(poly.centroid), g)[1]
        away = _unit((poly.centroid.x - q.x, poly.centroid.y - q.y))     # yard side, away from the road
        c = poly.centroid
        # slide along the slab until we find clear ground 9-13 m out
        for t in (-.3, -.15, .15, .3, 0):
            bx0 = c.x + (q.x - c.x) * 0 + away[0] * 11 + (-away[1]) * t * poly.length
            by0 = c.y + away[1] * 11 + away[0] * t * poly.length
            if not clear(bx0, by0):
                continue
            ang = math.degrees(math.atan2(away[1], away[0]))
            m.drape("gravel", Point(bx0, by0).buffer(3.2, resolution=6).intersection(bx), .07, 3)
            for du, nm in ((-1.8, "container"), (1.7, "container_green")):
                x, y = bx0 + du * math.cos(math.radians(ang + 90)), by0 + du * math.sin(math.radians(ang + 90))
                if clear(x, y):
                    m.box("metal_dark", (x, y, ground(x, y) + .05), (.3, .3, .1), ang)   # small pad, container comes as prop
            if clear(bx0 + away[0] * 2.5, by0 + away[1] * 2.5):
                pass
            break

    # ---- old-village yards: clothes lines, vegetable beds, wood piles
    for b in D.in_cell("buildings", cell):
        if b.kind not in ("house", "yes", "apartments") or (b.levels or 1) > 2:
            continue
        r = rng(b.id, "c14y")
        poly = b.poly()
        c = poly.centroid
        near = min(((poly.distance(fw[0]), fw[0], fw[1]) for fw in frames), key=lambda t: t[0], default=None)
        if near is None:
            continue
        d0, g, hw = near
        if d0 > 24:
            continue
        q = nearest_points(c, g)[1]
        away = _unit((c.x - q.x, c.y - q.y))
        wv = (-away[1], away[0])
        ray = LineString([(c.x, c.y), (c.x + away[0] * 60, c.y + away[1] * 60)])
        coords = shapely.get_coordinates(ray.intersection(poly))
        if len(coords) == 0:
            continue
        back = coords[int(np.argmax((coords[:, 0] - c.x) * away[0] + (coords[:, 1] - c.y) * away[1]))]
        if r.random() < .5:                                          # clothes line 2 m behind the house
            p0 = (back[0] + wv[0] * 1.5 + away[0] * 2.0, back[1] + wv[1] * 1.5 + away[1] * 2.0)
            p1 = (back[0] - wv[0] * 2.5 + away[0] * 2.0, back[1] - wv[1] * 2.5 + away[1] * 2.0)
            if clear(*p0) and clear(*p1):
                _clothes_line(m, p0, p1, ground(*p0))
        if r.random() < .3:                                          # raised vegetable bed
            cc = (back[0] + wv[0] * r.uniform(-3, 3) + away[0] * r.uniform(3.5, 5.5),
                  back[1] + wv[1] * r.uniform(-3, 3) + away[1] * r.uniform(3.5, 5.5))
            rect = Polygon([(cc[0] + wv[0] * a + away[0] * b2, cc[1] + wv[1] * a + away[1] * b2)
                            for a, b2 in ((-2.2, -1.4), (2.2, -1.4), (2.2, 1.4), (-2.2, 1.4))])
            if bx.contains(rect) and not hs.intersects(rect) and not lane.intersects(rect):
                m.drape("soil", rect, .10, 2)
                _bed_frame(m, cc, wv, away)
        if r.random() < .18:                                         # wood pile against the back wall
            cc = (back[0] + wv[0] * r.uniform(-2.5, 2.5) + away[0] * 1.2,
                  back[1] + wv[1] * r.uniform(-2.5, 2.5) + away[1] * 1.2)
            if all(clear(cc[0] + dx, cc[1] + dy) for dx, dy in ((-.8, 0), (.8, 0), (0, -.5), (0, .5))):
                _wood_pile(m, cc, wv, away)


def place(cell):
    """Benches round the playground court, containers by the slabs, fruit trees and shrubs
    in the village yards, a bin by the container corners."""
    bx = shapely.box(*D.cells[cell]["bounds"])
    safe = bx.buffer(1.5)
    near30 = bx.buffer(30)
    lane = shapely.union_all([R.line(r).buffer(r["width"] / 2 - .1, cap_style=2)
                              for r in R.drivable()
                              if not r["tunnel"] and not r["bridge"] and R.line(r).intersects(near30)])
    hs = shapely.union_all([b.poly() for b in D.buildings if b.poly().intersects(near30)])
    shapely.prepare(lane); shapely.prepare(hs)
    sf = surfaces(cell)
    trees = [(p["x"], p["y"]) for p in D.points.get("tree", []) if p["cell"] == cell]
    placed = []

    def free(x, y):
        p = Point(x, y)
        return safe.contains(p) and not lane.contains(p) and not hs.contains(p) and \
            not any(math.hypot(x - px, y - py) < 1.2 for px, py in placed)

    # ---- playground court at Popova Shapka / Dimitar Sofiyaneц
    for g in (sf.get("playground").geoms if sf.get("playground") is not None and hasattr(sf.get("playground"), "geoms") else []):
        c = g.centroid
        if not free(c.x, c.y):
            continue
        yield "furniture/slide", c.x + 1.5, c.y, ground(c.x, c.y) + .06, rng("play", cell).uniform(0, 360), 1.0
        placed.append((c.x, c.y))

    # benches round it (4, facing in)
    pg = sf.get("playground")
    if pg is not None and not pg.is_empty:
        r = rng("pgbench", cell)
        for x, y in ((5704.5, 1352.0), (5709.0, 1351.5), (5716.5, 1360.0), (5712.0, 1372.5)):
            if free(x, y):
                rot = math.degrees(math.atan2(1361 - y, 5709 - x)) - 90
                yield "furniture/bench", x, y, ground(x, y) + .13, rot + r.uniform(-6, 6), 1.0
                placed.append((x, y))
        if free(5706.0, 1364.0):
            yield "furniture/bin_steel", 5706.0, 1364.0, ground(5706.0, 1364.0) + .06, r.uniform(0, 360), 1.0

    # ---- containers and a bench by the two long slabs (the pads are drawn in build())
    for bid in ("w166204866", "w246124417"):
        b = D.by_id.get(bid)
        if b is None:
            continue
        r = rng(bid, "c14pc")
        poly = b.poly()
        c = poly.centroid
        frames = _frames()
        d0, g, hw = min(((poly.distance(fw[0]), fw[0], fw[1]) for fw in frames), key=lambda t: t[0])
        q = nearest_points(c, g)[1]
        away = _unit((c.x - q.x, c.y - q.y))
        for t in (-.3, -.15, .15, .3, 0):
            bx0 = c.x + away[0] * 11 + (-away[1]) * t * poly.length
            by0 = c.y + away[1] * 11 + away[0] * t * poly.length
            if not free(bx0, by0):
                continue
            ang = math.atan2(away[1], away[0])
            for du, nm in ((-1.8, "furniture/container"), (1.7, "furniture/container_green")):
                x, y = bx0 + du * math.cos(ang + math.pi / 2), by0 + du * math.sin(ang + math.pi / 2)
                if free(x, y):
                    yield nm, x, y, ground(x, y) + .06, math.degrees(ang) + r.uniform(-4, 4), 1.0
                    placed.append((x, y))
            if free(bx0 + 3.0, by0):
                yield "furniture/bench", bx0 + 3.0, by0, ground(bx0 + 3.0, by0) + .06, \
                    math.degrees(ang + math.pi), 1.0
                placed.append((bx0 + 3.0, by0))
            break

    # ---- fruit trees and shrubs in the village backyards (clear of the street trees)
    n_tree = n_shrub = 0
    for b in D.in_cell("buildings", cell):
        if b.kind not in ("house", "yes") or (b.levels or 1) > 2:
            continue
        r = rng(b.id, "c14t")
        poly = b.poly()
        c = poly.centroid
        frames = _frames()
        d0, g, hw = min(((poly.distance(fw[0]), fw[0], fw[1]) for fw in frames), key=lambda t: t[0], default=(9e9, None, None))
        if g is None:
            continue
        q = nearest_points(c, g)[1]
        away = _unit((c.x - q.x, c.y - q.y))
        wv = (-away[1], away[0])
        if n_tree < 14 and r.random() < .5:
            for _k in range(4):
                x = c.x + away[0] * r.uniform(6, 12) + wv[0] * r.uniform(-5, 5)
                y = c.y + away[1] * r.uniform(6, 12) + wv[1] * r.uniform(-5, 5)
                if free(x, y) and all(math.hypot(x - px, y - py) > 4.0 for px, py in trees + placed):
                    yield "trees/fruit", x, y, ground(x, y) + .06, r.uniform(0, 360), r.uniform(.85, 1.2)
                    placed.append((x, y))
                    n_tree += 1
                    break
        if n_shrub < 8 and r.random() < .35:
            x = c.x + away[0] * r.uniform(3.5, 6) + wv[0] * r.uniform(-4, 4)
            y = c.y + away[1] * r.uniform(3.5, 6) + wv[1] * r.uniform(-4, 4)
            if free(x, y) and all(math.hypot(x - px, y - py) > 2.5 for px, py in trees + placed):
                yield "trees/shrub", x, y, ground(x, y) + .06, 0, r.uniform(.8, 1.15)
                placed.append((x, y))
                n_shrub += 1