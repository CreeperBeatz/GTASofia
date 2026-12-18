"""c-12_06 - Gorna banya north-east: the old village core around bul. Nikola Petkov.

One-storey lime-washed and brick houses of 1910-1960 with tile roofs, a few two-storey
flats, sheds and garages in the gardens. What the generic modules leave empty:
worn dirt paths from the pavement to every front door, gravel drives to the garages,
low garden walls and tube fences at the plot fronts with a gate where the path passes,
clothes lines and small soil beds in the front yards, a bench under the roadside trees.
"""
import math
import shapely
from shapely.geometry import LineString, Point, Polygon
from shapely.ops import nearest_points
from ks import Mesh, Wall, D, ground, rng, surfaces
from ks import roads as R

CELL = "c-12_06"
BOX = [0, 0, 0, 0]

WALL_COLS = ["#cfc6b4", "#c6bda9", "#d3c9b4", "#bdb4a2", "#c9bfae"]   # sun-faded lime garden walls
COPING = "#a59e92"
TUBE = "#6d7073"
PATH_COL = "#b3a488"          # worn dirt, tint over the soil texture
YARD_TINTS = ["#a3906a", "#95875f", "#8d7f5e", "#ab9a72", "#9a8a63"]   # dry/worn lawn patches
GARDEN_H = 0.8                # low garden wall height
FENCE_H = 1.05                # tube fence height
GATE_W = 1.4
BOX_M = 1.9                   # geometry may leave the cell box by 2 m; stay a hair inside


def _lane_free(a, b, margin=.45, step=.7):
    """No point of the a->b segment may stand where a car drives."""
    n = max(2, int(math.dist(a, b) / step))
    for k in range(n + 1):
        t = k / n
        if R.in_lane(a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t, margin):
            return False
    return True


def _in_box(x, y, m=1.0):
    x0, y0, x1, y1 = BOX
    return x0 - m <= x <= x1 + m and y0 - m <= y <= y1 + m


def _nearest_road(pt, roads):
    best, bd = None, 1e18
    for ln, r in roads:
        d = ln.distance(pt)
        if d < bd:
            bd, best = d, (ln, r)
    return best, bd


def _trim_ends(a, bb, bpolys, clip, box, m_b=.4, m_c=.3, step=.2):
    """Shorten the a->b segment from both ends until each end is inside the cell box
    and clear of neighbouring buildings and paved surfaces. None when too little is left."""
    x0, y0, x1, y1 = box
    n = max(2, int(math.dist(a, bb) / step))

    def ok(t):
        p = (a[0] + (bb[0] - a[0]) * t, a[1] + (bb[1] - a[1]) * t)
        if not (x0 - BOX_M <= p[0] <= x1 + BOX_M and y0 - BOX_M <= p[1] <= y1 + BOX_M):
            return False
        q = Point(p)
        return bpolys.distance(q) >= m_b and clip.distance(q) >= m_c

    t0 = next((k / n for k in range(n + 1) if ok(k / n)), None)
    if t0 is None:
        return None, None
    t1 = next((k / n for k in range(n, -1, -1) if ok(k / n)), None)
    if t1 is None or t1 - t0 < .08:
        return None, None
    f = lambda t: (a[0] + (bb[0] - a[0]) * t, a[1] + (bb[1] - a[1]) * t)
    return f(t0), f(t1)


def _box(m, mat, a, b, z0, z1, w, col):
    """A rigid horizontal box (wall / rail segment) between two plan points."""
    (ax, ay), (bx, by) = a, b
    L = math.dist(a, b)
    ang = math.degrees(math.atan2(by - ay, bx - ax))
    cx, cy = (ax + bx) / 2, (ay + by) / 2
    zg = min(ground(ax, ay), ground(bx, by))
    h = max(z1 - zg, (z1 - zg) + 0.25)
    m.box(mat, (cx, cy, zg - 0.25 + h / 2), (L, w, h), ang, col)


def _garden_fence(m, a, b, gate, col_wall, r):
    """Low wall or tube fence a->b with a gate gap at `gate` (0..1 along)."""
    if math.dist(a, b) < 1.5:
        return
    g0, g1 = max(0.0, gate - GATE_W / 2 / math.dist(a, b)), min(1.0, gate + GATE_W / 2 / math.dist(a, b))
    segs = [(0.0, g0), (g1, 1.0)]
    za, zb = ground(*a), ground(*b)
    for u0, u1 in segs:
        if u1 - u0 < 0.08:
            continue
        p = (a[0] + (b[0] - a[0]) * u0, a[1] + (b[1] - a[1]) * u0)
        q = (a[0] + (b[0] - a[0]) * u1, a[1] + (b[1] - a[1]) * u1)
        if r.random() < 0.55:                                          # plaster wall with a coping
            _box(m, "plaster", p, q, za, za + GARDEN_H, 0.22, col_wall)
            _box(m, "concrete", p, q, za + GARDEN_H - 0.02, za + GARDEN_H + 0.06, 0.32, COPING)
        else:                                                         # metal tube fence
            _box(m, "metal", p, q, za + FENCE_H - 0.05, za + FENCE_H, 0.05, TUBE)
            _box(m, "metal", p, q, za + FENCE_H * 0.5, za + FENCE_H * 0.5 + 0.05, 0.05, TUBE)
            n = max(2, int(math.dist(p, q) / 2.4) + 1)
            for k in range(n):
                t = k / (n - 1)
                x, y = p[0] + (q[0] - p[0]) * t, p[1] + (q[1] - p[1]) * t
                zg = ground(x, y)
                m.box("metal", (x, y, zg + FENCE_H / 2 - 0.15), (0.06, 0.06, FENCE_H + 0.3), 0, TUBE)


def build(cell, m, lod):
    global BOX
    BOX = D.cells[cell]["bounds"]
    sf = surfaces(cell)
    clip = shapely.union_all([g for g in (sf.get("carriageway"), sf.get("pavement"), sf.get("path_paved"),
                                          sf.get("cycleway"), sf.get("water"), sf.get("steps")) if g is not None])
    blds = [b for b in D.buildings if b.cell == cell]
    bpolys = shapely.union_all([b.poly() for b in blds])
    roads = [(LineString(r["pts"]), r) for r in D.roads if len(r["pts"]) > 1 and not r.get("tunnel")
             and r["kind"] not in ("rail_tram", "rail_subway")]
    step = 2 if lod == 0 else 4

    for b in blds:
        r = rng(b.id, "yard")
        e = b.main_edge()
        if e is None or e.get("party", 0) > .5:
            continue
        i = e["i"]
        p0, p1 = b.ring[i], b.ring[(i + 1) % len(b.ring)]
        mid = ((p0[0] + p1[0]) / 2, (p0[1] + p1[1]) / 2)
        nrm = e["normal"]
        nl = max(1e-9, math.hypot(nrm[0], nrm[1]))
        n = (nrm[0] / nl, nrm[1] / nl)
        (ln, rd), d = _nearest_road(Point(mid), roads)
        if ln is None or d > 30:
            continue
        q = ln.interpolate(ln.project(Point(mid)))
        qx, qy = q.x, q.y
        ux, uy = (qx - mid[0]) / d, (qy - mid[1]) / d
        rw = (rd.get("width") or 6) / 2
        start = (qx - ux * (rw + 0.5), qy - uy * (rw + 0.5))
        if not all(_in_box(x, y) for x, y in (mid, start)):
            continue

        util = b.kind in ("shed", "garage", "warehouse", "industrial")
        # ---- worn path / gravel drive from the roadside to the front door
        w = 2.6 if util else 1.1 + r.random() * .3
        path = LineString([start, ((start[0] + mid[0]) / 2 + (r.random() - .5) * 1.2,
                                   (start[1] + mid[1]) / 2 + (r.random() - .5) * 1.2), mid])
        poly = path.buffer(w / 2, cap_style=1).difference(clip).difference(bpolys.buffer(0.15))
        if poly.geom_type not in ("Polygon", "MultiPolygon") or poly.area <= 1.5:
            poly = None
        if poly is not None and all(_in_box(x, y, .5) for x, y in shapely.get_coordinates(
                poly.exterior if poly.geom_type == "Polygon" else poly.geoms[0].exterior)):
            if util:
                m.drape("gravel", poly, 0.09, step)
            else:
                m.drape("soil", poly, 0.09, step, PATH_COL)

            # ---- low garden fence at the plot front, gate where the path passes
            if lod == 0 and not util and b.levels <= 2 and 7 < d <= 26:
                fc = (qx - ux * (rw + 2.3), qy - uy * (rw + 2.3))
                tdx, tdy = (p1[0] - p0[0]) / max(1e-9, e["len"]), (p1[1] - p0[1]) / max(1e-9, e["len"])
                half = e["len"] / 2 - 0.2
                a = (fc[0] - tdx * half, fc[1] - tdy * half)
                bb = (fc[0] + tdx * half, fc[1] + tdy * half)
                a, bb = _trim_ends(a, bb, bpolys, clip, BOX)
                if a is not None and _lane_free(a, bb):
                    fl = LineString([a, bb])
                    inter = path.intersection(fl)
                    gate = .5
                    if not inter.is_empty:
                        pi = inter if inter.geom_type == "Point" else shapely.get_point(inter, 0)
                        if pi is not None:
                            gate = fl.project(Point(pi.x, pi.y)) / fl.length
                    _garden_fence(m, a, bb, gate, r.choice(WALL_COLS), rng(b.id, "fence"))

            # ---- dry / worn patches in the front yard: the lawn must not read as one flat colour
            if lod == 0 and not util:
                yd = d - rw - 2.6                                       # yard depth behind the fence line
                if yd > 1.6:
                    for _ in range(r.randrange(2, 5)):
                        t = r.uniform(.2, .8)
                        off = r.uniform(.8, max(1.0, yd - .6))
                        cx = p0[0] + (p1[0] - p0[0]) * t + n[0] * off
                        cy = p0[1] + (p1[1] - p0[1]) * t + n[1] * off
                        rad = r.uniform(1.0, min(2.6, yd * .5 + .9))
                        g = Point(cx, cy).buffer(rad, resolution=6).difference(bpolys).difference(clip)
                        if g.area < 2:
                            continue
                        parts = g.geoms if g.geom_type.startswith("Multi") else [g]
                        g = max(parts, key=lambda q: q.area)
                        coords = shapely.get_coordinates(g.exterior)
                        if not all(_in_box(x, y, .5) for x, y in coords) or any(R.in_lane(x, y, .3) for x, y in coords):
                            continue
                        m.drape("soil", g, 0.085, step, r.choice(YARD_TINTS))

            # ---- clothes line in the side yard
            if lod == 0 and not util and r.random() < .30:
                s = 1 if r.random() < .5 else -1
                c = (p1[0], p1[1]) if s > 0 else (p0[0], p0[1])
                dx, dy = tdx * s, tdy * s
                a = (c[0] + dx * .8 - n[0] * .5, c[1] + dy * .8 - n[1] * .5)
                bpt = (a[0] + dx * 3.6, a[1] + dy * 3.6)
                if _in_box(*a, 1) and _in_box(*bpt, 1) and not bpolys.contains(Point(*a)) and not clip.contains(Point(*a)) \
                        and not bpolys.contains(Point(*bpt)) and not clip.contains(Point(*bpt)) and _lane_free(a, bpt):
                    za, zb = ground(*a), ground(*bpt)
                    for (x, y, z) in (a[0], a[1], za), (bpt[0], bpt[1], zb):
                        m.box("wood", (x, y, z + .9), (.08, .08, 1.8 + (z - za)), 0, "#8a7a68")
                    for k, h in ((0, 1.75), (1, 1.35)):
                        m.box("plastic", ((a[0] + bpt[0]) / 2 - n[0] * .12 * k, (a[1] + bpt[1]) / 2 - n[1] * .12 * k,
                                          (za + zb) / 2 + h), (math.dist(a, bpt), .015, .015),
                              math.degrees(math.atan2(dy, dx)), "#d8d4c6")

            # ---- small soil bed by the door
            if lod == 0 and not util and r.random() < .35:
                s = 1 if r.random() < .5 else -1
                c = (mid[0] + tdx * s * 2.0 + n[0] * 1.1, mid[1] + tdy * s * 2.0 + n[1] * 1.1)
                g = Polygon([(c[0] + tdx * u - n[0] * v, c[1] + tdy * u - n[1] * v)
                             for u, v in ((-.9, -.45), (.9, -.45), (.9, .45), (-.9, .45))])
                g = g.difference(bpolys).difference(clip)
                if g.area > .5:
                    m.drape("soil", g, 0.10, step, "#8a6f52")


_DZ = {"pavement": .13, "path_paved": .13, "cycleway": .13, "steps": .13,
       "path_unpaved": .02, "grass": .06, "yard": .06, "wood": .06, "bare": .06,
       "flowerbed": .06, "playground": .06}


def place(cell):
    sf = surfaces(cell)

    def cls(x, y):
        pt = Point(x, y)
        for k, g in sf.items():
            if g is not None and shapely.covers(g, pt):
                return k
        return None

    def z(x, y):
        return float(ground(x, y)) + _DZ.get(cls(x, y), 0.0)

    free = lambda x, y: cls(x, y) in _DZ and not R.in_lane(x, y, .3)

    trees = [p for p in D.points.get("tree", []) if p.get("cell") == cell]
    mains = [(LineString(r["pts"]), r) for r in D.roads if r["kind"] in ("primary", "secondary", "tertiary", "residential", "service")]

    def to_road(x, y):
        best, bd, bang = None, 1e18, 0.0
        for ln, r in mains:
            q = nearest_points(Point(x, y), ln)[1]
            d = (q.x - x) ** 2 + (q.y - y) ** 2
            if d < bd:
                bd, best, bang = d, (q.x, q.y), math.degrees(math.atan2(q.y - y, q.x - x))
        return best, bang

    # ---- a bench under the roadside trees, facing the street
    n_bench = 0
    for t in trees:
        if n_bench >= 4:
            break
        x, y = t["x"], t["y"]
        (rx, ry), bang = to_road(x, y)
        if rx is None or math.dist((x, y), (rx, ry)) > 30 or rx is None:
            continue
        bx, by = x + (rx - x) / max(1e-9, math.dist((x, y), (rx, ry))) * 1.8, y + (ry - y) / max(1e-9, math.dist((x, y), (rx, ry))) * 1.8
        if not free(bx, by) or cls(bx, by) not in ("grass", "yard", "wood"):
            continue
        yield "furniture/bench_iron", bx, by, z(bx, by), bang + rng(x, y, "brot").uniform(-6, 6), 1.0
        n_bench += 1

    # ---- the little green by the south-end trees: table and a bench
    gx, gy = -4165.0, -231.0
    if free(gx, gy):
        yield "furniture/picnic_table", gx, gy, z(gx, gy), 20.0, 1.0
        for k in range(2):
            bx, by = gx + (k * 2 - 1) * 1.6, gy + 1.2
            if free(bx, by):
                yield "furniture/bench", bx, by, z(bx, by), 20.0 + (180 if k else 0), 1.0

    # ---- a bin and a bench at the bus stops
    for p in D.points.get("bus_stop", []):
        if p.get("cell") != cell:
            continue
        x, y = p["x"], p["y"]
        (rx, ry), bang = to_road(x, y)
        for k, nm in ((1.8, "furniture/bin_steel"), (3.0, "furniture/bench_iron")):
            bx, by = x - (rx - x) / max(1e-9, math.dist((x, y), (rx, ry))) * k, y - (ry - y) / max(1e-9, math.dist((x, y), (rx, ry))) * k
            if free(bx, by):
                yield nm, bx, by, z(bx, by), bang, 1.0