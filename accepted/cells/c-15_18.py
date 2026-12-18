"""c-15_18: the old village core of Suhodol east of the Ring road: small houses with
yards, wire fences, clothes lines and worn dirt paths between them; a shop block on
Суходолска; garages and sheds along 3-ти март. Lod 0 only; lod 1 draws nothing."""
import math
import numpy as np
import shapely
from shapely.geometry import LineString, Point, Polygon, box as SBox
from shapely.ops import nearest_points
from ks import D, ground, rng, surfaces
from ks import roads as R

KINDS = ("primary", "secondary", "tertiary", "residential", "service", "track")


def _poly(b):
    return Polygon(b["ring"])


def _roadbuf(cell, extra=1.3):
    g = [LineString(q["pts"]).buffer(q.get("width", 6) / 2 + extra) for q in D.in_cell("roads", cell) if q["kind"] in KINDS]
    return shapely.union_all(g) if g else Point(1e7, 1e7)


def _others(cell, skip=()):
    near = SBox(*D.cells[cell]["bounds"]).buffer(30)
    g = [_poly(b) for b in D.buildings if b["id"] not in skip and _poly(b).intersects(near)]
    return shapely.union_all(g) if g else Point(1e7, 1e7)


def _samples(pts, step):
    g = LineString(pts)
    n = max(1, int(g.length / step))
    return [g.interpolate(t / n) for t in range(n + 1)]


def _fence(m, pts, hg=1.05):
    """village wire fence: thin metal posts, three wires, follows the ground"""
    if len(pts) < 2:
        return
    P = _samples(pts, 2.6)
    for p in P:
        z = ground(p.x, p.y)
        m.box("metal", (p.x, p.y, z + hg / 2 - .05), (.07, .07, hg), color="#807d75", bottom=False)
    for h in (.38, .72, 1.02):
        for a, b in zip(P, P[1:]):
            m.tube("metal_dark", [(a.x, a.y, ground(a.x, a.y) + h), (b.x, b.y, ground(b.x, b.y) + h)], .009, 3)


def _fence_run(m, run, others):
    """one fence run: the straight chord may cut a neighbour, so draw only the
    parts that stand clear of every building footprint"""
    ls = LineString(run).difference(others.buffer(.9))
    for part in getattr(ls, "geoms", [ls]):
        if part.geom_type != "LineString" or part.length < 2.0:
            continue
        _fence(m, list(part.coords))


def _clothesline(m, x, y, ang, ln=5.0):
    """two wooden posts and a sagging line between them"""
    c, s = math.cos(math.radians(ang)), math.sin(math.radians(ang))
    ax, ay = x - c * ln / 2, y - s * ln / 2
    bx, by = x + c * ln / 2, y + s * ln / 2
    za, zb = ground(ax, ay), ground(bx, by)
    for px, py, pz in ((ax, ay, za), (bx, by, zb)):
        m.tube("wood", [(px, py, pz - .1), (px, py, pz + 1.5)], .045, 5, "#8a7a62")
    mid = ((ax + bx) / 2, (ay + by) / 2, (za + zb) / 2 + 1.36)
    m.tube("flat", [(ax, ay, za + 1.45), mid, (bx, by, zb + 1.45)], .008, 3, "#c9c4b8")


def _plot(cell, b, roadbuf, others):
    fp = _poly(b)
    plot = fp.buffer(2.9, join_style=2).intersection(SBox(*D.cells[cell]["bounds"]))
    free = plot.difference(roadbuf).difference(others.buffer(.7))
    return fp, plot, (free if not free.is_empty and free.area > 10 else None)


def _garden(m, cell, b, roadbuf, others):
    """one house plot: wire fence on the open sides and a worn dirt path to the gate"""
    fp, plot, free = _plot(cell, b, roadbuf, others)
    if free is None:
        return
    ring = list(plot.exterior.coords)[:-1]
    keep = [p for p in ring if free.covers(Point(p))]
    if len(keep) < 3:
        return
    idx = {tuple(np.round(p, 3)): i for i, p in enumerate(ring)}
    runs, cur = [], [keep[0]]
    for p in keep[1:]:
        if idx[tuple(np.round(p, 3))] - idx[tuple(np.round(cur[-1], 3))] == 1:
            cur.append(p)
        else:
            if len(cur) > 1:
                runs.append(cur)
            cur = [p]
    if len(cur) > 1:
        runs.append(cur)
    pav = surfaces(cell).get("pavement")
    if pav is not None and runs:
        # the pavement-side edge is fenced by ground/barriers already; no double fence
        runs = [q for q in runs if LineString(q).distance(pav) > 3.0]
    if not runs:
        return
    for run in runs:
        _fence_run(m, run, others)
    # a clothes line a couple of metres inside the longest fenced side,
    # both posts kept clear of every wall
    if rng(b["id"], "line").random() < .75:
        run = max(runs, key=lambda q: LineString(q).length)
        mid = LineString(run).interpolate(.5)
        ang = math.degrees(math.atan2(run[-1][1] - run[0][1], run[-1][0] - run[0][0]))
        dx, dy = fp.centroid.x - mid.x, fp.centroid.y - mid.y
        n = math.hypot(dx, dy) or 1.0
        rr = rng(b["id"], "garden")
        cx, cy = mid.x + dx / n * 1.8, mid.y + dy / n * 1.8
        ln = rr.uniform(4.0, 5.5)
        for da in (0, 90, 45, 135):
            a = math.radians(ang + da)
            p1 = (cx - math.cos(a) * ln / 2, cy - math.sin(a) * ln / 2)
            p2 = (cx + math.cos(a) * ln / 2, cy + math.sin(a) * ln / 2)
            if free.covers(Point(*p1)) and free.covers(Point(*p2)):
                _clothesline(m, cx, cy, ang + da, ln)
                break
    # worn dirt path from the house wall to the middle of the closest fenced side
    if runs:
        side = min(runs, key=lambda run: LineString(run).distance(fp.centroid))
        g = LineString(side).interpolate(.5)
        p0 = nearest_points(Point(g.x, g.y), fp)[1]
        ln = LineString([p0.coords[0], (g.x, g.y)])
        if ln.length >= 1.6:
            a = ln.interpolate(.9)                   # start clear of the concrete apron
            e = ln.interpolate(ln.length - .3)       # stop short of the fence
            m.drape("soil", LineString([(a.x, a.y), (e.x, e.y)]).buffer(.7, cap_style=2), .09, 2.0)


def _car_spot(free):
    op = free.buffer(-1.6)
    if op.is_empty or op.area < 9:
        return None
    return op.representative_point()


def _village(cell, b):
    kind = (b.get("kind") or "").lower()
    return kind in ("house", "yes") and b["levels"] <= 2 and 30 <= b["area"] < 320 and b["centre"][0] < -4700


# ------------------------------------------------------------------ build
def build(cell, m, lod):
    if lod > 0:
        return
    roadbuf, others = _roadbuf(cell), _others(cell)
    for b in D.in_cell("buildings", cell):
        if _village(cell, b):
            _garden(m, cell, b, roadbuf, others)


# ------------------------------------------------------------------ place
def place(cell):
    roadbuf, others = _roadbuf(cell), _others(cell)
    cars = ["hatch", "logan", "wagon", "compact", "merc", "suzuki"]
    i = 0
    for b in D.in_cell("buildings", cell):
        if not _village(cell, b):
            continue
        r = rng(b["id"], "car")
        if r.random() >= .5:
            continue
        fp, plot, free = _plot(cell, b, roadbuf, others)
        p = _car_spot(free) if free else None
        if p is None:
            continue
        i += 1
        yield "vehicles/" + cars[i % len(cars)], p.x, p.y, ground(p.x, p.y), r.uniform(0, 180), 1.0
    # waste containers and a bag beside the bus-stop shelters, never in a lane
    rb = rng(cell, "bin")
    x0, y0, x1, y1 = D.cells[cell]["bounds"]
    for p in D.points.get("bus_stop", []):
        if p.get("cell") != cell or p.get("tags", {}).get("shelter") != "yes":
            continue
        spot = None
        for d in (3.2, 4.6, 6.0):
            for a in range(0, 360, 45):
                cx = p["x"] + d * math.cos(math.radians(a))
                cy = p["y"] + d * math.sin(math.radians(a))
                if not (x0 + 1 < cx < x1 - 1 and y0 + 1 < cy < y1 - 1):
                    continue
                q = Point(cx, cy)
                if roadbuf.contains(q) or others.contains(q):
                    continue
                spot = (cx, cy)
                break
            if spot:
                break
        if spot is None:
            continue
        x, y = spot
        yield "furniture/container", x, y, ground(x, y), rb.uniform(0, 20), 1.0
        bx, by = x - 1.2, y + .6
        if not (roadbuf.contains(Point(bx, by)) or others.contains(Point(bx, by))):
            yield "furniture/trashbag", bx, by, ground(bx, by), rb.uniform(0, 360), 1.0