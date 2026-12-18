"""c-4_-6: the east half of the villa slope - Панчарица, Ботко войвода, Деян Гьоргов,
Росен. The kindergarten (Деян Гьоргов 4) gets its yard: low wire fence with a gate to the
street, sand pit with play equipment, benches; the garage rows get gravel aprons; the
houses keep their clothes lines, beds and wood piles.

Everything is placed from the real surfaces and never stands in a traffic lane.
"""
import math
import shapely
from shapely.geometry import Point, box as sbox
from ks import D, ground, rng, surfaces, cell_box, kit

_BLOCK = ("building", "cut", "carriageway", "tram_bed", "water", "cycleway")
_DZ = {"pavement": .13, "path_paved": .13, "cycleway": .13, "steps": .13,
       "path_unpaved": .02, "grass": .06, "wood": .06, "yard": .06, "bare": .06,
       "flowerbed": .06, "industrial": .06}
_CLOTH = ["#c9c3b5", "#b4c1b4", "#cab9a9", "#a9b6c4", "#d3cbae", "#b9a7a0"]
_GRAVEL = ["#dcdad4", "#d0cec8", "#c4c2bc"]
_HOUSEY = ("house", "yes", "apartment", "apartments", "detached", "semidetached_house")


def _polys(g):
    if g is None or g.is_empty: return []
    return list(g.geoms) if g.geom_type.startswith("Multi") else [g]


def _site(cell):
    sf = surfaces(cell)
    def U(keys):
        gs = [sf[k] for k in keys if sf.get(k) is not None and not sf[k].is_empty]
        return shapely.union_all(gs) if gs else shapely.Polygon()
    blocked = U(_BLOCK + ("pavement", "path_paved", "path_unpaved", "industrial"))
    free = U(("yard", "grass", "bare")).difference(blocked).intersection(cell_box(cell))
    shapely.prepare(free)
    return sf, free


def _cls(sf, x, y):
    p = Point(x, y)
    for k in _BLOCK:
        g = sf.get(k)
        if g is not None and not g.is_empty and shapely.covers(g, p): return k
    for k, g in sf.items():
        if g is not None and not g.is_empty and shapely.covers(g, p): return k
    return None


def _pole(m, x, y, h, mat, t=.08, color=None):
    m.box(mat, (x, y, ground(x, y) + h / 2), (t, t, h), color=color)


def _seg(free, x0, y0, x1, y1):
    L = math.hypot(x1 - x0, y1 - y0)
    def ok(t0, t1):
        n = max(2, math.ceil((t1 - t0) * L / .6))
        return all(free.contains(Point(x0 + (x1 - x0) * (t0 + (t1 - t0) * i / n),
                                       y0 + (y1 - y0) * (t0 + (t1 - t0) * i / n))) for i in range(n + 1))
    if ok(0, 1):
        return (x0, y0, x1, y1)
    for k in (.75, .5, .3):
        t0, t1 = (1 - k) / 2, (1 + k) / 2
        if ok(t0, t1):
            return (x0 + (x1 - x0) * t0, y0 + (y1 - y0) * t0, x0 + (x1 - x0) * t1, y0 + (y1 - y0) * t1)
    return None


def _clothesline(m, x0, y0, x1, y1, r):
    h = 1.8
    _pole(m, x0, y0, h, "metal_dark", .07)
    _pole(m, x1, y1, h, "metal_dark", .07)
    z0, z1 = ground(x0, y0) + h, ground(x1, y1) + h
    L = math.hypot(x1 - x0, y1 - y0)
    a = math.degrees(math.atan2(y1 - y0, x1 - x0))
    m.box("metal_dark", ((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2 - .04), (L, .022, .022), rot=a)
    for i in range(r.randint(1, 3)):
        t = (i + 1) / 4 + r.uniform(-.06, .06)
        cx, cy = x0 + (x1 - x0) * t, y0 + (y1 - y0) * t
        cz = z0 + (z1 - z0) * t
        ln = r.uniform(.55, .9)
        m.box("fabric", (cx, cy, cz - ln / 2 - .05), (r.uniform(.5, .85), .03, ln), rot=a, color=r.choice(_CLOTH))


def _woodpile(m, x, y, a, r):
    z = ground(x, y)
    m.box("wood", (x, y, z + .3), (1.15, .7, .6), rot=a, color="#7d6046")
    for i in range(3):
        m.box("wood", (x + math.cos(a) * .58 - math.sin(a) * (-.35 + i * .35),
                       y + math.sin(a) * .58 + math.cos(a) * (-.35 + i * .35), z + .3),
              (.06, .3, .3), rot=a, color="#9a7c58")


def _garden(m, poly, r):
    m.drape("soil", poly, .09, 2.0)
    for _ in range(r.randint(1, 3)):
        p = poly.representative_point()
        q = poly.intersection(sbox(p.x - 1.6, p.y - 1.2, p.x + 1.6, p.y + 1.2))
        if q.is_empty: continue
        pt = q.representative_point()
        kit.add(m, "tree/shrub", 1, pos=(pt.x, pt.y, ground(pt.x, pt.y) + .08), rot=r.uniform(0, 360), scale=r.uniform(.35, .55))


def _shrub(m, x, y, r, s=None):
    kit.add(m, "tree/shrub", 1, pos=(x, y, ground(x, y) + .06), rot=r.uniform(0, 360),
            scale=s if s else r.uniform(.45, .8))


def _near_roads(cell):
    bx = cell_box(cell).buffer(60)
    out = []
    for r in D.roads:
        if r["kind"] not in ("residential", "service", "tertiary", "secondary", "unclassified", "living_street"): continue
        if r.get("bridge") or r.get("tunnel"): continue
        g = shapely.LineString([p[:2] for p in r["pts"]])
        if g.intersects(bx): out.append((g, r.get("width") or 6))
    return out


def _drive_quad(poly, roads_near, houses, water, box, width=3.0):
    """gravel drive / garage apron from the nearest road to the building's street edge"""
    c = poly.representative_point()
    best = None
    for g, w in roads_near:
        d = g.distance(c)
        if best is None or d < best[0]:
            best = (d, g.interpolate(g.project(c)))
    if best is None: return None
    d, q = best
    if d > 55: return None
    ring = list(poly.exterior.coords)[:-1]
    edge, ed = None, 1e9
    for i in range(len(ring)):
        seg = shapely.LineString([ring[i], ring[(i + 1) % len(ring)]])
        mid = seg.interpolate(seg.project(q))
        dd = mid.distance(q)
        if dd < ed: ed, edge = dd, mid
    if edge is None or ed < 2: return None
    L = math.hypot(edge.x - q.x, edge.y - q.y)
    if L < 3 or L > 55: return None
    n = max(3, math.ceil(L))
    for i in range(n + 1):
        t = i / n
        p = Point(q.x + (edge.x - q.x) * t, q.y + (edge.y - q.y) * t)
        for h in houses:
            if h.contains(p): return None
        if water is not None and water.contains(p): return None
    a = math.atan2(edge.y - q.y, edge.x - q.x)
    nx, ny = -math.sin(a) * width / 2, math.cos(a) * width / 2
    quad = shapely.Polygon([(q.x + nx, q.y + ny), (q.x - nx, q.y - ny),
                            (edge.x - nx, edge.y - ny), (edge.x + nx, edge.y + ny)])
    quad = quad.intersection(box)
    return quad if not quad.is_empty else None


def _panel(m, a, za, b, zb, color, h=1.42):
    """double-sided vertical panel between two ground points"""
    a1, a2 = (a[0], a[1], za + .02), (a[0], a[1], za + h)
    b1, b2 = (b[0], b[1], zb + .02), (b[0], b[1], zb + h)
    m.quad("concrete", a1, b1, b2, a2, color)
    m.quad("concrete", b1, a1, a2, b2, color)


def _kdg_fence(m, ring, gate):
    """low concrete panel fence with posts; the gate faces the street pavement"""
    pts = []
    for i in range(len(ring)):
        p, q = ring[i], ring[(i + 1) % len(ring)]
        L = math.hypot(q[0] - p[0], q[1] - p[1])
        n = max(1, round(L / 2.5))
        for k in range(n):
            t = k / n
            pts.append((p[0] + (q[0] - p[0]) * t, p[1] + (q[1] - p[1]) * t))
    keep = [q for q in pts if gate is None or math.hypot(q[0] - gate[0], q[1] - gate[1]) >= 2.3]
    if len(keep) < 2: return
    gaps = [math.hypot(keep[(i + 1) % len(keep)][0] - keep[i][0], keep[(i + 1) % len(keep)][1] - keep[i][1]) for i in range(len(keep))]
    start = (int(max(range(len(gaps)), key=lambda i: gaps[i])) + 1) % len(keep)
    run = [keep[(start + i) % len(keep)] for i in range(len(keep))]
    runs, cur = [], [run[0]]
    for a, b in zip(run, run[1:]):
        if math.hypot(b[0] - a[0], b[1] - a[1]) > 3.2: runs.append(cur); cur = [b]
        else: cur.append(b)
    runs.append(cur)
    for ru in runs:
        if len(ru) < 2: continue
        for j, (x, y) in enumerate(ru):
            z = ground(x, y)
            end = j == 0 or j == len(ru) - 1
            t, h = (.18, 1.72) if end else (.13, 1.5)
            m.box("concrete", (x, y, z + h / 2 - .06), (t, t, h), color="#aca595" if end else "#bab3a4")
        for a, b in zip(ru, ru[1:]):
            _panel(m, a, ground(*a), b, ground(*b), "#c9c2b3")


def build(cell, m, lod):
    if lod > 0: return
    sf, free = _site(cell)
    box = cell_box(cell)
    houses = [b.poly() for b in D.buildings if b.get("cell") == cell or shapely.Point(b["centre"]).intersects(box)]
    houses = [p for p in houses if not p.is_empty]
    water = sf.get("water")
    roads_near = _near_roads(cell)

    # ---- the kindergarten yard (Деян Гьоргов 4)
    kdg = None
    for a in D.in_cell("areas", cell):
        if a.get("kind") == "amenity=kindergarten":
            kdg = shapely.Polygon(a["ring"])
    if kdg is not None:
        ring = list(kdg.exterior.coords)[:-1]
        # gate on the side that faces Деян Гьоргов (east)
        best, gate = 1e9, None
        for i in range(len(ring)):
            p, q = ring[i], ring[(i + 1) % len(ring)]
            mid = ((p[0] + q[0]) / 2, (p[1] + q[1]) / 2)
            d = Point(mid).distance(Point(-2536, -2716))
            if d < best: best, gate = d, mid
        _kdg_fence(m, ring, gate)
        # sand pit under the play equipment, clear of the building
        bld = D.by_id["w489667558"].poly()
        pit = Point(-2562, -2717).buffer(6.0, resolution=12).intersection(kdg).difference(bld.buffer(1.5))
        if not pit.is_empty:
            m.drape("sand", pit, .05, 2.0, "#d8c9a8")
        # a few bushes along the inside of the fence
        r = rng("kdg", "yard")
        for i in range(8):
            t = i / 8
            idx = int(t * len(ring))
            p, q = ring[idx], ring[(idx + 1) % len(ring)]
            x, y = p[0] + (q[0] - p[0]) * .5, p[1] + (q[1] - p[1]) * .5
            inward = kdg.representative_point()
            dx, dy = inward.x - x, inward.y - y
            dl = math.hypot(dx, dy) or 1
            x, y = x + dx / dl * 1.6, y + dy / dl * 1.6
            if free.contains(Point(x, y)) and not bld.buffer(1).contains(Point(x, y)):
                _shrub(m, x, y, r, s=r.uniform(.5, .9))

    # ---- yard life and garage aprons
    for b in D.in_cell("buildings", cell):
        kind = b.get("kind")
        bp = b.poly()
        r = rng(b.id, "yard")
        if kind in ("garage", "garages"):
            quad = _drive_quad(bp, roads_near, houses, water, box, width=4.5)
            if quad is not None and quad.area > 6:
                m.drape("gravel", quad, .06, 2.0, r.choice(_GRAVEL))
            continue
        if kind not in _HOUSEY or (b.get("levels") or 9) > 3: continue
        zone = bp.buffer(7).intersection(free)
        parts = [p for p in _polys(zone) if p.area > 40 and not p.intersection(bp.buffer(1.5)).is_empty]
        if not parts: continue
        yard = max(parts, key=lambda p: p.area).intersection(box)
        if yard.is_empty or yard.area < 25: continue
        c = yard.representative_point()
        if r.random() < .5:
            quad = _drive_quad(bp, roads_near, houses, water, box, width=3.0)
            if quad is not None and quad.area > 6:
                m.drape("gravel", quad, .06, 2.0, r.choice(_GRAVEL))
        ex = list(yard.exterior.coords)[:-1]
        far = max(ex, key=lambda p: (p[0] - c.x) ** 2 + (p[1] - c.y) ** 2)
        mx, my = (c.x + far[0]) / 2, (c.y + far[1]) / 2
        dx, dy = far[0] - c.x, far[1] - c.y
        L = math.hypot(dx, dy) or 1
        px, py = -dy / L * 2.5, dx / L * 2.5
        if r.random() < .38 and L > 6:
            s = _seg(free, mx - px, my - py, mx + px, my + py)
            if s: _clothesline(m, *s, r)
        if r.random() < .45:
            bed = yard.buffer(-1.6).intersection(sbox(c.x - 3, c.y - 2.2, c.x + 3, c.y + 2.2))
            if not bed.is_empty and bed.area > 10:
                _garden(m, bed.intersection(box), r)
        if r.random() < .35:
            for pull in (.15, .3, .45):
                wx, wy = far[0] + (c.x - far[0]) * pull, far[1] + (c.y - far[1]) * pull
                if free.contains(Point(wx, wy)):
                    _woodpile(m, wx, wy, math.atan2(dy, dx), r)
                    break
        if r.random() < .3:
            p = yard.buffer(-1.2).representative_point()
            if r.random() < .4:
                kit.add(m, "tree/fruit", 1, pos=(p.x, p.y, ground(p.x, p.y) + .05), rot=r.uniform(0, 360), scale=r.uniform(.6, .85))
            else:
                _shrub(m, p.x, p.y, r)


def place(cell):
    sf, free = _site(cell)
    kdg = None
    for a in D.in_cell("areas", cell):
        if a.get("kind") == "amenity=kindergarten":
            kdg = shapely.Polygon(a["ring"])
    bld = D.by_id["w489667558"].poly()

    def ok(x, y, want=None):
        c = _cls(sf, x, y)
        return c is not None and c not in _BLOCK and (want is None or c in want)
    def z(x, y):
        c = _cls(sf, x, y)
        return float(ground(x, y)) + _DZ.get(c, 0.0)
    def in_kdg(x, y):
        return kdg is not None and kdg.contains(Point(x, y)) and not bld.buffer(1.2).contains(Point(x, y))
    out = []
    # kindergarten yard: benches towards the building, play equipment on the sand
    for x, y, rot in [(-2570, -2718, 90), (-2556, -2724, 45), (-2545, -2710, 0)]:
        if in_kdg(x, y):
            out.append(("furniture/bench", x, y, z(x, y), rot, 1.0))
    for name, x, y, rot in [("swing", -2563, -2716, 20), ("slide", -2554, -2719, 200),
                            ("climbing_frame", -2569, -2711, 0), ("spring_rider", -2560, -2723, 90),
                            ("spring_rider", -2566, -2725, 160)]:
        if in_kdg(x, y):
            out.append((f"furniture/{name}", x, y, z(x, y), rot, 1.0))
    # Ботко войвода / Панчарица corner
    for x, y, rot in [(-2441.0, -2780.5, 135), (-2447.5, -2774.0, 315)]:
        if ok(x, y, ("pavement", "path_paved", "yard", "grass")):
            out.append(("furniture/bench", x, y, z(x, y), rot, 1.0))
    for x, y in [(-2444.0, -2774.0), (-2445.5, -2780.0)]:
        if ok(x, y, ("pavement", "path_paved")):
            out.append(("furniture/bin_steel", x, y, z(x, y), 0, 1.0))
    # garage clusters: waste containers at the ends
    for x, y, rot in [(-2468.5, -2706.0, 0), (-2531.0, -2690.0, 90), (-2501.5, -2627.5, 0), (-2545.0, -2740.0, 0)]:
        if ok(x, y, ("yard", "grass", "bare", "pavement")):
            out.append(("furniture/container", x, y, z(x, y), rot, 1.0))
    return out