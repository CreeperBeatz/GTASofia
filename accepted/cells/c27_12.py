"""c27_12: the Yunak stadium's west half, the old chapel in its trees and the
sports-hall yard between them.

Hand-made details: worn dirt from the hall doors into the yard, a worn
clearing around the chapel, and the street furniture the data leaves out -
benches on the footways facing the ground, bins and bike racks by the doors."""
import math
import shapely
from shapely.geometry import LineString, Point, box
from ks import D, ground, rng, surfaces, cell_box

DZ_DIRT = 0.09            # worn dirt above grass (0.06) and gravel (0.02)
CH_R0, CH_R1 = 3.2, 5.6   # chapel clearing ring radii
BENCH_OFF = 2.3
DIRT_W = 2.2
DIRT_L = 9.0
STAD_C = (3669.2, 978.9)  # the stadium building's centre
RING_MIN, RING_MAX = 2.5, 26.0    # metres from the stand's outer wall
RING_STEP = 18.0          # metres between ring benches
RING_MAX_N = 10
OFFS = (2.4, 3.4, 4.4)    # door-furniture offsets, tried until one is clear
DANGS = (0.0, 0.7, -0.7, 1.4, -1.4, 3.14159)


def entrance_xy(b, e):
    """(x, y, outward normal angle) of one recorded entrance."""
    ring = b.ring
    i = e["edge"] % len(ring)
    p0, p1 = ring[i], ring[(i + 1) % len(ring)]
    L = math.dist(p0, p1) or 1e-9
    t = min(1.0, max(0.0, e.get("at", L / 2) / L))
    x, y = p0[0] + (p1[0] - p0[0]) * t, p0[1] + (p1[1] - p0[1]) * t
    nx, ny = (p1[1] - p0[1]) / L, -(p1[0] - p0[0]) / L        # CCW ring: outward is (dy, -dx)
    return x, y, math.atan2(ny, nx)


def _free(x, y, houses, lane, x0, y0, x1, y1):
    if not (x0 + 1 < x < x1 - 1 and y0 + 1 < y < y1 - 1): return False
    if lane is not None and lane.contains(Point(x, y)): return False
    for h in houses:
        if h.contains(Point(x, y)): return False
    return True


def _net(x0, y0, x1, y1):
    """The lane union the checker uses: drivable roads near the cell."""
    from ks import roads as R
    near = [q for q in R.drivable() if not q["tunnel"] and not q["bridge"]
            and R.line(q).intersects(box(x0 - 30, y0 - 30, x1 + 30, y1 + 30))]
    return shapely.union_all([R.line(q).buffer(q["width"] / 2 - 0.1, cap_style=2) for q in near]) if near else None


def build(cell, m, lod):
    sf = surfaces(cell)
    x0, y0, x1, y1 = cell_box(cell).bounds
    grass = sf.get("grass"); yard = sf.get("yard"); wood = sf.get("wood")
    soft = shapely.union_all([g for g in (grass, yard, wood) if g is not None and not g.is_empty])
    step = 4.0 if lod == 0 else 8.0
    houses = [shapely.Polygon(b["ring"]) for b in D.in_cell("buildings", cell)]

    for b in D.in_cell("buildings", cell):
        r = rng(b["id"], "celldirt")
        # worn paths from the sports-hall doors into the yard
        for e in (b.get("entrances") or []):
            if e.get("kind") == "emergency" or b.get("levels", 1) > 2: continue
            if soft is None or r.random() < 0.3: continue
            ex, ey, ang = entrance_xy(b, e)
            L = DIRT_L * r.uniform(0.6, 1.1)
            a = ang + r.uniform(-0.35, 0.35)
            q = (ex + math.cos(a) * L, ey + math.sin(a) * L)
            strip = LineString([(ex, ey), q]).buffer(DIRT_W / 2 * r.uniform(0.8, 1.2), cap_style=2)
            g = strip.intersection(soft)
            for h in houses:
                g = g.difference(h.buffer(0.2))
            if g.is_empty or g.area < 2: continue
            m.drape("soil", g, DZ_DIRT, step, "#8d7f6a" if r.random() < 0.5 else "#94897b")

    # worn clearing around the old chapel among the trees
    ch = D.by_id.get("w302823154")
    if ch is not None:
        cx, cy = shapely.Polygon(ch["ring"]).centroid.coords[0]
        ring = Point(cx, cy).buffer(CH_R1, quad_segs=12).difference(
            Point(cx, cy).buffer(CH_R0, quad_segs=12))
        g = ring.intersection(soft)
        g = g.difference(shapely.Polygon(ch["ring"]).buffer(0.3))
        if not g.is_empty and g.area > 2:
            m.drape("soil", g, DZ_DIRT, step, "#93876f")


def place(cell):
    """Benches facing the ground, bins and racks by the doors."""
    x0, y0, x1, y1 = cell_box(cell).bounds
    sf = surfaces(cell)
    hard = shapely.union_all([g for g in (sf.get("pavement"), sf.get("path_paved"))
                              if g is not None and not g.is_empty])
    houses = [shapely.Polygon(b["ring"]) for b in D.in_cell("buildings", cell)]
    lane = _net(x0, y0, x1, y1)

    def put(name, x, y, rot, zextra=0.03):
        if not _free(x, y, houses, lane, x0, y0, x1, y1): return
        z = ground(x, y) + zextra + (0.10 if hard.contains(Point(x, y)) else 0.0)
        yield name, x, y, z, rot, 1.0

    def spot(ex, ey, ang, base_off, dangs=DANGS):
        """First free point at base_off out from a door, rotating the angle."""
        for off in OFFS:
            for da in dangs:
                a = ang + da
                x, y = ex + math.cos(a) * (base_off + off - 2.4), ey + math.sin(a) * (base_off + off - 2.4)
                if _free(x, y, houses, lane, x0, y0, x1, y1):
                    return x, y, a
        return None

    # --- doors of the sports centre and the hall ----------------------------
    taken = []
    def drop(name, x, y, rot, zextra=0.03):
        if any(math.dist((x, y), q) < 1.7 for q in taken): return
        taken.append((x, y))
        yield from put(name, x, y, rot, zextra)

    for b in D.in_cell("buildings", cell):
        if b["id"] not in ("w341964892", "w1448720862"): continue
        r = rng(b["id"], "cellprops")
        for e in (b.get("entrances") or []):
            if e.get("kind") == "emergency": continue
            ex, ey, ang = entrance_xy(b, e)
            s = spot(ex, ey, ang, BENCH_OFF)
            if s is None: continue
            bx, by, ba = s
            yield from drop("furniture/bench", bx, by, math.degrees(ba) + 3.14159)   # face the door
            t = spot(ex, ey, ba + 1.3, 1.9)
            if t: yield from drop("furniture/bin_steel", t[0], t[1], r.uniform(0, 360))
            t = spot(ex, ey, ba + 2.1, 2.4)
            if t: yield from drop("furniture/bike_rack", t[0], t[1], math.degrees(t[2]))

    # --- a rough bench ring on the footways facing the ground ---------------
    stad = shapely.Polygon(D.by_id["w838967331"]["ring"])
    placed = []
    for rd in D.in_cell("roads", cell):
        if rd["kind"] not in ("footway", "path", "pedestrian"): continue
        ls = LineString(rd["pts"])
        r = rng(rd["id"], "ring")
        s = r.uniform(0.0, 4.0)
        while s < ls.length:
            p = ls.interpolate(s)
            d = stad.exterior.distance(p)
            if RING_MIN <= d <= RING_MAX:
                # step off the path centreline (the lane buffer is 0.8 m wide),
                # prefer the side facing the stadium so the sitter looks at it
                a = math.atan2(STAD_C[1] - p.y, STAD_C[0] - p.x)
                for side in (1.0, -1.0):
                    bx = p.x + math.cos(a) * 1.15 * side
                    by = p.y + math.sin(a) * 1.15 * side
                    if not _free(bx, by, houses, lane, x0, y0, x1, y1): continue
                    if any(math.dist((bx, by), q) < RING_STEP for q in placed): continue
                    placed.append((bx, by))
                    yield from put("furniture/bench_iron", bx, by, math.degrees(a), 0.04)
                    break
            if len(placed) >= RING_MAX_N: break
            s += 4.0
        if len(placed) >= RING_MAX_N: break

    # --- bins along the ring -------------------------------------------------
    if len(placed) >= 4:
        for k in (len(placed) // 3, 2 * len(placed) // 3):
            bx, by = placed[k]
            yield from put("furniture/bin_steel", bx + 1.3, by, r.uniform(0, 360))