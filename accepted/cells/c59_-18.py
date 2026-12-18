"""c59_-18 Gorublyane Centre, Sofia: a village-style quarter of 1-3 storey houses with
gardens, garages and sheds in the backyards, crossed by Искър, Петър Дипларов,
Висока ела and ОСвобождение.

What this file adds on top of the archetypes:
  * worn dirt paths from the front door of most houses to the pavement edge
  * gravel / concrete aprons in front of the garage and shed doors that face a lane
  * a few street fittings: benches on the pavement, one rubbish point by the garage
    clusters, electricity cabinets, two hydrants.

Standalone on purpose: nothing is imported from other gen/cells or gen/landmarks files.
"""
import math

import numpy as np
import shapely
from shapely.geometry import Point, LineString, box as sbox
from shapely.ops import nearest_points

from ks import D, ground, rng, surfaces
from ks import roads as R
from ks import classify

CELL = "c59_-18"


# ---------------------------------------------------------------- helpers

def _bounds():
    return D.cells[CELL]["bounds"]


def _poly(rec):
    return shapely.Polygon(rec["ring"])


def _records():
    return D.in_cell("buildings", CELL)


def _road_lines():
    """drivable road lines that touch this cell, by street name"""
    bx = _bounds()
    near = sbox(bx[0] - 5, bx[1] - 5, bx[2] + 5, bx[3] + 5)
    out = {}
    for r in R.drivable():
        ln = R.line(r)
        if ln.intersects(near):
            name = (r.get("tags") or {}).get("name") or ""
            out.setdefault(name, ln)
    return out


def _face_point(rec, e):
    """midpoint of one outline edge, outward unit normal"""
    ring = rec["ring"]
    p0, p1 = ring[e["i"] % len(ring)], ring[(e["i"] + 1) % len(ring)]
    mid = ((p0[0] + p1[0]) / 2.0, (p0[1] + p1[1]) / 2.0)
    nx, ny = e["normal"]
    nl = math.hypot(nx, ny) or 1.0
    return mid, (nx / nl, ny / nl), e["len"]


def _road_edge(rec):
    """the outline edge that faces a street: longest, not on a neighbour, near a road"""
    cands = [e for e in rec.get("edges") or []
             if e.get("road") and e.get("len", 0) >= 2.5 and (e.get("party") or 0) <= 0.5
             and 1.5 < e.get("road_dist", 99) < 30]
    if not cands:
        return None
    return min(cands, key=lambda e: (e["road_dist"], -e["len"]))


# ---------------------------------------------------------------- build: paths and aprons

def build(cell, m, lod):
    recs = _records()
    bx = _bounds()
    clip = sbox(bx[0], bx[1], bx[2], bx[3])
    sf = surfaces(cell)
    pave = sf.get("pavement")
    bpolys = [(rec["id"], _poly(rec)) for rec in recs]
    step = 2.0 if lod == 0 else 4.0

    for rec in recs:
        rid = rec["id"]
        r = rng(rid, "cell-detail")
        arch = classify.arch(rec)
        e = _road_edge(rec)
        if e is None:
            continue
        mid, n, elen = _face_point(rec, e)

        if arch == "house":
            poly = _walk(rec, mid, n, r, pave, bpolys, rid)
            if poly is not None:
                m.drape("soil", poly.intersection(clip), dz=.09, step=step)

        elif arch == "utility" and e["road_dist"] < 12 and elen >= 3:
            # apron in front of a garage / shed door, worn into the yard
            ln = e["road_dist"] + r.uniform(1.0, 3.0)
            w = min(elen, r.uniform(3.0, 5.5)) / 2.0
            a = (mid[0] - n[1] * w, mid[1] + n[0] * w)
            b = (mid[0] + n[1] * w, mid[1] - n[0] * w)
            c = (b[0] + n[0] * ln, b[1] + n[1] * ln)
            d = (a[0] + n[0] * ln, a[1] + n[1] * ln)
            poly = shapely.Polygon([a, b, c, d]).intersection(clip)
            if poly.is_empty or poly.area < 2:
                continue
            mat = "gravel" if r.random() < .6 else "concrete"
            m.drape(mat, poly, dz=.09, step=step)


def _walk(rec, mid, n, r, pave, bpolys, rid):
    """worn path: from the house edge out to the pavement edge or the lane, whichever comes first"""
    L = r.uniform(6.0, 16.0)
    w = r.uniform(.55, .8)                       # half width, 1.1-1.6 m overall
    pts = []
    t = .4
    while t <= L:
        x, y = mid[0] + n[0] * t, mid[1] + n[1] * t
        p = Point(x, y)
        if R.in_lane(x, y, .2):
            break
        if pave is not None and shapely.covers(pave, p):
            break
        hit = False
        for bid, bp in bpolys:
            if bid != rid and shapely.covers(bp, p):
                hit = True
                break
        if hit:
            break
        pts.append((x, y))
        t += 1.0
    if len(pts) < 3:
        return None
    line = LineString([mid] + pts)
    return line.buffer(w, cap_style=2, join_style=2)


# ---------------------------------------------------------------- place: street fittings

def place(cell):
    sf = surfaces(cell)
    bx = _bounds()
    inside = sbox(bx[0] + 1, bx[1] + 1, bx[2] - 1, bx[3] - 1)
    roads = _road_lines()
    bpolys = [(rec["id"], _poly(rec)) for rec in _records()]

    def z_at(x, y):
        g = float(ground(x, y))
        for k, dz in (("pavement", .13), ("path_paved", .13), ("steps", .13),
                      ("grass", .06), ("yard", .06), ("path_unpaved", .02)):
            q = sf.get(k)
            if q is not None and shapely.covers(q, Point(x, y)):
                return g + dz
        return g

    def free(x, y, pad=0):
        """not in a lane, not inside a building, inside the cell"""
        if not inside.buffer(-pad).covers(Point(x, y)):
            return False
        if R.in_lane(x, y, .3):
            return False
        for _, bp in bpolys:
            if shapely.covers(bp, Point(x, y)):
                return False
        return True

    def toward_road(x, y):
        best, bd = None, 1e18
        for ln in roads.values():
            q = nearest_points(Point(x, y), ln)[1]
            d = (q.x - x) ** 2 + (q.y - y) ** 2
            if d < bd:
                bd, best = d, q
        if best is None:
            return 0.0
        return math.degrees(math.atan2(best.y - y, best.x - x))

    # --- benches on the pavement of the three streets people actually walk
    placed = []
    for name, fracs in (("Искър", (.30, .62)), ("Петър Дипларов", (.35,)), ("Висока ела", (.45,))):
        ln = roads.get(name)
        if ln is None:
            continue
        for f in fracs:
            r = rng(name, "bench")
            p = ln.interpolate(f * ln.length)
            q = ln.interpolate(min(f * ln.length + 1.0, ln.length))
            dx, dy = q.x - p.x, q.y - p.y
            nl = math.hypot(dx, dy) or 1.0
            side = 1 if r.random() < .5 else -1
            for off in (4.2, 4.8, 5.4, 6.0, 3.6):
                x, y = p.x - dy / nl * off * side, p.y + dx / nl * off * side
                if not free(x, y):
                    continue
                if not (sf.get("pavement") is not None and shapely.covers(sf["pavement"], Point(x, y))):
                    continue
                placed.append((x, y))
                yield "furniture/bench", x, y, z_at(x, y), toward_road(x, y), 1.0
                break

    # --- one rubbish point by each of three garage / shed clusters
    utils = sorted(rec["id"] for rec in _records() if classify.arch(rec) == "utility")
    for rid in utils[::max(1, len(utils) // 3)][:3]:
        rec = next(q for q in _records() if q["id"] == rid)
        r = rng(rid, "rubbish")
        e = _road_edge(rec)
        if e is None:
            continue
        mid, n, _ = _face_point(rec, e)
        x, y = mid[0] + n[0] * (e["road_dist"] * .55 + r.uniform(0, 1.5)), mid[1] + n[1] * (e["road_dist"] * .55 + r.uniform(0, 1.5))
        x, y = R.push_out(x, y, gap=.8)
        if not free(x, y):
            continue
        ang = toward_road(x, y) + 90
        yield "furniture/container_green", x, y, z_at(x, y), ang, 1.0
        ox, oy = -math.sin(math.radians(ang)) * 1.6, math.cos(math.radians(ang)) * 1.6
        if free(x + ox, y + oy):
            yield "furniture/bin_steel", x + ox, y + oy, z_at(x + ox, y + oy), ang, 1.0
        for k in range(2):
            tx = x + r.uniform(-1.4, 1.4)
            ty = y + r.uniform(-1.4, 1.4)
            if free(tx, ty):
                yield "furniture/trashbag", tx, ty, z_at(tx, ty), r.uniform(0, 360), r.uniform(.9, 1.1)

    # --- electricity cabinets by two houses on Искър
    houses = sorted(rec["id"] for rec in _records() if classify.arch(rec) == "house")
    isk = roads.get("Искър")
    if isk is not None:
        near = sorted(houses, key=lambda h: min(nearest_points(Point(*next(q["centre"] for q in _records() if q["id"] == h)), isk)[1].coords[0]))[:14]
        for rid in near[3:5]:
            rec = next(q for q in _records() if q["id"] == rid)
            r = rng(rid, "cabinet")
            e = _road_edge(rec)
            if e is None:
                continue
            mid, n, _ = _face_point(rec, e)
            x, y = mid[0] + n[0] * 1.6, mid[1] + n[1] * 1.6
            x, y = R.push_out(x, y, gap=.5)
            if not free(x, y):
                continue
            yield "furniture/cabinet", x, y, z_at(x, y), math.degrees(math.atan2(-n[0], -n[1])) + 180, 1.0

    # --- two hydrants near the two street junctions of the quarter
    for name, f in (("Искър", .97), ("Висока ела", .04)):
        ln = roads.get(name)
        if ln is None:
            continue
        p = ln.interpolate(f * ln.length)
        q = ln.interpolate(min(max(f * ln.length - 1.0, 0), ln.length))
        dx, dy = p.x - q.x, p.y - q.y
        nl = math.hypot(dx, dy) or 1.0
        for off in (4.0, 4.6, 5.2):
            x, y = p.x - dy / nl * off, p.y + dx / nl * off
            if free(x, y):
                yield "furniture/hydrant", x, y, z_at(x, y), toward_road(x, y), 1.0
                break