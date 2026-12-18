"""c-15_17: the garage-and-warehouse belt at the south edge of Suhodol: the Фамоза
supermarket, the Киров works and two more warehouses on old asphalt, a row of garages and
the last village houses on 3-ти март with wire fences and clothes lines. Cars park where
the belt really parks: by the garages, in front of the shop and at the works. Lod 0 only;
lod 1 draws nothing."""
import math
import numpy as np
import shapely
from shapely.geometry import LineString, Point, Polygon, box as SBox
from ks import D, ground, rng, surfaces

KINDS = ("primary", "secondary", "tertiary", "residential", "service", "track")
VILLAGE = ("w176522698", "w532752032", "m1528921809", "m1528821897",
           "m1538321917", "m1539821835", "m1527421986", "m1528821992")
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
        if r.random() < .7:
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

    out = []

    def car(x, y, rad, clear=2.7, ang=None, name=None):
        s = free_spot(x, y, rad, clear)
        if s is None:
            return
        spots.append(s)
        a = ang if ang is not None else r.uniform(0, 180)
        out.append((name or "vehicles/" + CARS[len(spots) % len(CARS)],
                    s[0], s[1], ground(*s), a + r.uniform(-10, 10), 1.0))

    def prop(name, x, y, rad, clear):
        s = free_spot(x, y, rad, clear)
        if s is None:
            return
        spots.append(s)
        out.append((name, s[0], s[1], ground(*s), r.uniform(0, 180), 1.0))

    # cars by the garages on 3-ти март, nose to the sheds
    for gx, gy in ((-4796, 1954), (-4795, 1959), (-4795, 1894)):
        car(gx, gy, (2.0, 6.5), clear=2.3)
    # the Фамоза car park: a loose row in front of and beside the supermarket
    for _ in range(5):
        car(-4731, 1818, (5.0, 17.0), clear=3.4)
    # the Киров works and the second warehouse: workhorses and a van
    car(-4691, 1928, (5.0, 14.0), clear=3.2)
    car(-4686, 1940, (4.0, 12.0), clear=3.2, name="vehicles/ducato")
    car(-4655, 1975, (4.0, 12.0), clear=3.2)
    # one car in each village yard
    for b in D.in_cell("buildings", cell):
        if b["id"] in VILLAGE and r.random() < .45:
            c = _poly(b).centroid
            car(c.x, c.y, (3.0, 8.0), clear=2.5)
    # waste containers at the works and at the shop
    prop("furniture/container", -4691, 1930, (4.0, 12.0), 2.8)
    prop("furniture/container_green", -4650, 1975, (3.0, 10.0), 2.8)
    prop("furniture/container", -4738, 1816, (3.0, 9.0), 2.8)
    # trash bags by the two smallest houses
    prop("furniture/trashbag", -4726, 1984, (2.0, 4.5), 2.0)
    prop("furniture/trashbag", -4631, 1988, (2.0, 4.5), 2.0)
    # bins beside the bus-stop shelter on 3-ти март, never in the lane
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
        spots.append(spot)
        out.append(("furniture/container", x, y, ground(x, y), r.uniform(0, 20), 1.0))
        bx, by = x - 1.2, y + .6
        if not (roadbuf.contains(Point(bx, by)) or others.contains(Point(bx, by))):
            out.append(("furniture/trashbag", bx, by, ground(bx, by), r.uniform(0, 360), 1.0))
    for o in out:
        yield o