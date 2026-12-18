"""c48_15 — the old village (маала) around 511-та street, Hristo Botev north-west.

Low lime-washed houses with tile roofs on big plots, sheds and one garage between them,
three village shops on 511-та, open grass where the new blocks did not reach.
This file adds what the generic modules leave empty: the worn dirt paths people actually
take from door to gate and across the plots, low garden fences (wire and a few plaster
garden walls), clothes lines, vegetable plots, flower boxes by the shops, and the odd
bench, bin, fruit tree and shrub.
"""
import math
import numpy as np
import shapely
from shapely.geometry import LineString, Point, box
from ks import D, ground, rng
from ks import roads as RO

CELL = "c48_15"

SOIL = "soil"
WOOD = "#7a6a52"
WIRE = "#8f9491"
POST = "#6e5c44"
LAUNDRY = ["#a8564e", "#7a8894", "#d8d2c2", "#6a7a5a", "#8a6a86"]
WALLC = ["#c9c0ae", "#d3c9b6", "#bfb6a4"]          # low garden walls, sun-faded plaster
ROW = "#4e6a38"                                     # vegetable rows

_cache = {}


def _prep(cell):
    if cell in _cache:
        return _cache[cell]
    bx = D.cells[cell]["bounds"]
    boxc = box(*bx)
    clip = boxc.buffer(1.0)
    roads = [r for r in D.roads if r["kind"] in ("residential", "tertiary", "service") and not r["tunnel"]]
    lane = shapely.union_all([RO.line(r).buffer(r["width"] / 2 - .1, cap_style=2) for r in RO.drivable()
                              if not r["tunnel"] and not r["bridge"] and RO.line(r).intersects(boxc.buffer(30))])
    hs = shapely.union_all([shapely.Polygon(b["ring"], b["holes"]).buffer(-.3) for b in D.buildings
                            if shapely.Polygon(b["ring"], b["holes"]).intersects(boxc.buffer(30))])
    shapely.prepare(lane)
    shapely.prepare(hs)
    _cache[cell] = (boxc, clip, lane, hs, roads)
    return _cache[cell]


def _bad(p, clip, lane, hs, m=0.35):
    q = Point(p)
    return lane.contains(q) or hs.contains(q) or not clip.contains(q)


def _clear(pts, clip, lane, hs, m=0.35):
    l = LineString(pts)
    n = max(2, int(l.length / 0.6))
    return not any(_bad(l.interpolate(t, normalized=True), clip, lane, hs, m) for t in np.linspace(0, 1, n))


def _door(b):
    me = b.main_edge()
    if not me:
        return None, None
    i = me["i"]
    R = b["ring"]
    p, q = R[i], R[(i + 1) % len(R)]
    return ((p[0] + q[0]) / 2, (p[1] + q[1]) / 2), me


def _paths(cell, clip, lane, hs, roads):
    """Worn dirt: every house gets a path from its door to the street edge, bent around
    neighbours; nearby path ends are then joined so the plots form a real foot network."""
    out, ends = [], []
    for b in D.in_cell("buildings", cell):
        if b["kind"] == "shed":
            continue
        d, me = _door(b)
        if d is None:
            continue
        best = None
        for r in roads:
            l = LineString(r["pts"])
            dd = l.distance(Point(d))
            if dd < 30 and (best is None or dd < best[0]):
                best = (dd, r, l.interpolate(l.project(Point(d))))
        if best is None:
            continue
        dd, r, np_ = best
        stop = dd - (r["width"] / 2 + 1.6)
        if stop < 1.5:
            continue
        ux, uy = (np_.x - d[0]) / dd, (np_.y - d[1]) / dd
        end = (d[0] + ux * stop, d[1] + uy * stop)
        if not clip.contains(Point(end)):
            inter = LineString([d, end]).intersection(clip.boundary)
            if inter.is_empty:
                continue
            pts = sum([list(g.coords) for g in shapely.get_parts(inter)], [])
            if not pts:
                continue
            end = min(pts, key=lambda c: (c[0] - d[0]) ** 2 + (c[1] - d[1]) ** 2)
        r_ = rng(b["id"], "path")
        nx, ny = -uy, ux
        found = None
        for j in (0, r_.uniform(1.5, 3), -r_.uniform(1.5, 3), r_.uniform(3, 5), -r_.uniform(3, 5)):
            mid = ((d[0] + end[0]) / 2 + nx * j, (d[1] + end[1]) / 2 + ny * j)
            if _clear([d, mid, end], clip, lane, hs):
                found = [d, mid, end]
                break
        if found is None:
            for j in (2.5, -2.5, 4.5, -4.5):
                m1 = (d[0] + nx * j, d[1] + ny * j)
                m2 = ((m1[0] + end[0]) / 2 + nx * j * .5, (m1[1] + end[1]) / 2 + ny * j * .5)
                if _clear([d, m1, m2, end], clip, lane, hs):
                    found = [d, m1, m2, end]
                    break
        if found is None:
            continue
        out.append(found)
        ends.append(found[-1])
    # join the network: nearest clear pairs first, one connection per end
    cand = []
    for i in range(len(ends)):
        for j in range(i + 1, len(ends)):
            L = math.dist(ends[i], ends[j])
            if 8 < L < 28:
                cand.append((L, i, j))
    cand.sort()
    taken = []
    for L, i, j in cand:
        if len(taken) >= 14:
            break
        a, b_ = ends[i], ends[j]
        if any(math.dist(a, t) < 6 for t in taken) or any(math.dist(b_, t) < 6 for t in taken):
            continue
        if not _clear([a, b_], clip, lane, hs):
            continue
        out.append([a, b_])
        taken += [a, b_]
    # a worn path across the open grass in the north-east
    for poly in ([(7908, 1568), (7940, 1550), (7972, 1532), (7990, 1524)],
                 [(7930, 1590), (7958, 1562), (7982, 1543)]):
        if _clear(poly, clip, lane, hs):
            out.append(poly)
    return out


def _fences(cell, m, clip, lane, hs):
    """Low garden fences on the street side of a selection of houses: wire on wooden
    posts, every third run a low plaster garden wall. Gaps at the door path."""
    ids = ["w473900332", "w473900362", "w474697512", "w474697686", "w474697760", "w473899341",
           "w474697652", "w473899389", "w474697701", "w474697694", "w474697503",
           "w474697614", "w474697736", "w473899406"]
    byid = {b["id"]: b for b in D.in_cell("buildings", cell)}
    k = 0
    for bid in ids:
        b = byid.get(bid)
        if b is None:
            continue
        me = b.main_edge()
        if not me:
            continue
        i = me["i"]
        R = b["ring"]
        p, q = R[i], R[(i + 1) % len(R)]
        L = math.dist(p, q)
        if L < 4:
            continue
        nx, ny = me["normal"]
        ux, uy = (q[0] - p[0]) / L, (q[1] - p[1]) / L
        off = 2.0
        a = (p[0] + nx * off, p[1] + ny * off)
        du = L / 2
        ed = b.get("entrances") or []
        if ed and ed[0]["edge"] == i:
            du = ed[0]["at"]
        segs, cur = [], []
        for t in np.linspace(0, L, max(2, int(L / 0.5))):
            pt = (a[0] + ux * t, a[1] + uy * t)
            if _bad(pt, clip, lane, hs) or abs(t - du) < 0.9:
                if len(cur) >= 2:
                    segs.append(cur)
                cur = []
            else:
                cur.append(pt)
        if len(cur) >= 2:
            segs.append(cur)
        if sum(len(s) for s in segs) < 6:
            continue
        k += 1
        wall = rng(bid, "fence").random() < 0.3
        if wall:
            wc = WALLC[k % len(WALLC)]
            for s in segs:
                for t in range(len(s) - 1):
                    p0, p1 = s[t], s[t + 1]
                    Ls = math.dist(p0, p1)
                    if Ls < 1e-6:
                        continue
                    ang = math.degrees(math.atan2(p1[1] - p0[1], p1[0] - p0[0]))
                    zm = (ground(*p0) + ground(*p1)) / 2
                    m.box("plaster", ((p0[0] + p1[0]) / 2, (p0[1] + p1[1]) / 2, zm + 0.24),
                          (Ls + 0.02, 0.14, 0.48), ang, wc)
                    m.box("concrete", ((p0[0] + p1[0]) / 2, (p0[1] + p1[1]) / 2, zm + 0.50),
                          (Ls + 0.06, 0.20, 0.06), ang, "#a8a297")
        else:
            pts = []
            for s in segs:
                pts += s
            # posts every ~2.2 m along each segment, wires between consecutive posts
            for s in segs:
                acc = 0.0
                prev = s[0]
                zprev = ground(*s[0])
                for t in range(1, len(s)):
                    acc += math.dist(s[t - 1], s[t])
                    if acc >= 2.2 or t == len(s) - 1:
                        acc = 0.0
                        pp, pz = s[t], ground(*s[t])
                        m.box("wood", (pp[0], pp[1], pz + 0.53), (0.08, 0.08, 1.06), 0, POST)
                        for h in (0.55, 0.8, 1.02):
                            m.tube("rail", [[prev[0], prev[1], zprev + h], [pp[0], pp[1], pz + h]], 0.012, 4, WIRE)
                        prev, zprev = pp, pz


def _lines(cell, m, clip, lane, hs):
    """Clothes lines in open yard spots: two posts, a sagging wire, a few cloths."""
    spots = [(7852, 1524), (7866, 1552), (7908, 1532), (7946, 1452), (7817, 1585), (7967, 1540), (7884, 1447)]
    for n, (x, y) in enumerate(spots):
        r = rng("line", n)
        if any(_bad((x + 2.2 * math.cos(a), y + 2.2 * math.sin(a)), clip, lane, hs, 0.3)
               for a in np.linspace(0, 2 * math.pi, 8, endpoint=False)):
            continue
        ang = r.uniform(0, math.pi)
        dx, dy = math.cos(ang), math.sin(ang)
        L = r.uniform(5.5, 7.5)
        z0 = ground(x, y)
        p0, p1 = (x - dx * L / 2, y - dy * L / 2), (x + dx * L / 2, y + dy * L / 2)
        for p in (p0, p1):
            m.box("wood", (p[0], p[1], z0 + 0.95), (0.09, 0.09, 1.9), 0, POST)
        zm = z0 + 1.82
        m.tube("rail", [[p0[0], p0[1], zm], [(p0[0] + p1[0]) / 2, (p0[1] + p1[1]) / 2, zm - 0.14], [p1[0], p1[1], zm]], 0.01, 4, WIRE)
        for c in range(r.randint(2, 4)):
            t = 0.2 + 0.6 * r.random()
            cx, cy = p0[0] + (p1[0] - p0[0]) * t, p0[1] + (p1[1] - p0[1]) * t
            w = r.uniform(0.5, 0.75)
            h = r.uniform(0.65, 0.9)
            top = zm - 0.14 * (1 - abs(2 * t - 1))
            m.quad("fabric", (cx - dx * w / 2, cy - dy * w / 2, top), (cx + dx * w / 2, cy + dy * w / 2, top),
                   (cx + dx * w / 2, cy + dy * w / 2, top - h), (cx - dx * w / 2, cy - dy * w / 2, top - h),
                   r.choice(LAUNDRY))


def _plots(cell, m, clip, lane, hs):
    """Vegetable plots on the open plots: soil bed with three low rows."""
    spots = [(7860, 1500, 20), (7952, 1462, 0), (7812, 1540, 0), (7970, 1520, 0),
             (7888, 1447, 30), (7930, 1560, 0), (7952, 1545, 0)]
    for n, (x, y, rot) in enumerate(spots):
        r = rng("plot", n)
        w, h = r.uniform(6, 8), r.uniform(3, 4)
        rad = math.radians(rot)
        corners = []
        for dx, dy in ((-w / 2, -h / 2), (w / 2, -h / 2), (w / 2, h / 2), (-w / 2, h / 2)):
            corners.append((x + dx * math.cos(rad) - dy * math.sin(rad), y + dx * math.sin(rad) + dy * math.cos(rad)))
        if any(_bad(c, clip, lane, hs, 0.3) for c in corners) or _bad((x, y), clip, lane, hs, 0.3):
            continue
        m.drape(SOIL, shapely.Polygon(corners), 0.10, 2.0)
        for k in range(3):
            off = (k - 1) * h / 3.2
            cx, cy = x - off * math.sin(rad), y + off * math.cos(rad)
            zm = ground(x, y)
            m.box("grass", (cx, cy, zm + 0.20), (w * 0.9, 0.45, 0.22), rot, ROW)


def _flowerbeds(cell, m, clip, lane, hs):
    """Soil boxes with shrubs by the village shops."""
    for n, (x, y, rot) in enumerate([(7868.5, 1528.5, 65), (7866.0, 1521.0, 65), (7819.5, 1410.5, 25)]):
        r = rng("bed", n)
        w, h = 3.2, 1.1
        rad = math.radians(rot)
        corners = [(x + dx * math.cos(rad) - dy * math.sin(rad), y + dx * math.sin(rad) + dy * math.cos(rad))
                   for dx, dy in ((-w / 2, -h / 2), (w / 2, -h / 2), (w / 2, h / 2), (-w / 2, h / 2))]
        if any(_bad(c, clip, lane, hs, 0.3) for c in corners):
            continue
        zm = ground(x, y)
        m.drape(SOIL, shapely.Polygon(corners), 0.12, 2.0)
        for k in range(4):
            t = (k + 0.5) / 4 - 0.5
            px, py = x + t * w * math.cos(rad), y + t * w * math.sin(rad)
            m.box("hedge", (px, py, zm + 0.28), (0.55, 0.5, 0.34), rot, "#5a7a42")


def build(cell, m, lod):
    boxc, clip, lane, hs, roads = _prep(cell)
    zg = lambda xs, ys: ground(xs, ys) + 0.09
    for path in _paths(cell, clip, lane, hs, roads):
        w = 0.9 + rng("pw", round(path[0][0], 1), round(path[0][1], 1)).uniform(0, 0.4)
        m.ribbon(SOIL, path, w, zg)
    if lod == 0:
        _fences(cell, m, clip, lane, hs)
        _lines(cell, m, clip, lane, hs)
        _plots(cell, m, clip, lane, hs)
        _flowerbeds(cell, m, clip, lane, hs)


def _spot(x, y, clip, lane, hs, r=1.4):
    if _bad((x, y), clip, lane, hs, 0.3):
        return False
    return not any(_bad((x + r * math.cos(a), y + r * math.sin(a)), clip, lane, hs, 0.3)
                   for a in np.linspace(0, 2 * math.pi, 8, endpoint=False))


def place(cell):
    boxc, clip, lane, hs, roads = _prep(cell)
    trees = [p for p in D.points["tree"] if p["cell"] == cell]
    # benches under the big trees
    for t in trees:
        if t.get("crown", 0) < 11:
            continue
        for dx, dy in ((2.5, 0), (-2.5, 0), (0, 2.5), (0, -2.5), (2, 2), (-2, -2)):
            x, y = t["x"] + dx, t["y"] + dy
            if _spot(x, y, clip, lane, hs, 1.0):
                yield "furniture/bench", round(x, 2), round(y, 2), round(float(ground(x, y)) + 0.06, 2), \
                    round(math.degrees(math.atan2(-dy, -dx)), 1), 1.0
                break
    # bins by the shops and at the path junctions
    for n, (x, y) in enumerate([(7860.5, 1534.0), (7860.5, 1541.0), (7841.0, 1461.0)]):
        if _spot(x, y, clip, lane, hs, 0.8):
            yield "furniture/bin_steel", x, y, round(float(ground(x, y)) + 0.06, 2), 20 + n * 40, 1.0
    # waste containers at the shed clusters and the NE green edge
    for n, (x, y, rot) in enumerate([(7905.0, 1437.5, 10), (7931.0, 1534.5, 80)]):
        if _spot(x, y, clip, lane, hs, 1.6):
            yield "furniture/container_green", x, y, round(float(ground(x, y)) + 0.06, 2), rot, 1.0
    # picnic tables on the open grass in the north-east
    for n, (x, y, rot) in enumerate([(7962.0, 1537.0, 15), (7975.0, 1549.0, -30)]):
        if _spot(x, y, clip, lane, hs, 1.4):
            yield "furniture/picnic_table", x, y, round(float(ground(x, y)) + 0.06, 2), rot, 1.0
    # fruit trees and shrubs in the yards
    fruit = [(7855, 1517), (7876, 1556), (7846, 1560), (7902, 1546), (7824, 1452), (7938, 1552), (7868, 1440)]
    for n, (x, y) in enumerate(fruit):
        if _spot(x, y, clip, lane, hs, 2.0):
            yield "trees/fruit", x, y, round(float(ground(x, y)) + 0.02, 2), n * 51, round(0.85 + 0.1 * (n % 3), 2)
    shrub = [(7852, 1528), (7864, 1546), (7893, 1526), (7841, 1566), (7908, 1526), (7826, 1546), (7946, 1458), (7872, 1512)]
    for n, (x, y) in enumerate(shrub):
        if _spot(x, y, clip, lane, hs, 1.2):
            yield "trees/shrub", x, y, round(float(ground(x, y)) + 0.02, 2), n * 77, round(0.8 + 0.15 * (n % 3), 2)