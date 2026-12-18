"""Cell c-13_04 (Горна баня – югоизток, villa quarter): the mapped streets are a
gravel ribbon (Пладнище), two winding lanes (Войнишка песен, Крива падина) and a
corner of Нестинарка.  Between them the generic ground leaves nothing but mown
grass, so this file lays what people actually made there: worn dirt-and-slab
walks from every gate to every front door, gravel aprons in front of the garage
rows, clothes lines and two small fenced vegetable plots in the side courts.
Nothing stands in a traffic lane or inside a building."""
import math
import shapely
from shapely.geometry import LineString, Point, Polygon
from ks import D, cell_box, ground, rng, surfaces
from ks import roads as R

WALK_Z = 0.10         # worn path above the 0.06 grass, under the 0.13 pavement
GARDEN_Z = 0.07       # soil of a plot, a hair above grass

WALK_W = 1.3          # gate-to-door walk
APRON_W = 3.4         # garage apron

BOX = cell_box("c-13_04")          # nothing may be drawn outside this

GRAY = ("#b8ad97", "#c2b8a2", "#aca289", "#c9bfa9")     # worn dirt pours on the walk
DIRT = "#b3a88f"

FABRIC = ("#c9c2b4", "#aeb6bd", "#c4b8a8", "#9aa7a0", "#b9a8a0", "#d3cec2")


def _roads():
    """Drivable road lines near this cell, as (LineString, width, name)."""
    from ks.data import cell_box
    box = cell_box("c-13_04").buffer(40)
    out = []
    for r in R.drivable():
        ln = LineString([p[:2] for p in r["pts"]])
        if box.intersects(ln):
            out.append((ln, r.get("width") or 6.0))
    return out


def _walks(r):
    """(polyline, width) worn walks: road shoulder -> front door of every house
    whose main edge is close to a street.  Skipped when a building is in the way."""
    roads = _roads()
    bld = [Polygon(b["ring"]) for b in D.in_cell("buildings", "c-13_04")]
    out = []
    for b in D.in_cell("buildings", "c-13_04"):
        garage = b["kind"] in ("garage", "garages")
        if b["kind"] == "shed":
            continue
        e = b.main_edge() or {}
        lim = 30 if garage else 22
        if e.get("road_dist", 99) > lim:
            continue
        i = e["i"]; ring = b["ring"]
        p, q = ring[i], ring[(i + 1) % len(ring)]
        mid = ((p[0] + q[0]) / 2, (p[1] + q[1]) / 2)
        n = e["normal"]
        front = (mid[0] + n[0] * .8, mid[1] + n[1] * .8)
        # nearest road
        best = min(roads, key=lambda rl: rl[0].distance(Point(front)))
        ln, w = best
        c = ln.interpolate(ln.project(Point(front)))
        # NB: shapely 2.x Point-Point is NOT vector subtraction -- do the math by hand
        L = Point(front).distance(c)
        if L < 5 or L > 45:
            continue                                      # stubs under 5 m are not walks
        ux, uy = (front[0] - c.x) / L, (front[1] - c.y) / L
        s0 = (c.x + ux * (w / 2 + .7), c.y + uy * (w / 2 + .7))
        end = front
        midp = ((s0[0] + end[0]) / 2, (s0[1] + end[1]) / 2)
        if R.in_lane(*s0) or R.in_lane(*midp):
            continue
        if not (BOX.contains(Point(*s0)) and BOX.contains(Point(*end))):
            continue                                      # walks stay inside the cell
        j = min(1.0, L * .08)                             # gentle bend, scaled to length
        pts = [s0, (midp[0] + r.uniform(-j, j), midp[1] + r.uniform(-j, j)), end]
        g = LineString(pts).buffer(WALK_W / 2, cap_style=2, join_style=1)
        for poly in bld:                                   # never through a house
            if g.intersection(poly).area > .8:
                break
        else:
            wide = garage or (b["kind"] in ("yes",) and b["area"] > 200)
            out.append((pts, APRON_W if wide else WALK_W))
    return out


def _ribbon(m, pts, w, r, patches=True):
    line = LineString(pts)
    g = line.buffer(w / 2, cap_style=2, join_style=1).intersection(BOX)
    if g.is_empty:
        return
    m.drape("gravel", g, WALK_Z, 4 if patches else 16, DIRT)
    if not patches:
        return
    for _ in range(max(2, int(line.length / 9))):
        p = line.interpolate(r.random() * line.length)
        s = r.uniform(1.0, 2.4); a = r.uniform(0, math.pi)
        ca, sa = math.cos(a), math.sin(a)
        q = [(p.x + s * (dx * ca - dy * sa), p.y + s * (dx * sa + dy * ca))
             for dx, dy in ((-0.5, -0.4), (0.5, -0.5), (0.5, 0.45), (-0.45, 0.5))]
        poly = shapely.Polygon(q).intersection(g)
        if poly.is_empty or poly.area < .3:
            continue
        m.drape("gravel", poly, WALK_Z + .02, 2, r.choice(GRAY))


def _clothesline(m, p0, p1, r, bld=()):
    (x0, y0), (x1, y1) = p0, p1
    L = math.hypot(x1 - x0, y1 - y0)
    if L < 1.5:
        return
    for (x, y) in ((x0, y0), (x1, y1)):
        if R.in_lane(x, y) or not BOX.contains(Point(x, y)) or any(bp.contains(Point(x, y)) for bp in bld):
            return                                        # never in the lane, house or outside
    nx, ny = -(y1 - y0) / L, (x1 - x0) / L
    g0, g1 = ground(x0, y0), ground(x1, y1)
    for (x, y, gz) in ((x0, y0, g0), (x1, y1, g1)):
        m.tube("wood", [(x, y, gz - .05), (x, y, gz + 1.9)], .05, 6, "#8d7d64")
    pts, n = [], 6
    for i in range(n + 1):
        t = i / n
        x, y = x0 + (x1 - x0) * t, y0 + (y1 - y0) * t
        pts.append((x, y, g0 + (g1 - g0) * t + 1.86 - .24 * math.sin(math.pi * t)))
    m.tube("metal_dark", pts, .012, 4, "#71695f")
    for t in sorted(r.uniform(.28, .72) for _ in range(2)):
        i = min(n - 1, max(0, int(t * n))); f = t * n - i
        a, b2 = pts[i], pts[i + 1]
        top0 = tuple(a[k] + (b2[k] - a[k]) * f for k in range(3))
        top1 = tuple(top0[k] + (b2[k] - a[k]) * .55 for k in range(3))
        drop, sway = r.uniform(.9, 1.15), r.uniform(-.15, .15)
        bot0 = (top0[0] + nx * sway, top0[1] + ny * sway, top0[2] - drop)
        bot1 = (top1[0] + nx * sway, top1[1] + ny * sway, top1[2] - drop + r.uniform(-.06, .06))
        col = r.choice(FABRIC)
        for off in (.015, -.015):
            ox, oy = nx * off, ny * off
            m.quad("fabric", (top0[0] + ox, top0[1] + oy, top0[2]), (top1[0] + ox, top1[1] + oy, top1[2]),
                   (bot1[0] + ox, bot1[1] + oy, bot1[2]), (bot0[0] + ox, bot0[1] + oy, bot0[2]), col)


def _garden(m, yard, r, bld):
    """Small fenced vegetable plot inside a mapped yard: soil, three ridges,
    low post-and-wire fence.  The plot is placed at the roomiest spot of the
    yard part (grid search for the biggest clearance), sized to fit that spot,
    kept clear of every building and of the traffic lanes."""
    P = yard if yard.geom_type == "Polygon" else max(yard.geoms, key=lambda g: g.area)
    rr = P.minimum_rotated_rectangle
    a = math.atan2(rr.exterior.coords[1][1] - rr.exterior.coords[0][1], rr.exterior.coords[1][0] - rr.exterior.coords[0][0])
    ca, sa = math.cos(a), math.sin(a)
    x0, y0, x1, y1 = P.bounds
    best = None                                          # (clearance, cx, cy)
    yy = y0 + .5
    while yy <= y1:
        xx = x0 + .5
        while xx <= x1:
            pt = Point(xx, yy)
            if P.contains(pt):
                cl = min(P.boundary.distance(pt), min((bp.exterior.distance(pt) for bp in bld), default=9))
                if best is None or cl > best[0]:
                    best = (cl, xx, yy)
            xx += 1.2
        yy += 1.2
    if best is None or best[0] < 2.2:
        return False                                    # no room for a plot here
    cl, cx, cy = best
    w = min(9.0, 2 * cl - .4); h = min(6.0, 2 * cl - .4)
    if w < 4 or h < 3:
        return False
    q = [(cx + u * ca - v * sa, cy + u * sa + v * ca) for u, v in ((-w / 2, -h / 2), (w / 2, -h / 2), (w / 2, h / 2), (-w / 2, h / 2))]
    poly = Polygon(q)
    if not P.covers(poly):
        poly = poly.buffer(-.4)
        if poly.is_empty or not P.covers(poly):
            return False
    if any(poly.intersects(bp) for bp in bld):
        return False                                    # the plot stands on open ground only
    ring = list(poly.exterior.coords)[:-1]
    per = LineString(ring + [ring[0]])
    step = 2.3
    posts = []
    d = 0.0
    while d < per.length:
        p = per.interpolate(d)
        posts.append((p.x, p.y))
        d += step
    if any(R.in_lane(x, y) for (x, y) in posts):
        return False
    m.drape("soil", poly, GARDEN_Z, 3, "#8a7458")
    x0, y0, x1, y1 = poly.bounds
    long_x = (x1 - x0) >= (y1 - y0)
    n = 3
    for k in range(n):
        if long_x:
            yy = y0 + (y1 - y0) * (k + 1) / (n + 1)
            m.drape("soil", shapely.box(x0 + .6, yy - .28, x1 - .6, yy + .28), GARDEN_Z + .12, 2, "#7d6748")
        else:
            xx = x0 + (x1 - x0) * (k + 1) / (n + 1)
            m.drape("soil", shapely.box(xx - .28, y0 + .6, xx + .28, y1 - .6), GARDEN_Z + .12, 2, "#7d6748")
    for (x, y) in posts:                                   # posts + two wire rails
        gz = ground(x, y)
        m.box("wood", (x, y, gz + .48), (.07, .07, 1.0), 0, "#7d6a52")
    for h in (.55, .92):
        rail = [(x, y, ground(x, y) + h) for (x, y) in posts] + [(posts[0][0], posts[0][1], ground(*posts[0]) + h)]
        m.tube("metal_dark", rail, .012, 4, "#6e675e")
    return True


def build(cell, m, lod):
    if cell != "c-13_04":
        return
    r = rng(cell, "walks")
    fine = lod == 0
    for pts, w in _walks(r):
        _ribbon(m, pts, w, r, fine)
    if not fine:
        return
    bld = [Polygon(b["ring"]) for b in D.in_cell("buildings", cell)]
    # two vegetable plots and clothes lines in the side courts (from the mapped yards)
    yard = surfaces(cell).get("yard")
    parts = []
    if yard is not None and not yard.is_empty:
        geoms = yard.geoms if yard.geom_type.startswith("Multi") else [yard]
        parts = sorted((g for g in geoms if g.area > 60), key=lambda g: -g.area)
    gardens = 0
    for ypoly in parts[:6]:
        if gardens >= 2:
            break
        if _garden(m, ypoly, r, bld):
            gardens += 1
    lines = [((-4262, -778), (-4258, -774)),        # by the Пладнище / Войнишка песен corner
             ((-4289, -704), (-4284, -700)),        # Войнишка песен bend
             ((-4349, -745), (-4344, -741))]        # Крива падина, back of the row
    for p0, p1 in lines:
        _clothesline(m, p0, p1, r, bld)


def place(cell):
    """No prop-module objects here; the cell geometry is all in build()."""
    return ()