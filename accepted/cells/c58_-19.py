"""c58_-19 (Gorublyane centre): place details the generic modules leave empty.
A low villa quarter: garden fences along the two residential streets, clothes lines in
the yards, a construction-site fence around the mapped construction plot, a couple of
benches and bins by the wood edge and the zebra crossings. Lod 1 draws nothing.
"""
import math
import shapely
from shapely.geometry import LineString, Point
from ks import D, ground, rng, surfaces, cell_box
from ks import roads as R

CELL = "c58_-19"

POST = "#77756c"          # weathered steel posts
WIRE = "#5a675d"          # old fence wire, faded green
SITE = "#6b7d7a"          # construction fence panels, dusty teal
POLE = "#8a8f8c"          # clothes-line poles
WIREC = "#3a3d40"         # clothes wire


def _road_line(name):
    for r in D.roads:
        if (r.get("tags") or {}).get("name") == name:
            return LineString([p[:2] for p in r["pts"]])
    return None


def _garden_fence(m, bid, road_name, length=12.0, step=2.5):
    """A low wire fence along the street side of one house's garden, pushed out of the lane."""
    b = D.by_id[bid]
    xs = [p[0] for p in b.ring]; ys = [p[1] for p in b.ring]
    c = Point(sum(xs) / len(xs), sum(ys) / len(ys))
    line = _road_line(road_name)
    if line is None:
        return
    t = line.project(c)
    a = line.interpolate(t)
    p0 = line.interpolate(max(t - 1, 0)); p1 = line.interpolate(min(t + 1, line.length))
    L = max(1e-6, p0.distance(p1))
    dirv = ((p1.x - p0.x) / L, (p1.y - p0.y) / L)
    nrm = (-dirv[1], dirv[0])
    if nrm[0] * (c.x - a.x) + nrm[1] * (c.y - a.y) < 0:
        nrm = (-nrm[0], -nrm[1])
    off = max(4.5, min(c.distance(a) - 3.0, 9.0))
    cx, cy = a.x + nrm[0] * off, a.y + nrm[1] * off
    ux, uy = dirv
    p0 = (cx - ux * length / 2, cy - uy * length / 2)
    p1 = (cx + ux * length / 2, cy + uy * length / 2)
    pts = []
    for q in (p0, p1):
        if R.in_lane(q[0], q[1], .2):
            q = R.push_out(q[0], q[1], .8)
        pts.append(q)
    if R.in_lane((pts[0][0] + pts[1][0]) / 2, (pts[0][1] + pts[1][1]) / 2, .2):
        return
    if any(g.buffer(.3).contains(shapely.Point((pts[0][0] + pts[1][0]) / 2, (pts[0][1] + pts[1][1]) / 2)) for g in _buildings_near()):
        return
    _fence(m, pts, 1.1, step, WIRE, rails=(.35, .7, 1.05))


def _fence(m, pts, h, step, color, rails=(), panels=False):
    line = LineString(pts)
    if line.length < .5:
        return
    n = max(1, int(line.length / step))
    js = [line.interpolate(i * line.length / n) for i in range(n + 1)]
    for p in js:
        m.box("metal", (p.x, p.y, ground(p.x, p.y) + h / 2), (.07, .07, h), 0.0, POST)
    for i in range(n):
        a, b = js[i], js[i + 1]
        L = a.distance(b)
        if L < .1:
            continue
        ang = math.degrees(math.atan2(b.y - a.y, b.x - a.x))
        cx, cy = (a.x + b.x) / 2, (a.y + b.y) / 2
        gz = ground(cx, cy)
        if panels:
            m.box("metal", (cx, cy, gz + h / 2 - .05), (L, .04, h - .12), ang, color)
        for rv in rails:
            m.box("metal", (cx, cy, gz + rv), (L, .03, .03), ang, color)


def _clothesline(m, x, y, ang_deg, length=7.0):
    ang = math.radians(ang_deg)
    ux, uy = math.cos(ang), math.sin(ang)
    x0, y0 = x - ux * length / 2, y - uy * length / 2
    x1, y1 = x + ux * length / 2, y + uy * length / 2
    for (px, py) in ((x0, y0), (x1, y1)):
        m.box("metal", (px, py, ground(px, py) + 1.1), (.06, .06, 2.2), 0.0, POLE)
    ang = math.degrees(math.atan2(y1 - y0, x1 - x0))
    m.box("metal_dark", ((x0 + x1) / 2, (y0 + y1) / 2, ground(x, y) + 2.05), (length, .02, .02), ang, WIREC)


def _buildings_near():
    near = shapely.box(*cell_box(CELL).bounds).buffer(30)
    out = []
    for b in D.buildings:
        if b.poly().intersects(near):
            out.append(b.poly())
    return out


def _construction_fence(m, blds):
    """Fenced construction plot (the mapped landuse=construction area), gate left on the east
    side; runs break where a building stands on the plot edge."""
    ring = None
    for a in D.in_cell("areas", CELL):
        if a.get("kind") == "landuse=construction":
            ring = a["ring"]
    if not ring:
        return
    A = sum(ring[i][0] * ring[(i + 1) % len(ring)][1] - ring[(i + 1) % len(ring)][0] * ring[i][1] for i in range(len(ring)))
    if A < 0:
        ring = ring[::-1]
    line = LineString(list(ring) + [ring[0]])
    xs = [p[0] for p in ring]; ys = [p[1] for p in ring]
    # leave a 4 m gate in the middle of the eastern side
    gate_t = line.project(shapely.Point(max(xs), (min(ys) + max(ys)) / 2))
    runs = [(0.0, gate_t - 2.0), (gate_t + 2.0, line.length)]
    for (t0, t1) in runs:
        if t1 - t0 < 2:
            continue
        pts, ok = [], []
        n = max(2, int((t1 - t0) / .7))
        for i in range(n + 1):
            t = t0 + (t1 - t0) * i / n
            p = line.interpolate(t)
            bad = any(g.buffer(.15).contains(p) for g in blds)
            if bad and pts:
                if LineString(pts).length >= 3:
                    _fence(m, pts, 2.0, 3.0, SITE, panels=True)
                pts = []
            if not bad:
                pts.append((p.x, p.y))
        if LineString(pts).length >= 3:
            _fence(m, pts, 2.0, 3.0, SITE, panels=True)


def build(cell, m, lod):
    if cell != CELL or lod > 0:
        return
    blds = _buildings_near()
    _construction_fence(m, blds)
    _garden_fence(m, "w219502507", "Петър Дипларов", 12.0)
    _garden_fence(m, "w219502659", "Петър Дипларов", 14.0)
    _garden_fence(m, "w440261616", "Георги Зоев", 10.0)
    _garden_fence(m, "w219502704", "Георги Зоев", 12.0)
    _clothesline(m, 9905.0, -5340.0, 90, 6.5)
    _clothesline(m, 9910.0, -5300.0, 70, 6.5)
    _clothesline(m, 9900.0, -5260.0, 90, 6.0)


def _z(x, y, sf):
    g = ground(x, y)
    return g + (.13 if sf.get("pavement") and shapely.Point(x, y).within(sf["pavement"]) else .02)


def place(cell):
    if cell != CELL:
        return
    sf = surfaces(cell)
    for name, x, y, rot, sc in (
            ("furniture/bench_iron", 9817.5, -5297.0, 0.0, 1.0),
            ("furniture/bench_iron", 9855.0, -5234.5, 90.0, 1.0),
            ("furniture/bin_steel", 9853.0, -5233.0, 0.0, 1.0),
            ("furniture/bin_steel", 9804.0, -5390.0, 0.0, 1.0),
            ("furniture/bin_steel", 9830.0, -5270.5, 0.0, 1.0),
            ("furniture/bin_steel", 9890.0, -5322.0, 0.0, 1.0),
            # the wood strip is mapped but the tree records leave it an empty lawn:
            # five crowns and two shrubs make it read as wood from the street
            ("trees/lime", 9801.0, -5282.0, 20.0, 0.93),
            ("trees/maple", 9806.0, -5290.0, 140.0, 0.94),
            ("trees/ash", 9814.0, -5284.0, 260.0, 0.89),
            ("trees/chestnut", 9820.0, -5296.0, 320.0, 0.84),
            ("trees/lime_b", 9803.0, -5300.0, 80.0, 0.97),
            ("trees/shrub", 9810.0, -5281.0, 0.0, 1.1),
            ("trees/shrub_b", 9818.0, -5290.0, 0.0, 1.0)):
        if R.in_lane(x, y):
            x, y = R.push_out(x, y, .8)
        yield name, x, y, _z(x, y, sf), rot, sc