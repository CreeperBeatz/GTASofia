"""c-20_18 - Suhodol old centre: the village core before the blocks came.
Low houses with deep plots between them: worn gravel-soil paths from the gate to the
front door, low front fences (wire on concrete posts, clipped hedge, low plaster wall),
clothes lines in the side yards, small fenced vegetable patches with ridges, fruit
trees, one concrete village well where a few paths meet. Heights always from ground();
nothing in a traffic lane, nothing outside the cell box.
"""
import math
import numpy as np
import shapely
from shapely.geometry import LineString, Point, Polygon, box as sbox
from ks import D, ground, rng, surfaces, cell_box
from ks import kit
from ks import roads as R

CELL = "c-20_18"

PATH_W = 1.15            # worn path width, m
PATH_DZ = .095           # above terrain: over the .06 grass/yard, under the .13 pavement
FENCE_H = 1.12           # wire fence height
POST = .07               # fence post section
LINE_H = 2.15            # clothes-line post height
LINE_SAG = .13
WALL_H = .62             # low plaster garden wall
VEG_W, VEG_L = 5.5, 3.6  # vegetable patch
GREEN = "#6a7d4a"


def _hex(c): return [int(c[i:i + 2], 16) for i in (1, 3, 5)]


def _houses(cell):
    out = []
    for b in D.buildings:
        if b.cell != cell or b.get("parts"): continue
        if b.kind not in ("house", "yes") or (b.levels or 1) > 3: continue
        out.append(b)
    return out


def _door(b):
    """(point, outward unit vector toward the street, edge length) of the front door,
    mirroring arch/house.py: entrance[0].edge or main_edge, middle bay of that wall."""
    ed = b.get("entrances") or []
    e = None
    if ed:
        i = ed[0].get("edge")
        e = next((x for x in b.edges if x["i"] == i), None)
    if e is None:
        e = b.main_edge()
    if not e or e.get("party", 0) > .5: return None
    p, q = np.asarray(b.ring[e["i"]], float), np.asarray(b.ring[(e["i"] + 1) % len(b.ring)], float)
    L = float(np.hypot(*(q - p))); u = (q - p) / L
    n = max(1, round(L / (3.4 + .8 * min(1, max(0, (Polygon(b.ring).area - 160) / 120)))))
    if n < 3: return None                                    # house.py draws no door then
    s = L / n; du = (n // 2) * s + (s - 1.0) / 2 + .5        # door centre along the wall
    mid = p + u * du
    nrm = np.array([-u[1], u[0]])
    return mid, u, nrm, L


def _toward_road(mid, roads):
    """unit vector from the wall midpoint to the nearest point of any road centre line"""
    best, bd = None, 1e9
    for r in roads:
        ln = LineString([tuple(pt[:2]) for pt in r["pts"]])
        q = ln.interpolate(ln.project(Point(mid)))
        d = math.dist(mid, (q.x, q.y))
        if d < bd: best, bd = (q.x, q.y), d
    if best is None or bd < .5: return None, bd
    v = np.array(best) - mid
    return v / np.linalg.norm(v), bd


def _valid(pt, keep, ban, boxc, margin=0.):
    x, y = pt
    if not (boxc.bounds[0] + margin <= x <= boxc.bounds[2] - margin and boxc.bounds[1] + margin <= y <= boxc.bounds[3] - margin): return False
    q = Point(x, y)
    if ban.contains(q): return False
    return keep.contains(q)


def _path(m, b, door, roads, keep, ban, boxc, r):
    """worn path from the front door to the road edge; for a road far across the
    neighbours' plots only a small apron in front of the door"""
    mid, u, nrm, L = door
    n, dist = _toward_road(mid, roads)
    if n is None: return
    reach = dist + 3 if dist <= 22 else r.uniform(3.5, 5.0)
    bend = r.uniform(-.9, .9); ph = r.uniform(0, 3)
    pts = []
    t = .25
    while t < reach:
        lat = math.sin(t * .30 + ph) * bend * min(1, t / 6)
        pts.append(tuple(mid + n * t + u * lat))
        t += .5
    run = [pts[0]]
    for p in pts[1:]:
        if _valid(p, keep, ban, boxc, .3): run.append(p)
        else: break
    if len(run) < 2: return
    ln = LineString(run)
    if ln.length < 1.2: return
    w = PATH_W if dist <= 22 else 1.6
    g = ln.buffer(w / 2, cap_style=2, join_style=1).intersection(boxc)
    if g.is_empty or g.area < 1.5: return
    m.drape("gravel", g, PATH_DZ, 2)


def _fence(m, b, door, roads, keep, ban, boxc, r, lod):
    """low front fence along the plot line, gate gap where the path arrives"""
    mid, u, nrm, L = door
    n, dist = _toward_road(mid, roads)
    if n is None or dist < 3: return
    off = max(2.6, min(dist - 1.4, r.uniform(3.2, 6.0)))
    a = mid - u * (L / 2 - .4) + n * off
    c = mid + u * (L / 2 - .4) + n * off
    kind = r.choice(["wire", "wire", "hedge", "wall"])
    # sample the line, keep only the stretch that stands on yard/grass and off the road
    ts = np.linspace(0, 1, max(8, int(L / .5)))
    pts = [tuple(a + (c - a) * t) for t in ts]
    ok = [_valid(p, keep, ban, boxc, .5) and not R.in_lane(p[0], p[1], .3) for p in pts]
    if sum(ok) < len(pts) * .6: return
    du = float(np.dot(mid + n * off - a, c - a) / max(1e-9, np.dot(c - a, c - a)))     # gate at the path
    gap = .95 / max(1e-6, math.dist(a, c) / 2)
    segs, run = [], []
    for t, p, o in zip(ts, pts, ok):
        if o and not abs(t - du) < gap: run.append(p)
        else:
            if len(run) > 2: segs.append(run)
            run = []
    if len(run) > 2: segs.append(run)
    if not segs: return
    if kind == "hedge":
        for s_ in segs:
            if LineString(s_).length < 1.5: continue
            zz = [ground(*p) for p in s_]
            kit.hedge(m, np.array(s_), np.array(zz), r.uniform(.95, 1.35), lod, rng(b.id, "hedge"))
        return
    if kind == "wall":
        col = r.choice(["#ddd4bc", "#d3c8ae", "#e2dcc8"])
        for s_ in segs:
            ln = LineString(s_)
            d = max(1e-9, ln.length)
            for k in range(int(d / 2.2)):
                s0, s1 = k * 2.2 + .05, min(d, (k + 1) * 2.2 - .05)
                if s1 - s0 < .3: continue
                p0, p1 = ln.interpolate(s0), ln.interpolate(s1)
                mx, my = (p0.x + p1.x) / 2, (p0.y + p1.y) / 2
                ang = math.degrees(math.atan2(p1.y - p0.y, p1.x - p0.x))
                z0 = min(ground(p0.x, p0.y), ground(p1.x, p1.y)) - .05
                m.box("plaster", (mx, my, z0 + WALL_H / 2), (math.dist((p0.x, p0.y), (p1.x, p1.y)), .16, WALL_H), ang, col)
                m.box("concrete", (mx, my, z0 + WALL_H + .03), (math.dist((p0.x, p0.y), (p1.x, p1.y)), .22, .06), ang, "#b0aca2")
        return
    # wire on posts
    pc = r.choice(["#a8a49a", "#9d9a92"])                       # concrete posts
    for s_ in segs:
        ln = LineString(s_); d = ln.length
        if d < 1.2: continue
        npst = max(2, int(d / 2.3) + 1)
        posts = []
        for k in range(npst):
            p = ln.interpolate(d * k / (npst - 1))
            zg = ground(p.x, p.y)
            m.box("concrete", (p.x, p.y, zg + FENCE_H / 2 - .05), (POST, POST, FENCE_H + .1), 0, pc)
            posts.append((p.x, p.y, zg))
        for h in (FENCE_H - .10, FENCE_H * .52):                # two wires, following the slope
            m.tube("rail", [(x, y, zg + h) for (x, y, zg) in posts], .012, 4, "#8f9498")


def _clothes(m, b, door, roads, keep, ban, boxc, r):
    """two posts and three sagging wires in the side yard"""
    mid, u, nrm, L = door
    n, dist = _toward_road(mid, roads)
    if n is None: return
    side = 1 if r.random() < .5 else -1
    ln = r.uniform(3.6, 5.2)
    a = mid + u * side * (L * .30) + n * r.uniform(2.2, 4.0)
    v = u * side
    pts = [tuple(a + v * ln * t) for t in (0, .25, .5, .75, 1)]
    if not all(_valid(p, keep, ban, boxc, .8) and not R.in_lane(p[0], p[1], .4) for p in pts): return
    zs = [ground(*p) for p in pts]
    for (x, y), zg in zip((pts[0], pts[-1]), (zs[0], zs[-1])):
        m.box("metal", (x, y, zg + LINE_H / 2 - .05), (.06, .06, LINE_H + .1), 0, "#7d8286")
    for k, sag in enumerate((.10, .16, .13)):
        h = LINE_H - .12 - k * .22
        wp = [(p[0], p[1], zg + h - sag * math.sin(math.pi * t)) for (p, zg), t in zip(zip(pts, zs), (0, .25, .5, .75, 1))]
        m.tube("rail", wp, .008, 4, "#a7abae")


def _veg(m, b, door, roads, keep, ban, boxc, r):
    """small vegetable patch: soil, ridges, a few cabbages, thin wire border"""
    mid, u, nrm, L = door
    n, dist = _toward_road(mid, roads)
    if n is None: return
    side = 1 if r.random() < .5 else -1
    c = mid + u * side * (L * .5 + VEG_W / 2 + r.uniform(.5, 2.5)) + n * r.uniform(-1.5, 2.5)
    ang = math.degrees(math.atan2(u[1], u[0]))
    ca, sa = math.cos(math.radians(ang)), math.sin(math.radians(ang))
    corners = []
    for dx, dy in ((-VEG_W / 2, -VEG_L / 2), (VEG_W / 2, -VEG_L / 2), (VEG_W / 2, VEG_L / 2), (-VEG_W / 2, VEG_L / 2)):
        corners.append((c[0] + dx * ca - dy * sa, c[1] + dx * sa + dy * ca))
    g = Polygon(corners).intersection(boxc)
    if g.is_empty or g.area < 8: return
    if not all(_valid(p, keep, ban, boxc, .5) for p in corners): return
    m.drape("soil", g, .10, 2)
    nr = int(VEG_L / 1.1)
    for k in range(nr):                                          # ridges along the short side
        t = -VEG_L / 2 + .6 + k * 1.1
        p0 = (c[0] - VEG_W / 2 * .85 * ca - t * sa, c[1] - VEG_W / 2 * .85 * sa + t * ca)
        p1 = (c[0] + VEG_W / 2 * .85 * ca - t * sa, c[1] + VEG_W / 2 * .85 * sa + t * ca)
        zm = max(ground(*p0), ground(*p1))
        m.box("soil", ((p0[0] + p1[0]) / 2, (p0[1] + p1[1]) / 2, zm + .16), (VEG_W * .85, .3, .14), ang, "#5d4c39")
        for j in range(4):                                       # cabbages / seedlings
            t2 = -VEG_W * .35 + j * VEG_W * .23
            x = (p0[0] + p1[0]) / 2 + t2 * ca; y = (p0[1] + p1[1]) / 2 + t2 * sa
            m.box("plastic", (x, y, zm + .30), (.3, .3, .18), r.uniform(0, 90), GREEN)
    # corner posts + one wire round it
    for (x, y) in corners:
        zg = ground(x, y)
        m.box("wood", (x, y, zg + .45), (.07, .07, .95), 0, "#8a7a62")
    top = [(x, y, ground(x, y) + .86) for (x, y) in corners]
    m.tube("rail", top + [top[0]], .01, 4, "#9a9ea2")


def _well(m, x, y, r):
    """concrete village well: ring, two posts, small gable roof, pulley"""
    zg = ground(x, y)
    prof = [(.75, 0), (.75, .85), (.62, .85), (.62, .0)]
    m.revolve("concrete", prof, (x, y, zg), 14, "#a9a59a")
    for sx in (-1, 1):
        m.box("wood", (x + sx * .68, y, zg + 1.35), (.09, .09, 2.7), 0, "#7a6046")
    m.box("wood", (x, y, zg + 2.62), (1.7, .12, .12), 0, "#6b5238")
    for sy in (-1, 1):
        m.quad("roof_tile", (x - .95, y, zg + 2.66), (x + .95, y, zg + 2.66),
               (x + .95, y + sy * .55, zg + 2.28), (x - .95, y + sy * .55, zg + 2.28), "#8a5a48")
    m.box("metal", (x, y, zg + 2.5), (.05, .05, .3), 0, "#5d666c")


def build(cell, m, lod):
    if lod >= 2: return
    sf = surfaces(cell)
    g = lambda k: sf.get(k)
    bld = g("building")
    if bld is None: return
    keep = shapely.union_all([q for q in (g("yard"), g("grass"), g("bare"), g("path_unpaved")) if q is not None and not q.is_empty])
    shapely.prepare(bld)
    ban = bld
    boxc = cell_box(cell).buffer(-.5)
    roads = D.in_cell("roads", cell)
    r0 = rng(cell, "layout")
    well_at = None
    for b in _houses(cell):
        r = rng(b.id, "yard")
        door = _door(b)
        if door is None: continue
        poly = Polygon(b.ring)
        ban_i = shapely.difference(bld, poly)                   # own footprint may host the path start
        if lod == 0:
            _path(m, b, door, roads, keep, ban_i, boxc, rng(b.id, "path"))
            if r.random() < .55: _fence(m, b, door, roads, keep, ban_i, boxc, rng(b.id, "fence"), lod)
            if r.random() < .42: _clothes(m, b, door, roads, keep, ban_i, boxc, rng(b.id, "line"))
            if r.random() < .33: _veg(m, b, door, roads, keep, ban_i, boxc, rng(b.id, "veg"))
        else:
            _path(m, b, door, roads, keep, ban_i, boxc, rng(b.id, "path"))
    if lod == 0:
        # the well where three plots meet: near the centroid of the biggest free grass patch
        gg = g("grass")
        if gg is not None and not gg.is_empty:
            parts = sorted(shapely.get_parts(gg), key=lambda q: -q.area)[:6]
            c = max(parts, key=lambda q: q.area).representative_point()
            x, y = R.push_out(c.x, c.y, 1.5) or (c.x, c.y)
            if not ban.contains(Point(x, y)) and not R.in_lane(x, y, 1.0):
                _well(m, x, y, rng(cell, "well"))
                well_at = (x, y)


def place(cell):
    """fruit trees in the side yards, a bench by the well"""
    sf = surfaces(cell)
    bld = sf.get("building")
    keep = shapely.union_all([q for q in (sf.get("yard"), sf.get("grass")) if q is not None and not q.is_empty])
    boxc = cell_box(cell).buffer(-1.0)
    roads = D.in_cell("roads", cell)
    for b in _houses(cell):
        r = rng(b.id, "tree")
        if r.random() > .55: continue
        door = _door(b)
        if door is None: continue
        mid, u, nrm, L = door
        n, dist = _toward_road(mid, roads)
        if n is None or dist > 40: continue
        side = 1 if r.random() < .5 else -1
        p = mid + u * side * (L * .45) + n * r.uniform(2.5, 5.5)
        if not keep.contains(Point(p)) or bld.contains(Point(p)) or R.in_lane(p[0], p[1], .8): continue
        if not (boxc.bounds[0] < p[0] < boxc.bounds[2] and boxc.bounds[1] < p[1] < boxc.bounds[3]): continue
        yield "trees/fruit", float(p[0]), float(p[1]), float(ground(p[0], p[1])), r.uniform(0, 360), r.uniform(.45, .68)