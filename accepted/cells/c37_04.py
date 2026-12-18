"""c37_04 - Iztok SE, streets Чехов / Шевченко / Григоров / Стоянов / Люлякова градина.

Courtyard life the generic modules leave empty: worn gravel footpaths cut across the yard
belts between the parallel streets and to the back doors, garden fences (tube or board)
around the old house plots with a gate to the street, benches by the entrances, groups of
grey waste containers at the blocks' back corners, two transformer huts in the yards.
"""
import math
import shapely
from shapely.geometry import LineString, Point, Polygon
from shapely.ops import nearest_points
from ks import D, ground, rng, surfaces, cell_box
from ks import roads as R
from ks.mesh import Mesh

CELL = "c37_04"

PATH_W = 1.3          # worn footpath width
FENCE_H = 1.15        # garden fence height
POST_STEP = 2.6       # fence post spacing
HUT = (2.6, 1.8, 2.4)  # transformer hut sx, sy, sz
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


def _fence(m, ring, r, mat, gate_at=None, gate_w=2.0):
    """Posts + rails around a closed ring of 2D points; one gap for the gate."""
    pts = list(ring)
    if len(pts) < 4:
        return
    h = FENCE_H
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
            for z in (zg + .5, zg + .95):
                m.tube("metal_dark", [(a[0], a[1], z), (b[0], b[1], z)], .024, 5)
            m.box("metal_dark", (mx, my, zg + h / 2), (.07, .07, h), rot=ang, color="#4c5250")
        else:
            for z in (zg + .35, zg + .7, zg + 1.02):
                m.quad("wood", (a[0], a[1], z - .09), (b[0], b[1], z - .09), (b[0], b[1], z + .09), (a[0], a[1], z + .09), color="#8a6a48")
                m.quad("wood", (a[0], a[1], z + .09), (b[0], b[1], z + .09), (b[0], b[1], z - .09), (a[0], a[1], z - .09), color="#8a6a48")
            m.box("wood", (mx, my, zg + h / 2), (.08, .08, h), rot=ang, color="#7b5c3e")


def _hut(m, x, y, ang):
    sx, sy, sz = HUT
    zg = ground(x, y)
    m.box("concrete", (x, y, zg + sz / 2), (sx, sy, sz), rot=ang, color="#a8a49a")
    m.box("concrete", (x, y, zg + sz + .06), (sx + .3, sy + .3, .12), rot=ang, color="#8f8b81")
    # door leaf + vent slots on the long side
    c, s = math.cos(math.radians(ang)), math.sin(math.radians(ang))
    dx, dy = x + c * (sx / 2 + .01), y + s * (sx / 2 + .01)
    m.quad("metal_dark", (dx - s * .5, dy + c * .5, zg + .1), (dx + s * .5, dy - c * .5, zg + .1),
           (dx + s * .5, dy - c * .5, zg + 1.9), (dx - s * .5, dy + c * .5, zg + 1.9), color="#5d6163")


def build(cell, m, lod):
    sf = surfaces(cell)
    box = cell_box(cell)
    dirt = _dirt(sf)
    if dirt is None:
        return
    r = rng(cell, "details")

    # ---- 1. worn footpaths cut across the yard belts between parallel streets
    roads = [x for x in D.in_cell("roads", cell) if x["kind"] == "residential" and len(x["pts"]) > 1]
    lines = [(LineString(x["pts"]), x) for x in roads]
    used = set()
    for i, (ga, ra) in enumerate(lines):
        for j, (gb, rb) in enumerate(lines):
            if j <= i or (i, j) in used:
                continue
            aa = math.atan2(ra["pts"][-1][1] - ra["pts"][0][1], ra["pts"][-1][0] - ra["pts"][0][0])
            ab = math.atan2(rb["pts"][-1][1] - rb["pts"][0][1], rb["pts"][-1][0] - rb["pts"][0][0])
            d = math.degrees(abs(aa - ab)) % 180
            d = min(d, 180 - d)
            dist = ga.distance(gb)
            if d < 25 and 30 < dist < 95:
                used.add((i, j))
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
    for b in D.in_cell("buildings", cell):
        if b["kind"] not in ("apartments", "yes"):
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

    # ---- 3. garden fences around the old house plots
    if lod == 0:
        for b in D.in_cell("buildings", cell):
            if b["kind"] not in ("house", "detached", "semidetached_house", "yes") or b["levels"] > 3:
                continue
            rr = rng(b["id"], "garden")
            if rr.random() < .3:
                continue
            # semi-detached pairs touch: fence the pair as one plot, else the fence
            # ring would cut through the neighbour
            allb = {x["id"]: x for x in D.in_cell("buildings", CELL)}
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
            ring = list(plot.exterior.coords)[:-1]
            mat = "tube" if rr.random() < .55 else "board"
            # gate: ring point nearest to the closest road
            gate = None
            best = 1e18
            for x_, y_ in ring:
                for ga, _ in lines:
                    q = nearest_points(Point(x_, y_), ga)[1]
                    dd = (q.x - x_) ** 2 + (q.y - y_) ** 2
                    if dd < best:
                        best, gate = dd, (x_, y_)
            _fence(m, ring, rr, mat, gate_at=gate)

    # ---- 4. transformer huts at two blocks' back corners
    for bid, off in (("w166205485", 7.0), ("w166204378", 6.0)):
        b = D.by_id[bid]
        free = sorted([e for e in b["edges"] if not e.get("road") and e["party"] < .5 and e["len"] > 10], key=lambda e: -e["len"])
        for e in free:
            R_ = b["ring"]
            p, q = R_[e["i"]], R_[(e["i"] + 1) % len(R_)]
            mx, my = (p[0] + q[0]) / 2, (p[1] + q[1]) / 2
            nx, ny = e["normal"]
            x, y = mx + nx * off, my + ny * off
            if not box.buffer(-4).covers(Point(x, y)):
                continue
            if R.in_lane(x, y, 1.0) or _cls(x, y, sf) in ("building", "carriageway"):
                continue
            _hut(m, x, y, math.degrees(math.atan2(ny, nx)))
            break


def place(cell):
    sf = surfaces(cell)
    box = cell_box(cell)

    def free(x, y, okc):
        if not box.buffer(-2).covers(Point(x, y)):
            return False
        c = _cls(x, y, sf)
        return c in okc and not R.in_lane(x, y, .4)

    # benches by the entrances of the longer apartment blocks
    n = 0
    for b in D.in_cell("buildings", cell):
        if b["kind"] not in ("apartments",) or b["levels"] < 4 or n >= 8:
            continue
        rr = rng(b["id"], "bench")
        if rr.random() < .45:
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
    # waste container groups at the back corners of the big blocks
    groups = 0
    for b in D.in_cell("buildings", cell):
        if b["kind"] not in ("apartments",) or groups >= 4 or b["area"] < 250:
            continue
        rr = rng(b["id"], "wd")
        free_e = [e for e in b["edges"] if not e.get("road") and e["party"] < .5 and e["len"] > 10]
        if not free_e:
            continue
        e = max(free_e, key=lambda e: e["len"])
        R_ = b["ring"]
        p, q = R_[e["i"]], R_[(e["i"] + 1) % len(R_)]
        mx, my = (p[0] + q[0]) / 2, (p[1] + q[1]) / 2
        nx, ny = e["normal"]
        x, y = mx + nx * 2.6, my + ny * 2.6
        if not free(x, y, ("yard", "grass", "bare")):
            continue
        ang = math.degrees(math.atan2(ny, nx))
        for k in range(2):
            ox, oy = x - ny * (k * 2.6) * .3, y + nx * (k * 2.6)
            if free(ox, oy, ("yard", "grass", "bare")):
                yield "furniture/container" if k == 0 else "furniture/container_green", ox, oy, ground(ox, oy) + .06, ang, 1.0
        groups += 1
    # a couple of steel bins near the shops' corner
    for bid in ("w166205485", "w166203984"):
        b = D.by_id[bid]
        e = b.main_edge()
        R_ = b["ring"]
        p, q = R_[e["i"]], R_[(e["i"] + 1) % len(R_)]
        t = .25
        x, y = p[0] + (q[0] - p[0]) * t, p[1] + (q[1] - p[1]) * t
        nx, ny = e["normal"]
        x, y = x + nx * 1.5, y + ny * 1.5
        if free(x, y, ("pavement", "path_paved", "yard")):
            yield "furniture/bin_steel", x, y, ground(x, y) + .13, rng(bid, "bin").uniform(0, 360), 1.0