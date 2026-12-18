"""c26_-10: the south end of Георги Райчев, Иван Радоев and Емануил Попдимитров -
1970s blocks and one panel tower mixed with 1990s-2000s houses on deep plots.

What this file adds:
  - worn soil paths from the block doors and the house gates across the grass to
    the pavement;
  - low wire garden fences in front of the house plots, gap at the walk;
  - a clothes line in one block courtyard;
  - props: lamps filling the gaps of the lit streets, a bench and a bin by the
    Попдимитров bus stop (the data maps the stop without a shelter), container
    groups at three block corners with stray bags and a recycling bell.
"""
import math
import shapely
from shapely.geometry import Point, LineString
from shapely.ops import nearest_points
from ks import D, ground, rng, surfaces, cell_box
from ks import roads as R

POLE = "#8f9498"
WIRE = "#5a5f62"
CLOTH = ["#b9c4ae", "#d9cbb0", "#aebfc9", "#c9a9a0", "#e4ded2", "#8fa3b8"]
FENCE_H = 1.05
SOFT = ("grass", "yard", "bare")
HARD = ("pavement", "parking", "path_paved")


def _parts(g):
    return list(getattr(g, "geoms", [g])) if g is not None else []


def _soft_union(sf):
    u = None
    for k in SOFT:
        for p in _parts(sf.get(k)):
            if p.geom_type == "Polygon":
                u = p if u is None else u.union(p)
    return u


def _cls_at(sf, x, y):
    for k, g in sf.items():
        for p in _parts(g):
            if p.geom_type == "Polygon" and p.contains(Point(x, y)):
                return k
    return None


def _nearest(sf, x, y, kinds, maxd=26.0):
    best, bp = 1e18, None
    pt = Point(x, y)
    for k in kinds:
        for p in _parts(sf.get(k)):
            if p.geom_type != "Polygon":
                continue
            q = nearest_points(pt, p)[1]
            d = (q.x - x) ** 2 + (q.y - y) ** 2
            if d < best:
                best, bp = d, q
    return (bp.x, bp.y) if bp is not None and best <= maxd * maxd else None


def worn(m, sf, soft, x, y, kinds=HARD, w=.55, dz=.085):
    t = _nearest(sf, x, y, kinds)
    if t is None:
        return
    poly = LineString([(x, y), t]).buffer(w, cap_style=2).intersection(soft)
    if poly.is_empty or poly.area < 1.5:
        return
    m.drape("soil", poly, dz, 2.0)


def edge_point(b, e, u, off):
    r = b.ring
    p, q = r[e["i"]], r[(e["i"] + 1) % len(r)]
    x = p[0] + (q[0] - p[0]) * u
    y = p[1] + (q[1] - p[1]) * u
    nx, ny = e["normal"]
    return x + nx * off, y + ny * off, math.degrees(math.atan2(q[1] - p[1], q[0] - p[0]))


def fence_segment(m, p, q, zg):
    L = math.dist(p, q)
    n = max(2, round(L / 2.5))
    pts = [(p[0] + (q[0] - p[0]) * i / n, p[1] + (q[1] - p[1]) * i / n) for i in range(n + 1)]
    for t in pts:
        z = ground(*t)
        m.tube("metal_dark", [(t[0], t[1], z - .12), (t[0], t[1], z + FENCE_H)], .022, 5, POLE)
    for zv in (.32, .62, .92):
        m.tube("metal_dark", [(pts[0][0], pts[0][1], zg + zv), (pts[-1][0], pts[-1][1], zg + zv)], .009, 4, WIRE)


def garden_fences(cell, m, frac=.55):
    sf = surfaces(cell)
    for b in D.in_cell("buildings", cell):
        if b.kind not in ("detached", "semidetached_house", "yes") or (b.levels or 0) > 3:
            continue
        if rng(b.id, "fence").random() > frac:
            continue
        for e in b.edges:
            if (e.get("party") or 0) > .5 or (e.get("road_dist") or 99) > 8:
                continue
            r = rng(b.id, "fence2", e["i"])
            x0, y0, ang = edge_point(b, e, .04, 2.0 + r.uniform(0, .8))
            x1, y1, _ = edge_point(b, e, .96, 2.0 + r.uniform(0, .8))
            if math.dist((x0, y0), (x1, y1)) < 4:
                continue
            for (ua, ub) in ((0.0, .42), (.58, 1.0)):
                pa = (x0 + (x1 - x0) * ua, y0 + (y1 - y0) * ua)
                pb = (x0 + (x1 - x0) * ub, y0 + (y1 - y0) * ub)
                if math.dist(pa, pb) < 1.5:
                    continue
                if _cls_at(sf, *pa) in ("carriageway", "building", None) or _cls_at(sf, *pb) in ("carriageway", "building", None):
                    continue
                fence_segment(m, pa, pb, ground(*pa))


def clothesline(m, x, y, ang, ln, h, r):
    ca, sa = math.cos(math.radians(ang)), math.sin(math.radians(ang))
    z = ground(x, y)
    p0 = (x - ca * ln / 2, y - sa * ln / 2)
    p1 = (x + ca * ln / 2, y + sa * ln / 2)
    for p in (p0, p1):
        m.tube("metal", [(p[0], p[1], z - .15), (p[0], p[1], z + h)], .035, 5, POLE)
    m.tube("metal_dark", [(p0[0], p0[1], z + h - .04), (p1[0], p1[1], z + h - .04)], .01, 4, WIRE)
    nx, ny = -sa, ca
    for _ in range(r.randrange(3, 6)):
        u, wd, ht = r.uniform(.1, .9), r.uniform(.5, .95), r.uniform(.55, .95)
        cx, cy = p0[0] + (p1[0] - p0[0]) * u, p0[1] + (p1[1] - p0[1]) * u
        col = CLOTH[r.randrange(len(CLOTH))]
        m.quad("fabric", (cx - nx * wd / 2, cy - ny * wd / 2, z + h - .06),
               (cx + nx * wd / 2, cy + ny * wd / 2, z + h - .06),
               (cx + nx * wd / 2, cy + ny * wd / 2, z + h - .06 - ht),
               (cx - nx * wd / 2, cy - ny * wd / 2, z + h - .06 - ht), color=col)


# ===============================================================================
def build(cell, m, lod):
    if lod:
        return
    sf = surfaces(cell)
    soft = _soft_union(sf)
    for b in D.in_cell("buildings", cell):
        lvl = b.levels or 0
        if b.kind not in ("apartments", "residential", "yes", "detached", "semidetached_house"):
            continue
        r = rng(b.id, "worn")
        if r.random() > (.6 if lvl >= 2 else .35):
            continue
        for e in b.edges:
            if (e.get("party") or 0) > .5 or (e.get("road_dist") or 99) > 9:
                continue
            x, y, _ = edge_point(b, e, .28 + .44 * r.random(), .8)
            worn(m, sf, soft, x, y, HARD, .55 if lvl >= 2 else .4)
    garden_fences(cell, m, frac=.55)
    n = 0
    for b in D.in_cell("buildings", cell):
        if n >= 1 or (b.levels or 0) < 4 or not b.holes:
            continue
        for h in b.holes:
            poly = shapely.geometry.Polygon(h)
            if poly.area < 120:
                continue
            c = poly.representative_point()
            if not soft.contains(c):
                continue
            r2 = rng(b.id, "line", n)
            clothesline(m, c.x, c.y, r2.uniform(0, 180), min(9.0, math.sqrt(poly.area) * .6), 2.4, r2)
            n += 1
            break


# ===============================================================================
def place(cell):
    sf = surfaces(cell)
    box = cell_box(cell)
    taken = [(p["x"], p["y"]) for p in D.points.get("light_pole", ()) + D.points.get("tree", ())
             if p.get("cell") == cell]

    def free(x, y, d2=9.0):
        return not any((x - tx) ** 2 + (y - ty) ** 2 < d2 for tx, ty in taken)

    # ---- bus stop on Емануил Попдимитров: mapped without a shelter, so a sign
    #      pole (from the furniture module) plus our bench and bin beside it
    for p in D.points.get("bus_stop", ()):
        if p.get("cell") != cell:
            continue
        x0, y0 = p["x"], p["y"]
        best = None
        for rd in D.in_cell("roads", cell):
            ln = R.line(rd)
            q = nearest_points(Point(x0, y0), ln)[1]
            d = (q.x - x0) ** 2 + (q.y - y0) ** 2
            if best is None or d < best[0]:
                best = (d, ln, q)
        _, ln, q = best
        s = ln.project(Point(x0, y0))
        a, b = ln.interpolate(max(0, s - .6)), ln.interpolate(min(ln.length, s + .6))
        dx, dy = b.x - a.x, b.y - a.y
        nl = math.hypot(dx, dy) or 1
        nx, ny = -dy / nl, dx / nl
        for sgn in (1, -1):
            for off in (4.2, 5.2, 3.6):
                x, y = q.x + nx * sgn * off, q.y + ny * sgn * off
                if _cls_at(sf, x, y) != "pavement" or R.in_lane(x, y, .3):
                    continue
                rot = math.degrees(math.atan2(q.y - y, q.x - x))
                bx, by = x + dx / nl * 2.2, y + dy / nl * 2.2
                if _cls_at(sf, bx, by) == "pavement" and not R.in_lane(bx, by, .3) and free(bx, by, 4.0):
                    taken.append((bx, by))
                    yield "bench_iron", bx, by, ground(bx, by) + .13, rot, 1.0
                gx, gy = x - dx / nl * 1.6, y - dy / nl * 1.6
                if _cls_at(sf, gx, gy) == "pavement" and not R.in_lane(gx, gy, .3) and free(gx, gy, 4.0):
                    taken.append((gx, gy))
                    yield "furniture/bin_steel", gx, gy, ground(gx, gy) + .13, rot, 1.0
                break
            else:
                continue
            break

    # ---- street lamps on the lit streets, every ~34 m, arm over the road
    for rd in D.in_cell("roads", cell):
        tags = rd.get("tags") or {}
        if tags.get("lit") != "yes" or rd["kind"] in ("footway", "path", "steps"):
            continue
        ln = R.line(rd)
        L = ln.length
        if L < 20:
            continue
        n = max(1, round(L / 34.0))
        for i in range(n):
            s = (i + .5) / n * L
            c = ln.interpolate(s)
            a, b = ln.interpolate(max(0, s - .6)), ln.interpolate(min(L, s + .6))
            dx, dy = b.x - a.x, b.y - a.y
            nl = math.hypot(dx, dy) or 1
            nx, ny = -dy / nl, dx / nl
            for sgn in (1, -1):
                for off in (4.2, 5.2, 3.6, 6.2):
                    x, y = c.x + nx * sgn * off, c.y + ny * sgn * off
                    if not box.buffer(2).contains(Point(x, y)) or _cls_at(sf, x, y) != "pavement":
                        continue
                    if R.in_lane(x, y, .3) or not free(x, y, 100.0):
                        continue
                    taken.append((x, y))
                    yield "lights/lamp_steel", x, y, ground(x, y) + .13, \
                        math.degrees(math.atan2(c.y - y, c.x - x)), 1.0
                    break
                else:
                    continue
                break

    # ---- container groups at three block corners, with stray bags and a bell
    groups = 0
    for b in D.in_cell("buildings", cell):
        if groups >= 3 or (b.levels or 0) < 4:
            continue
        if rng(b.id, "wd").random() > .6:
            continue
        r = rng(b.id, "wd2")
        for e in b.edges:
            if (e.get("party") or 0) > .5:
                continue
            x, y, ang = edge_point(b, e, .12 if r.random() < .5 else .88, 2.4)
            if _cls_at(sf, x, y) not in ("yard", "grass", "bare", "pavement") or R.in_lane(x, y, .4):
                continue
            ncont = 2 if r.random() < .7 else 3
            ca, sa = math.cos(math.radians(ang)), math.sin(math.radians(ang))
            ok = all(free(x + ca * 1.6 * i, y + sa * 1.6 * i, 4.0) and not R.in_lane(x + ca * 1.6 * i, y + sa * 1.6 * i, .4)
                     for i in range(ncont))
            if not ok:
                continue
            groups += 1
            zc = ground(x, y) + (.13 if _cls_at(sf, x, y) == "pavement" else .06)
            for i in range(ncont):
                xx, yy = x + ca * 1.6 * i, y + sa * 1.6 * i
                nm = "container_green" if r.random() < .25 else "container"
                if R.prop_blocks_lane("furniture/" + nm, xx, yy, ang, 1.0):
                    continue
                yield "furniture/" + nm, xx, yy, zc, ang + r.uniform(-4, 4), 1.0
                taken.append((xx, yy))
            for _ in range(r.choice((0, 1, 2))):
                u2, v2 = r.uniform(-1, 1.5 * ncont), r.choice((-1, 1)) * r.uniform(.7, 1.0)
                xx, yy = x + ca * u2 - sa * v2, y + sa * u2 + ca * v2
                if free(xx, yy, 2.0) and _cls_at(sf, xx, yy) in SOFT:
                    yield "furniture/trashbag", xx, yy, ground(xx, yy) + .06, r.uniform(0, 360), r.uniform(.8, 1.15)
            if groups == 2:
                bx, by = x - sa * 1.5, y + ca * 1.5
                if free(bx, by, 2.0) and _cls_at(sf, bx, by) in SOFT:
                    yield "furniture/bell_yellow", bx, by, ground(bx, by) + .06, ang, 1.0
                    taken.append((bx, by))
            break

    # ---- two more benches: on the Райчев pavement and by the panel block
    spots = [("w220314162", .4, 2.8, "bench_iron"), ("w330302520", .6, 2.8, "bench")]
    for bid, u, off, nm in spots:
        b = D.by_id.get(bid)
        if b is None or b.cell != cell:
            continue
        e = b.main_edge()
        x, y, ang = edge_point(b, e, u, off)
        if _cls_at(sf, x, y) not in ("pavement", "yard", "grass", "parking"):
            continue
        if R.in_lane(x, y, .3) or not free(x, y, 6.0):
            continue
        taken.append((x, y))
        yield "furniture/" + nm, x, y, ground(x, y) + (.13 if _cls_at(sf, x, y) == "pavement" else .06), \
            math.degrees(math.atan2(e["normal"][1], e["normal"][0])), .95 + .1 * rng(x, y, "bs").random()