"""c58_-15 (Gorublyane North, streets Poruchik Moroz / Preslav): the hand-made details
the generic modules leave empty - worn footpaths and gravel drives across the front
yards, the few benches, bins and waste containers where people actually stop.

Everything drapes on the terrain: paths sit 9 cm above ground (on top of the yard
grass at 6 cm, under the pavement at 13 cm, so they never flicker and they disappear
under the pavement instead of crossing it in mid-air).
"""
import math
import numpy as np
import shapely
from shapely.geometry import Point
from ks import D, ground, rng, surfaces
from ks import roads as R

# --- sizes in metres
PATH_W = (1.1, 1.5)          # worn footpath width range
DRIVE_W = 3.0                # garage / car drive
PATH_DZ = 0.09               # above terrain: over yard grass (0.06), under pavement (0.13)
WALK_STEP = 0.75
WALK_MAX = 34.0
CONTAINER_Z = 0.02
BENCH_DZ = 0.02

def _mid(b, i):
    R = b["ring"]; j = (i + 1) % len(R)
    return ((R[i][0] + R[j][0]) / 2, (R[i][1] + R[j][1]) / 2)


SKIP_KIND = {"garage", "garages", "shed", "warehouse", "industrial", "construction",
             "roof", "greenhouse", "carport", "static_caravan", "toilets"}


def _frame(cell):
    """Lane and pavement polygons around this cell (roads are whole, they leave the square)."""
    near = shapely.box(*D.cells[cell]["bounds"]).buffer(30)
    lanes = []
    for r in R.drivable():
        if r.get("tunnel") or r.get("bridge"):
            continue
        ln = R.line(r)
        if ln.intersects(near):
            lanes.append(ln.buffer(r["width"] / 2 - .1, cap_style=2))
    lane = shapely.union_all(lanes) if lanes else shapely.Point(1e7, 1e7)
    sf = surfaces(cell)
    pav = sf.get("pavement") or shapely.Point(1e7, 1e7)
    near = shapely.box(*D.cells[cell]["bounds"]).buffer(30)
    hs = shapely.union_all([b.poly().buffer(-.3) for b in D.buildings if b.poly().intersects(near)]
                           or [shapely.Point(1e7, 1e7)])
    return lane, pav, D.cells[cell]["bounds"], hs


def _walk(p, n, lane, pav, box, start=1.0):
    """From p along n: the first point that touches pavement or the traffic lane;
    never leaves this cell's box (the neighbour agent draws its own paths there)."""
    t = start
    last = None
    while t < WALK_MAX:
        q = (p[0] + n[0] * t, p[1] + n[1] * t)
        if q[0] < box[0] + .5 or q[1] < box[1] + .5 or q[0] > box[2] - .5 or q[1] > box[3] - .5:
            return last
        if lane.contains(Point(q)):
            return last if last else q
        if pav.contains(Point(q)):
            return q
        last = q
        t += WALK_STEP
    return last


def build(cell, m, lod):
    if lod:                                        # lod 1+: nothing, the ground reads fine from far
        return
    lane, pav, box, _hs = _frame(cell)
    r = rng(cell, "paths")
    for b in D.in_cell("buildings", cell):
        k = b["kind"]
        if k in SKIP_KIND or k == "yes":
            continue
        garage = k in ("garage", "garages")
        if not garage and (b.get("levels") or 1) > 4:
            continue
        edges = sorted([e for e in b["edges"] if e["party"] <= .5 and e["len"] >= 4],
                       key=lambda e: e.get("road_dist", 99))
        for e in edges[:2 if not garage else 1]:
            p = _mid(b, e["i"])
            n = e["normal"]
            end = _walk(p, n, lane, pav, box, start=1.2 if garage else 0.8)
            if not end or math.dist(p, end) < 2.5:
                continue
            w = DRIVE_W if garage else r.uniform(*PATH_W)
            mat = "gravel" if (garage or r.random() < .45) else "soil"
            tint = None if mat == "gravel" else r.choice(["#d8d1c6", "#cfc7ba", "#ded7cc"])
            m.ribbon(mat, [p, end], w, lambda xs, ys: ground(xs, ys) + PATH_DZ, color=tint)
            m.cover(b["id"])
    _yards(cell, m, lane, pav, r)


def _yards(cell, m, lane, pav, r):
    """A little life in the front yards: a paved slab by a few doors, a sand box or two,
    low beds of dry grass where the soil is worn to nothing."""
    for b in D.in_cell("buildings", cell):
        if b["kind"] in SKIP_KIND or b["kind"] == "yes":
            continue
        if r.random() > .30:
            continue
        i = min(range(len(b["ring"])), key=lambda k: b["edges"][k]["party"] if k < len(b["edges"]) else 9)
        e = b["edges"][i]
        if e["party"] > .5:
            continue
        p = _mid(b, i)
        n = e["normal"]
        q = (p[0] + n[0] * 2.6, p[1] + n[1] * 2.6)
        if lane.contains(Point(q)) or pav.contains(Point(q)) or shapely.Point(q).distance(shapely.Point(p)) < 2:
            continue
        d = 1.6 + r.uniform(0, .8)
        g = shapely.Point(q).buffer(d / 2, resolution=8)
        m.drape("paving_slab", g, PATH_DZ - .01, 2)
        m.cover(b["id"])


def place(cell):
    """Benches under the big street trees, bins and waste containers by the garage rows."""
    lane, pav, box, hs = _frame(cell)
    out = []
    trees = [p for p in D.points.get("tree", []) if p["cell"] == cell and (p.get("crown") or 0) >= 9]
    trees.sort(key=lambda p: -(p.get("crown") or 0))
    picked = []
    for t in trees:
        if len(picked) >= 4:
            break
        if any(math.dist((t["x"], t["y"]), q) < 45 for q in picked):
            continue
        picked.append((t["x"], t["y"]))
        rd = _road_dir(t["x"], t["y"])
        rp = _road_point(t["x"], t["y"])
        dx, dy = (rp[0] - t["x"], rp[1] - t["y"])
        L = math.hypot(dx, dy) or 1.0
        q = R.push_out(t["x"] + 1.7 * dx / L, t["y"] + 1.7 * dy / L)
        if not q:
            continue
        bx, by = q
        if lane.contains(Point(bx, by)) or hs.contains(Point(bx, by)):
            continue
        z = ground(bx, by) + (0.13 if pav.contains(Point(bx, by)) else BENCH_DZ)
        rd = _road_dir(bx, by)
        out.append(("furniture/bench", round(bx, 2), round(by, 2), round(z, 2), round(rd, 1), 1.0))
    # a bench on the pavement at each corner of the crossroads where two streets meet
    cross = None
    ins = [R.line(r) for r in D.in_cell("roads", cell) if r["kind"] not in ("footway", "steps", "cycleway", "rail_tram")]
    for a in range(len(ins)):
        for b in range(a + 1, len(ins)):
            pt = ins[a].intersection(ins[b])
            if not pt.is_empty:
                cross = (pt.x, pt.y)
    for rr in [r for r in R.drivable() if not r.get("tunnel")]:
        ln = R.line(rr)
        if cross is None or ln.distance(Point(*cross)) > 30:
            continue
        s = ln.project(Point(*cross))
        got = False
        for d in (12, 17, 22):
            for side in (1, -1):
                for off in (3.6, 4.0, 4.4):
                    p = ln.interpolate(min(max(s - d, 0), ln.length))
                    q2 = ln.interpolate(min(max(s - d + 6, 0), ln.length))
                    nrm = np.array([-(q2.y - p.y), q2.x - p.x])
                    nrm /= np.linalg.norm(nrm) or 1
                    q = (p.x + side * off * nrm[0], p.y + side * off * nrm[1])
                    if lane.contains(Point(q)) or hs.contains(Point(q)) or not pav.contains(Point(q)):
                        continue
                    if any(math.dist(q, o[1:3]) < 8 for o in out):
                        continue
                    a, b = ln.interpolate(max(s - d - 4, 0)), ln.interpolate(min(s - d + 4, ln.length))
                    rot = math.degrees(math.atan2(b.y - a.y, b.x - a.x))
                    if not got:
                        out.append(("furniture/bench", round(float(q[0]), 2), round(float(q[1]), 2),
                                    round(ground(q[0], q[1]) + 0.13, 2), round(rot, 1), 1.0))
                        got = True
    # waste containers: one group by each garage row, one at the Preslav house cluster
    gar = [b for b in D.in_cell("buildings", cell) if b["kind"] in ("garages", "garage")]
    seen = []
    for b in sorted(gar, key=lambda b: b["id"]):
        cx, cy = b["centre"]
        if any(math.dist((cx, cy), q) < 40 for q in seen):
            continue
        seen.append((cx, cy))
        q = _yard_edge((cx, cy), lane, pav, hs, box)
        if not q:
            continue
        bx, by = q
        z = ground(bx, by) + CONTAINER_Z
        out.append(("furniture/container", round(bx, 2), round(by, 2), round(z, 2),
                    round(_road_dir(bx, by), 1), 1.0))
        for dx, dy in ((1.5, .7), (-1.5, .7), (1.5, -.7), (-1.5, -.7), (.0, 1.5), (.0, -1.5)):
            if not hs.contains(Point(bx + dx, by + dy)) and not lane.contains(Point(bx + dx, by + dy)):
                out.append(("furniture/bin_steel", round(bx + dx, 2), round(by + dy, 2),
                            round(ground(bx + dx, by + dy) + CONTAINER_Z, 2),
                            round(_road_dir(bx, by), 1), 1.0))
                break
    return out


def _yard_edge(centre, lane, pav, hs, box):
    """A spot in the open yard near a building centre, out of the lane, off the pavement,
    not inside any building (this one or a neighbour's) and inside this cell."""
    best = None
    for a in range(0, 360, 30):
        for d in (6, 9, 12, 15, 18):
            q = (centre[0] + d * math.cos(math.radians(a)), centre[1] + d * math.sin(math.radians(a)))
            if q[0] < box[0] + 3 or q[1] < box[1] + 3 or q[0] > box[2] - 3 or q[1] > box[3] - 3:
                continue
            if lane.contains(Point(q)) or pav.contains(Point(q)) or hs.contains(Point(q)):
                continue
            best = q
            break
        if best:
            break
    return best


def _nearest_road(x, y):
    best, bd = None, 1e9
    for rr in R.drivable():
        ln = R.line(rr)
        d = ln.distance(Point(x, y))
        if d < bd:
            bd, best = d, ln
    return best


def _road_dir(x, y):
    """Direction of the nearest drivable road, degrees - benches and containers face it."""
    ln = _nearest_road(x, y)
    if ln is None:
        return 0.0
    s = ln.project(Point(x, y))
    p = ln.interpolate(s)
    q = ln.interpolate(min(s + 5, ln.length))
    return math.degrees(math.atan2(q.y - p.y, q.x - p.x))


def _road_point(x, y):
    ln = _nearest_road(x, y)
    p = ln.interpolate(ln.project(Point(x, y))) if ln is not None else None
    return (p.x, p.y) if p is not None else (x, y + 1)