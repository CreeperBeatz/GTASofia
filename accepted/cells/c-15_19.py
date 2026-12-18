"""c-15_19: the south end of the Suhodol village strip: four old houses with wire-fenced
yards, clothes lines and worn dirt paths on the grass west of the Ring road; north of them
the industrial pad with the shop, its sheds and a few parked cars. The track along the top
of the cell stays clear. Lod 0 only; lod 1 draws nothing."""
import math
import numpy as np
import shapely
from shapely.geometry import LineString, Point, Polygon, box as SBox
from shapely.ops import nearest_points
from ks import D, ground, rng, surfaces

KINDS = ("primary", "secondary", "tertiary", "residential", "service", "track")
VILLAGE = ("m1524922220", "m1525922221", "m1525722232", "w521720294")
CARS = ["punto", "compact", "hatch", "hatch5", "logan", "suzuki", "saloon", "wagon", "merc", "tucson", "vaz", "taxi"]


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


def _clothesline(m, x, y, ang, ln=4.5):
    """two wooden posts and a sagging line between them"""
    c, s = math.cos(math.radians(ang)), math.sin(math.radians(ang))
    ax, ay = x - c * ln / 2, y - s * ln / 2
    bx, by = x + c * ln / 2, y + s * ln / 2
    za, zb = ground(ax, ay), ground(bx, by)
    for px, py, pz in ((ax, ay, za), (bx, by, zb)):
        m.tube("wood", [(px, py, pz - .1), (px, py, pz + 1.5)], .045, 5, "#8a7a62")
    mid = ((ax + bx) / 2, (ay + by) / 2, (za + zb) / 2 + 1.36)
    m.tube("flat", [(ax, ay, za + 1.45), mid, (bx, by, zb + 1.45)], .008, 3, "#c9c4b8")


def _runs_of(plot, free):
    """contiguous stretches of the plot edge that stand on free ground -> fence runs"""
    ring = list(plot.exterior.coords)[:-1]
    keep = [p for p in ring if free.covers(Point(p))]
    if len(keep) < 3:
        return []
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
    return runs


# ------------------------------------------------------------------ build
def build(cell, m, lod):
    if lod > 0:
        return
    roadbuf, others = _roadbuf(cell), _others(cell)
    bounds = SBox(*D.cells[cell]["bounds"])
    pav = surfaces(cell).get("pavement")
    for b in D.in_cell("buildings", cell):
        if b["id"] not in VILLAGE:
            continue
        fp = _poly(b)
        plot = fp.buffer(2.9, join_style=2).intersection(bounds)
        free = plot.difference(roadbuf).difference(others.buffer(.7))
        if free.is_empty or free.area < 10:
            continue
        runs = _runs_of(plot, free)
        if pav is not None and runs:
            # the pavement-side edge is fenced by ground/barriers already; no double fence
            runs = [q for q in runs if LineString(q).distance(pav) > 3.0]
        if not runs:
            continue
        r = rng(b["id"], "garden")
        for run in runs:
            _fence_run(m, run, others)
        # a clothes line a couple of metres inside the longest fenced side,
        # both posts kept clear of every wall
        if r.random() < .8:
            run = max(runs, key=lambda q: LineString(q).length)
            mid = LineString(run).interpolate(.5)
            ang = math.degrees(math.atan2(run[-1][1] - run[0][1], run[-1][0] - run[0][0]))
            dx, dy = fp.centroid.x - mid.x, fp.centroid.y - mid.y
            n = math.hypot(dx, dy) or 1.0
            cx, cy = mid.x + dx / n * 1.8, mid.y + dy / n * 1.8
            ln = r.uniform(4.0, 5.5)
            for da in (0, 90, 45, 135):
                a = math.radians(ang + da)
                p1 = (cx - math.cos(a) * ln / 2, cy - math.sin(a) * ln / 2)
                p2 = (cx + math.cos(a) * ln / 2, cy + math.sin(a) * ln / 2)
                if free.covers(Point(*p1)) and free.covers(Point(*p2)):
                    _clothesline(m, cx, cy, ang + da, ln)
                    break
        # worn dirt path from the house wall to the middle of the closest fenced side
        side = min(runs, key=lambda run: LineString(run).distance(fp.centroid))
        g = LineString(side).interpolate(.5)
        p0 = nearest_points(Point(g.x, g.y), fp)[1]
        ln = LineString([p0.coords[0], (g.x, g.y)])
        if ln.length < 1.6:
            continue
        a = ln.interpolate(.9)                       # start clear of the concrete apron
        e = ln.interpolate(ln.length - .3)           # stop short of the fence
        m.drape("soil", LineString([(a.x, a.y), (e.x, e.y)]).buffer(.7, cap_style=2), .09, 2.0)


# ------------------------------------------------------------------ place
def place(cell):
    roadbuf, others = _roadbuf(cell), _others(cell)
    x0, y0, x1, y1 = D.cells[cell]["bounds"]
    r = rng(cell, "park")
    spots = []                                       # every object already placed

    def free_spot(x, y, rad, clear):
        """a point rad metres from (x, y), out of the lanes, out of the buildings and
        clear of everything already placed"""
        for _ in range(40):
            a = r.uniform(0, 360)
            d = r.uniform(rad[0], rad[1])
            cx, cy = x + d * math.cos(math.radians(a)), y + d * math.sin(math.radians(a))
            if not (x0 + 2.5 < cx < x1 - 2.5 and y0 + 2.5 < cy < y1 - 2.5):
                continue
            q = Point(cx, cy)
            if roadbuf.contains(q) or others.distance(q) < clear:
                continue
            if any(math.dist((cx, cy), s) < 3.4 for s in spots):
                continue
            return cx, cy
        return None

    def car(x, y, rad, clear=2.7, ang=None):
        s = free_spot(x, y, rad, clear)
        if s is None:
            return
        cx, cy = s
        spots.append(s)
        a = ang if ang is not None else r.uniform(0, 180)
        yield_ = ("vehicles/" + CARS[len(spots) % len(CARS)], cx, cy, ground(cx, cy), a + r.uniform(-10, 10), 1.0)
        return yield_

    out = []
    # cars in the village yards
    for b in D.in_cell("buildings", cell):
        if b["id"] in VILLAGE and r.random() < .55:
            c = _poly(b).centroid
            o = car(c.x, c.y, (3.5, 9.0))
            if o:
                out.append(o)
    # parking by the shop and by the transport shed
    for _ in range(4):
        o = car(-4707, 2297, (5.0, 15.0), clear=3.4)
        if o:
            out.append(o)
    for _ in range(2):
        o = car(-4790, 2252, (4.0, 12.0))
        if o:
            out.append(o)
    # a waste container at the back of the shop
    s = free_spot(-4711, 2291, (3.0, 8.0), 2.6)
    if s:
        spots.append(s)
        out.append(("furniture/container", s[0], s[1], ground(*s), r.uniform(0, 30), 1.0))
    for o in out:
        yield o