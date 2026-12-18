"""c25_-10: the 1970s-80s co-op block row on Георги Райчев and Никола Недев,
the school on the south edge and a few 1990s houses between.

What this file adds (nothing the map data does not already say):
  - worn soil paths from the block doors / stairwells across the yard grass to
    the pavement or the parking apron (the data has no path_unpaved here yet,
    and every block row grows these by feet);
  - clothes lines in two block courtyards (poles, wire, a few hanging cloths);
  - props: the street lamps the lit streets are missing (Георги Райчев and the
    lit service roads), container groups at block corners with stray bags, a
    recycling bell, benches facing the road, a street cabinet and a bin by the
    bakery. Heights come from ground(); nothing stands in a traffic lane.
"""
import math
import shapely
from shapely.geometry import Point, LineString
from shapely.ops import nearest_points
from ks import D, ground, rng, surfaces, cell_box
from ks import roads as R

# ---- muted, sun-faded colours for the small things
POLE = "#8f9498"
WIRE = "#5a5f62"
CLOTH = ["#b9c4ae", "#d9cbb0", "#aebfc9", "#c9a9a0", "#e4ded2", "#8fa3b8"]
SOFT = ("grass", "yard", "bare")            # ground the worn paths lie on
HARD = ("pavement", "parking", "path_paved")


# ---- helpers (standalone: this file imports nothing from other cell files)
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
    """A worn dirt ribbon from (x, y) to the nearest pavement / parking, only on grass."""
    t = _nearest(sf, x, y, kinds)
    if t is None:
        return
    poly = LineString([(x, y), t]).buffer(w, cap_style=2).intersection(soft)
    if poly.is_empty or poly.area < 1.5:
        return
    m.drape("soil", poly, dz, 2.0)


def edge_point(b, e, u, off):
    """point `off` m outside wall edge e, at fraction u along it"""
    r = b.ring
    p, q = r[e["i"]], r[(e["i"] + 1) % len(r)]
    x = p[0] + (q[0] - p[0]) * u
    y = p[1] + (q[1] - p[1]) * u
    nx, ny = e["normal"]
    return x + nx * off, y + ny * off, math.degrees(math.atan2(q[1] - p[1], q[0] - p[0]))


def block_paths(cell, m, frac=.6, kinds=HARD, w=.55):
    sf, soft = surfaces(cell), None
    soft = _soft_union(sf)
    for b in D.in_cell("buildings", cell):
        if (b.levels or 0) < 2 or b.kind not in ("apartments", "school", "residential", "yes"):
            continue
        if rng(b.id, "worn").random() > frac:
            continue
        r = rng(b.id, "worn2")
        for e in b.edges:
            if (e.get("party") or 0) > .5 or (e.get("road_dist") or 99) > 9:
                continue
            x, y, _ = edge_point(b, e, .28 + .44 * r.random(), .8)
            worn(m, sf, soft, x, y, kinds, w)


def clothesline(m, x, y, ang, ln, h, r):
    """two steel poles, one wire, a few hanging cloths; ang degrees, ln metres"""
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
        return                                                    # far: the plain cell is enough
    sf = surfaces(cell)
    soft = _soft_union(sf)
    block_paths(cell, m, frac=.65)
    # clothes lines in the courtyards of the big blocks (holes in the outline)
    n = 0
    for b in D.in_cell("buildings", cell):
        if n >= 2 or (b.levels or 0) < 4 or not b.holes:
            continue
        r = rng(b.id, "yard")
        for h in b.holes:
            poly = shapely.geometry.Polygon(h)
            if poly.area < 90:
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

    # ---- street lamps on the lit streets, every ~30 m, arm over the road
    for rd in D.in_cell("roads", cell):
        tags = rd.get("tags") or {}
        if tags.get("lit") != "yes" or rd["kind"] in ("footway", "path", "steps"):
            continue
        ln = R.line(rd)
        L = ln.length
        if L < 20:
            continue
        n = max(1, round(L / 30.0))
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
                    if R.in_lane(x, y, .3) or not free(x, y):
                        continue
                    taken.append((x, y))
                    yield "lights/lamp_steel", x, y, ground(x, y) + .13, \
                        math.degrees(math.atan2(c.y - y, c.x - x)), 1.0
                    break
                else:
                    continue
                break

    # ---- container groups at the corners of the block row, with stray bags
    groups = 0
    for b in D.in_cell("buildings", cell):
        if groups >= 3 or (b.levels or 0) < 4:
            continue
        if rng(b.id, "wd").random() > .55:
            continue
        r = rng(b.id, "wd2")
        for e in b.edges:
            if (e.get("party") or 0) > .5 or (e.get("road_dist") or 99) > 9:
                continue
            u = .1 if r.random() < .5 else .9
            x, y, ang = edge_point(b, e, u, 2.3)
            if _cls_at(sf, x, y) not in ("yard", "grass", "bare", "pavement") or R.in_lane(x, y, .4):
                continue
            ncont = 2 if r.random() < .7 else 3
            ca, sa = math.cos(math.radians(ang)), math.sin(math.radians(ang))
            ok = True
            for i in range(ncont):
                xx, yy = x + ca * 1.6 * i, y + sa * 1.6 * i
                if not free(xx, yy, 4.0) or R.in_lane(xx, yy, .4):
                    ok = False
                    break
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
            if groups == 1:
                bx, by = x - sa * 1.4, y + ca * 1.4
                if free(bx, by, 2.0) and _cls_at(sf, bx, by) in SOFT:
                    yield "furniture/bell_blue", bx, by, ground(bx, by) + .06, ang, 1.0
                    taken.append((bx, by))
            break

    # ---- benches facing the street: by the bakery, by the school gate, by a lamp
    spots = [("w220315163", .5, 2.6, "bench_iron"), ("w905918104", .5, 3.0, "bench"),
             ("w220315152", .35, 2.6, "bench_iron")]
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

    # ---- street cabinet and a bin where the shops are
    b = D.by_id.get("w220315162")
    if b is not None and b.cell == cell:
        e = b.main_edge()
        x, y, ang = edge_point(b, e, .72, 1.6)
        if _cls_at(sf, x, y) == "pavement" and not R.in_lane(x, y, .3) and free(x, y, 6.0):
            taken.append((x, y))
            yield "furniture/cabinet", x, y, ground(x, y) + .13, ang, 1.0
        x, y, ang = edge_point(b, e, .3, 1.2)
        if _cls_at(sf, x, y) == "pavement" and not R.in_lane(x, y, .3) and free(x, y, 4.0):
            taken.append((x, y))
            yield "furniture/bin_steel", x, y, ground(x, y) + .13, ang, 1.0