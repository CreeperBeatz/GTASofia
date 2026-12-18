"""c38_-25: the villa streets Архитекти Васильов и Цолов / Проф. Теодор Горанов.
Place details: concrete drives and worn paths to the houses, small front beds with
flower clumps, pool decks with a bench, and the kindergarten's fenced yard with a
swing, a slide and benches."""
import math
import numpy as np
import shapely
from shapely.geometry import Polygon, LineString, Point, box as sbox
from ks import D, ground, rng, surfaces, cell_box
from ks import roads as R

DRIVE_DZ = .08
PATH_DZ = .07
FLOWERS = ["#b8697d", "#c98f4e", "#a84a5a", "#d3b49c", "#8f6ea8", "#c46a4a"]


def _surf(cell, x, y):
    sf = surfaces(cell)
    for k in ("carriageway", "parking", "pavement", "path_paved", "path_unpaved", "grass",
              "yard", "wood", "bare", "water", "building", "flowerbed", "playground"):
        g = sf.get(k)
        if g is not None and g.contains(Point(x, y)):
            return {"carriageway": .0, "parking": .0, "pavement": .13, "path_paved": .13,
                    "path_unpaved": .02, "grass": .06, "yard": .06, "wood": .06,
                    "bare": .04, "water": -.6, "building": .06, "flowerbed": .06,
                    "playground": .06}[k]
    return .06


def _nearest_road(c, dmax=45):
    best = None
    for r in R.drivable():
        if r["tunnel"] or r["bridge"]:
            continue
        L = R.line(r)
        d = L.distance(c)
        if d < dmax and (best is None or d < best[0]):
            best = (d, r, L)
    return best


def _front(b):
    """(start at road edge, end at building) toward the nearest road"""
    poly = b.poly(); c = poly.centroid
    nb = _nearest_road(c)
    if nb is None:
        return None
    d, r, L = nb
    p0 = L.interpolate(L.project(c))
    v = np.array([c.x - p0.x, c.y - p0.y]); nv = float(np.hypot(*v))
    if nv < .5:
        return None
    v /= nv
    start = np.array([p0.x, p0.y]) + v * (r["width"] / 2 - .3)
    end = poly.exterior.interpolate(poly.exterior.project(Point(start)))
    return start, np.array([end.x, end.y]), r, L


def _lane_union(cell):
    """the same lane buffers the check uses"""
    near = shapely.box(*D.cells[cell]["bounds"]).buffer(30)
    gs = [R.line(r).buffer(r["width"] / 2 - .1, cap_style=2)
          for r in R.drivable()
          if not r["tunnel"] and not r["bridge"] and R.line(r).intersects(near)]
    return shapely.union_all(gs) if gs else shapely.Point(1e9, 1e9)


def _way(m, b, width, mat, dz, color, step=4, flowers=None, r=None, avoid=None):
    fr = _front(b)
    if fr is None:
        return
    start, end, road, L = fr
    g = LineString([tuple(start), tuple(end)]).buffer(width / 2, cap_style=2)
    g = g.difference(shapely.buffer(L, road["width"] / 2)).difference(b.poly().buffer(.15)).intersection(cell_box(b["cell"]))
    if g.is_empty or g.area < .5:
        return
    m.drape(mat, g, dz, step, color)
    if flowers and r is not None:
        line = LineString([tuple(start), tuple(end)])
        roadbuf = shapely.buffer(L, road["width"] / 2 + .2)
        for k in range(flowers):
            t = .25 + .5 * r.random()
            p = line.interpolate(line.length * t)
            off = (r.random() - .5) * width * .8
            a = math.atan2(end[1] - start[1], end[0] - start[0])
            cx, cy = p.x - math.sin(a) * off, p.y + math.cos(a) * off
            if roadbuf.contains(Point(cx, cy)):
                continue
            corners = [(cx - .35, cy - .35), (cx + .35, cy + .35),
                       (cx - .35, cy + .35), (cx + .35, cy - .35)]
            if avoid is not None and any(avoid.contains(Point(*q)) for q in corners):
                continue
            z = ground(cx, cy) + dz
            for rot in (0, math.pi / 2):
                ca, sa = math.cos(rot), math.sin(rot)
                dx, dy = ca * .35, sa * .35
                m.quad("plastic", (cx - dx, cy - dy, z), (cx + dx, cy + dy, z),
                       (cx + dx, cy + dy, z + .3), (cx - dx, cy - dy, z + .3), r.choice(FLOWERS))
                m.quad("plastic", (cx - dx, cy - dy, z + .3), (cx + dx, cy + dy, z + .3),
                       (cx + dx, cy + dy, z), (cx - dx, cy - dy, z), r.choice(FLOWERS))


def _fence(m, pts, h=1.05):
    line = LineString(pts); L = line.length
    if L < 1.5:
        return
    n = max(2, round(L / 2.6))
    for i in range(n + 1):
        p = line.interpolate(L * i / n)
        m.box("metal", (p.x, p.y, ground(p.x, p.y) + h / 2), (.06, .06, h), 0, "#6f7276")
    for hz in (.92, .5):
        k = max(2, round(L / 3))
        pts2 = []
        for i in range(k + 1):
            p = line.interpolate(L * i / k)
            pts2.append((p.x, p.y, ground(p.x, p.y) + hz))
        m.tube("rail", pts2, .014, 4, "#75787b")


DRIVES = ["w171853548", "w171853527", "w395179799", "w171853560", "w171857164",
          "w171857151", "w171857196", "w171857140", "w171857204", "m2584113583",
          "w171857228", "w171857127", "w395442184", "w171857194", "w395445264", "w171857182"]
BEDS = ["w171853548", "w171857196", "w171857204", "w171857140"]


def _kg_yard_poly(cell):
    """the kindergarten's yard on its most open side, or None"""
    b = D.by_id["w171853488"]
    poly = b.poly()
    M = poly.minimum_rotated_rectangle
    c = list(M.exterior.coords)[:-1]
    if (c[1][0] - c[0][0]) * (c[2][1] - c[0][1]) - (c[1][1] - c[0][1]) * (c[2][0] - c[0][0]) < 0:
        c = c[::-1]
    near = poly.buffer(22)
    others = shapely.union_all([o.poly() for o in D.buildings if o.id != b.id and o.poly().intersects(near)])
    roads = shapely.union_all([shapely.buffer(R.line(r), r["width"] / 2 + .6)
                               for r in R.drivable() if not r["tunnel"] and not r["bridge"] and R.line(r).intersects(near)])
    blocked = shapely.union_all([others, roads])
    best = None
    for i in range(4):
        p, q = np.array(c[i]), np.array(c[(i + 1) % 4])
        d = q - p; d = d / np.hypot(*d)
        n = np.array([d[1], -d[0]])
        rect = Polygon([tuple(p), tuple(q), tuple(q + n * 10), tuple(p + n * 10)])
        yard = rect.difference(poly)
        if yard.area < 25:
            continue
        if not yard.buffer(-.4).disjoint(blocked):
            continue
        if best is None or yard.area > best.area:
            best = yard
    return best


def _kg_yard(m, cell):
    """fenced kindergarten yard; returns the yard polygon or None"""
    b = D.by_id["w171853488"]
    best = _kg_yard_poly(cell)
    if best is None:
        return None
    poly = b.poly()
    ext = list(best.exterior.coords)
    for i in range(len(ext) - 1):
        a, b2 = ext[i], ext[i + 1]
        mid = Point((a[0] + b2[0]) / 2, (a[1] + b2[1]) / 2)
        if mid.distance(poly) < .5:
            continue
        L = math.dist(a, b2)
        if L > 6:                                    # gate gap in the middle of long sides
            f0, f1 = .5 - 1.1 / L, .5 + 1.1 / L
            _fence(m, [a, (a[0] + (b2[0] - a[0]) * f0, a[1] + (b2[1] - a[1]) * f0)], h=1.15)
            _fence(m, [(a[0] + (b2[0] - a[0]) * f1, a[1] + (b2[1] - a[1]) * f1), b2], h=1.15)
        else:
            _fence(m, [a, b2], h=1.15)
    return best


def build(cell, m, lod):
    r = rng(cell, "details")
    for bid in DRIVES:
        b = D.by_id[bid]
        _way(m, b, 3.0, "concrete", DRIVE_DZ, "#a5a199" if r.random() < .5 else "#9b978f", 8 if lod else 4)
    avoid = _lane_union(cell)
    for bid in BEDS:
        _way(m, D.by_id[bid], 1.8, "soil", PATH_DZ, "#e0dcd2", 8 if lod else 4, flowers=5, r=r, avoid=avoid)
    yard = _kg_yard(m, cell)
    # pool decks
    for a in D.in_cell("areas", cell):
        if a["kind"] == "leisure=swimming_pool":
            ring = a.get("pts") or a.get("ring")
            g = Polygon(ring)
            deck = g.buffer(1.3).difference(g.buffer(.1)).intersection(cell_box(cell))
            if not deck.is_empty:
                m.drape("paving_slab", deck, .10, 8 if lod else 3)


def place(cell):
    r = rng(cell, "place")
    for a in D.in_cell("areas", cell):
        if a["kind"] == "leisure=swimming_pool":
            ring = a.get("pts") or a.get("ring")
            g = Polygon(ring)
            c = g.centroid
            p = g.exterior.interpolate(g.exterior.project(c))
            v = np.array([c.x - p.x, c.y - p.y]); nv = float(np.hypot(*v)) or 1
            x, y = c.x + v[0] / nv * 1.0, c.y + v[1] / nv * 1.0
            yield "furniture/bench", x, y, ground(x, y) + .10, math.degrees(math.atan2(v[1], v[0])) + 180, 1
    # kindergarten yard: swing, slide, bench at the yard's representative point
    yard = _kg_yard_poly(cell)
    if yard is not None:
        rp = yard.representative_point()
        base = (rp.x, rp.y)
        yield "furniture/swing", base[0], base[1], ground(*base), 20, 1
        sx, sy = base[0] + 4.5, base[1] - 2.5
        if yard.contains(Point(sx, sy)):
            yield "furniture/slide", sx, sy, ground(sx, sy), 110, 1
        bx, by = base[0] - 3, base[1] - 2
        if yard.contains(Point(bx, by)):
            yield "furniture/bench_iron", bx, by, ground(bx, by), 40, 1
        nx, ny = base[0] + 1.5, base[1] + 3
        if yard.contains(Point(nx, ny)):
            yield "furniture/bin_steel", nx, ny, ground(nx, ny), 0, 1