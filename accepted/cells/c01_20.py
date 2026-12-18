"""c01_20 - the village edge north of the garage colony: one asphalt road curving
through small houses with gardens, garage rows and field sheds, wood to the west.

What the generic modules leave empty is exactly what this place is: worn dirt lanes
between the plots, low garden fences (wire with concrete posts, pieces of sheeting),
fruit trees, clothes lines, wood stores, a waste corner by the road and no street
lamps at all on a road that is used every night.

build(cell, m, lod): lod 0 geometry, lod 1 nothing (far views only need the buildings).
place(cell): props - trees, benches, bins, a few parked cars, lamp posts on the road.
"""
import math
import numpy as np
import shapely
from shapely.geometry import Polygon, LineString, Point, MultiPoint
from shapely.ops import unary_union
from ks import Mesh, Wall, Opening, D, ground, rng, surfaces, cell_box
from ks import roads as R

CELL = "c01_20"

# ------------------------------------------------------------------ palettes
WOOD = ["#6b4a33", "#86643f", "#54402f", "#7a5c3d"]
PLY = ["#c9b795", "#d2c2a0", "#bfae8e", "#d8c9ab"]
SHEET = ["#8a5f43", "#7c6a54", "#6f7a70", "#94897b", "#7f5638", "#6e7d84"]   # rusty / faded sheeting
POST = "#a9a49a"                                                              # concrete fence post
WIRE = "#5a564e"
SOIL = "#c8c0b0"
GRAVEL = "#c6c1b6"

# ------------------------------------------------------------------ worn paths people really take
# start and end points; the worn line between them is routed around the houses
SOUTH = ((-1398.5, 2493.5), (-1427, 2404), 1.4)
WEST = ((-1423.5, 2519.5), (-1481, 2514), 1.3)
WOOD_TRAIL = ((-1481, 2514), (-1501, 2533), 0.9)
ROUTES = [SOUTH, WEST, WOOD_TRAIL]

def _route(cell, a, b, clearance=1.1):
    """The worn line people actually took between a and b: A* over a 1.2 m grid
    of the cell, routed around every building. Returns a simplified point list."""
    import heapq
    step = 1.2
    x0, y0, x1, y1 = cell_box(cell).bounds
    x0, y0 = x0 + 1.0, y0 + 1.0
    x1, y1 = x1 - 1.0, y1 - 1.0
    nx = int((x1 - x0) / step) + 1
    ny = int((y1 - y0) / step) + 1
    X, Y = np.meshgrid(x0 + np.arange(nx) * step, y0 + np.arange(ny) * step)
    blocked = np.zeros((ny, nx), bool)
    for bld in D.buildings:
        if bld["cell"] == cell:
            blocked |= shapely.contains_xy(bld.poly().buffer(clearance), X, Y)

    def snap(p):
        ix = min(nx - 1, max(0, int(round((p[0] - x0) / step))))
        iy = min(ny - 1, max(0, int(round((p[1] - y0) / step))))
        for rr in range(1, 15):                       # nearest free cell
            for dy in range(-rr, rr + 1):
                for dx in range(-rr, rr + 1):
                    if max(abs(dx), abs(dy)) != rr:
                        continue
                    i, j = ix + dx, iy + dy
                    if 0 <= i < nx and 0 <= j < ny and not blocked[j, i]:
                        return (i, j)
        return None

    sa, sb = snap(a), snap(b)
    if sa is None or sb is None:
        return None
    goal = sb
    gscore = {sa: 0.0}
    came = {sa: None}
    heap = [(math.hypot(sa[0] - goal[0], sa[1] - goal[1]), sa)]
    nbrs = ((-1, 0, 1.), (1, 0, 1.), (0, -1, 1.), (0, 1, 1.),
            (-1, -1, 1.414), (1, -1, 1.414), (-1, 1, 1.414), (1, 1, 1.414))
    found = False
    closed = set()
    while heap:
        f, cur = heapq.heappop(heap)
        if cur in closed:
            continue
        closed.add(cur)
        if cur == goal:
            found = True
            break
        ci, cj = cur
        for di, dj, w in nbrs:
            i, j = ci + di, cj + dj
            if not (0 <= i < nx and 0 <= j < ny) or blocked[j, i]:
                continue
            if di and dj and (blocked[cj, ci + di] or blocked[cj + dj, ci]):
                continue                              # no corner cutting
            ng = gscore[cur] + w * step
            if ng < gscore.get((i, j), 1e9):
                gscore[(i, j)] = ng
                came[(i, j)] = cur
                heapq.heappush(heap, (ng + math.hypot(i - goal[0], j - goal[1]), (i, j)))
    if not found:
        return None
    pts = []
    cur = goal
    while cur is not None:
        pts.append((x0 + cur[0] * step, y0 + cur[1] * step))
        cur = came[cur]
    pts.reverse()
    return list(LineString(pts).simplify(.7).coords)

# houses that get a fenced plot, and what their gate looks out on
# (id, gate target point)
PLOTS = {
    "w425423232": (-1411, 2562), "w425423205": (-1408, 2553), "w425423201": (-1401, 2554),
    "w425423239": (-1411, 2534), "w425423224": (-1409, 2543), "w425423223": (-1410, 2527),
    "w425423215": (-1399, 2514), "w425416695": (-1428, 2550), "w425416670": (-1431, 2541),
    "w425416678": (-1441, 2527), "w425412667": (-1398, 2479), "m1859722461": (-1401, 2458),
    "w425412531": (-1404, 2434), "w425412534": (-1411, 2424),
}

def _roads_near(cell):
    """drivable road lines within 60 m of the cell"""
    bb = cell_box(cell).buffer(60)
    out = []
    for _, r in R._index()[0]:
        ln = R.line(r)
        if ln.intersects(bb) and not r["tunnel"] and not r["bridge"]:
            out.append((ln, r["width"] / 2 - 0.1, r))
    return out

def _allb(cell):
    try:
        return _allb.cache
    except AttributeError:
        _allb.cache = unary_union([D.by_id[b["id"]].poly().buffer(.5) for b in D.in_cell("buildings", cell)])
        return _allb.cache

def _waste_spots(cell):
    """Two spots for the waste corner: a concrete slab beside the road and by the south
    lane, far enough from the lane and from every house, computed from the centre lines."""
    try:
        return _waste_spots.cache
    except AttributeError:
        roads = _roads_near(cell)
        allb = _allb(cell)
        lanes = unary_union([ln.buffer(hw + .6) for ln, hw, _ in roads])
        box = cell_box(cell).buffer(-3)
        cands = []
        main = min((ln for ln, hw, rr in roads if rr["id"] == "w208790806"), default=None)
        if main is not None:
            for sgn in (-1, 1):
                for s in range(10, int(main.length), 5):
                    q = main.interpolate(s); q2 = main.interpolate(min(main.length, s + 1))
                    dx, dy = q2.x - q.x, q2.y - q.y; d = math.hypot(dx, dy) or 1
                    cands.append((q.x - dy / d * 5.6 * sgn, q.y + dx / d * 5.6 * sgn,
                                  math.degrees(math.atan2(dy, dx)), main.interpolate(s).y > 2530))
        spts = _route(cell, ROUTES[0][0], ROUTES[0][1])
        if spts and len(spts) > 4:
            ln0 = LineString(spts)
            for s in (min(9, ln0.length * .4), min(16, ln0.length * .6)):
                q = ln0.interpolate(s); q2 = ln0.interpolate(min(ln0.length, s + 1))
                dx, dy = q2.x - q.x, q2.y - q.y; d = math.hypot(dx, dy) or 1
                cands.append((q.x + dy / d * 3.4, q.y - dx / d * 3.4, math.degrees(math.atan2(dy, dx)), False))
        out = [None, None]
        for x, y, rot, north in cands:
            p = Point(x, y)
            if not box.contains(p) or lanes.contains(p) or allb.contains(p):
                continue
            if any(allb.contains(Point(x + t, y + u)) or lanes.contains(Point(x + t, y + u))
                   for t, u in ((1.8, 0), (-1.8, 0), (0, 1.4), (0, -1.4))):
                continue
            k = 0 if north else 1
            if out[k] is None:
                out[k] = (x, y, rot)
        _waste_spots.cache = [o for o in out if o]
        return _waste_spots.cache

def _clear_of_lanes(pt, roads, gap=0.5):
    for ln, half, _ in roads:
        if ln.distance(pt) < half + gap:
            return False
    return True

def _poly(pt, roads, houses, step=0.3, maxn=20):
    """walk pt towards the house centre until it is clear of lanes and outside buildings"""
    p = Point(pt); tgt = None
    for _ in range(maxn):
        if _clear_of_lanes(p, roads) and not houses.contains(p):
            return p
        if tgt is None:
            break
        p = p.buffer(-step, join_style=1).representative_point() if False else Point(
            p.x + (tgt[0] - p.x) * .12, p.y + (tgt[1] - p.y) * .12)
    return p

# ------------------------------------------------------------------ fence pieces
def _post(m, x, y, h, wd=.08):
    z = ground(x, y)
    m.box("concrete", (x, y, z + h / 2), (wd, wd, h), bottom=False, color=POST)

def _rail(m, a, b, va, vb):
    """one wire rail between two posts: a, b = xy, va, vb = height above each post's ground"""
    za, zb = ground(*a) + va, ground(*b) + vb
    t = .022
    m.quad("metal_dark", (a[0], a[1], za), (b[0], b[1], zb), (b[0], b[1], zb + t), (a[0], a[1], za + t), color=WIRE)

def _sheet(m, a, b, h, color, z0=None):
    """piece of corrugated sheeting / boarding between two points, standing on the ground"""
    za = ground(*a); zb = ground(*b)
    m.quad("metal", (a[0], a[1], za - .05), (b[0], b[1], zb - .05),
           (b[0], b[1], zb + h), (a[0], a[1], za + h), color=color)
    m.quad("metal", (b[0], b[1], zb - .05), (a[0], a[1], za - .05),
           (a[0], a[1], za + h), (b[0], b[1], zb + h), color=color)

def fence(m, ring, gate_at, r, h_wire=1.15, sheet_share=.35, bad=None):
    """a plot fence: concrete posts + 3 wires, some spans boarded with sheeting;
    gate_at: a point near the gate side, the middle 2.6 m of that side stays open.
    bad(pt): spans whose middle falls there are left open (road, neighbour wall)."""
    pts = list(ring)
    n = len(pts)
    # find the side whose midpoint is nearest to gate_at
    gs, gd = 0, 1e9
    for i in range(n):
        a, b = pts[i], pts[(i + 1) % n]
        mid = ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2)
        d = math.hypot(mid[0] - gate_at[0], mid[1] - gate_at[1])
        if d < gd:
            gs, gd = i, d
    posts = {}
    for i in range(n):
        a, b = pts[i], pts[(i + 1) % n]
        L = math.hypot(b[0] - a[0], b[1] - a[1])
        if L < .6:
            continue
        k = max(1, round(L / 2.4))
        step = [(j / k, (j + 1) / k) for j in range(k)]
        if i == gs and gd < 14:
            # leave the middle open for the gate
            step = [(u0, u1) for u0, u1 in step if not (L > 4 and abs((u0 + u1) / 2 - .5) * L < 1.5)]
        prev = None
        for u0, u1 in step:
            p0 = (a[0] + (b[0] - a[0]) * u0, a[1] + (b[1] - a[1]) * u0)
            p1 = (a[0] + (b[0] - a[0]) * u1, a[1] + (b[1] - a[1]) * u1)
            if bad is not None and bad((p0[0] + p1[0]) / 2, (p0[1] + p1[1]) / 2):
                prev = None
                continue
            posts[round(p0[0], 2), round(p0[1], 2)] = True
            if prev is not None:
                if r.random() < sheet_share:
                    _sheet(m, prev, p0, 1.45, r.choice(SHEET))
                else:
                    for va in (.35, .7, h_wire - .08):
                        _rail(m, prev, p0, va, va)
            prev = p0
        if prev is not None:
            posts[round(prev[0], 2), round(prev[1], 2)] = True
    for (x, y) in posts:
        _post(m, x, y, h_wire + (.1 if r.random() < .3 else 0))

def clothesline(m, a, b, r):
    za, zb = ground(*a) + 1.9, ground(*b) + 1.9
    _post(m, *a, 1.9, wd=.09); _post(m, *b, 1.9, wd=.09)
    pts = []
    for t in np.linspace(0, 1, 7):
        x = a[0] + (b[0] - a[0]) * t; y = a[1] + (b[1] - a[1]) * t
        sag = .18 * math.sin(math.pi * t)
        pts.append((x, y, za + (zb - za) * t - sag))
    m.tube("plastic", pts, .012, 4, "#d8d4c6")
    for t in (.3, .55, .8):
        x = a[0] + (b[0] - a[0]) * t; y = a[1] + (b[1] - a[1]) * t
        z = za + (zb - za) * t - .18 * math.sin(math.pi * t)
        m.quad("fabric", (x - .28, y, z - .75), (x + .28, y, z - .75), (x + .28, y, z), (x - .28, y, z),
               color=r.choice(["#b9c2b0", "#c9c2d2", "#d2c2a0", "#8fa3b0"]))

def woodpile(m, x, y, rot, r):
    z = ground(x, y)
    m.box("wood", (x, y, z + .35), (1.5, .8, .7), rot=rot, color=r.choice(WOOD))
    for i in range(3):
        dz = .78
        m.tube("bark", [(x - .7 + i * .05, y - .25 + i * .22, z + dz), (x + .7 + i * .05, y - .25 + i * .22, z + dz)],
               .11, 6, "#7a6a55")

def slab(m, x, y, w, d, rot=0, mat="concrete", dz=.08):
    g = shapely.affinity.rotate(shapely.box(-w / 2, -d / 2, w / 2, d / 2), rot, origin=(0, 0))
    g = shapely.affinity.translate(g, x, y)
    m.drape(mat, g, dz, 2)

def garden(m, x, y, w, d, rot, r):
    """a gradinka: bare soil plot with two stakes"""
    g = shapely.affinity.rotate(shapely.box(-w / 2, -d / 2, w / 2, d / 2), rot, origin=(0, 0))
    g = shapely.affinity.translate(g, x, y)
    m.drape("soil", g, .08, 2, "#8a7355")
    for dx, dy in ((-w / 2 + .3, -d / 2 + .3), (w / 2 - .3, d / 2 - .3)):
        ca, sa = math.cos(math.radians(rot)), math.sin(math.radians(rot))
        px, py = x + dx * ca - dy * sa, y + dx * sa + dy * ca
        _post(m, px, py, .9, wd=.05)

# ------------------------------------------------------------------ build
def build(cell, m, lod):
    if lod > 0:
        return
    r = rng(cell)
    roads = _roads_near(cell)
    sf = surfaces(cell)

    # worn lanes: soil, draped on the terrain like the ground modules do it
    box = cell_box(cell)
    for ra, rb, half in ROUTES:
        pts = _route(cell, ra, rb)
        if pts is None or len(pts) < 2:
            continue
        ln = LineString(pts)
        g = ln.buffer(half, cap_style=2, join_style=2).intersection(box)
        if g.is_empty:
            continue
        m.drape("soil", g, .13, 1, SOIL)
        # a gravellier centre where the lane is really walked in
        if half > 1.4 and g.area > 4:
            g2 = ln.buffer(half * .45, cap_style=2, join_style=2).intersection(box)
            if not g2.is_empty:
                m.drape("gravel", g2, .14, 1, GRAVEL)

    houses = unary_union([D.by_id[i].poly().buffer(.45) for i in PLOTS if i in D.by_id])
    allb = _allb(cell)
    lanes = unary_union([ln.buffer(hw + .35) for ln, hw, _ in roads])

    def bad(x, y):
        p = Point(x, y)
        return lanes.contains(p) or allb.contains(p)

    bx = cell_box(cell)
    inner = shapely.box(bx.bounds[0] + 1.5, bx.bounds[1] + 1.5, bx.bounds[2] - 1.5, bx.bounds[3] - 1.5)
    for bid, gate in PLOTS.items():
        b = D.by_id.get(bid)
        if b is None:
            continue
        rr = rng(bid, "fence")
        poly = Polygon(b["ring"])
        cx, cy = poly.centroid.x, poly.centroid.y
        near = min((ln.distance(Point(cx, cy)) - hw for ln, hw, _ in roads), default=99)
        mrg = 1.7 if near < 12 else 3.0
        plot = poly.buffer(mrg, join_style=2, resolution=2).intersection(inner)
        plot = plot.difference(allb).buffer(-.7, join_style=1).buffer(.7, resolution=1)
        if plot.is_empty:
            continue
        plot = max(plot.geoms, key=lambda g: g.area) if plot.geom_type == "MultiPolygon" else plot
        if plot.area < 25 or plot.length < 12:
            continue
        ring = [(x, y) for x, y in plot.exterior.coords][:-1]
        if len(ring) > 24:                       # keep the triangle count sane
            ring = list(plot.simplify(.7).exterior.coords)[:-1]
        gate_pt = _poly(Point(gate), roads, houses)
        fence(m, ring, (gate_pt.x, gate_pt.y), rr, bad=bad)

    # clothes lines between the posts of two yards (skipped where a house stands)
    def free(x, y):
        p = Point(x, y)
        return not lanes.contains(p) and not allb.contains(p)
    for (ax, ay), (bx2, by2), key in (((-1409, 2524), (-1406, 2525.2), "cl1"),
                                      ((-1412.5, 2424.5), (-1409.5, 2425.5), "cl2"),
                                      ((-1441.5, 2529.5), (-1438.5, 2530.5), "cl3")):
        if free(ax, ay) and free(bx2, by2):
            clothesline(m, (ax, ay), (bx2, by2), rng(key))

    # wood stores by the sheds and garages
    for x, y, rot, key in ((-1444.5, 2495, 12, "wp1"), (-1449.5, 2497, -78, "wp2"), (-1419.5, 2562.5, 8, "wp3")):
        if free(x, y):
            woodpile(m, x, y, rot, rng(key))

    # waste corner by the road: concrete slab, then the containers are props
    for x, y, rot in _waste_spots(cell):
        slab(m, x, y, 4.4, 2.4, rot=rot)

    # two small gardens with bare soil
    for x, y, w, d, rot, key in ((-1404.5, 2556, 3.2, 5.5, 6, "g1"), (-1402, 2466, 3, 4.5, -4, "g2")):
        if free(x, y):
            garden(m, x, y, w, d, rot, rng(key))


# ------------------------------------------------------------------ props
def place(cell):
    r = rng(cell, "place")
    roads = _roads_near(cell)
    allb = _allb(cell)

    # street lamps: the road has none, and it is used at night
    main = min((ln for ln, hw, rr in roads if rr["id"] == "w208790806"), default=None)
    if main is not None:
        for s in range(14, int(main.length) - 6, 26):
            q = main.interpolate(s)
            q2 = main.interpolate(min(main.length, s + 1))
            dx, dy = q2.x - q.x, q2.y - q.y
            d = math.hypot(dx, dy) or 1
            for sgn in (1, -1):                      # east side first, then the other
                x, y = q.x - dy / d * 4.0 * sgn, q.y + dx / d * 4.0 * sgn
                if not _clear_of_lanes(Point(x, y), roads, gap=.35) or allb.contains(Point(x, y)):
                    continue
                yield "lights/lamp_steel", x, y, ground(x, y) + .13, math.degrees(math.atan2(-dx * sgn, dy * sgn)), 1.0
                break

    # fruit trees and shrubs in the fenced yards
    cb = cell_box(cell).buffer(-2)
    for bid in PLOTS:
        b = D.by_id.get(bid)
        if b is None:
            continue
        rr = rng(bid, "tree")
        poly = Polygon(b["ring"])
        cx, cy = poly.centroid.x, poly.centroid.y
        for k in range(rr.randint(1, 2)):
            x = cx + rr.uniform(-7, 7); y = cy + rr.uniform(-7, 7)
            p = Point(x, y)
            if not cb.contains(p) or not poly.buffer(9).contains(p) or R.in_lane(x, y) or allb.contains(p):
                continue
            name = "trees/fruit" if rr.random() < .6 else "trees/shrub_b"
            yield name, x, y, ground(x, y) + .06, rr.uniform(0, 360), rr.uniform(.75, 1.05)
        if rr.random() < .5:
            x, y = cx + rr.uniform(-5, 5), cy + rr.uniform(-5, 5)
            p = Point(x, y)
            if cb.contains(p) and not R.in_lane(x, y) and not allb.contains(p):
                yield "trees/shrub", x, y, ground(x, y) + .06, rr.uniform(0, 360), rr.uniform(.8, 1.3)

    # benches: one under the big tree by the south lane, one by the road cluster
    for x, y, rot in ((-1415.5, 2416.5, 200), (-1404.5, 2545.5, 90)):
        if not R.in_lane(x, y) and not allb.contains(Point(x, y)) and cell_box(cell).buffer(-2).contains(Point(x, y)):
            yield "furniture/bench_iron", x, y, ground(x, y) + .06, rot, 1.0

    # waste containers and a few bags on the slabs
    for x, y, rot in _waste_spots(cell):
        ca, sa = math.cos(math.radians(rot)), math.sin(math.radians(rot))
        for t in (-1.05, 1.05):
            yield "furniture/container", x + ca * t, y + sa * t, ground(x, y) + .05, rot, 1.0
        for t, off in ((-1.9, .5), (1.9, -.4)):
            bx2, by2 = x + ca * t - sa * off, y + sa * t + ca * off
            if not allb.contains(Point(bx2, by2)) and not R.in_lane(bx2, by2):
                yield "furniture/trashbag", bx2, by2, ground(bx2, by2) + .02, r.uniform(0, 360), r.uniform(.9, 1.15)

    # cars where people park: by the garage rows and in front of the houses, off the lane
    cars = [("vehicles/logan", -1419.2, 2556.5, 175), ("vehicles/hatch", -1410.6, 2533.5, 100),
            ("vehicles/punto", -1401.5, 2434.5, 120), ("vehicles/wagon", -1398.6, 2477.5, 105),
            ("vehicles/ducato", -1452.5, 2494.5, 65), ("vehicles/compact", -1433.5, 2549.5, 160)]
    for name, x, y, rot in cars:
        if R.in_lane(x, y):
            q = R.push_out(x, y, gap=.8)
            if q is None:
                continue
            x, y = q
        if not R.in_lane(x, y) and not _allb(cell).contains(Point(x, y)):
            yield name, x, y, ground(x, y), rot, 1.0