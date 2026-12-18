"""c-16_15 - Suhodol centre edge: a village strip along the road that leaves the ring
road and the north shore of the lake: one- and two-storey houses with fenced gardens,
sheds and garages behind, a roadside commercial plot (warehouse, open shed-roof hall).
Hand-made: worn soil paths road->door, post-and-wire / plank yard fences with a gate at
each path, dirt links house->shed, clothes lines, kitchen gardens, a gravel yard in
front of the warehouse and a bench at the lake shore.
"""
import math
from shapely.geometry import LineString, Point, Polygon, box as SBox
from shapely import unary_union

from ks import D, ground, rng
from ks import roads as R

CELL = "c-16_15"

FENCE_OFF = 2.8         # yard fence stands this far in front of the front wall
POST_EVERY = 2.6        # fence post spacing
WIRE_H = (0.38, 0.66, 0.94)   # three plain wire rails - reads from across the road
PLANK_H = 0.55          # solid plank fence height
PATH_W = 2.1            # worn path width (a worn village path is wide where kids play)
GATE_W = 1.8            # gate gap in the fence
POLE_H = 2.3            # clothes line poles
ROAD_FIND = 45.0        # a house gets a front fence only if a road is this close


def _poly(b):
    return Polygon(b["ring"])


def _ccw(ring):
    a = sum(ring[i][0] * ring[(i + 1) % len(ring)][1] - ring[(i + 1) % len(ring)][0] * ring[i][1]
            for i in range(len(ring)))
    return ring if a > 0 else ring[::-1]


def _out_normal(ring, i):
    p, q = ring[i], ring[(i + 1) % len(ring)]
    dx, dy = q[0] - p[0], q[1] - p[1]
    L = math.hypot(dx, dy) or 1.0
    return (dy / L, -dx / L)          # CCW ring -> outward


def _roads(cell):
    """(LineString, width) of every carriageway near the cell.  Road attribution in the
    data is coarse: the village street that ends at a cell border is often stored two
    rows away, so scan a 5x5 block of cells and keep what passes within 130 m."""
    from ks.data import cell_xy
    c, r = cell_xy(cell)
    cb0 = SBox(*D.cells[cell]["bounds"]) if cell in getattr(D, "cells", {}) else SBox(-5000, 1400, -4800, 1600)
    zone = cb0.buffer(130)
    out, seen = [], set()
    for dc in range(-2, 3):
        for dr in range(-2, 3):
            try:
                rds = D.in_cell("roads", f"c{c + dc}_{r + dr}")
            except Exception:
                continue
            for w in rds:
                if w.get("kind") in ("footway", "steps", "cycleway"):
                    continue
                pts = w.get("pts") or []
                if len(pts) < 2:
                    continue
                key = (tuple(pts[0]), tuple(pts[-1]))
                if key in seen:
                    continue
                ln = LineString(pts)
                if not ln.intersects(zone):
                    continue
                seen.add(key)
                out.append((ln, w.get("width") or 6.0))
    return out


def _nearest_road(roads, p):
    best = None
    for ln, w in roads:
        d = ln.distance(Point(p))
        if best is None or d < best[0]:
            q = ln.interpolate(ln.project(Point(p)))
            best = (d, (q.x, q.y), ln, w)
    return best


def _samples(a, b, step=1.0):
    k = max(2, int(math.dist(a, b) / step) + 1)
    return [(a[0] + (b[0] - a[0]) * i / (k - 1), a[1] + (b[1] - a[1]) * i / (k - 1)) for i in range(k)]


def _fence(m, a, b, r, plank):
    """Post-and-wire (plank=False) or low plank fence along a-b, following the ground."""
    pts = _samples(a, b, 2.0)
    zs = [ground(x, y) for x, y in pts]
    if not plank:
        for h in WIRE_H:
            m.tube("metal_dark", [(x, y, z + h) for (x, y), z in zip(pts, zs)], .017, sides=4)
    else:
        L = math.dist(a, b)
        ang = math.degrees(math.atan2(b[1] - a[1], b[0] - a[0]))
        zm = sum(zs) / len(zs)
        m.box("wood", ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2, zm + PLANK_H / 2), (L, .06, PLANK_H),
              rot=ang, color=r.choice(["#a8946f", "#b0a084", "#9c8a6c", "#8f7d62"]))
    n_post = max(2, int(math.dist(a, b) / POST_EVERY) + 1)
    for i in range(n_post + 1):
        t = i / n_post
        x, y = a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t
        z = ground(x, y)
        if plank:
            m.box("wood", (x, y, z + .5), (.12, .12, 1.05), color="#8f7d62")
        else:
            m.box("concrete", (x, y, z + .52), (.11, .11, 1.05))


def build(cell, m, lod):
    if lod > 0:
        return
    r = rng(cell, "yard")
    cb = SBox(*D.cells[cell]["bounds"]) if cell in getattr(D, "cells", {}) else SBox(-5000, 1400, -4800, 1600)
    roads = _roads(cell)
    road = unary_union([ln.buffer(w / 2 + .3, cap_style=2) for ln, w in roads])
    houses, outs = [], []
    for b in D.buildings:
        if b["cell"] != cell:
            continue
        (outs if b["kind"] == "utility" else houses).append(b)
    bpoly = unary_union([_poly(b) for b in D.buildings if b["cell"] == cell])

    def _ok(x, y):
        return cb.contains(Point(x, y)) and not R.in_lane(x, y) and not bpoly.contains(Point(x, y))

    # ---------------- houses: path, fence, yard ----------------
    for b in houses:
        ring = _ccw(list(b["ring"]))
        # party share per edge, found by midpoint (the ring may have been re-oriented)
        pd = {}
        for e in b["edges"]:
            p0, q0 = b["ring"][e["i"]], b["ring"][(e["i"] + 1) % len(b["ring"])]
            pd[tuple(round(v, 1) for v in ((p0[0] + q0[0]) / 2, (p0[1] + q0[1]) / 2))] = e["party"]
        near = _nearest_road(roads, b["centre"])
        if near is None or near[0] > ROAD_FIND:
            continue
        d_road, rp, _, _w = near
        # the free edge that faces the road
        best = None
        for i in range(len(ring)):
            p, q = ring[i], ring[(i + 1) % len(ring)]
            if pd.get(tuple(round(v, 1) for v in ((p[0] + q[0]) / 2, (p[1] + q[1]) / 2)), 0) >= .5:
                continue
            mid = ((p[0] + q[0]) / 2, (p[1] + q[1]) / 2)
            n = _out_normal(ring, i)
            v = (rp[0] - mid[0], rp[1] - mid[1])
            L = math.hypot(*v) or 1
            score = (n[0] * v[0] + n[1] * v[1]) / L - math.dist(mid, rp) / 200
            if best is None or score > best[0]:
                best = (score, i, mid, n, math.dist(p, q))
        if best is None:
            continue
        _sc, i, mid, n, elen = best
        p, q = ring[i], ring[(i + 1) % len(ring)]
        # worn path road -> door, kept off the asphalt and out of the house
        path = LineString([rp, mid]).buffer(PATH_W / 2).difference(road).difference(bpoly).intersection(cb)
        if path.area > 1:
            m.drape("soil", path, .03, step=2)
        # fence in front of the edge, gate where the path lands;
        # houses that stand close to the asphalt get the fence closer to the wall
        fl = None
        for off in (FENCE_OFF, 2.0, 1.4):
            a = (p[0] + n[0] * off, p[1] + n[1] * off)
            bq = (q[0] + n[0] * off, q[1] + n[1] * off)
            g = LineString([a, bq]).intersection(cb.buffer(-.25))
            if g.is_empty:
                continue
            if g.geom_type == "MultiLineString":
                g = max(g.geoms, key=lambda t: t.length)
            if g.geom_type != "LineString":
                continue
            if any(R.in_lane(x, y) or road.contains(Point(x, y)) for x, y in _samples(g.coords[0], g.coords[-1], 1.0)):
                continue
            fl = g
            break
        if fl is None:
            continue
        a, bq = fl.coords[0], fl.coords[-1]
        plank = r.random() < .35
        L = math.dist(a, bq)
        if L < 2:
            continue
        ln = LineString([a, bq])
        gt = ln.project(Point(mid))
        g0, g1 = max(0, gt - GATE_W / 2), min(L, gt + GATE_W / 2)
        for (s0, s1) in ((0, g0), (g1, L)):
            if s1 - s0 < .8:
                continue
            A = (a[0] + (bq[0] - a[0]) * s0 / L, a[1] + (bq[1] - a[1]) * s0 / L)
            B = (a[0] + (bq[0] - a[0]) * s1 / L, a[1] + (bq[1] - a[1]) * s1 / L)
            _fence(m, A, B, r, plank)
        # yard life
        cx, cy = b["centre"]
        dl = math.dist(p, q) or 1
        d = ((q[0] - p[0]) / dl, (q[1] - p[1]) / dl)
        # dirt link to a shed / garage behind
        for o in outs:
            if math.dist((cx, cy), o["centre"]) < 32:
                link = LineString([(cx, cy), o["centre"]]).buffer(1.0).difference(bpoly).intersection(cb)
                if link.area > 1:
                    m.drape("gravel", link, .02, step=2)
                break
        if r.random() < .55:                      # clothes line on the side of the house
            sx = cx + d[0] * (b["box"][0] / 2 + 3.5)
            sy = cy + d[1] * (b["box"][1] / 2 + 3.5)
            if all(_ok(sx + t * d[0], sy + t * d[1]) for t in (-2.5, 0, 2.5)):
                z0 = ground(sx, sy)
                for t in (-2.5, 2.5):
                    m.tube("metal_dark", [(sx + t * d[0], sy + t * d[1], z0), (sx + t * d[0], sy + t * d[1], z0 + POLE_H)], .04, sides=5)
                m.tube("metal_dark", [(sx - 2.5 * d[0], sy - 2.5 * d[1], z0 + POLE_H - .05),
                                      (sx, sy, z0 + POLE_H - .18),
                                      (sx + 2.5 * d[0], sy + 2.5 * d[1], z0 + POLE_H - .05)], .006, sides=4)
        if r.random() < .3:                       # kitchen garden on the other side
            gx = cx - d[0] * (b["box"][0] / 2 + 5)
            gy = cy - d[1] * (b["box"][1] / 2 + 5)
            g = SBox(gx - 3, gy - 2, gx + 3, gy + 2).intersection(cb)
            if g.area > 4 and all(_ok(gx + ox, gy + oy) for ox, oy in ((-3, -2), (3, -2), (3, 2), (-3, 2))) \
                    and not bpoly.intersects(g):
                m.drape("soil", g, .04, step=2)
                for (ox, oy, lx, ly) in ((0, -2, 6.2, .12), (0, 2, 6.2, .12), (-3, 0, .12, 4.2), (3, 0, .12, 4.2)):
                    m.box("wood", (gx + ox, gy + oy, ground(gx, gy) + .15), (lx, ly, .3), color="#8f7d62")

    # ---------------- commercial plot, east ----------------
    for a in D.in_cell("areas", cell):
        kind = a.get("kind") or (a.get("tags") or {}).get("landuse") or ""
        if "commercial" in str(kind):
            g = Polygon(a["ring"]).intersection(cb)
            if g.area > 50:
                m.drape("gravel", g, .015, step=4)
    # lake north shore: a small gravel look-out
    for a in D.in_cell("areas", cell):
        if "water" in str(a.get("kind") or (a.get("tags") or {})):
            water = Polygon(a["ring"])
            top = max(((x, y) for x, y in water.exterior.coords if cb.contains(Point(x, y))),
                      key=lambda t: t[1], default=None)
            if top:
                bx, by = top[0] - 2.5, top[1] + 3.5
                if not water.contains(Point(bx, by)) and _ok(bx, by):
                    m.drape("gravel", SBox(bx - 2, by - 1.5, bx + 2, by + 1.5).intersection(cb), .03, step=2)


def place(cell):
    """Props: benches at the lake, waste containers at the warehouse, parked cars in the yard."""
    cb = SBox(-5000, 1400, -4800, 1600)
    yield "furniture/bench", -4877.5, 1486.0, ground(-4877.5, 1486.0), 90, 1.0
    yield "furniture/picnic_table", -4874.0, 1489.0, ground(-4874.0, 1489.0), 200, 1.0
    yield "furniture/container", -4868.0, 1412.0, ground(-4868.0, 1412.0), 33, 1.0
    yield "furniture/bin_steel", -4866.5, 1413.5, ground(-4866.5, 1413.5), 0, 1.0
    for name, x, y, rot in (("hatch", -4820.0, 1497.0, 90), ("wagon", -4812.0, 1530.0, 0),
                            ("ducato", -4806.0, 1530.0, 0), ("compact", -4818.0, 1530.0, 0),
                            ("saloon", -4862.0, 1399.0, 0), ("minivan", -4856.0, 1399.0, 0)):
        if cb.contains(Point(x, y)) and not R.in_lane(x, y):
            yield "vehicles/" + name, x, y, ground(x, y), rot, 1.0