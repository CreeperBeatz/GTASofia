"""c-16_16: village edge of Suhodol - single-family houses (1-2 floors, some 3),
garage co-ops and sheds on big plots, three quiet residential streets
(Кирил Христов, Траян Танев, Момина сълза) with kerbs and pavements, chestnuts and
poplars everywhere. The generic modules build the houses; this file adds the traces
people leave: worn gravel paths from door to pavement, concrete aprons in front of the
garage doors, small paved patches at the doors, clothes lines with hung laundry in
the front yards, a bench under some of the street trees and waste containers where
the houses meet the pavement. The garden fences and the bus shelter are the shared
ground and furniture modules' work; nothing mapped is moved and everything stands
on ground(x, y), out of the traffic lanes and out of the buildings.
"""
import math
import numpy as np
import shapely
from shapely.geometry import LineString, Point, Polygon, box as sbox

from ks import D, ground, rng, surfaces
from ks import roads as R

PATH_HW = .55          # half width of a worn gravel path
PATH_DZ = .10          # above the yard surface (.035-.06), below the pavement kerb
PATCH_DZ = .11
APRON_DZ = .10         # 3 cm below the pavement, so it hides under the kerb side
CLOTH_OFF = 2.6        # clothes line stands this far out from the street wall
FABRIC = ["#d8d5cc", "#8b95a0", "#a8503c", "#6d7a68", "#c9c2b2"]   # hung laundry, muted

UTIL = ("utility", "shed", "garage", "garages")     # kinds that get an apron, not a path


def _front_wall(b):
    """(p, q, n, L) of the wall that faces the nearest street, or None."""
    ring = list(b["ring"])
    best = None
    for e in b["edges"]:
        if e["party"] > .5 or e.get("road_dist", 99) > 30:
            continue
        i = e["i"]; p, q = ring[i], ring[(i + 1) % len(ring)]
        if best is None or e["road_dist"] < best[0]:
            best = (e["road_dist"], p, q)
    if best is None:
        e = b.main_edge()
        if e["party"] > .5:
            return None
        i = e["i"]; best = (99, ring[i], ring[(i + 1) % len(ring)])
    _, p, q = best
    p, q = np.asarray(p, float), np.asarray(q, float)
    d = q - p; L = float(np.hypot(*d))
    if L < 2.0:
        return None
    n = np.array([d[1], -d[0]]) / L                # outward normal for a ccw outline
    return p, q, n, L


def _context(cell):
    """(CELL, lane, hs, pave): cell box, traffic lanes, buildings (shrunk), pavement."""
    bx = D.cells[cell]["bounds"]
    near = sbox(*bx).buffer(30)
    CELL = sbox(bx[0] - 1, bx[1] - 1, bx[2] + 1, bx[3] + 1)
    lane = shapely.union_all([R.line(r).buffer(r["width"] / 2 - .1, cap_style=2)
                              for r in R.drivable()
                              if not r["tunnel"] and not r["bridge"] and R.line(r).intersects(near)]
                             or [Point(1e7, 1e7)])
    shapely.prepare(lane)
    hs = shapely.union_all([b.poly().buffer(-.3) for b in D.buildings
                            if b.poly().intersects(near)] or [Point(1e7, 1e7)])
    shapely.prepare(hs)
    pave = surfaces(cell).get("pavement")
    if pave is not None and pave.is_empty:
        pave = None
    return CELL, lane, hs, pave


def _geoms(g):
    return list(g.geoms) if hasattr(g, "geoms") else [g]


def _hits(lane, hs, pts):
    """True if any point lies in a traffic lane or inside a building."""
    P = shapely.points(np.asarray(pts, float))
    return bool(shapely.contains(lane, P).any() or shapely.contains(hs, P).any())


def _pave_point(pave, pt):
    """Nearest point on the pavement outline (the kerb side) to pt."""
    p = Point(*pt); near, bd = None, 1e18
    for g in _geoms(pave):
        if g.geom_type != "Polygon" or g.is_empty:
            continue
        t = g.exterior.interpolate(g.exterior.project(p))
        d2 = (t.x - p.x) ** 2 + (t.y - p.y) ** 2
        if d2 < bd:
            near, bd = t, d2
    return near


def _containers(cell):
    """Waste containers beside houses, at the end of a front wall: [(x, y, ang, name)].
    build() pads the ground under them, place() stands them on the pad."""
    CELL, lane, hs, pave = _context(cell)
    rc = rng(cell, "containers")
    out = []
    for b in D.in_cell("buildings", cell):
        if len(out) >= 3:
            break
        if b["kind"] in UTIL or (b["kind"] == "yes" and b["area"] < 45):
            continue
        fw = _front_wall(b)
        if fw is None:
            continue
        p, q, nn, L = fw
        if L < 8.0 or rc.random() < .6:
            continue
        u = (q - p) / L; c = (p + q) / 2
        x, y = c + u * (L / 2 + 1.6) + nn * 1.4
        if _hits(lane, hs, [(x, y)]) or (pave is not None and pave.distance(Point(x, y)) < .7):
            continue
        roads = R.drivable_near(x, y, 40)
        ang = 0.0
        if roads:
            ln = R.line(roads[0])
            d0 = ln.project(Point(x, y))
            t0 = ln.interpolate(max(0.0, d0 - 1.0)); t1 = ln.interpolate(min(ln.length, d0 + 1.0))
            ang = math.degrees(math.atan2(t1.y - t0.y, t1.x - t0.x))
        out.append((x, y, ang + rc.uniform(-5, 5),
                    "furniture/container" if rc.random() < .7 else "furniture/container_green"))
    return out


def _line_ok(lane, hs, pave, a, bpt, pave_gap=.6):
    """A straight run in the front yard: clear of lanes, buildings and pavement."""
    smp = [tuple(np.asarray(a) + (np.asarray(bpt) - a) * t) for t in np.linspace(0, 1, 7)]
    if _hits(lane, hs, smp):
        return False
    if pave is not None and min(pave.distance(Point(*s)) for s in smp) < pave_gap:
        return False
    return True


def build(cell, m, lod):
    if lod != 0:
        return                                                # the far levels keep the plain ground
    CELL, lane, hs, pave = _context(cell)

    for b in D.in_cell("buildings", cell):
        r = rng(b.id, "cells")
        fw = _front_wall(b)
        if fw is None:
            continue
        p, q, n, L = fw
        u = (q - p) / L                                       # unit vector along the wall
        c = (p + q) / 2                                       # middle of the wall
        kind = b["kind"]
        util = kind in UTIL or (kind == "yes" and b["area"] < 45)

        if util:
            # concrete apron in front of the garage / shed door
            w = min(L - 1.0, 6.0)
            a = c - n * .2 + u * (w / 2)
            g = Polygon([a, a + n * 3.2, a + n * 3.2 + u * w, a + u * w]).intersection(CELL)
            if g.area > 2:
                m.drape("concrete", g, APRON_DZ, 1.0, "#a5a199")
            continue

        door = c + n * .9
        # ---- worn gravel path from the door to the pavement
        if pave is not None:
            tq = _pave_point(pave, door)
            if tq is not None:
                t = (tq.x, tq.y)
                dd = math.dist(door, t)
                if 2.0 < dd < 40:
                    # a worn path wanders: bow it sideways a little, never dead straight
                    a0 = np.asarray(door); b0 = np.asarray(t)
                    dv = b0 - a0; nv = float(np.hypot(*dv)) or 1.0
                    mid = (a0 + b0) / 2 + np.array([-dv[1], dv[0]]) / nv * r.uniform(-.9, .9)
                    line = LineString([tuple(a0), tuple(mid), t])
                    if not _hits(lane, hs, [(q.x, q.y) for q in (line.interpolate(s / 6.0) for s in range(7))]):
                        g = line.buffer(PATH_HW, cap_style=1).intersection(CELL).difference(lane.buffer(.3))
                        if not g.is_empty and g.area > .5:
                            m.drape("gravel", g, PATH_DZ, 1.0)
        # ---- small paved patch at the door
        if r.random() < .5:
            g = Polygon([c + n * .1 - u * 1.1, c + n * .1 + u * 1.1,
                         c + n * 1.5 + u * 1.1, c + n * 1.5 - u * 1.1]).intersection(CELL)
            if g.area > .5:
                m.drape("paving_slab", g, PATCH_DZ, 1.0, "#c2bdb2")

        residential = kind not in ("retail", "apartments")
        # ---- clothes line in the front yard, parallel to the street wall
        if residential and (b["levels"] or 1) <= 2 and r.random() < .45:
            ln = min(6.0, L - 2.0)
            a = c + n * CLOTH_OFF - u * ln / 2
            bpt = a + u * ln
            if ln > 3.0 and _line_ok(lane, hs, pave, a, bpt):
                top = max(ground(*a), ground(*bpt)) + 2.1
                for t in (a, bpt):
                    m.tube("metal_dark", [(t[0], t[1], ground(*t)), (t[0], t[1], top)], .04, 6, "#8a8d8f")
                m.tube("metal", [(a[0], a[1], top), (bpt[0], bpt[1], top)], .012, 4, "#9a9c9c")
                for t in (.3, .5, .7):                        # three pieces of laundry on the line
                    x, y = a[0] + (bpt[0] - a[0]) * t, a[1] + (bpt[1] - a[1]) * t
                    p1 = (x - u[0] * .35, y - u[1] * .35, top - .05)
                    p2 = (x + u[0] * .35, y + u[1] * .35, top - .05)
                    p3 = (p2[0] + n[0] * .03, p2[1] + n[1] * .03, top - 1.0)
                    p4 = (p1[0] + n[0] * .03, p1[1] + n[1] * .03, top - 1.0)
                    m.quad("fabric", p1, p2, p3, p4, color=r.choice(FABRIC))

    # ---- concrete pad under every waste container
    for x, y, ang, _nm in _containers(cell):
        ca, sa = math.cos(math.radians(ang)), math.sin(math.radians(ang))
        g = Polygon([(x + dx * ca - dy * sa, y + dx * sa + dy * ca)
                     for dx, dy in ((-1.2, -.9), (1.2, -.9), (1.2, .9), (-1.2, .9))]).intersection(CELL)
        if g.area > 1:
            m.drape("concrete", g, .08, 1.0, "#9d9992")


def place(cell):
    """Benches under the street trees and waste containers on their pad by the houses."""
    _, lane, hs, pave = _context(cell)
    trees = [p for p in D.points.get("tree", []) if p.get("cell") == cell]

    # ---- benches: 2 m out from a street tree, away from the road, on the pavement or the grass
    if pave is not None:
        cand = []
        for p in trees:
            x, y = p["x"], p["y"]
            if shapely.contains(lane, Point(x, y)) or shapely.contains(hs, Point(x, y)):
                continue
            dp = pave.distance(Point(x, y))
            if dp > 3.0:
                continue
            roads = R.drivable_near(x, y, 40)
            if not roads:
                continue
            ln = R.line(roads[0])
            t = ln.interpolate(ln.project(Point(x, y)))
            d = np.array([x - t.x, y - t.y]); nd = float(np.hypot(*d))
            if nd < .5:
                continue
            bx, by = x + d[0] / nd * 2.0, y + d[1] / nd * 2.0       # away from the road
            if shapely.contains(hs, Point(bx, by)) or shapely.contains(lane, Point(bx, by)):
                continue
            on_pave = shapely.contains(pave, Point(bx, by))
            cand.append((bx, by, ground(bx, by) + (.13 if on_pave else 0.0),
                         math.degrees(math.atan2(t.y - by, t.x - bx))))
        rb = rng(cell, "benches")
        rb.shuffle(cand)
        for x, y, z, rot in cand[:3]:
            yield "furniture/bench_iron", x, y, z, rot + rb.uniform(-6, 6), 1.0

    # ---- waste containers on their concrete pad beside the houses
    for x, y, ang, name in _containers(cell):
        yield name, x, y, ground(x, y) + .08, ang, 1.0