"""Cell c05_-10 — the villa quarter of Kinotsentr III (streets 732-ра, Калоянова крепост, Подграмада).

What the shared modules leave empty here, a person from the quarter would fill:
worn gravel paths from every house door to the street, gravel pads in front of the
garage doors, clothes lines in the side yards, two fenced kitchen gardens on the
open grass, benches and waste containers where the paths meet the street, cars
parked in the yards instead of on the kerb, and a concrete apron with a ladder
round the back-yard pool. Heights always from ground(x, y); nothing in a lane,
nothing inside a building, nothing outside the cell box."""
import math
import numpy as np
import shapely
from shapely.geometry import Point, Polygon
from ks import D, ground, rng, surfaces
from ks import roads as R

CELL = "c05_-10"
PATH_W, PAD_W = 1.0, 2.4          # worn footway, garage yard
PATH_DZ = .14                     # just over the pavement (.13), a little over the grass (.06)
LINE_H = 2.0                      # clothes-line poles
GARDEN = (5.0, 3.0)               # kitchen-garden plot, m

_CARS = ["hatch", "saloon", "wagon", "logan", "compact", "merc", "punto", "suzuki", "tucson", "vaz", "hatch5", "minivan"]


def _polys(cell):
    out = []
    for b in D.in_cell("buildings", cell):
        out.append((b, Polygon(b["ring"])))
    return out


def _street_edge(b):
    """Free edge that faces a street within 18 m, the closest one; (mid, outward normal, road_dist)."""
    best = None
    for e in b["edges"]:
        if e["party"] > .5 or e.get("road_dist", 99) > 18: continue
        ring = b["ring"]; i = e["i"]
        p, q = ring[i], ring[(i + 1) % len(ring)]
        mid = ((p[0] + q[0]) / 2, (p[1] + q[1]) / 2)
        n = e["normal"]
        if best is None or e["road_dist"] < best[2]: best = (mid, n, e["road_dist"], e)
    return best


def _walk(d0, n, stop, x0, y0, x1, y1, cap):
    """Outward from the door until a lane, another building or the cap; returns the free end point."""
    end = d0
    for t in [i * .5 for i in range(1, int(cap / .5) + 1)]:
        pt = (d0[0] + n[0] * t, d0[1] + n[1] * t)
        if not (x0 + .5 < pt[0] < x1 - .5 and y0 + .5 < pt[1] < y1 - .5): break
        if any(poly.buffer(0).contains(Point(pt)) for _, poly in stop): break
        if R.in_lane(pt[0], pt[1]): break
        end = pt
    return end


def build(cell, m, lod):
    sf = surfaces(cell)
    x0, y0, x1, y1 = D.cells[cell]["bounds"]
    stop = _polys(cell)
    trees = [(p["x"], p["y"]) for p in D.points.get("tree", []) if p["cell"] == cell]
    tstr = shapely.STRtree(shapely.points(np.array(trees, float) if trees else np.array([[0.0, 9e9]])))

    # ---- worn paths and garage pads -------------------------------------------------
    for b, poly in stop:
        kind, area = b["kind"], b["area"]
        garage = kind == "garage"
        if not (garage or kind in ("house", "detached", "apartments") or (kind in ("yes", "industrial", "commercial") and area > 90)): continue
        se = _street_edge(b)
        if not se: continue
        mid, n, rd, e = se
        d0 = (mid[0] + n[0] * .15, mid[1] + n[1] * .15)
        r = rng(b["id"], "path")
        cap = min(rd + 6, 16) if not garage else 7
        end = _walk(d0, n, [(bb, pp) for bb, pp in stop if bb is not b], x0, y0, x1, y1, cap)
        if math.dist(d0, end) < 1.5: continue
        j = r.uniform(-.35, .35)
        midpt = (d0[0] + (end[0] - d0[0]) * .5 - n[1] * j, d0[1] + (end[1] - d0[1]) * .5 + n[0] * j)
        m.ribbon("gravel", [d0, midpt, end], PAD_W if garage else PATH_W, z=lambda xs, ys: ground(xs, ys) + PATH_DZ)

    if lod: return                                                              # far away: the paths are all this quarter needs

    # ---- clothes lines in the side yards --------------------------------------------
    n_lines = 0
    for b, poly in stop:
        if b["kind"] not in ("house", "detached") or n_lines >= 6: continue
        se = _street_edge(b)
        if not se: continue
        mid, n, rd, e = se
        r = rng(b["id"], "line")
        if r.random() > .22: continue
        ring = b["ring"]; i = e["i"]; p, q = ring[i], ring[(i + 1) % len(ring)]
        dx, dy = q[0] - p[0], q[1] - p[1]; L = math.hypot(dx, dy) or 1; dx, dy = dx / L, dy / L
        c = (mid[0] + n[0] * (4.5 + r.random() * 2), mid[1] + n[1] * (4.5 + r.random() * 2))
        half = 3.0
        a = (c[0] - dx * half, c[1] - dy * half); bpt = (c[0] + dx * half, c[1] + dy * half)
        if any(R.in_lane(*pt) or poly.buffer(.3).contains(Point(pt)) for pt in (a, bpt)): continue
        if any(tstr.query(Point(pt).buffer(1.2), predicate="intersects").size for pt in (a, bpt)): continue
        za, zb = ground(*a), ground(*bpt)
        for pt, z in ((a, za), (bpt, zb)):
            m.tube("wood", [(pt[0], pt[1], z - .1), (pt[0], pt[1], z + LINE_H)], .035, 5, "#7a6a52")
        for h, sag in ((LINE_H - .15, .10), (LINE_H - .55, .14)):
            pts = [(a[0] + (bpt[0] - a[0]) * f, a[1] + (bpt[1] - a[1]) * f,
                    za + (zb - za) * f + h - sag * math.sin(math.pi * f)) for f in (0, .25, .5, .75, 1)]
            m.tube("metal_dark", pts, .006, 4, "#4c4c4c")
        n_lines += 1

    # ---- two kitchen gardens on the open grass --------------------------------------
    cand = []
    for gx in range(int(x0) + 8, int(x1) - 8, 4):
        for gy in range(int(y0) + 8, int(y1) - 8, 4):
            pt = Point(gx, gy)
            if not (sf.get("grass") and sf["grass"].contains(pt)): continue
            if R.in_lane(gx, gy): continue
            if any(poly.buffer(2.5).contains(pt) for _, poly in stop): continue
            if tstr.query(pt.buffer(2.0), predicate="intersects").size: continue
            cand.append((gx, gy))
    r = rng(cell, "garden")
    for _ in range(2):
        if not cand: break
        gx, gy = cand.pop(r.randrange(len(cand)))
        w, d = GARDEN
        ring = [(gx - w / 2, gy - d / 2), (gx + w / 2, gy - d / 2), (gx + w / 2, gy + d / 2), (gx - w / 2, gy + d / 2)]
        m.polygon("soil", ring, z=lambda xs, ys: ground(xs, ys) + .10)
        per = ring + [ring[0]]
        for k in range(len(per) - 1):
            a, bpt = per[k], per[k + 1]
            n = max(2, int(math.dist(a, bpt) / 1.2))
            for s in range(n + 1):
                f = s / n; px, py = a[0] + (bpt[0] - a[0]) * f, a[1] + (bpt[1] - a[1]) * f
                if k == 0 and .3 < f < .7: continue                             # gate gap on one side
                m.box("wood", (px, py, ground(px, py) + .45), (.06, .06, .95), 0, "#8a7a5e")
            for h in (.45, .8):
                pts = [(a[0], a[1], ground(*a) + h), ((a[0] + bpt[0]) / 2, (a[1] + bpt[1]) / 2, ground((a[0] + bpt[0]) / 2, (a[1] + bpt[1]) / 2) + h - .05), (bpt[0], bpt[1], ground(*bpt) + h)]
                m.tube("metal_dark", pts, .005, 4, "#565656")

    # ---- the back-yard pool: concrete apron and a ladder ----------------------------
    water = sf.get("water")
    if water is not None and not water.is_empty:
        apr = water.buffer(1.0)
        ring = list(apr.exterior.coords)[:-1]
        holes = [list(h.coords)[:-1] for h in apr.interiors] or [list(water.exterior.coords)[:-1]]
        m.polygon("paving", ring, z=lambda xs, ys: ground(xs, ys) + .12, holes=holes)
        wx, wy = water.representative_point().coords[0]
        hx, hy = (-612.0, -3446.0)                                              # step towards the houses
        dx, dy = hx - wx, hy - wy; L = math.hypot(dx, dy) or 1; dx, dy = dx / L, dy / L
        e = water.exterior.interpolate(water.exterior.project(Point(hx, hy)))
        za = ground(e.x, e.y)
        for s in (-.25, .25):
            px, py = e.x - dy * s, e.y + dx * s
            m.tube("metal", [(px, py, za - .55), (px, py, za + .45)], .025, 6, "#9a9c9e")
        for h in (.15, -.15, -.45):
            m.tube("metal", [(e.x - dy * .25, e.y + dx * .25, za + h), (e.x + dy * .25, e.y - dx * .25, za + h)], .02, 6, "#9a9c9e")


def place(cell):
    """Benches and bins where the paths meet the street, cars in the yards, containers at the corner."""
    sf = surfaces(cell)
    x0, y0, x1, y1 = D.cells[cell]["bounds"]
    trees = [(p["x"], p["y"]) for p in D.points.get("tree", []) if p["cell"] == cell]
    tstr = shapely.STRtree(shapely.points(np.array(trees, float) if trees else np.array([[0.0, 9e9]])))
    stop = _polys(cell)
    pav = sf.get("pavement")

    def free(x, y, gap=.6):
        pt = Point(x, y)
        if not (x0 + gap < x < x1 - gap and y0 + gap < y < y1 - gap): return False
        if R.in_lane(x, y): return False
        if any(poly.contains(pt) for _, poly in stop): return False
        return True

    # ---- benches under the trees beside the pavement
    got = 0
    for tx, ty in trees:
        if got >= 3: break
        if not (x0 < tx < x1 and y0 < ty < y1): continue
        if pav is None or not pav.buffer(8).contains(Point(tx, ty)): continue
        r = rng(tx, ty, "bench")
        if r.random() > .5: continue
        # stand 2 m from the trunk, on the pavement side, facing the street
        for ang in range(0, 360, 45):
            a = math.radians(ang)
            bx, by = tx + 2.0 * math.cos(a), ty + 2.0 * math.sin(a)
            if not free(bx, by, 1.2): continue
            on_pav = bool(pav is not None and pav.contains(Point(bx, by)))
            if not on_pav and r.random() < .8: continue
            z = ground(bx, by) + (.13 if on_pav else 0)
            yield "furniture/bench", bx, by, z, ang + 180, .95 + .1 * r.random()
            got += 1
            break

    # ---- waste containers at the two street corners people use
    for cx, cy in ((-797, -3434), (-726, -3424)):
        for k in range(2):
            px, py = cx + k * 2.6, cy + (1.1 if k else 0)
            if not free(px, py, .8): continue
            yield "furniture/container", px, py, ground(px, py), rng(px, py, "cont").uniform(0, 20), 1.0

    # ---- cars in the yards, in front of the garage doors and beside a few houses
    n = 0
    for b, poly in stop:
        if n >= 6: break
        r = rng(b["id"], "car")
        if b["kind"] == "garage":
            if r.random() < .3: continue
            se = _street_edge(b)
            if not se: continue
            mid, nn, rd, e = se
            cx, cy = mid[0] + nn[0] * 3.0, mid[1] + nn[1] * 3.0
            rot = math.degrees(math.atan2(nn[1], nn[0])) + 90
        else:
            if r.random() > .18: continue
            se = _street_edge(b)
            if not se: continue
            mid, nn, rd, e = se
            ring = b["ring"]; i = e["i"]; p, q = ring[i], ring[(i + 1) % len(ring)]
            dx, dy = q[0] - p[0], q[1] - p[1]; L = math.hypot(dx, dy) or 1; dx, dy = dx / L, dy / L
            cx, cy = mid[0] + nn[0] * 4.0 + dx * 2.2, mid[1] + nn[1] * 4.0 + dy * 2.2
            rot = math.degrees(math.atan2(dy, dx))
        if not free(cx, cy, .8): continue
        if tstr.query(Point(cx, cy).buffer(1.4), predicate="intersects").size: continue
        yield "vehicles/" + _CARS[r.randrange(len(_CARS))], cx, cy, ground(cx, cy), rot, 1.0
        n += 1