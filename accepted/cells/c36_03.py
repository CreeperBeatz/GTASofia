"""c36_03 - Iztok SE, streets Вълко Радински / Самоков / Чарлз Дарвин / Асен Пейков.

Cell life around the big blocks: worn gravel footpaths across the yard belts between the
parallel streets and to the back doors, garden fences around the old house plots, and the
kindergarten's own yard - a low metal fence with a gate to the street, a sand patch with a
swing, a slide and a climbing frame, benches by the tower and panel entrances, one waste
container group at blk 47's back corner.
"""
import math
import shapely
from shapely.geometry import LineString, Point, Polygon
from shapely.ops import nearest_points
from ks import D, ground, rng, surfaces, cell_box
from ks import roads as R

CELL = "c36_03"
KG = "w1259454438"          # the kindergarten
TOWERS = ("w166205063", "w166204804")
PANELS = ("w166205619", "w166205545", "w166205445")

PATH_W = 1.3          # worn footpath width
FENCE_H = 1.15        # garden fence height
POST_STEP = 3.0       # fence post spacing
KG_FENCE = 1.2        # kindergarten fence height
_DZ = {"pavement": .13, "path_paved": .13, "yard": .06, "grass": .06, "bare": .0, "path_unpaved": .02}
_DIRT = ("yard", "grass", "bare", "path_unpaved")


def _cls(x, y, sf):
    pt = Point(x, y)
    for k, g in sf.items():
        if g is not None and shapely.covers(g, pt):
            return k
    return None


def _dirt(sf):
    gs = [sf.get(k) for k in _DIRT if sf.get(k) is not None]
    return shapely.unary_union(gs) if gs else None


def _fence(m, ring, r, mat, gate_at=None, gate_w=2.0, h=FENCE_H):
    """Posts + rails around a closed ring of 2D points; one gap for the gate."""
    pts = list(ring)
    if len(pts) < 4:
        return
    segs = []
    n = len(pts)
    for i in range(n):
        p, q = pts[i], pts[(i + 1) % n]
        L = math.dist(p, q)
        if L < .3:
            continue
        k = max(1, int(L / POST_STEP))
        for j in range(k):
            a = (p[0] + (q[0] - p[0]) * j / k, p[1] + (q[1] - p[1]) * j / k)
            b = (p[0] + (q[0] - p[0]) * (j + 1) / k, p[1] + (q[1] - p[1]) * (j + 1) / k)
            segs.append((a, b))
    for a, b in segs:
        mx, my = (a[0] + b[0]) / 2, (a[1] + b[1]) / 2
        if gate_at and math.dist((mx, my), gate_at) < gate_w:
            continue
        ang = math.degrees(math.atan2(b[1] - a[1], b[0] - a[0]))
        zg = (ground(a[0], a[1]) + ground(b[0], b[1])) / 2   # terrain is not at 0 here
        if mat == "tube":
            for z in (zg + .5, zg + h - .2):
                m.tube("metal_dark", [(a[0], a[1], z), (b[0], b[1], z)], .024, 5)
            m.box("metal_dark", (mx, my, zg + h / 2), (.07, .07, h), rot=ang, color="#4c5250")
        else:
            for z in (zg + .45, zg + .95):
                m.quad("wood", (a[0], a[1], z - .09), (b[0], b[1], z - .09), (b[0], b[1], z + .09), (a[0], a[1], z + .09), color="#8a6a48")
                m.quad("wood", (a[0], a[1], z + .09), (b[0], b[1], z + .09), (b[0], b[1], z - .09), (a[0], a[1], z - .09), color="#8a6a48")
            m.box("wood", (mx, my, zg + h / 2), (.08, .08, h), rot=ang, color="#7b5c3e")


def _kg_yard(cell, box):
    """(fence ring points, gate point, sand rectangle) for the kindergarten yard, or Nones.

    Deterministic: same inputs, same output, on every run.
    """
    b = D.by_id[KG]
    kp = b.poly()
    ring_poly = kp.buffer(9.0).intersection(box)
    if ring_poly.is_empty:
        return None, None, None
    # keep the fence out of neighbouring houses and out of the carriageway
    others = shapely.unary_union([b.poly().buffer(.6)
                                  for b in D.in_cell("buildings", CELL) if b["id"] != KG])
    ring_poly = ring_poly.difference(others)
    car = surfaces(cell).get("carriageway")
    if car is not None:
        ring_poly = ring_poly.difference(car.buffer(.3))
    if ring_poly.is_empty:
        return None, None, None
    if ring_poly.geom_type != "Polygon":
        ring_poly = max(ring_poly.geoms, key=lambda g: g.area)
    ring = list(ring_poly.exterior.coords)[:-1]
    # gate: ring point nearest to the closest street
    roads = [x for x in D.in_cell("roads", CELL) if x["kind"] == "residential" and len(x["pts"]) > 1]
    gate, best = None, 1e18
    for x_, y_ in ring:
        for rd in roads:
            q = nearest_points(Point(x_, y_), LineString(rd["pts"]))[1]
            dd = (q.x - x_) ** 2 + (q.y - y_) ** 2
            if dd < best:
                best, gate = dd, (x_, y_)
    # sand patch: a rectangle against one long wall, 1..6 m out into the yard
    sf = surfaces(cell)
    sand = None
    cands = sorted(b["edges"], key=lambda e: -e["len"])
    for e in cands:
        if e["len"] < 8:
            continue
        R_ = b["ring"]
        p, q = R_[e["i"]], R_[(e["i"] + 1) % len(R_)]
        ex, ey = q[0] - p[0], q[1] - p[1]
        L = math.hypot(ex, ey) or 1
        ex, ey = ex / L, ey / L
        nx, ny = e["normal"]
        mx, my = (p[0] + q[0]) / 2, (p[1] + q[1]) / 2
        hw = min(4.0, L / 2 - 1)
        corners = [(mx + ex * s * hw + nx * d, my + ey * s * hw + ny * d)
                   for s in (-1, 1) for d in (1.2, 6.0)]
        ok = all(box.buffer(-2.5).covers(Point(cx, cy))
                 and not kp.buffer(.4).covers(Point(cx, cy))
                 and _cls(cx, cy, sf) in ("yard", "grass", "bare")
                 and not R.in_lane(cx, cy, .8) for cx, cy in corners)
        if ok:
            sand = [(mx - ex * hw + nx * 1.2, my - ey * hw + ny * 1.2),
                    (mx + ex * hw + nx * 1.2, my + ey * hw + ny * 1.2),
                    (mx + ex * hw + nx * 6.0, my + ey * hw + ny * 6.0),
                    (mx - ex * hw + nx * 6.0, my - ey * hw + ny * 6.0)]
            break
    return ring, gate, sand


def build(cell, m, lod):
    if lod != 0:
        return                      # the yard details are lod0-only; lod1 stays empty
    sf = surfaces(cell)
    box = cell_box(cell)
    dirt = _dirt(sf)
    r = rng(CELL, "details")

    roads = [x for x in D.in_cell("roads", CELL) if x["kind"] == "residential" and len(x["pts"]) > 1]
    lines = [(LineString(x["pts"]), x) for x in roads]

    # ---- 1. worn footpaths across the yard belts between parallel streets
    if dirt is not None:
        used = set()
        npaths = 0
        for i, (ga, ra) in enumerate(lines):
            for j, (gb, rb) in enumerate(lines):
                if j <= i or (i, j) in used:
                    continue
                aa = math.atan2(ra["pts"][-1][1] - ra["pts"][0][1], ra["pts"][-1][0] - ra["pts"][0][0])
                ab = math.atan2(rb["pts"][-1][1] - rb["pts"][0][1], rb["pts"][-1][0] - rb["pts"][0][0])
                d = math.degrees(abs(aa - ab)) % 180
                d = min(d, 180 - d)
                dist = ga.distance(gb)
                if d < 25 and 30 < dist < 95 and npaths < 8:
                    used.add((i, j))
                    npaths += 1
                    qa, qb = nearest_points(ga, gb)
                    mid = ((qa.x + qb.x) / 2, (qa.y + qb.y) / 2)
                    nrm = (-(qb.y - qa.y), (qb.x - qa.x))
                    ln = math.hypot(*nrm) or 1
                    jitter = r.uniform(-6, 6)
                    mid = (mid[0] + nrm[0] / ln * jitter, mid[1] + nrm[1] / ln * jitter)
                    line = LineString([(qa.x, qa.y), mid, (qb.x, qb.y)])
                    poly = line.buffer(PATH_W / 2, cap_style=1).intersection(dirt).intersection(box)
                    if poly.area > 4:
                        m.drape("gravel", poly, .09, step=2)

        # ---- 2. stubs to the back doors across the yard
        for b in D.in_cell("buildings", CELL):
            if b["kind"] != "apartments" or b["levels"] < 4:
                continue
            rr = rng(b["id"], "stub")
            free = [e for e in b["edges"] if not e.get("road") and e["party"] < .5 and e["len"] > 6]
            for e in free[:1]:
                if rr.random() < .35:
                    continue
                R_ = b["ring"]
                p, q = R_[e["i"]], R_[(e["i"] + 1) % len(R_)]
                mx, my = (p[0] + q[0]) / 2, (p[1] + q[1]) / 2
                nx, ny = e["normal"]
                L = rr.uniform(3.5, 8)
                line = LineString([(mx + nx * .3, my + ny * .3), (mx + nx * L, my + ny * L)])
                poly = line.buffer(.6, cap_style=1).intersection(dirt).intersection(box)
                if poly.area > 2:
                    m.drape("gravel", poly, .09, step=2)

    # ---- 3. kindergarten yard: metal fence with a gate, sand patch
    ring, gate, sand = _kg_yard(cell, box)
    if ring:
        _fence(m, ring, rng(KG, "kgf"), "tube", gate_at=gate, gate_w=3.0, h=KG_FENCE)
    if sand:
        m.drape("gravel", Polygon(sand), .08, step=2, color="#c6b283")

    # ---- 4. garden fences around the old house plots
    if lod == 0 and dirt is not None:
        allb = {x["id"]: x for x in D.in_cell("buildings", CELL)}
        for b in D.in_cell("buildings", CELL):
            if b["kind"] not in ("house", "detached", "semidetached_house", "yes") or b["levels"] > 3:
                continue
            rr = rng(b["id"], "garden")
            if rr.random() < .4:
                continue
            # semi-detached pairs touch: fence the pair as one plot, else the fence
            # ring would cut through the neighbour
            group = [b]
            for n in allb.values():
                if n["id"] != b["id"] and b.poly().distance(n.poly()) < 1.0:
                    if n["id"] not in [g["id"] for g in group]:
                        group.append(n)
            members = {g["id"] for g in group}
            src = shapely.unary_union([g.poly() for g in group])
            others = shapely.unary_union([x.poly().buffer(.3)
                                          for x in allb.values() if x["id"] not in members])
            plot = src.buffer(rr.uniform(3.0, 4.6)).intersection(box).difference(others)
            car = sf.get("carriageway")
            if car is not None:
                plot = plot.difference(car.buffer(.3))
            if plot.is_empty or plot.area < 60:
                continue
            if plot.geom_type != "Polygon":
                plot = max(plot.geoms, key=lambda g: g.area)
            ring2 = list(plot.exterior.coords)[:-1]
            mat = "tube" if rr.random() < .55 else "board"
            gate2 = None
            best = 1e18
            for x_, y_ in ring2:
                for ga, _ in lines:
                    q = nearest_points(Point(x_, y_), ga)[1]
                    dd = (q.x - x_) ** 2 + (q.y - y_) ** 2
                    if dd < best:
                        best, gate2 = dd, (x_, y_)
            _fence(m, ring2, rr, mat, gate_at=gate2)


def place(cell):
    box = cell_box(cell)
    sf = surfaces(cell)

    def free(x, y, okc):
        if not box.buffer(-2).covers(Point(x, y)):
            return False
        c = _cls(x, y, sf)
        return c in okc and not R.in_lane(x, y, .4)

    # ---- kindergarten playground on the sand patch + a bench by the gate
    ring, gate, sand = _kg_yard(cell, box)
    if sand:
        cx = sum(p[0] for p in sand) / 4
        cy = sum(p[1] for p in sand) / 4
        ex, ey = sand[1][0] - sand[0][0], sand[1][1] - sand[0][1]
        L = math.hypot(ex, ey) or 1
        ex, ey = ex / L, ey / L
        z = ground(cx, cy) + .08
        yaw = math.degrees(math.atan2(ey, ex))
        yield "furniture/swing", cx - ex * 2.0, cy - ey * 2.0, z, yaw, 1.0
        yield "furniture/slide", cx + ex * 2.0, cy + ey * 2.0, z, yaw + 90, 1.0
        yield "furniture/climbing_frame", cx + ey * 1.2, cy - ex * 1.2, z, yaw, 1.0
    if gate:
        b = D.by_id[KG]
        kx, ky = b.poly().centroid.x, b.poly().centroid.y
        tx, ty = kx - gate[0], ky - gate[1]
        tl = math.hypot(tx, ty) or 1
        x, y = gate[0] + tx / tl * 2.5, gate[1] + ty / tl * 2.5
        if free(x, y, ("yard", "grass")):
            yield "furniture/bench", x, y, ground(x, y) + .06, math.degrees(math.atan2(ty, tx)), 1.0

    # ---- benches by the tower and panel entrances
    n = 0
    for bid in TOWERS + PANELS:
        if n >= 5:
            break
        b = D.by_id[bid]
        if b["kind"] != "apartments":
            continue
        rr = rng(bid, "bench")
        if rr.random() < .4:
            continue
        e = b.main_edge()
        R_ = b["ring"]
        p, q = R_[e["i"]], R_[(e["i"] + 1) % len(R_)]
        t = rr.uniform(.3, .7)
        x, y = p[0] + (q[0] - p[0]) * t, p[1] + (q[1] - p[1]) * t
        nx, ny = e["normal"]
        x, y = x + nx * 1.7, y + ny * 1.7
        if free(x, y, ("pavement", "path_paved")):
            yield "furniture/bench", x, y, ground(x, y) + .13, math.degrees(math.atan2(ny, nx)) + rr.uniform(-6, 6), 1.0
            n += 1

    # ---- one waste container group at blk 47's back corner
    b = D.by_id["w166205619"]
    free_e = [e for e in b["edges"] if not e.get("road") and e["party"] < .5 and e["len"] > 10]
    if free_e:
        e = max(free_e, key=lambda e: e["len"])
        R_ = b["ring"]
        p, q = R_[e["i"]], R_[(e["i"] + 1) % len(R_)]
        mx, my = (p[0] + q[0]) / 2, (p[1] + q[1]) / 2
        nx, ny = e["normal"]
        ang = math.degrees(math.atan2(ny, nx))
        for k in range(2):
            ox, oy = mx + nx * 2.6 + nx * 0, my + ny * 2.6
            ox += -ny * (k * 2.6) * .3
            oy += nx * (k * 2.6)
            if free(ox, oy, ("yard", "grass", "bare")):
                yield "furniture/container" if k == 0 else "furniture/container_green", ox, oy, ground(ox, oy) + .06, ang, 1.0
