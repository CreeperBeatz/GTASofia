"""c01_32 - streets and courtyards of the south-western fringe, corner buł. Сливница / Ветрен.

Low-rise village edge: 46 old houses behind low garden fences, eight garage clusters
and a few sheds between them, five small industry halls and one warehouse towards
Ветрен and Беравица, two bus shelters on the boulevard. The map data has no paths,
no bins, no benches and no yard detail here, so this file lays the missing ground:
gravel aprons on the door side of every garage and hall, worn soil tracks through
the garage yards, gravel waiting pads at the two bus stops and soil flower beds
in front of a few houses. place() adds what belongs on the ground but not modelled
as geometry: benches and a bin at the stops, cars and vans on the aprons, a
container or two by the warehouse, shrubs and meter cabinets in the front yards.
Everything stays off the traffic lanes and inside the cell box.
"""
import math
import shapely
from shapely.geometry import LineString, Point, Polygon, box as sbox
from ks import D, ground, rng
from ks import roads as RO

CELL = "c01_32"
BX = D.cells[CELL]["bounds"]

APRON_Z = .09          # gravel pad on the door side (yard sheets top out at .06)
TRACK_Z = .085         # worn soil tracks through the garage yards
PAD_Z = .15            # gravel waiting pads: 2 cm over the pavement
BED_Z = .085           # soil flower beds in front of houses
APRON_GAP = .75        # clear the concrete strip the terrain lays around every building
APRON_D = 3.4          # how far the apron reaches out from the wall
TRACK_W = 3.0
PAD_W, PAD_L = 2.2, 5.0

# garage clusters: worn tracks connecting the boxes (hand placed, checked off the lanes)
TRACKS = [
    [(-1543, 4803.5), (-1536, 4806.5), (-1528, 4807.5)],                       # south, by Беравица
    [(-1561, 4837.5), (-1565.5, 4843.5), (-1558, 4847.5), (-1552, 4849)],      # middle, by Тодор Г. Влайков
    [(-1593, 4812.5), (-1588, 4811), (-1582, 4809.5)],                         # west end, by Илия Цанов
    [(-1587, 4873.5), (-1590, 4870), (-1586, 4867)],                           # by Ветрен, next to the restaurant
    [(-1504, 4918.5), (-1502, 4922), (-1499, 4924)],                           # lone garage by Беравица
]
APRONS = ["w26666692", "w26666429", "w26668742", "w26667651", "w26672571", "w26671276",
          "m1849624920", "w498115528", "w26669742", "m1840524893", "m1847624944",
          "m1848624961", "w26667330", "w1456419599", "m1843124924", "w26650121",
          "w498115538", "m1851024842"]
BEDS = ["w26649633", "w26650523", "w26665971", "w26668123", "w26669207", "w316957904"]
STOPS = [(-1542.36, 4992.25), (-1469.54, 4964.46)]

_RS = None
_LANES = None
_HOUSES = None


def _near(x, y):
    """Nearest drivable line: (distance, point on it, unit vector towards x,y, half width, road)."""
    best = None
    for r in RO.drivable():
        ln = LineString([p[:2] for p in r["pts"]])
        q = ln.interpolate(ln.project(Point(x, y)))
        d = math.hypot(x - q.x, y - q.y)
        if best is None or d < best[0]:
            L = d or 1.0
            best = (d, (q.x, q.y), ((x - q.x) / L, (y - q.y) / L), r["width"] / 2, r)
    return best


def _lanes():
    """Traffic-lane union, for clipping the ground pads clear of the asphalt."""
    global _LANES
    if _LANES is None:
        bx = sbox(*BX).buffer(30)
        g = shapely.union_all([LineString([p[:2] for p in r["pts"]]).buffer(r["width"] / 2 - .1, cap_style=2)
                               for r in RO.drivable() if not r["tunnel"] and not r["bridge"]
                               and LineString([p[:2] for p in r["pts"]]).intersects(bx)])
        _LANES = g
    return _LANES


def _houses():
    global _HOUSES
    if _HOUSES is None:
        _HOUSES = [(b, Polygon(b.ring).buffer(-.3)) for b in D.in_cell("buildings", CELL)]
    return _HOUSES


def _free(x, y, margin=.3):
    """Not in a traffic lane and not inside a building."""
    if RO.in_lane(x, y, margin): return False
    for b, poly in _houses():
        if poly.contains(Point(x, y)): return False
    return True


def _front(b):
    """(mid, outward normal, tangent, wall length, wall angle deg) of the wall facing the nearest street."""
    R = b.ring
    c = (sum(p[0] for p in R) / len(R), sum(p[1] for p in R) / len(R))
    best = None
    for e in b.edges or []:
        if (e.get("road_dist") or 999) > 60: continue
        i = e["i"]; p, q = R[i], R[(i + 1) % len(R)]
        L = math.hypot(q[0] - p[0], q[1] - p[1])
        if L < 1.2: continue
        n = ((q[1] - p[1]) / L, -(q[0] - p[0]) / L)
        m = ((p[0] + q[0]) / 2, (p[1] + q[1]) / 2)
        if n[0] * (m[0] - c[0]) + n[1] * (m[1] - c[1]) < 0: n = (-n[0], -n[1])
        d = e.get("road_dist") or 0
        if best is None or d < best[0]:
            best = (d, m, n, ((q[0] - p[0]) / L, (q[1] - p[1]) / L), L, math.degrees(math.atan2(q[1] - p[1], q[0] - p[0])))
    return best[1:] if best else None


def _pad_poly(ring):
    """Clip a ring to the cell and off the lanes; returns the pieces worth draping."""
    g = shapely.intersection(Polygon(ring), sbox(*BX).buffer(-.3))
    g = g.difference(_lanes())
    out = [p for p in (g.geoms if g.geom_type == "MultiPolygon" else [g]) if p.geom_type == "Polygon" and p.area > 2]
    return out


def _resample(pts, step):
    ls = LineString(pts)
    n = max(2, int(ls.length / step))
    return [ls.interpolate(ls.length * k / n).coords[0] for k in range(n + 1)]


# ---------------------------------------------------------------- build
def build(cell, m, lod):
    if cell != CELL: return
    step = 4 if lod == 0 else 12
    r = rng(cell, "detail")
    for bid in APRONS:
        b = D.by_id.get(bid)
        f = _front(b) if b else None
        if not f: continue
        m_, n, t, L, ang = f
        a0 = (m_[0] - t[0] * (L / 2 - .2) + n[0] * APRON_GAP, m_[1] - t[1] * (L / 2 - .2) + n[1] * APRON_GAP)
        a1 = (m_[0] + t[0] * (L / 2 - .2) + n[0] * APRON_GAP, m_[1] + t[1] * (L / 2 - .2) + n[1] * APRON_GAP)
        d = APRON_D
        for g in _pad_poly([a0, a1, (a1[0] + n[0] * d, a1[1] + n[1] * d), (a0[0] + n[0] * d, a0[1] + n[1] * d)]):
            m.drape("gravel", g, APRON_Z, step, "#d9d5cb" if r.random() < .5 else "#cfcac0")
    for pts in TRACKS:
        q = _resample([p for p in pts], 2 if lod == 0 else 6)
        m.ribbon("soil", [(x, y) for x, y in q], TRACK_W, ground(*q[0]) + TRACK_Z)
    for (sx, sy) in STOPS:
        d, q, n, hw, road = _near(sx, sy)
        ang = math.atan2(q[1] - sy, q[0] - sx)          # towards the road centre
        u = (-math.sin(ang), math.cos(ang))
        ring = []
        for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
            ring.append((sx + math.cos(ang) * a * PAD_L / 2 + math.cos(ang + math.pi / 2) * b * PAD_W / 2,
                         sy + math.sin(ang) * a * PAD_L / 2 + math.sin(ang + math.pi / 2) * b * PAD_W / 2))
        for g in _pad_poly(ring):
            m.drape("gravel", g, PAD_Z, step, "#d4d0c6")
    for bid in BEDS:
        b = D.by_id.get(bid)
        f = _front(b) if b else None
        if not f: continue
        m_, n, t, L, ang = f
        cx, cy = m_[0] + n[0] * 1.7, m_[1] + n[1] * 1.7
        bl = min(2.6, L * .6)
        ring = [(cx + t[0] * a * bl / 2 + n[0] * b * .5, cy + t[1] * a * bl / 2 + n[1] * b * .5)
                for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
        for g in _pad_poly(ring):
            m.drape("soil", g, BED_Z, step, "#8a7a63")


# ---------------------------------------------------------------- place
def place(cell):
    if cell != CELL: return
    r = rng(cell, "props")
    # benches and a bin at the two bus stops: bench 2.6 m along the road, bin by the shelter
    for (sx, sy) in STOPS:
        d, q, n, hw, road = _near(sx, sy)
        u = (q[0] - sx, q[1] - sy); L = math.hypot(*u) or 1.0; u = (u[0] / L, u[1] / L)
        bx, by = sx - u[0] * 2.6, sy - u[1] * 2.6
        if _free(bx, by, .5):
            yield "furniture/bench_iron", bx, by, ground(bx, by) + .13, math.degrees(math.atan2(u[1], u[0])) + 90 + r.uniform(-5, 5), .95 + .1 * r.random()
    sx, sy = STOPS[0]
    d, q, n, hw, road = _near(sx, sy)
    bx, by = sx + n[0] * 1.1, sy + n[1] * 1.1
    if _free(bx, by, .5):
        yield "furniture/bin_steel", bx, by, ground(bx, by) + .13, math.degrees(math.atan2(-n[1], -n[0])), 1.0
    # cars and vans on the aprons, facing the wall they are parked in front of
    for bid, names, off in (("w26666692", ("compact", "logan"), 1.9), ("w26666429", ("hatch",), 1.9),
                            ("w26668742", ("vaz",), 2.0), ("w26672571", ("suzuki",), 1.8),
                            ("w498115528", ("wagon",), 2.0), ("m1849624920", ("saloon",), 1.9),
                            ("w26669742", ("ducato",), 3.2), ("m1847624944", ("ducato",), 2.6)):
        b = D.by_id.get(bid)
        f = _front(b) if b else None
        if not f: continue
        m_, n, t, L, ang = f
        rr = rng(bid, "car")
        for k in names:
            cx, cy = m_[0] + n[0] * off, m_[1] + n[1] * off
            if not _free(cx, cy, .6): continue
            yield f"vehicles/{rr.choice(names) if k == names[0] else k}", cx, cy, ground(cx, cy) + APRON_Z, ang + (180 if rr.random() < .5 else 0), 1.0
    # container and a couple of bags by the warehouse, one by the industry hall
    for bid, cnt in (("w26669742", 2), ("m1847624944", 1)):
        b = D.by_id.get(bid)
        f = _front(b) if b else None
        if not f: continue
        m_, n, t, L, ang = f
        rr = rng(bid, "bin")
        for i in range(cnt):
            cx, cy = m_[0] + n[0] * 2.0 + t[0] * (1.6 + i * 1.4), m_[1] + n[1] * 2.0 + t[1] * (1.6 + i * 1.4)
            if not _free(cx, cy, .5): continue
            yield "furniture/container" if i == 0 else "furniture/trashbag", cx, cy, ground(cx, cy) + .06, ang + rr.uniform(-6, 6), 1.0
        if rr.random() < .8:
            cx, cy = m_[0] + n[0] * 1.6 + t[0] * 3.4, m_[1] + n[1] * 1.6 + t[1] * 3.4
            if _free(cx, cy, .5):
                yield "furniture/trashbag", cx, cy, ground(cx, cy) + .02, rr.uniform(0, 360), .9 + .2 * rr.random()
    # shrubs and a few flowerbeds owners in the front yards
    for bid in BEDS + ["w26666607", "w26667885", "w26670739", "w26672075", "w26669063", "w498115536", "w316957915"]:
        b = D.by_id.get(bid)
        f = _front(b) if b else None
        if not f: continue
        m_, n, t, L, ang = f
        rr = rng(bid, "garden")
        cx, cy = m_[0] + n[0] * 1.9 + t[0] * rr.uniform(-1.4, 1.4), m_[1] + n[1] * 1.9 + t[1] * rr.uniform(-1.4, 1.4)
        if not _free(cx, cy, .5): continue
        yield rr.choice(("trees/shrub", "trees/shrub_b", "trees/fruit")), cx, cy, ground(cx, cy) + .05, rr.uniform(0, 360), .8 + .4 * rr.random()
    # meter cabinets at the street-facing houses on the boulevard side
    for bid in ("w316957904", "w498115536", "w26668203"):
        b = D.by_id.get(bid)
        f = _front(b) if b else None
        if not f: continue
        m_, n, t, L, ang = f
        cx, cy = m_[0] + n[0] * 2.3 + t[0] * (L / 2 - 1.0), m_[1] + n[1] * 2.3 + t[1] * (L / 2 - 1.0)
        if not _free(cx, cy, .5): continue
        yield "furniture/cabinet", cx, cy, ground(cx, cy) + .05, ang, 1.0