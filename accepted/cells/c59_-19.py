"""c59_-19 - Gorublyane centre: a villa quarter of small houses (1-2 floors, some 1940s-60s
village houses and 1970s-80s family blocks), garden sheds, two garage co-ops and a small
depot/warehouse row on Georgi Zoev street. Streets: Iskar (east), Georgi Zoev (north),
Bote Burborkov (west), Petar Diplarov (south-west).

What the generic modules leave empty, filled here (lod 0 only):
  - worn gravel footpaths from every house gate to the pavement
  - concrete drive aprons to the garage co-op doors
  - dirt tracks and a parking row in the depot yard
  - clothes lines, tyre-and-wire kitchen gardens in a few back yards
  - a sheet-metal construction fence, site container around the landuse=construction plot
  - waste containers by the street at the depot and the garage co-op (place)
  - a few workers' cars in the depot yard (place)
"""
import math
import numpy as np
import shapely
from shapely.geometry import LineString, Point, Polygon, box as SBox
from ks import D, ground, rng, surfaces, Wall, Mesh
from ks import roads as R

CELL = "c59_-19"

GARAGES = ("w175971205", "w175971282", "w1313234712", "w409625616")   # garage co-ops / depot
DEPOT = ("w175971221", "w409625616", "w1313234712", "w1489956412")


def _ccw(ring):
    a = sum(ring[i][0] * ring[(i + 1) % len(ring)][1] - ring[(i + 1) % len(ring)][0] * ring[i][1]
            for i in range(len(ring)))
    return ring if a > 0 else ring[::-1]


def _edges(b):
    """[(p, q, mid, outward normal, length)] counter-clockwise."""
    R_ = _ccw(b.ring)
    out = []
    for i in range(len(R_)):
        p, q = np.asarray(R_[i]), np.asarray(R_[(i + 1) % len(R_)])
        d = q - p
        L = float(np.hypot(*d)) or 1e-9
        out.append((p, q, (p + q) / 2, np.asarray([d[1], -d[0]]) / L, L))
    return out


def _nearest_road(x, y, kinds=("residential", "service", "unclassified", "tertiary")):
    best, bd = None, 1e9
    for r in R.drivable():
        if r["kind"] not in kinds:
            continue
        ln = R.line(r)
        d = ln.distance(Point(x, y))
        if d < bd:
            bd, best = d, (ln, r)
    return best


def _clip_seg(a, b, boxm):
    """Clip segment a..b to the inset box; returns (a2, b2) arrays or None."""
    g = LineString([tuple(a), tuple(b)]).intersection(boxm)
    if g.is_empty:
        return None
    parts = [LineString(q.coords) for q in shapely.get_parts(g) if q.geom_type == "LineString"]
    if not parts:
        return None
    g = max(parts, key=lambda q: q.length)
    c = list(g.coords)
    return np.asarray(c[0]), np.asarray(c[-1])


def _z_on(mats, pave):
    """z function: ground + 0.17 over pavement, + 0.10 over yard/grass."""
    if pave is not None:
        shapely.prepare(pave)
    def z(xs, ys):
        base = ground(xs, ys)
        if pave is not None:
            on = shapely.contains_xy(pave, xs, ys)
            return base + np.where(on, .17, .10)
        return base + .10
    return z


def build(cell, m, lod):
    if lod:
        return
    r = rng(cell, "det")
    sf = surfaces(cell)
    pave = sf.get("pavement")
    bare = sf.get("bare")
    blds = D.in_cell("buildings", cell)
    bpolys = [(Polygon(b.ring), b) for b in blds]
    zb = _z_on(None, pave)
    bx0, by0, bx1, by1 = D.cells[cell]["bounds"]

    def _free(p, poly, buf=.5):
        """A spot in open ground behind a house: in the cell, off the roadway, off the
        pavement, not inside another building."""
        x, y = float(p[0]), float(p[1])
        if not (bx0 + 1 < x < bx1 - 1 and by0 + 1 < y < by1 - 1):
            return False
        if R.in_lane(x, y, 0):
            return False
        if pave is not None and shapely.contains_xy(pave, x, y):
            return False
        return not any(pp.buffer(buf).covers(Point(x, y)) for pp, _ in bpolys if pp is not poly)

    # ---------------------------------------------------- worn footpaths house -> pavement
    for poly, b in bpolys:
        if b.get("kind") not in ("house", "yes", "residential", "apartments") or b.get("levels", 1) > 3:
            continue
        ed = _edges(b)
        # the edge that faces the nearest street = the door side
        nr = _nearest_road(*poly.centroid.coords[0])
        if nr is None:
            continue
        ln, road = nr
        be, bd = None, 1e9
        for p, q, mid, n, L in ed:
            if L < 2:
                continue
            d = ln.distance(Point(mid))
            if d < bd:
                bd, be = d, (p, q, mid, n, L)
        if be is None:
            continue
        p, q, mid, n, L = be
        start = mid + n * .8
        t = ln.project(Point(start))
        onln = np.asarray(ln.interpolate(t).coords[0])
        dvec = np.asarray(start) - onln
        dist = float(np.hypot(*dvec)) or 1e-9
        end = np.asarray(onln) + dvec / dist * (road["width"] / 2 + .55)
        bx0, by0, bx1, by1 = D.cells[cell]["bounds"]
        seg = _clip_seg(start, end, SBox(bx0 + .5, by0 + .5, bx1 - .5, by1 - .5))
        if seg is None:
            continue
        start, end = seg
        length = float(np.hypot(*(np.asarray(end) - start)))
        if length < 1.6 or length > 45:
            continue
        # keep the path out of other buildings
        midp = (np.asarray(start) + np.asarray(end)) / 2
        if any(pp.buffer(.4).covers(Point(midp)) for pp, _ in bpolys if pp is not poly):
            continue
        pts = [tuple(start), tuple(end)]
        m.ribbon("gravel", pts, 1.1, zb, color="#b9b4a6")
        m.cover(b["id"])

    # ---------------------------------------------------- drive aprons to the garage co-ops
    for bid in GARAGES:
        b = D.by_id.get(bid)
        if b is None:
            continue
        poly = Polygon(b.ring)
        nr = _nearest_road(*poly.centroid.coords[0])
        if nr is None:
            continue
        ln, road = nr
        ed = _edges(b)
        be, bd = None, 1e9
        for p, q, mid, n, L in ed:
            d = ln.distance(Point(mid))
            if d < bd:
                bd, be = d, (mid, n, L)
        mid, n, L = be
        wdt = min(3.6, L - .6)
        if wdt < 1.5:
            continue
        t = ln.project(Point(mid))
        onln = np.asarray(ln.interpolate(t).coords[0])
        dvec = np.asarray(mid) + np.asarray(n) * 1.0 - onln
        dist = float(np.hypot(*dvec)) or 1e-9
        u = dvec / dist
        v = np.asarray([-u[1], u[0]])
        reach = max(1.0, dist - road["width"] / 2 - .3)
        a = np.asarray(mid) + np.asarray(n) * .3
        c = onln + u * reach
        quad = [a - v * wdt / 2, c - v * wdt / 2, c + v * wdt / 2, a + v * wdt / 2]
        m.polygon("concrete", [tuple(p) for p in quad], z=lambda xs, ys: ground(xs, ys) + .09,
                  color="#a9a59b")
        m.cover(bid)

    # ---------------------------------------------------- depot yard: tracks + parking strip
    dep = [D.by_id[i] for i in DEPOT if i in D.by_id]
    if dep:
        xs = [p.centroid.x for p in (Polygon(b.ring) for b in dep)]
        ys = [p.centroid.y for p in (Polygon(b.ring) for b in dep)]
        y0 = min(ys)
        # track from the pavement up to the warehouse doors
        nr = _nearest_road(sum(xs) / len(xs), y0 - 8)
        if nr is not None:
            ln, road = nr
            t = ln.project(Point(sum(xs) / len(xs), y0 - 4))
            on = np.asarray(ln.interpolate(t).coords[0])
            door = np.asarray([sum(xs) / len(xs), y0 - 2])
            bx0, by0, bx1, by1 = D.cells[cell]["bounds"]
            seg = _clip_seg(on, door, SBox(bx0 + .5, by0 + .5, bx1 - .5, by1 - .5))
            if seg is not None and float(np.hypot(*(seg[1] - seg[0]))) > 1.5:
                m.ribbon("gravel", [tuple(seg[0]), tuple(seg[1])], 4.0, zb, color="#b3ada0")
        # worn parking row along the south wall of the long hall
        row_y = y0 - 3.2
        x_a, x_b = min(xs) + 2, max(xs) - 2
        m.ribbon("gravel", [(x_a, row_y), (x_b, row_y)], 3.2, zb, color="#b3ada0")

    # ---------------------------------------------------- clothes lines and kitchen gardens
    homes = [(poly, b) for poly, b in bpolys if b.get("kind") == "house" and b.get("levels", 1) <= 2]
    r.shuffle(homes)
    n_line = 0
    for poly, b in homes:
        if n_line >= 9:
            break
        ed = _edges(b)
        # back edge: the one farthest from the nearest road
        nr = _nearest_road(*poly.centroid.coords[0])
        if nr is None:
            continue
        ln = nr[0]
        be, bd = None, -1
        for p, q, mid, n, L in ed:
            if L < 4:
                continue
            d = ln.distance(Point(mid))
            if d > bd:
                bd, be = d, (mid, n, L, ln.distance(Point(mid + n * 4)))
        if be is None:
            continue
        mid, n, L, d4 = be
        if d4 > 40:
            continue
        c = mid + n * (3.5 if L > 8 else 2.5)
        along = np.asarray([n[1], -n[0]])
        half = min(3.0, L * .35)
        p1, p2 = c - along * half, c + along * half
        if not all(_free(p, poly) for p in (p1, p2)):
            continue
        z1 = ground(*c) + 1.9
        for p in (p1, p2):
            m.tube("wood", [(p[0], p[1], ground(*p) - .1), (p[0], p[1], z1)], .04, 5, "#8b765e")
        m.tube("metal_dark", [(p1[0], p1[1], z1), (p2[0], p2[1], z1)], .012, 4)
        # a couple of hung sheets
        for k in range(r.randint(1, 3)):
            t = (k + 1) / 3.2
            a = p1 + (p2 - p1) * (t - .09)
            bq = p1 + (p2 - p1) * (t + .09)
            drop = r.uniform(.9, 1.3)
            col = r.choice(["#c8d0d8", "#d8cfc0", "#b8c4cc", "#cfc4b4"])
            m.quad("fabric", (a[0], a[1], z1 - .05), (bq[0], bq[1], z1 - .05),
                   (bq[0], bq[1], z1 - drop), (a[0], a[1], z1 - drop), color=col)
            m.quad("fabric", (a[0], a[1], z1 - drop), (bq[0], bq[1], z1 - drop),
                   (bq[0], bq[1], z1 - .05), (a[0], a[1], z1 - .05), color=col)
        m.cover(b["id"])
        n_line += 1

    r.shuffle(homes)
    n_g = 0
    for poly, b in homes:
        if n_g >= 5:
            break
        ed = _edges(b)
        nr = _nearest_road(*poly.centroid.coords[0])
        if nr is None:
            continue
        ln = nr[0]
        be, bd = None, -1
        for p, q, mid, n, L in ed:
            if L < 4:
                continue
            d = ln.distance(Point(mid))
            if d > bd:
                bd, be = d, (mid, n)
        if be is None:
            continue
        mid, n = be
        c = mid + n * 5.0
        gw, gh = 4.0, 2.2
        if not _free(c, poly, .6):
            continue
        a = np.asarray([-n[1], n[0]])
        cor = [c - a * gw / 2 - n * gh / 2, c + a * gw / 2 - n * gh / 2, c + a * gw / 2 + n * gh / 2, c - a * gw / 2 + n * gh / 2]
        if not all(_free(p, poly, .6) for p in cor):
            continue
        m.polygon("soil", [tuple(p) for p in cor], z=lambda xs, ys: ground(xs, ys) + .10, color="#8a7357")
        for p in cor:
            m.tube("wood", [(p[0], p[1], ground(*p) - .1), (p[0], p[1], ground(*p) + .75)], .035, 5, "#7d6b55")
        for i in range(4):
            p, q = cor[i], cor[(i + 1) % 4]
            for h in (.35, .65):
                m.tube("metal_dark", [(p[0], p[1], ground(*p) + h), (q[0], q[1], ground(*q) + h)], .008, 4)
        m.cover(b["id"])
        n_g += 1

    # ---------------------------------------------------- construction plot: sheet fence + container
    if bare is not None and not bare.is_empty:
        x0, y0, x1, y1 = D.cells[cell]["bounds"]
        site = bare.intersection(SBox(x0, y0, x1, y1))
        if not site.is_empty:
            for g in shapely.get_parts(site):
                if g.geom_type != "Polygon" or g.area < 40:
                    continue
                ring = list(g.exterior.coords)[:-1]
                for i in range(len(ring)):
                    p, q = np.asarray(ring[i]), np.asarray(ring[(i + 1) % len(ring)])
                    # skip the edge that runs along the cell border (the plot goes on outside)
                    if abs(p[0] - x0) < .6 and abs(q[0] - x0) < .6:
                        continue
                    L = float(np.hypot(*(q - p)))
                    if L < 1:
                        continue
                    n = max(1, int(round(L / 2.5)))
                    for k in range(n):
                        a = p + (q - p) * (k / n)
                        bq = p + (q - p) * ((k + 1) / n)
                        za, zb2 = ground(*a), ground(*bq)
                        col = "#7c6952" if r.random() < .12 else "#78838b"
                        hgt = 2.0 + r.uniform(-.06, .10)
                        m.quad("metal", (a[0], a[1], za - .1), (bq[0], bq[1], zb2 - .1),
                               (bq[0], bq[1], zb2 + hgt), (a[0], a[1], za + hgt), color=col)
                        m.quad("metal", (bq[0], bq[1], zb2 - .1), (a[0], a[1], za - .1),
                               (a[0], a[1], za + hgt), (bq[0], bq[1], zb2 + hgt), color=col)
                    m.tube("metal_dark", [(p[0], p[1], ground(*p) - .1), (p[0], p[1], ground(*p) + 2.15)], .05, 5, "#565c60")
                # site container inside the plot
                c = g.representative_point()
                if g.area > 300:
                    cx, cy = c.x, c.y
                    if not R.in_lane(cx, cy, 0):
                        m.box("metal", (cx, cy, ground(cx, cy) + 1.35), (6.0, 2.4, 2.5), rot=8, color="#6e7d84")
                        m.box("metal_dark", (cx + 3.05, cy, ground(cx, cy) + 1.2), (.15, 1.0, 2.1), rot=8, color="#4e565b")
                m.cover("bare")

    # ---------------------------------------------------- footpath into the scrub (south-east)
    pu = sf.get("path_unpaved")
    if pu is not None and not pu.is_empty:
        c = pu.centroid
        nr = _nearest_road(c.x, c.y)
        if nr is not None:
            ln, road = nr
            t = ln.project(Point(c))
            on = np.asarray(ln.interpolate(t).coords[0])
            dvec = np.asarray([c.x, c.y]) - on
            d = float(np.hypot(*dvec)) or 1
            a = on + dvec / d * (road["width"] / 2 + .4)
            b2 = np.asarray([c.x, c.y]) + dvec / d * 12
            bx0, by0, bx1, by1 = D.cells[cell]["bounds"]
            seg = _clip_seg(a, b2, SBox(bx0 + .5, by0 + .5, bx1 - .5, by1 - .5))
            if seg is not None:
                m.ribbon("soil", [tuple(seg[0]), tuple(seg[1])], .9, zb, color="#9a8f7d")


def place(cell):
    r = rng(cell, "place")
    # workers' cars in the depot yard, along the south wall of the long hall
    hall = D.by_id.get("w175971221")
    if hall is not None:
        poly = Polygon(hall.ring)
        bx0, by0, bx1, by1 = poly.bounds
        y = by0 - 3.4
        for x in np.arange(bx0 + 4, bx1 - 3, 5.5):
            if r.random() < .45:
                continue
            cx, cy = float(x) + r.uniform(-.4, .4), y + r.uniform(-.3, .3)
            if R.in_lane(cx, cy, 0):
                cx, cy = R.push_out(cx, cy, .8) or (cx, cy)
                if R.in_lane(cx, cy, 0):
                    continue
            yield "vehicles/" + r.choice(["hatch5", "saloon", "wagon", "tucson", "logan", "minivan", "vaz"]), \
                cx, cy, ground(cx, cy) + .06, r.uniform(88, 92), 1.0
    # waste containers: two groups by the pavement
    for gx, gy in ((10094.5, -5264.5), (10077.5, -5225.5)):
        for k in range(2):
            x, y = gx + k * 2.6, gy
            if R.in_lane(x, y, 0):
                x, y = R.push_out(x, y, 1.0) or (x, y)
            yield "furniture/" + ("container" if r.random() < .6 else "container_green"), \
                x, y, ground(x, y) + .06, r.uniform(0, 6), 1.0