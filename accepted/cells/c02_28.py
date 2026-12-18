"""c02_28: the bl.110-112 panel court, two kindergartens and the service row.
Street-level detail the map data does not carry: worn desire-line paths from the
stair doors towards the roads and each other, a couple of clotheslines in the
bl.111 court, concrete aprons at the kindergarten gates. All geometry is clipped
away from traffic lanes and buildings, so nothing stands in the way of a car.
"""
import math
import shapely
from shapely.geometry import LineString, Point, box as sbox
from shapely.ops import unary_union
from ks import D, ground, rng, cell_box
from ks import roads as R

GRAVEL = "#d8d4cc"          # worn earth path, a touch lighter than the gravel base
PAVING = "#b6b2aa"
CONCRETE = "#a8a49c"
WIRE = "#5a564e"
POLE = "#8f8b82"
CLOTH = ("#e8e6e0", "#aebfd4", "#d8b9b0", "#b8c4ae", "#e0d3ae")

# buildings whose stair doors deserve a desire line / a bench / a bin
APARTMENTS = ("w317603981", "w317604124", "w26672384", "w26666051")
KINDERGARTEN = ("w501070411", "w501070412")


# ------------------------------------------------------------------ helpers (copied, cells stand alone)
def _safe(cell, gap=0.6):
    """cell box minus traffic lanes minus building footprints: everything drawable."""
    bx = sbox(*cell_box(cell).bounds)
    near = bx.buffer(30)
    try:
        lanes = [R.line(r).buffer(r["width"] / 2 - 0.1 + gap, cap_style=2)
                 for r in R.drivable() if not r.get("tunnel") and not r.get("bridge") and R.line(r).intersects(near)]
        lane = unary_union(lanes) if lanes else shapely.Point(1e7, 1e7)
        blds = [b.poly().buffer(-0.3) for b in D.buildings if b.poly().intersects(near)]
        hs = unary_union(blds) if blds else shapely.Point(1e7, 1e7)
        return bx.difference(lane).difference(hs)
    except Exception:
        return bx


def _ent_pts(b):
    """world (x, y) of every staircase entrance of a building."""
    ring, E = b["ring"], b["edges"]
    out = []
    for e in b.get("entrances") or []:
        if e.get("kind") not in ("staircase", "yes"):
            continue
        i = e["edge"] % len(ring)
        p, q = ring[i], ring[(i + 1) % len(ring)]
        L = math.hypot(q[0] - p[0], q[1] - p[1]) or 1.0
        t = min(e.get("at", 1.0), L) / L
        out.append((p[0] + (q[0] - p[0]) * t, p[1] + (q[1] - p[1]) * t))
    return out


def _nearest_road(p, dmax=60.0):
    """the closest point on any drivable line, if within dmax metres."""
    best, bd = None, dmax
    q = Point(p)
    for r in R.drivable():
        if r.get("tunnel") or r.get("bridge"):
            continue
        ln = R.line(r)
        d = ln.distance(q)
        if d < bd:
            bd, best = d, ln.interpolate(ln.project(q))
    return (best.x, best.y) if best else None


def track(m, safe, pts, width=1.7, dz=0.09, mat="gravel", color=GRAVEL, step=3.0):
    g = LineString(pts).buffer(width / 2, cap_style=1, join_style=2).intersection(safe)
    if g.is_empty or g.area < 3:
        return
    if g.geom_type != "Polygon":
        g = max(g.geoms, key=lambda q: q.area)
    m.drape(mat, g, dz, step, color)


def clothesline(m, safe, a, b, h=2.0, cloths=2):
    """two poles and a sagging wire with a bit of laundry, as in every panel court."""
    for x, y in (a, b):
        if not safe.contains(Point(x, y)):
            return
    z0, z1 = ground(*a), ground(*b)
    m.tube("metal", [(a[0], a[1], z0), (a[0], a[1], z0 + h)], 0.04, 5, POLE)
    m.tube("metal", [(b[0], b[1], z1), (b[0], b[1], z1 + h)], 0.04, 5, POLE)
    r = rng("c02_28", "cl", round(a[0]), round(a[1]))
    n = 7
    pts = []
    for i in range(n):
        t = i / (n - 1)
        x, y = a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t
        z = ground(x, y) + h - 0.28 * math.sin(math.pi * t)
        pts.append((x, y, z))
    m.tube("metal_dark", pts, 0.012, 4, WIRE)
    for i in range(cloths):
        t = r.uniform(0.25, 0.7)
        k = int(t * (n - 1))
        x, y = a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t
        z = ground(x, y) + h - 0.28 * math.sin(math.pi * t)
        wdt, hgt = r.uniform(0.5, 0.8), r.uniform(0.7, 1.1)
        dx, dy = (b[0] - a[0]) / math.dist(a, b) * wdt / 2, (b[1] - a[1]) / math.dist(a, b) * wdt / 2
        m.quad("fabric", (x - dx, y - dy, z), (x + dx, y + dy, z),
               (x + dx, y + dy, z - hgt), (x - dx, y - dy, z - hgt), r.choice(CLOTH))


# ------------------------------------------------------------------ build
def build(cell, m, lod):
    safe = _safe(cell)
    r = rng(cell, "court")
    by = {b["id"]: b for b in D.in_cell("buildings", cell)}
    step = 3.0 if lod == 0 else 12.0

    # desire lines: stair doors -> nearest road, and door -> door across the court
    for bid in APARTMENTS + KINDERGARTEN:
        b = by.get(bid)
        if not b:
            continue
        eps = _ent_pts(b)
        if not eps:
            continue
        for e in eps[:6]:
            t = _nearest_road(e)
            if t and 6.0 < math.dist(e, t) < 60.0 and r.random() < 0.9:
                track(m, safe, [e, ((e[0] + t[0]) / 2 + r.uniform(-3, 3), (e[1] + t[1]) / 2 + r.uniform(-3, 3)), t],
                      width=r.uniform(1.4, 2.0), step=step)
    # one footpath linking the two big slabs past the kindergartens
    track(m, safe, [(-1330, 4152), (-1305, 4160), (-1280, 4165), (-1266, 4160)], width=1.5, step=step)

    if lod == 0:
        # clotheslines in the bl.111 / bl.110П court (skipped where a building stands)
        for a, b2 in (((-1358, 4150), (-1366, 4156)), ((-1350, 4176), (-1358, 4180)),
                      ((-1370, 4172), (-1378, 4178)), ((-1338, 4046), (-1346, 4050))):
            clothesline(m, safe, a, b2, h=r.uniform(1.8, 2.1), cloths=r.randint(1, 3))
        # concrete apron at the kindergarten gates
        for bid in KINDERGARTEN:
            b = by.get(bid)
            if not b:
                continue
            for e in _ent_pts(b)[:2]:
                g = Point(e).buffer(1.6).intersection(safe)
                if not g.is_empty and g.area > 2:
                    m.drape("concrete", g, 0.10, 2.0, CONCRETE)


# ------------------------------------------------------------------ place
def place(cell):
    safe = _safe(cell)
    by = {b["id"]: b for b in D.in_cell("buildings", cell)}
    r = rng(cell, "props")

    def ok(x, y):
        return safe.contains(Point(x, y))

    # benches and bike racks by the stair doors of the four slabs
    for i, bid in enumerate(APARTMENTS):
        b = by.get(bid)
        if not b:
            continue
        eps = _ent_pts(b)
        for j, e in enumerate(eps[:2]):
            t = _nearest_road(e, 40.0)
            if not t:
                continue
            d = math.dist(e, t) or 1.0
            bx, byy = e[0] + (t[0] - e[0]) / d * 3.0, e[1] + (t[1] - e[1]) / d * 3.0
            if not ok(bx, byy):
                continue
            rot = math.degrees(math.atan2(t[1] - e[1], t[0] - e[0]))
            if j == 0 and i % 2 == 0:
                yield "furniture/bench_iron", round(bx, 2), round(byy, 2), round(ground(bx, byy), 2), round(rot, 1), 1.0
            elif j == 1:
                yield "furniture/bike_rack", round(bx, 2), round(byy, 2), round(ground(bx, byy), 2), round(rot + 90, 1), 1.0
    # a bench facing the playground, bins around the court
    for x, y in ((-1369, 4115), (-1355, 4146), (-1384, 4131)):
        if ok(x, y):
            yield "furniture/bench", x, y, round(ground(x, y), 2), r.choice((0, 90, 180, 270)), 1.0
    for x, y in ((-1357, 4119), (-1258, 4191), (-1236, 4021), (-1330, 4049), (-1345, 4155)):
        if ok(x, y):
            yield "furniture/bin_steel", x, y, round(ground(x, y), 2), 0, 1.0
    # benches under the trees that the tree module already planted
    trees = [p for p in D.points.get("tree", []) if p.get("cell") == cell]
    n = 0
    for p in trees:
        if n >= 3:
            break
        x, y = p["x"] + 1.6, p["y"] + 0.4
        if ok(x, y) and not any(abs(x - q["x"]) < 6 and abs(y - q["y"]) < 6 for q in trees):
            yield "furniture/bench_iron", round(x, 2), round(y, 2), round(ground(x, y), 2), r.choice((0, 90, 180, 270)), 1.0
            n += 1