"""Cell c-5_01: the България 29 АД works campus (one huge 19 000 m2 hall, an office, a
warehouse and two small industrial sheds) behind its mapped wall, with the service roads
around it. What the generic modules leave empty: worn paths between the campus buildings,
the entrance paving to the office door, a row of workers' cars parked along the campus wall,
and bins by the doors.
"""
import math
import numpy as np
import shapely
from shapely.geometry import Polygon, Point, LineString
from ks import D, ground, rng, surfaces, cell_box
from ks import roads as R

PATH_W, PATH_DZ = 1.4, .10
CAR_GAP = 5.6                        # workers' cars along the wall
CARS = ("punto", "logan", "hatch", "hatch5", "compact", "wagon", "saloon", "suzuki", "tucson", "minivan", "merc", "ducato")


def _strip(a, b, w):
    a, b = np.asarray(a, float), np.asarray(b, float)
    d = b - a; L = float(np.hypot(*d))
    if L < 1e-6: return None
    n = np.array([-d[1], d[0]]) / L * w / 2
    return Polygon([a - n, b - n, b + n, a + n])


def build(cell, m, lod):
    cb = cell_box(cell)
    bld = D.in_cell("buildings", cell)
    others = [Polygon(b.ring).buffer(.5) for b in bld]
    for o in others: shapely.prepare(o)
    step = 2 if lod == 0 else 8

    # ---- worn paths between the campus buildings (gravel service routes in the yard)
    yard = [b for b in bld if (b.area or 0) < 1200]
    for i in range(len(yard) - 1):
        a = np.asarray(yard[i].centre, float); b = np.asarray(yard[i + 1].centre, float)
        d = b - a; L = float(np.hypot(*d))
        if L < 8 or L > 160: continue
        u = d / L
        p0 = a + u * min(10, L * .3); p1 = b - u * min(10, L * .3)
        g = _strip(p0, p1, PATH_W).intersection(cb)
        if g.is_empty or g.area < 2: continue
        if any(o.intersects(g) for o in others): continue
        if R.in_lane(*np.array(g.representative_point().coords[0]), 1.0): continue
        m.drape("gravel", g, .06, step)

    # ---- entrance paving: office door to the pavement
    off = D.by_id.get("w224205005")
    if off is not None:
        E = [e for e in (off.edges or []) if e.get("road")]
        if E:
            e = min(E, key=lambda e: e.get("road_dist", 99))
            ring = off.ring; i = e["i"]
            p, q = np.asarray(ring[i], float), np.asarray(ring[(i + 1) % len(ring)], float)
            d = p + (q - p) * .5
            n = np.asarray(e["normal"], float)
            roads = [LineString([pp[:2] for pp in r["pts"]]) for r in D.in_cell("roads", cell)]
            if roads:
                L = min(roads, key=lambda t: t.distance(Point(d)))
                s = L.project(Point(d)); rp = np.array(L.interpolate(s).coords[0])
                v = d - rp; dv = float(np.hypot(*v))
                if 2 < dv < 40:
                    g = _strip(d + v / dv * .3, rp + v / dv * .8, 2.6).intersection(cb)
                    if not g.is_empty and g.area > 2 and not any(o.intersects(g) for o in others):
                        m.drape("paving", g, PATH_DZ, step)

    # ---- worn gravel strip where the workers' cars park along the campus wall
    for l in D.lines:
        if l.get("cell") != cell or l.get("kind") != "barrier=wall": continue
        ln = LineString([np.asarray(p, float) for p in l["pts"]])
        hall = min((b for b in bld if (b.area or 0) > 5000), key=lambda b: ln.distance(Point(b.centre)), default=None)
        hc = np.asarray(hall.centre, float) if hall is not None else np.asarray(ln.interpolate(ln.length / 2).coords[0], float)
        for s0 in np.arange(0, ln.length - .1, 12):
            a = np.array(ln.interpolate(s0).coords[0]); b2 = np.array(ln.interpolate(min(s0 + 12, ln.length)).coords[0])
            t = b2 - a; t /= max(np.hypot(*t), 1e-9)
            nrm = np.array([-t[1], t[0]])
            side = 1 if np.hypot(*(hc - (a + nrm * 4))) < np.hypot(*(hc - (a - nrm * 4))) else -1
            g = _strip(a + nrm * side * 3.6 - t * .5, b2 + nrm * side * 3.6 + t * .5, 4.6).intersection(cb)
            if g.is_empty or g.area < 4: continue
            if any(o.intersects(g) for o in others): continue
            m.drape("gravel", g, .06, step)


def place(cell):
    """Workers' cars along the campus wall; bins by the office and warehouse doors."""
    cb = cell_box(cell).buffer(-5)
    S = surfaces(cell)
    r = rng(cell, "wallcars")
    bld = D.in_cell("buildings", cell)
    bpoly = [Polygon(b.ring).buffer(1.6) for b in bld]
    for o in bpoly: shapely.prepare(o)

    wall = [l for l in D.lines if l.get("cell") == cell and l.get("kind") == "barrier=wall"]
    n = 0
    for l in wall:
        ln = LineString([np.asarray(p, float) for p in l["pts"]])
        hall = min((b for b in bld if (b.area or 0) > 5000), key=lambda b: ln.distance(Point(b.centre)), default=None)
        hc = np.asarray(hall.centre, float) if hall is not None else np.asarray(ln.interpolate(ln.length / 2).coords[0], float)
        for s in np.arange(5, ln.length - 4, CAR_GAP):
            if n >= 10: break
            if r.random() > .7: continue
            a = np.array(ln.interpolate(s).coords[0]); b2 = np.array(ln.interpolate(min(s + 1, ln.length)).coords[0])
            t = b2 - a; t /= max(np.hypot(*t), 1e-9)
            nrm = np.array([-t[1], t[0]])
            side = 1 if np.hypot(*(hc - (a + nrm * 4))) < np.hypot(*(hc - (a - nrm * 4))) else -1
            p = a + nrm * side * 3.6
            if not cb.contains(Point(p).buffer(2.6)): continue
            if R.in_lane(p[0], p[1], 1.0): continue
            if any(o.covers(Point(p)) for o in bpoly): continue
            ang = math.degrees(math.atan2(t[1], t[0])) + (180 if r.random() < .5 else 0)
            z = float(ground(p[0], p[1])) + .04
            if S.get("pavement") is not None and S["pavement"].contains(Point(p)): z += .10
            yield "vehicles/" + CARS[r.randrange(len(CARS))], p[0], p[1], z, ang, 1.0
            n += 1

    # bins by the office and the warehouse doors
    for bid, dx, dy in (("w224205005", 4, -3), ("m1720418659", -5, 4), ("w301894155", 6, 5)):
        b = D.by_id.get(bid)
        if not b: continue
        c = np.asarray(b.centre, float) + np.array([dx, dy])
        if not cb.contains(Point(c).buffer(1.2)): continue
        if any(Polygon(bb.ring).buffer(.5).covers(Point(c)) for bb in bld): continue
        p = R.push_out(c[0], c[1], .8)
        if p is None or R.in_lane(p[0], p[1], .4): continue
        z = float(ground(p[0], p[1]))
        if S.get("pavement") is not None and S["pavement"].contains(Point(p)): z += .13
        yield "furniture/bin_steel", p[0], p[1], z, r.uniform(0, 360), 1.0