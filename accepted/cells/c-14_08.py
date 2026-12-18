"""c-14_08: the Гorna баня cemetery park and the gravel village streets around it.

The cemetery (Гробищен парк "Горна баня") is a bare lawn in the data: it gets a gravel
path ring, a main walk with cross paths, ranks of headstones, cypresses on the paths and
a few benches. The house yards get worn paths from the door to the street and clothes
lines in the back yard; benches under the mapped trees.
"""
import math
import numpy as np
from shapely.geometry import Polygon, LineString, Point
from shapely.ops import unary_union
import shapely
from ks import D, ground, rng, Mesh, Wall
from ks import roads as R
from props.furniture import PROPS as FUR

CEM = Polygon([(-4604, 34), (-4565, 42), (-4534, 51), (-4521, 58), (-4533, 64),
               (-4570, 90), (-4603, 111), (-4609, 89), (-4610, 71)])

# main walk through the cemetery, west end to the east tip
MAIN = [(-4600, 66), (-4580, 68), (-4560, 66), (-4540, 62), (-4527, 57)]
# cross paths north-south
CROSS = [[(-4585, 44), (-4585, 92)], [(-4555, 45), (-4555, 78)], [(-4596, 40), (-4596, 100)]]

# muted marble / granite tones of a Bulgarian groben park
STONE = ["#e6e3da", "#cfccc3", "#b6b3aa", "#8f8d85", "#d9d2c6", "#6d6b66"]


def _cem(cell):
    """The cemetery clipped to this cell's box."""
    return CEM.intersection(shapely.box(*D.cells[cell]["bounds"]))


def _paths(cem):
    """(main walk, cross paths, ring band) as gravel areas inside the fence."""
    inner = cem.buffer(-2.0)
    main = LineString(MAIN).buffer(1.35, cap_style=2).intersection(inner)
    cross = unary_union([LineString(c).buffer(1.0, cap_style=2).intersection(inner) for c in CROSS])
    ring = cem.buffer(-1.2).difference(cem.buffer(-3.0))
    return main, cross, ring


def build(cell, m, lod):
    if lod > 1:
        return
    cem = _cem(cell)
    main, cross, ring = _paths(cem)
    inner = cem.buffer(-3.4)
    # ---- hedge along the park edge, the way a groben park is enclosed;
    # the ground falls ~5 m west to east, so the hedge goes in chunks that follow it
    out_ring = list(cem.buffer(-0.35).exterior.coords)[:-1]
    for a, b in zip(out_ring, out_ring[1:]):
        n = max(1, int(math.hypot(b[0] - a[0], b[1] - a[1]) // 6))
        for i in range(n):
            x0, y0 = a[0] + (b[0] - a[0]) * i / n, a[1] + (b[1] - a[1]) * i / n
            x1, y1 = a[0] + (b[0] - a[0]) * (i + 1) / n, a[1] + (b[1] - a[1]) * (i + 1) / n
            cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
            zg = ground(cx, cy)
            m.box("hedge", (cx, cy, zg + 0.55),
                  (math.hypot(x1 - x0, y1 - y0) + 0.2, 0.7, 1.5),
                  math.degrees(math.atan2(y1 - y0, x1 - x0)), "#75835a")
    # ---- gravel paths, a little above the grass they stand on
    m.drape("gravel", ring, 0.10, 4, "#d6d1c8")
    m.drape("gravel", main, 0.10, 4, "#dad5cb")
    if not cross.is_empty:
        m.drape("gravel", cross, 0.10, 4, "#d2cdc4")
    if lod:
        return
    # ---- headstones: neat ranks of upright slabs parallel to the main walk
    r = rng(cell, "cem")
    ln = LineString(MAIN).intersection(cem.buffer(-1.0))
    placed = 0
    for side in (1, -1):
        for off in (2.9, 4.5, 6.1, 7.7, 9.3, 10.9):
            s = 2.5
            while s < ln.length - 2.0 and placed < 780:
                p = ln.interpolate(s)
                q = ln.interpolate(min(s + 1.0, ln.length))
                d = np.array([q.x - p.x, q.y - p.y]); d /= (np.hypot(*d) or 1)
                nrm = np.array([-d[1], d[0]]) * side
                x, y = p.x + nrm[0] * off, p.y + nrm[1] * off
                s += 1.02 + r.uniform(-0.04, 0.04)
                pt = Point(x, y)
                if not inner.contains(pt):
                    continue
                if main.distance(pt) < 1.9 or (not cross.is_empty and cross.distance(pt) < 1.3):
                    continue
                h = 0.78 + r.random() * 0.24
                wdt = 0.55 + r.random() * 0.12
                rot = math.degrees(math.atan2(d[1], d[0])) + r.uniform(-1.5, 1.5)
                zg = ground(x, y)
                col = r.choice(STONE)
                m.box("tiles", (x, y, zg + h / 2 + 0.02), (wdt, 0.11, h), rot, col)   # polished slab
                m.box("stone", (x, y, zg + 0.02), (wdt + 0.14, 0.26, 0.16), rot, "#b9b5aa")  # grave border
                if r.random() < 0.10:                                   # a small cross on some older stones
                    m.box("tiles", (x, y, zg + h + 0.17), (0.06, 0.06, 0.34), rot, col)
                    m.box("tiles", (x, y, zg + h + 0.24), (0.26, 0.06, 0.06), rot, col)
                placed += 1
    # ---- house yards: worn path door -> street, clothes line in the back yard
    B = D.in_cell("buildings", cell)
    pol = [Polygon(b["ring"]) for b in B]
    for b in B:
        if b.get("kind") not in ("house", "yes"):
            continue
        rr = rng(b["id"], "yard")
        ed = [e for e in b.edges if e.get("road_dist", 99) < 16 and e["party"] < .5]
        if not ed:
            continue
        e = min(ed, key=lambda t: t["road_dist"])
        i = e["i"]; p, q = b.ring[i], b.ring[(i + 1) % len(b.ring)]
        d = np.array(q) - np.array(p); L = float(np.hypot(*d)); d /= L
        nrm = np.array([d[1], -d[0]])                                  # outline ccw -> outward
        start = np.array(p) + d * (L * 0.5)
        ln_len = min(max(e["road_dist"] - 1.5, 2.0), 8.0)
        end = start + nrm * ln_len
        mid = (start + end) / 2
        free = (not any(R.in_lane(q[0], q[1], 0.4) for q in (mid, end))
                and all(not g.contains(Point(q[0], q[1])) for g in pol for q in (mid, end)))
        if free:
            m.ribbon("gravel", [start, end], 0.8, lambda a, bb: ground(a, bb) + 0.07, "#b7ab97")
        if rr.random() < 0.30:                                        # clothes line behind the house
            depth = -min((np.array(pt) - start) @ nrm for pt in b.ring)
            c = start + nrm * (-(depth + 2.4)) + d * rr.uniform(-2, 2)
            pts = [c, c + d * 1.7, c - d * 1.7]
            if all(not g.contains(Point(q[0], q[1])) for g in pol for q in pts) \
               and not any(R.in_lane(q[0], q[1], 0.4) for q in pts):
                ang = math.degrees(math.atan2(d[1], d[0]))
                for t in (-1.6, 1.6):
                    pp = c + d * t
                    zg = ground(pp[0], pp[1])
                    m.box("wood", (pp[0], pp[1], zg + 1.0), (0.08, 0.08, 2.0), ang, "#8a7a68")
                m.tube("rail", [(c[0] - d[0] * 1.6, c[1] - d[1] * 1.6, ground(c[0], c[1]) + 1.95),
                                (c[0] + d[0] * 1.6, c[1] + d[1] * 1.6, ground(c[0], c[1]) + 1.95)], 0.01, 4)
    # ---- benches under a few mapped trees
    trees = [p for p in D.points.get("tree", []) if p.get("cell") == cell]
    r2 = rng(cell, "bench")
    for p in trees:
        if r2.random() > 0.10:
            continue
        # stand beside the trunk, on the side away from the nearest house
        near = min(pol, key=lambda g: g.distance(Point(p["x"], p["y"]))) if pol else None
        cx, cy = (near.centroid.x, near.centroid.y) if near is not None else (p["x"], p["y"] - 1)
        vx, vy = p["x"] - cx, p["y"] - cy
        vl = math.hypot(vx, vy) or 1
        x, y = p["x"] + vx / vl * 1.3, p["y"] + vy / vl * 1.3
        if R.in_lane(x, y, 0.4) or cem.contains(Point(x, y)) or any(g.distance(Point(x, y)) < 0.8 for g in pol):
            continue
        z = ground(x, y) + 0.06
        bm = Mesh(); FUR["bench_iron"](bm, 0); m.add(bm, (x, y, z), r2.uniform(0, 360))


def place(cell):
    """Cypresses around the cemetery paths and a few benches on the main walk."""
    cem = _cem(cell)
    r = rng(cell, "cypress")
    ext = cem.buffer(-2.4).exterior
    n = max(8, int(ext.length / 14))
    for i in range(n):
        p = ext.interpolate(i / n, normalized=True)
        x, y = p.x + r.uniform(-0.6, 0.6), p.y + r.uniform(-0.6, 0.6)
        if R.in_lane(x, y, 0.4):
            q = R.push_out(x, y, 0.8)
            if q is None:
                continue
            x, y = q
        yield "trees/thuja", x, y, ground(x, y), r.uniform(0, 360), r.uniform(1.3, 2.2)
    # a few broadleaf trees in the open lawn beyond the headstone ranks
    inner2 = cem.buffer(-5.5)
    main = LineString(MAIN)
    crs = unary_union([LineString(c) for c in CROSS])
    x0, y0, x1, y1 = inner2.bounds
    for i in range(14):
        x, y = r.uniform(x0, x1), r.uniform(y0, y1)
        pt = Point(x, y)
        if not inner2.contains(pt) or main.distance(pt) < 12.5 or crs.distance(pt) < 2.5:
            continue
        yield r.choice(["trees/maple", "trees/fruit"]), x, y, ground(x, y), \
            r.uniform(0, 360), r.uniform(0.5, 0.8)
    for s in (0.25, 0.5, 0.75):
        p = LineString(MAIN).interpolate(s, normalized=True)
        qx, qy = p.x, p.y - 2.0
        if not R.in_lane(qx, qy, 0.4):
            yield "furniture/bench_iron", qx, qy, ground(qx, qy) + 0.06, 90, 1.0