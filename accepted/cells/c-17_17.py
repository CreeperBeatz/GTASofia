"""Cell c-17_17 (Suhodol Centre,villa quarter between Момина сълза / Овчо поле / Градина).

What the shared modules leave empty, filled here:
  - worn dirt front paths from every house door to the pavement / yard gate,
    with a few darker and lighter pours on top,
  - a gate (posts + one open leaf) where the path meets a garden fence,
  - concrete aprons in front of the garage doors,
  - clothes lines strung between poles in the back yards,
  - benches on the pavement under the trees, waste containers at the kerb,
  - a small playground in the kindergarten yard and a bench at the school door.
Nothing tall goes near a carriageway or into a building footprint.
"""
import math
import shapely
from shapely.geometry import LineString, Point, Polygon
from ks import D, ground, rng, surfaces, cell_box
from ks import roads as R

CELL = "c-17_17"
PATH_Z = 0.10          # worn dirt path above the 0.06 grass, below the 0.13 pavement
APRON_Z = 0.10
STEP = 4.0
PATH_W = 1.3
SOIL = ("#b3a791", "#a99d87")                       # occasional darker pour
SOIL_L = ("#d6ccb6", "#cfc5af", "#c4baa6")          # lighter / near-path pours
FABRIC = ("#c9c2b4", "#aeb6bd", "#c4b8a8", "#9aa7a0", "#b9a8a0", "#d3cec2")
GATE_WOOD = "#8d7d64"
GATE_W = 1.6                          # width of a garden gate leaf


def _polys(g):
    if g is None:
        return []
    if g.geom_type == "Polygon":
        return [g]
    return [q for q in getattr(g, "geoms", []) if q.geom_type == "Polygon"]


def _carriageway(sf):
    g = shapely.union_all(_polys(sf.get("carriageway"))) if sf.get("carriageway") is not None else None
    return g if g is not None and not g.is_empty else None


def _entry_t(ray, g):
    """Distance along ray where it first meets g (Point, LineString, Polygon ...). None if no hit."""
    if g is None:
        return None
    hit = ray.intersection(g)
    if hit.is_empty:
        return None
    if hit.geom_type == "Point":
        return ray.project(hit)
    cs = []
    for q in getattr(hit, "geoms", [hit]):
        c = getattr(q, "coords", None)
        if c:
            cs.extend(c)
        elif q.geom_type == "Polygon":
            cs.extend(q.exterior.coords)
    if not cs:
        return None
    return min(ray.project(Point(c)) for c in cs)


def _door(b):
    """(point, outward normal) of the front door: middle of the nearest-road edge."""
    me = b.main_edge()
    if not me:
        return None
    R0 = b.ring
    i = me["i"]
    p, q = R0[i], R0[(i + 1) % len(R0)]
    L = math.dist(p, q)
    n = me["normal"]
    return (p[0] + n[0] * 0.0 + (q[0] - p[0]) * 0.5, p[1] + (q[1] - p[1]) * 0.5), (n[0], n[1])


def _patches(m, g, dz, r, n):
    """a few darker / lighter pours on a worn path: small, elongated, near the path colour."""
    x0, y0, x1, y1 = g.bounds
    for _ in range(n):
        x, y = r.uniform(x0, x1), r.uniform(y0, y1)
        a = r.uniform(0, math.pi)
        ca, sa = math.cos(a), math.sin(a)
        s = r.uniform(0.45, 1.1)                       # width across the path
        t = s * r.uniform(1.7, 2.8)                    # length along it
        q = [(x + (dx * s) * ca - (dy * t) * sa, y + (dx * s) * sa + (dy * t) * ca)
             for dx, dy in ((-0.5, -0.4), (0.5, -0.5), (0.5, 0.45), (-0.45, 0.5))]
        poly = shapely.Polygon(q).intersection(g)
        if poly.is_empty or poly.area < 0.25:
            continue
        m.drape("soil" if r.random() < 0.25 else "grass_dry", poly, dz + 0.02, 2,
                r.choice(SOIL) if r.random() < 0.25 else r.choice(SOIL_L))


def _clothesline(m, p0, p1, r):
    (x0, y0), (x1, y1) = p0, p1
    L = math.hypot(x1 - x0, y1 - y0)
    if L < 2.0:
        return
    nx, ny = -(y1 - y0) / L, (x1 - x0) / L
    g0, g1 = ground(x0, y0), ground(x1, y1)
    for (x, y, gz) in ((x0, y0, g0), (x1, y1, g1)):
        m.tube("wood", [(x, y, gz - 0.05), (x, y, gz + 1.9)], 0.05, 6, GATE_WOOD)
    pts, n = [], 6
    for i in range(n + 1):
        t = i / n
        x, y = x0 + (x1 - x0) * t, y0 + (y1 - y0) * t
        pts.append((x, y, g0 + (g1 - g0) * t + 1.86 - 0.24 * math.sin(math.pi * t)))
    m.tube("metal_dark", pts, 0.012, 4, "#71695f")
    for t in sorted(r.uniform(0.28, 0.72) for _ in range(2)):
        i = min(n - 1, max(0, int(t * n)))
        a, b = pts[i], pts[i + 1]
        f = t * n - i
        top0 = tuple(a[k] + (b[k] - a[k]) * f for k in range(3))
        top1 = tuple(top0[k] + (b[k] - a[k]) * 0.55 for k in range(3))
        drop = r.uniform(0.9, 1.15)
        sway = r.uniform(-0.15, 0.15)
        bot0 = (top0[0] + nx * sway, top0[1] + ny * sway, top0[2] - drop)
        bot1 = (top1[0] + nx * sway, top1[1] + ny * sway, top1[2] - drop + r.uniform(-0.06, 0.06))
        col = r.choice(FABRIC)
        for off in (0.015, -0.015):
            ox, oy = nx * off, ny * off
            m.quad("fabric",
                   (top0[0] + ox, top0[1] + oy, top0[2]),
                   (top1[0] + ox, top1[1] + oy, top1[2]),
                   (bot1[0] + ox, bot1[1] + oy, bot1[2]),
                   (bot0[0] + ox, bot0[1] + oy, bot0[2]), col)


def _gate(m, pt, along, r):
    """posts + one open leaf where a front path meets a garden fence."""
    z = ground(pt[0], pt[1])
    ax, ay = along
    for s in (-1, 1):
        x, y = pt[0] + ax * s * (GATE_W / 2 + 0.1), pt[1] + ay * s * (GATE_W / 2 + 0.1)
        m.box("wood", (x, y, z + 0.5), (0.09, 0.09, 1.0), math.degrees(math.atan2(ay, ax)), GATE_WOOD)
    # open leaf, swung into the yard: from the left post, perpendicular to the fence
    lx, ly = pt[0] - ax * (GATE_W / 2), pt[1] - ay * (GATE_W / 2)
    ox, oy = -ay, ax                                  # swing direction (into the yard side)
    for k in range(3):                                # three horizontal slats
        zz = z + 0.25 + k * 0.35
        m.box("wood", (lx + ox * GATE_W / 2, ly + oy * GATE_W / 2, zz), (GATE_W, 0.05, 0.16),
              math.degrees(math.atan2(oy, ox)) + 90, "#98826a")
    m.box("wood", (lx + ox * 0.05, ly + oy * 0.05, z + 0.6), (0.06, 0.06, 0.9), 0, "#7a6a56")


def build(cell, m, lod):
    if lod > 1:
        return
    r = rng(cell, "yard")
    sf = surfaces(cell)
    box = cell_box(cell)
    nb = box.buffer(5)
    bpolys = _polys(sf.get("building")) + [b.poly() for b in D.buildings if b.poly().intersects(nb)]
    bldg = shapely.union_all(bpolys) if bpolys else None
    pav = sf.get("pavement")
    pavb = pav.buffer(0.9) if pav is not None else None
    yards = [_p for _p in _polys(sf.get("yard")) if _p.area >= 60]
    houses = [b for b in D.buildings if b.cell == CELL and b.kind in ("house", "yes") and (b.levels or 1) <= 3 and b.area >= 50]
    hp = [Polygon(b.ring) for b in houses]
    allb = [Polygon(b.ring) for b in D.buildings if b.cell == CELL]
    # garden fence runs (same detection as ground/barriers._gardens)
    fences = []
    for y in yards:
        if not any(y.distance(h) < 14 for h in hp):
            continue
        bds = y.boundary
        for bl in (bds.geoms if bds.geom_type == "MultiLineString" else [bds]):
            if bl.geom_type != "LineString":
                continue
            cs = list(bl.coords)
            for p, q in zip(cs[:-1], cs[1:]):
                if pavb is not None and LineString([p, q]).intersection(pavb).length > 1.0:
                    fences.append(LineString([p, q]))
    fences = [f for f in fences if f.length > 3]
    step = STEP if lod == 0 else 16.0
    for b in houses:
        d = _door(b)
        if not d:
            continue
        (dx, dy), (nx, ny) = d
        ray = LineString([(dx, dy), (dx + nx * 25, dy + ny * 25)])
        lim = 25.0
        for g in allb:
            t = _entry_t(ray, g)
            if t is not None and g.distance(Point(dx, dy)) > 0.5:
                lim = min(lim, t - 0.6)
        fence_t = None
        for f in fences:
            t = _entry_t(ray, f.buffer(0.25))
            if t is not None:
                fence_t = t if fence_t is None else min(fence_t, t)
        car = _carriageway(sf)
        t = _entry_t(ray, car)
        if t is not None:
            lim = min(lim, t - 0.3)   # never into a traffic lane
        if pav is not None:
            t = _entry_t(ray, pav)
            if t is not None:
                lim = min(lim, t + 0.4)   # ... a little onto the pavement edge
        gate = fence_t is not None and fence_t <= lim + 0.01
        if gate:
            lim = min(lim, fence_t + 0.3)   # the worn path ends at the gate in the fence
        if lim < 1.2:
            continue
        if lod == 0 and gate:
            gp = Point(dx + nx * fence_t, dy + ny * fence_t)
            if gp.buffer(0.7).within(box) and (bldg is None or not bldg.intersects(gp.buffer(0.7))):
                _gate(m, (gp.x, gp.y), (-ny, nx), r)
        ex, ey = dx + nx * lim, dy + ny * lim
        g = LineString([(dx, dy), (ex, ey)]).buffer(PATH_W / 2, cap_style=1, join_style=1)
        if bldg is not None:
            g = g.difference(bldg)
        g = g.intersection(box)
        if g.is_empty:
            continue
        m.drape("gravel", g, PATH_Z, step, "#c9c2b2")
        if lod == 0:
            _patches(m, g, PATH_Z, r, 8)
    # ---- concrete aprons in front of the garage doors
    for b in D.buildings:
        if b.cell != CELL or b.kind not in ("garage", "garages"):
            continue
        d = _door(b)
        if not d:
            continue
        (dx, dy), (nx, ny) = d
        ex, ey = dx + nx * 4.0, dy + ny * 4.0
        ax, ay = ny, -nx
        ring = [(dx - ax * 3, dy - ay * 3), (ex - ax * 3, ey - ay * 3), (ex + ax * 3, ey + ay * 3), (dx + ax * 3, dy + ay * 3)]
        g = Polygon(ring).intersection(box)
        if bldg is not None:
            g = g.difference(bldg)
        car = _carriageway(sf)
        if car is not None:
            g = g.difference(car)
        if g.is_empty:
            continue
        m.drape("paving", g, APRON_Z, step, "#b7b3a9")
    # ---- clothes lines in back yards
    inside = box.buffer(-1.5)
    for b in houses:
        d = _door(b)
        if not d or r.random() > 0.14:
            continue
        (dx, dy), (nx, ny) = d
        cx = sum(p[0] for p in b.ring) / len(b.ring)
        cy = sum(p[1] for p in b.ring) / len(b.ring)
        bx, by = cx - nx * 6.0, cy - ny * 6.0                   # behind the house
        if any(g.contains(Point(bx, by)) for g in allb):
            continue
        if R.in_lane(bx, by):
            continue
        ang = math.atan2(ny, nx) + r.uniform(-0.5, 0.5)
        p0 = (bx - math.cos(ang) * 2.5, by - math.sin(ang) * 2.5)
        p1 = (bx + math.cos(ang) * 2.5, by + math.sin(ang) * 2.5)
        line = LineString([p0, p1]).buffer(0.4)
        if not inside.contains(line):                          # stay inside the cell
            continue
        if bldg is not None and bldg.intersects(line):         # ... and out of any building
            continue
        _clothesline(m, p0, p1, r)


def place(cell):
    r = rng(cell, "props")
    sf = surfaces(cell)
    pav = sf.get("pavement")
    if pav is None:
        return
    bld = _polys(sf.get("building")) + [b.poly() for b in D.buildings if b.poly().intersects(cell_box(cell).buffer(3))]

    def free(x, y):
        return not R.in_lane(x, y) and not any(g.contains(Point(x, y)) for g in bld)

    def bench_at(x, y, face):
        if not free(x, y):
            return None
        return ("furniture/bench_iron", round(x, 2), round(y, 2), round(ground(x, y) + 0.13, 2), round(math.degrees(face), 1), 1.0)

    # benches on the pavement, facing the street
    anchors = [(-5120, 1815), (-5075, 1912), (-5040, 1905), (-5100, 1975)]
    for ax_, ay_ in anchors:
        p = pav.boundary.interpolate(pav.boundary.project(Point(ax_, ay_)))
        d = Point(ax_, ay_) - p
        L = d.length or 1
        x, y = p.x + d.x / L * 0.9, p.y + d.y / L * 0.9
        if not pav.contains(Point(x, y)):
            continue
        b = bench_at(x, y, math.atan2(p.y - y, p.x - x))
        if b:
            yield b
    # waste containers at the kerb, in pairs
    for ax_, ay_ in [(-5085, 1810), (-5035, 1906), (-5125, 1968)]:
        p = pav.boundary.interpolate(pav.boundary.project(Point(ax_, ay_)))
        d = Point(ax_, ay_) - p
        L = d.length or 1
        x, y = p.x + d.x / L * 0.6, p.y + d.y / L * 0.6
        for k in range(2):
            xx, yy = x + k * 1.2 * (d.x / L), y + k * 1.2 * (d.y / L)
            if not free(xx, yy):
                continue
            yield ("furniture/bin_steel", round(xx, 2), round(yy, 2), round(ground(xx, yy) + 0.13, 2), round(r.uniform(0, 360), 1), 1.0)
    # kindergarten yard: small playground + bench (verify free ground)
    for name, x, y in (("furniture/slide", -5142, 1916), ("furniture/swing", -5137, 1914), ("furniture/bench_iron", -5130, 1910)):
        if not free(x, y):
            continue
        yield (name, x, y, round(ground(x, y) + 0.06, 2), round(r.uniform(0, 360), 1), 1.0)