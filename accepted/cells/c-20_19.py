"""Cell c-20_19, Suhodol Centre: the old villa quarter.
What the generic modules leave empty here: the gardens. Every house keeps its plot behind
a low fence that follows the street line (faded sheet-metal panels, wire on concrete
posts, or a knee wall with rail), a concrete drive from the kerb to the house or its
garage, a worn path to the door, and in the yard a clothes line and a raised bed.
Standalone file: only ks + stdlib. Drive/path lie 0.10 above terrain (over grass .06
and yard .08, under the pavement top .13)."""
import math
import numpy as np
import shapely
from shapely.geometry import LineString, Point, Polygon, box as SBox
from shapely.ops import nearest_points, unary_union
from ks import D, ground, rng, surfaces
from ks import roads as R

CELL = "c-20_19"
PAV_Z = 0.10          # drive / worn path above terrain
SPAN = 2.4            # fence panel width
SHEET = ["#8a5f43", "#7c6a54", "#6f7a70", "#94897b", "#7f5638", "#6e7d84", "#8d8578"]
WIRE = "#6d7073"
POST = "#9d9a92"
GATEC = "#a8a49a"
CLOTH = ["#7a8894", "#a05244", "#8a8f7a", "#5e6970"]
CARS = ["vehicles/punto", "vehicles/compact", "vehicles/hatch", "vehicles/wagon", "vehicles/logan", "vehicles/saloon"]


def _res(b):
    return b["kind"] == "house" or (b["kind"] == "yes" and b["area"] >= 45)


def _near_roads(cb):
    return [r for r in R.drivable() if R.line(r).intersects(cb.buffer(30))]


def _front(b, roads_near):
    """(road line, foot of the house on it, unit dir road->house, road-to-house distance, width)."""
    hp = Polygon(b["ring"])
    c = hp.centroid
    best = None
    for rd in roads_near:
        L = R.line(rd)
        dd = L.distance(hp)
        if best is None or dd < best[2]:
            d = L.project(c)
            best = (L, L.interpolate(d), dd, rd)
    L, f, dd, rd = best
    v = np.array([c.x - f.x, c.y - f.y])
    v /= np.linalg.norm(v)
    return L, (f.x, f.y), v, dd, rd["width"]


def _panel(m, p, q, r, st):
    """One fence span: sheet metal, wire on posts, or knee wall with rail."""
    g0, g1 = float(ground(p.x, p.y)), float(ground(q.x, q.y))
    L = math.dist((p.x, p.y), (q.x, q.y))
    ang = math.degrees(math.atan2(q.y - p.y, q.x - p.x))
    kind = r.random()
    if kind < .45:                                          # faded sheet-metal panels
        col = r.choice(SHEET)
        if st["last"] == col:                               # no two neighbours the same rust
            col = SHEET[(SHEET.index(col) + 3) % len(SHEET)]
        st["last"] = col
        h = 1.6 + r.uniform(-.06, .05)                      # uneven tops, sheets never bought new
        ux, uy = (q.x - p.x) / L, (q.y - p.y) / L
        nx, ny = -uy, ux
        n = max(4, int(L / .3))
        a, b = (p.x, p.y, g0), (q.x, q.y, g1)
        for i in range(n):                                  # corrugated face: light catches the ribs
            u0, u1 = i * L / n, (i + 1) * L / n
            o0 = .03 if i % 2 else -.03
            o1 = .03 if (i + 1) % 2 else -.03
            x0, y0 = p.x + ux * u0 + nx * o0, p.y + uy * u0 + ny * o0
            x1, y1 = p.x + ux * u1 + nx * o1, p.y + uy * u1 + ny * o1
            m.quad("metal", (x0, y0, g0 + (g1 - g0) * u0 / L), (x1, y1, g0 + (g1 - g0) * u1 / L),
                   (x1, y1, g0 + (g1 - g0) * u1 / L + h), (x0, y0, g0 + (g1 - g0) * u0 / L + h), color=col)
        m.quad("metal", a, b, (q.x, q.y, g1 + h), (p.x, p.y, g0 + h), color=col)   # plain back
        _post(m, p, g0, .06, 1.7)
    elif kind < .8:                                         # wire on concrete posts
        for zz in (.4, .95, 1.4):
            m.quad("metal_dark", (p.x, p.y, g0 + zz), (q.x, q.y, g1 + zz),
                   (q.x, q.y, g1 + zz + .04), (p.x, p.y, g0 + zz + .04), color=WIRE)
            m.quad("metal_dark", (p.x, p.y, g0 + zz), (p.x, p.y, g0 + zz + .04),
                   (q.x, q.y, g1 + zz + .04), (q.x, q.y, g1 + zz), color=WIRE)
        _post(m, p, g0, .07, 1.55)
    else:                                                   # knee wall + rail
        m.box("plaster", ((p.x + q.x) / 2, (p.y + q.y) / 2, (g0 + g1) / 2 + .25),
              (L, .18, .5), ang, "#b7b3ab")
        m.tube("rail", [[p.x, p.y, g0 + 1.0], [q.x, q.y, g1 + 1.0]], .025, 4)
        _post(m, p, g0, .06, 1.05)


def _post(m, p, g, w, h):
    m.box("concrete", (p.x, p.y, g + h / 2 - .05), (w, w, h), 0, POST)


def _fence(m, L, f, v, d, a0, a1, skip, r, allb, cb2):
    """Fence panels along the offset of L at distance d, between stations a0..a1 along L.
    Spans crossing `skip` (the drive) stay open; gate posts go at the gap ends.
    Spans inside a neighbour's wall or outside the cell are skipped."""
    runs = []
    for off in (shapely.offset_curve(L, d, join_style=2), shapely.offset_curve(L, -d, join_style=2)):
        for g in shapely.get_parts(off):
            if g.geom_type != "LineString":
                continue
            run = []
            for t in np.linspace(0, 1, 90):
                p = g.interpolate(t * g.length)
                if (p.x - f[0]) * v[0] + (p.y - f[1]) * v[1] > .3 and a0 - 1.0 <= L.project(p) <= a1 + 1.0:
                    run.append(p)
                elif len(run) > 1:
                    runs.append(LineString(run))
                    run = []
            if len(run) > 1:
                runs.append(LineString(run))
    if not runs:
        return
    st = {"last": None}
    line = max(runs, key=lambda s: s.length)
    n = max(1, round(line.length / SPAN))
    gaps = []
    for i in range(n):
        q0 = line.interpolate(i * line.length / n)
        q1 = line.interpolate((i + 1) * line.length / n)
        mid = line.interpolate((i + .5) * line.length / n)
        if not (cb2.contains(mid) and cb2.contains(q0) and cb2.contains(q1)):
            continue
        if allb.contains(mid) or allb.contains(q0) or allb.contains(q1):
            continue
        if skip is not None and skip.distance(mid) < .4:
            gaps.append((q0, q1))
            continue
        _panel(m, q0, q1, r, st)
    for g0, g1 in gaps:
        for p in (g0, g1):
            m.box("concrete", (p.x, p.y, float(ground(p.x, p.y)) + .95), (.14, .14, 1.9), 0, GATEC)


def _drive(b, L, f, v, w):
    """Concrete drive from the kerb to the house (or a nearby garage). Returns strip, line."""
    hp = Polygon(b["ring"])
    tgt = hp
    for o in D.buildings:
        if o["id"] == b["id"]:
            continue
        if o["kind"] == "garage":
            op = Polygon(o["ring"])
            if hp.distance(op) < 12 and op.distance(L) < 40:
                tgt = op
                break
    far = nearest_points(tgt, Point(f[0], f[1]))[0]
    s = (f[0] + v[0] * (w / 2 + .2), f[1] + v[1] * (w / 2 + .2))
    ln = LineString([s, (far.x, far.y)])
    strip = ln.buffer(1.4, cap_style=2).difference(hp)
    return strip, ln


def _door(b):
    e = b.main_edge()
    p0, p1 = b["ring"][e["i"]], b["ring"][(e["i"] + 1) % len(b["ring"])]
    return ((p0[0] + p1[0]) / 2, (p0[1] + p1[1]) / 2)


def _green(m, lod, allb, cb2):
    """The bare green west of the road curve: two worn desire lines between the two
    pavements and dirt scatter where feet stop, so the lawn stops reading as a golf
    course. Anchors verified against the map: both ends are pavement, bows stay on grass."""
    if lod:
        return
    s = surfaces(CELL)
    grass, pav = s.get("grass"), s.get("pavement")
    if grass is None or pav is None:
        return
    gu = unary_union(shapely.get_parts(grass))
    for pa, pb, mid in [(Point(-5756.0, 2241.5), Point(-5741.5, 2237.0), (-5748.5, 2244.0)),
                        (None, Point(-5747.0, 2252.0), (-5750.5, 2253.0))]:
        if pa is None:
            pa = nearest_points(pav, pb)[0]
        line = LineString([pa, shapely.Point(*mid), pb])
        cw = s.get("carriageway")
        ok = True
        for t in np.linspace(0, 1, 15):                     # only walk if it crosses no road and no house
            q = line.interpolate(t * line.length)
            if allb.covers(q) or R.in_lane(q.x, q.y) or (cw is not None and cw.covers(q)):
                ok = False
                break
        if not ok:
            continue
        strip = line.buffer(.55, cap_style=1).intersection(gu).difference(allb).intersection(cb2)
        if not strip.is_empty:
            m.drape("soil", strip, PAV_Z, 2.0)
    for x, y, rr in [(-5747.0, 2252.0, 1.7), (-5741.5, 2238.5, 1.5)]:   # dirt where feet stop
        p = Point(x, y)
        dirt = p.buffer(rr).intersection(gu).difference(allb).intersection(cb2)
        if not dirt.is_empty and not R.in_lane(x, y):
            m.drape("soil", dirt, PAV_Z, 2.0)


def build(cell, m, lod):
    cb = SBox(*D.cells[cell]["bounds"])
    cb2 = cb.buffer(2.0)
    pav = surfaces(cell).get("pavement")
    roads_near = _near_roads(cb)
    allb = unary_union([o.poly() for o in D.buildings if o.poly().intersects(cb.buffer(25))])
    for b in D.in_cell("buildings", cell):
        if not _res(b):
            continue
        r = rng(b.id, "c20_19")
        L, f, v, dd, w = _front(b, roads_near)
        strip, ln = _drive(b, L, f, v, w) if dd <= 26 else (None, None)
        if strip is not None:
            strip = strip.difference(allb).intersection(cb2)
            if lod == 1:
                m.drape("paving", strip, PAV_Z, 8.0)
                continue
            if lod == 0:
                m.drape("paving", strip, PAV_Z, 3.0)
        if lod:
            continue
        hp = Polygon(b["ring"])
        if dd <= 14 and strip is not None:                   # only street-facing houses get a fence
            cs = [L.project(Point(x, y)) for x, y in hp.exterior.coords]
            _fence(m, L, f, v, dd + 1.0, min(cs) - 1.0, max(cs) + 1.0, strip, r, allb, cb2)
        door = Point(_door(b))
        if ln is not None and ln.distance(door) > 3:         # worn path where the drive stops short
            m.drape("soil", LineString([ln.interpolate(.8), (door.x, door.y)]).buffer(.5, cap_style=2).intersection(cb2), PAV_Z, 2.0)
        c = np.array([hp.centroid.x, hp.centroid.y])
        cl = c - v * (dd * .3 + 3.5)                         # clothes line in the yard behind the house
        perp = np.array([-v[1], v[0]])
        p0, p1 = cl + perp * 2.0, cl - perp * 2.0
        ok = all(cb.contains(Point(*q)) and cb2.contains(Point(*q)) and not allb.contains(Point(*q))
                 and not hp.buffer(.5).contains(Point(*q)) for q in (p0, p1))
        if ok:
            for p in (p0, p1):
                m.tube("metal", [[p[0], p[1], ground(p[0], p[1]) - .05], [p[0], p[1], ground(p[0], p[1]) + 2.1]], .03, 5)
            m.tube("rail", [[p0[0], p0[1], ground(p0[0], p0[1]) + 2.0], [p1[0], p1[1], ground(p1[0], p1[1]) + 2.0]], .012, 4)
            if r.random() < .55:
                col = r.choice(CLOTH)
                za, zb = ground(p0[0], p0[1]) + .8, ground(p0[0], p0[1]) + 2.0
                m.quad("fabric", (p0[0] - perp[0] * .06, p0[1] - perp[1] * .06, zb), (p0[0] + perp[0] * .06, p0[1] + perp[1] * .06, zb),
                       (p0[0] + perp[0] * .06, p0[1] + perp[1] * .06, za), (p0[0] - perp[0] * .06, p0[1] - perp[1] * .06, za), color=col)
        if r.random() < .3:                                  # raised bed
            bp = c - v * (dd * .3 + 6.0)
            if cb.contains(Point(bp[0], bp[1])) and not hp.buffer(.5).contains(Point(bp[0], bp[1])) and not allb.contains(Point(bp[0], bp[1])):
                z = ground(bp[0], bp[1])
                m.box("wood", (bp[0], bp[1], z + .18), (1.6, .8, .36), math.degrees(math.atan2(v[1], v[0])), "#8a7a68")
                m.quad("soil", (bp[0] - .7, bp[1] - .3, z + .34), (bp[0] + .7, bp[1] - .3, z + .34),
                       (bp[0] + .7, bp[1] + .3, z + .34), (bp[0] - .7, bp[1] + .3, z + .34), color="#6b5844")
    for o in D.in_cell("buildings", cell):                   # paved apron in front of the garage rows
        if o["kind"] not in ("garage", "shed") or o["area"] > 90:
            continue
        L, f, v, dd, w = _front(o, roads_near)
        if dd > 35:
            continue
        gp = Polygon(o["ring"])
        e = nearest_points(gp, Point(*f))[0]
        s = (f[0] + v[0] * (w / 2 + .2), f[1] + v[1] * (w / 2 + .2))
        apron = LineString([s, (e.x, e.y)]).buffer(1.6, cap_style=2).difference(allb).intersection(cb2)
        if not apron.is_empty:
            m.drape("paving", apron, PAV_Z, 8.0 if lod else 3.0)
    _green(m, lod, allb, cb2)


def place(cell):
    cb = SBox(*D.cells[cell]["bounds"])
    pav = surfaces(cell).get("pavement")
    roads_near = _near_roads(cb)
    allb = unary_union([o.poly() for o in D.buildings if o.poly().intersects(cb.buffer(25))])
    houses = [b for b in D.in_cell("buildings", cell) if _res(b)]
    r = rng("c20_19", "place")
    n = 0
    for b in houses:                                        # a few cars parked in the drives
        if n >= 5:
            break
        L, f, v, dd, w = _front(b, roads_near)
        if dd > 26:
            continue
        strip, ln = _drive(b, L, f, v, w)
        p = ln.interpolate(.9)
        if R.in_lane(p.x, p.y) or not cb.contains(p) or allb.contains(p):
            continue
        ang = math.degrees(math.atan2(ln.coords[1][1] - ln.coords[0][1], ln.coords[1][0] - ln.coords[0][0]))
        yield r.choice(CARS), p.x, p.y, float(ground(p.x, p.y)) + PAV_Z, ang + r.uniform(-4, 4), 1.0
        n += 1
    trees = [t for t in D.points["tree"] if t["cell"] == CELL and pav is not None
             and pav.distance(Point(t["x"], t["y"])) < 3.0]
    for t in trees[::37][:3]:                               # benches by the pavement under street trees
        bp = Point(t["x"], t["y"]).buffer(1.8).intersection(pav)
        if bp.is_empty:
            continue
        q = bp.representative_point()
        yield "furniture/bench_iron", q.x, q.y, float(ground(q.x, q.y)) + .13, r.uniform(0, 360), 1.0
    for b in houses[::11][:3]:                              # bins at the garden edge
        L, f, v, dd, w = _front(b, roads_near)
        if dd > 20:
            continue
        p = (f[0] + v[0] * (dd + 2.4), f[1] + v[1] * (dd + 2.4))
        if cb.contains(Point(*p)) and not R.in_lane(*p) and not allb.contains(Point(*p)):
            yield "furniture/bin_steel", p[0], p[1], float(ground(*p)), r.uniform(0, 360), 1.0
    grass = surfaces(cell).get("grass")                     # benches at the green's edge
    if grass is not None:
        g = max(shapely.get_parts(grass), key=lambda p: p.area)
        edge = [p for p in shapely.get_parts(g.intersection(pav.buffer(1.2))) if p.area > 2]
        for q0 in edge[::2][:2]:
            q = q0.representative_point()
            if not R.in_lane(q.x, q.y) and not allb.contains(q):
                yield "furniture/bench_iron", q.x, q.y, float(ground(q.x, q.y)), r.uniform(0, 360), 1.0
        if edge:
            q = edge[0].representative_point()
            yield "furniture/bin_steel", q.x, q.y, float(ground(q.x, q.y)), r.uniform(0, 360), 1.0