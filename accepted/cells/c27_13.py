"""c27_13: three co-op blocks on bul. Евлоги, the sports-museum stand and the
canalised Vladayska park strip to the east.

Hand-made details: worn dirt paths from the yard doors, park benches facing the
water along the footway, bins by the doors."""
import math
import shapely
from shapely.geometry import LineString, Point, box
from ks import D, ground, rng, surfaces, cell_box

DZ_DIRT = 0.09
BENCH_OFF = 2.3
DIRT_W = 2.2
DIRT_L = 9.0
BENCH_STEP = 24.0         # metres between park benches


def entrance_xy(b, e):
    ring = b.ring
    i = e["edge"] % len(ring)
    p0, p1 = ring[i], ring[(i + 1) % len(ring)]
    L = math.dist(p0, p1) or 1e-9
    t = min(1.0, max(0.0, e.get("at", L / 2) / L))
    x, y = p0[0] + (p1[0] - p0[0]) * t, p0[1] + (p1[1] - p0[1]) * t
    nx, ny = (p1[1] - p0[1]) / L, -(p1[0] - p0[0]) / L
    return x, y, math.atan2(ny, nx)


def _free(x, y, houses, lane, x0, y0, x1, y1):
    if not (x0 + 1 < x < x1 - 1 and y0 + 1 < y < y1 - 1): return False
    if lane is not None and lane.contains(Point(x, y)): return False
    for h in houses:
        if h.contains(Point(x, y)): return False
    return True


def build(cell, m, lod):
    sf = surfaces(cell)
    grass = sf.get("grass"); yard = sf.get("yard"); pav = sf.get("pavement")
    soft = shapely.union_all([g for g in (grass, yard) if g is not None and not g.is_empty]) if (grass is not None or yard is not None) else None
    pavb = pav.buffer(0.25) if pav is not None else None
    step = 4.0 if lod == 0 else 8.0
    for b in D.in_cell("buildings", cell):
        r = rng(b.id, "celldirt")
        for e in (b.get("entrances") or []):
            if soft is None or b.levels < 2 or r.random() < 0.3: continue
            ex, ey, ang = entrance_xy(b, e)
            L = DIRT_L * r.uniform(0.6, 1.1)
            a = ang + r.uniform(-0.35, 0.35)
            q = (ex + math.cos(a) * L, ey + math.sin(a) * L)
            strip = LineString([(ex, ey), q]).buffer(DIRT_W / 2 * r.uniform(0.8, 1.2), cap_style=2)
            g = strip.intersection(soft)
            if pavb is not None: g = g.difference(pavb)
            if g.is_empty or g.area < 2: continue
            m.drape("soil", g, DZ_DIRT, step, "#8d7f6a" if r.random() < 0.5 else "#94897b")


def place(cell):
    from ks import roads as R
    x0, y0, x1, y1 = cell_box(cell).bounds
    sf = surfaces(cell)
    pav = sf.get("pavement"); water = sf.get("water")
    houses = [shapely.Polygon(b.ring) for b in D.in_cell("buildings", cell)]
    near = [q for q in R.drivable() if not q["tunnel"] and not q["bridge"]
            and R.line(q).intersects(box(x0 - 30, y0 - 30, x1 + 30, y1 + 30))]
    lane = shapely.union_all([R.line(q).buffer(q["width"] / 2 - 0.1, cap_style=2) for q in near]) if near else None

    def put(name, x, y, rot, zextra=0.03):
        if not _free(x, y, houses, lane, x0, y0, x1, y1): return
        z = ground(x, y) + zextra + (0.10 if pav is not None and pav.contains(Point(x, y)) else 0.0)
        yield name, x, y, z, rot, 1.0

    # benches by the yard doors of the three blocks
    for b in D.in_cell("buildings", cell):
        r = rng(b.id, "cellprops")
        for e in (b.get("entrances") or []):
            if b.levels < 2: continue
            ex, ey, ang = entrance_xy(b, e)
            off = BENCH_OFF + r.uniform(-0.2, 0.8)
            bx, by = ex + math.cos(ang) * off, ey + math.sin(ang) * off
            yield from put("furniture/bench", bx, by, math.degrees(ang))
            if r.random() < 0.6:
                tx, ty = bx + math.cos(ang + 1.2) * 1.8, by + math.sin(ang + 1.2) * 1.8
                yield from put("furniture/bin_steel", tx, ty, r.uniform(0, 360))
    # park benches facing the water along the footway
    if water is not None:
        wb = water.boundary
        last = None
        for rd in D.in_cell("roads", cell):
            if rd["kind"] not in ("footway", "path", "pedestrian"): continue
            ls = LineString(rd["pts"])
            s = 0.0
            while s < ls.length:
                p = ls.interpolate(s)
                if wb.distance(p) < 9.0:
                    n = wb.interpolate(wb.project(p))
                    a = math.atan2(n.y - p.y, n.x - p.x)
                    bx, by = p.x + math.cos(a) * 1.6, p.y + math.sin(a) * 1.6
                    if last is None or math.dist((bx, by), last) > BENCH_STEP:
                        last = (bx, by)
                        yield from put("furniture/bench_iron", bx, by, math.degrees(a), 0.13)
                s += 4.0