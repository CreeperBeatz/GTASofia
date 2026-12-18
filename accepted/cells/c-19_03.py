"""c-19_03: villa village on the gravel road Св. Крал (Gorna banya SW slope).
Old lime-wash houses and 2000s villas with gardens falling to the road.
Details: worn dirt paths from every door to the road, low yard fences at the
road edge with a gate where the path comes through, clothes lines, a bench
and a table at the wide spot where the second track joins."""
import math
import numpy as np
import shapely
from shapely.geometry import Point, LineString
from shapely.ops import nearest_points
from shapely.geometry import box as sbox
from ks import D, ground, surfaces, rng, cell_box
from ks import roads as R


def _cellpoly(cell):
    x0, y0, x1, y1 = cell_box(cell).bounds
    return sbox(x0 + .3, y0 + .3, x1 - .3, y1 - .3)

PATH_W, PATH_DZ = 1.5, .12          # worn dirt path width, above the grass
FENCE_OFF, FENCE_HALF = 2.6, 6.5    # fence line this far from the road centre, half length
GATE = .8                           # gate gap half width


def _roads(cell):
    bp = _cellpoly(cell)
    out = []
    for r in D.in_cell("roads", cell):
        if len(r.get("pts") or []) < 2: continue
        g = LineString(r["pts"]).intersection(bp)
        if g.is_empty: continue
        parts = list(getattr(g, "geoms", [g]))
        g = max(parts, key=lambda q: q.length)
        out.append((g, r))
    return out


def _near_line(lines, x, y):
    best = (1e18, None, None, None)
    for g, r in lines:
        q = nearest_points(Point(x, y), g)[1]
        d = (q.x - x) ** 2 + (q.y - y) ** 2
        if d < best[0]:
            best = (d, q.x, q.y, r)
    return best


def _door(b):
    ring = b.ring
    ed = b.get("entrances") or []
    if ed and ed[0].get("edge") is not None:
        i = ed[0]["edge"] % len(ring)
        p, q = ring[i], ring[(i + 1) % len(ring)]
        L = math.dist(p, q) or 1.0
        t = min(max((ed[0].get("at") or L / 2) / L, .05), .95)
        return (p[0] + (q[0] - p[0]) * t, p[1] + (q[1] - p[1]) * t)
    me = b.main_edge()
    if me is not None:
        i = me["i"] % len(ring); p, q = ring[i], ring[(i + 1) % len(ring)]
        return ((p[0] + q[0]) / 2, (p[1] + q[1]) / 2)
    return tuple(b.centre)


def _path(m, pts, w=PATH_W):
    # subdivide so the flat ribbon follows the slope instead of sinking into it
    out = [pts[0]]
    for a, b in zip(pts, pts[1:]):
        n = max(1, int(math.dist(a, b) / 2.0))
        for k in range(1, n + 1):
            t = k / n
            out.append((a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t))
    m.ribbon("gravel", out, w, lambda xs, ys: ground(xs, ys) + PATH_DZ, color="#a2957f")


def _wire_fence(m, a, b):
    L = math.dist(a, b); n = max(1, round(L / 2.4))
    for k in range(n + 1):
        t = k / n
        x, y = a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t
        m.box("wood", (x, y, ground(x, y) + .5), (.08, .08, 1.15), 0, "#7a6a56")
    for h in (.55, 1.0):
        pts = []
        for k in range(n + 1):
            t = k / n
            x, y = a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t
            pts.append((x, y, ground(x, y) + h))
        m.tube("rail", pts, .012, 4, "#6d7073")


def _stone_wall(m, a, b, r):
    L = math.dist(a, b); n = max(1, round(L / 1.15))
    ang = math.degrees(math.atan2(b[1] - a[1], b[0] - a[0]))
    for k in range(n):
        t = (k + .5) / n
        x, y = a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t
        m.box("concrete", (x, y, ground(x, y) + .24), (L / n - .02, .3, .5), ang,
              r.choice(["#a29b91", "#aaa398", "#989187", "#b0aca3"]))


def _clothesline(m, p, ang, r):
    ca, sa = math.cos(math.radians(ang)), math.sin(math.radians(ang))
    a = (p[0] - ca * 2.5, p[1] - sa * 2.5); b = (p[0] + ca * 2.5, p[1] + sa * 2.5)
    za, zb = ground(*a), ground(*b)
    for q, z in ((a, za), (b, zb)):
        m.box("wood", (q[0], q[1], z + .95), (.07, .07, 1.95), 0, "#7a6a56")
    m.tube("rail", [(a[0], a[1], za + 1.85), ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2, (za + zb) / 2 + 1.78),
                    (b[0], b[1], zb + 1.85)], .008, 4, "#8a8d90")
    for _ in range(r.randrange(1, 3)):
        t = .25 + .5 * r.random()
        x, y = a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t
        z = (za + zb) / 2 + 1.78
        m.box("fabric", (x, y, z - .45), (.65, .03, .9), ang + 90,
              r.choice(["#b9b4a8", "#8d9aa5", "#a6766a", "#c9c5ba"]))


def build(cell, m, lod):
    if lod >= 1: return
    r = rng(cell, "village")
    lines = _roads(cell)
    if not lines: return
    bx0, by0, bx1, by1 = cell_box(cell).bounds
    def clin(p):
        return (min(max(p[0], bx0 + .2), bx1 - .2), min(max(p[1], by0 + .2), by1 - .2))
    sf = surfaces(cell)
    bld = sf.get("building")
    bs = [b for b in D.buildings if b.cell == cell and b.kind != "shed"]
    fences = 0
    for b in bs:
        door = _door(b)
        d2, qx, qy, road = _near_line(lines, door[0], door[1])
        d = math.sqrt(d2)
        if d > 42 or d < 3: continue
        vx, vy = door[0] - qx, door[1] - qy
        n = math.hypot(vx, vy) or 1.0
        vx, vy = vx / n, vy / n
        px, py = -vy, vx
        gate = (qx + vx * FENCE_OFF, qy + vy * FENCE_OFF)
        # worn path: door -> a slight bend -> the gate -> the road
        mid = ((door[0] + gate[0]) / 2 + px * r.uniform(-.9, .9), (door[1] + gate[1]) / 2 + py * r.uniform(-.9, .9))
        _path(m, [door, mid, gate, (qx, qy)])
        # yard fence at the road edge, gate left open where the path lands
        if d < 32 and fences < 12 and r.random() < .8:
            e1 = clin((gate[0] + px * FENCE_HALF, gate[1] + py * FENCE_HALF))
            e2 = clin((gate[0] - px * FENCE_HALF, gate[1] - py * FENCE_HALF))
            ga = clin((gate[0] + px * GATE, gate[1] + py * GATE))
            gb = clin((gate[0] - px * GATE, gate[1] - py * GATE))
            stone = r.random() < .45
            for a, bpt in ((e1, ga), (gb, e2)):
                if math.dist(a, bpt) < 1.0: continue
                # cut away any part that would stand in a traffic lane
                keep = [s for s in R.clear([a, bpt], .4)]
                if bld is not None:
                    segs = []
                    for s in keep:
                        cut = LineString(s).difference(bld)
                        segs += [list(g.coords) for g in getattr(cut, "geoms", [cut])
                                 if g.geom_type == "LineString" and g.length > 1.0]
                else:
                    segs = keep
                for s in segs:
                    if stone: _stone_wall(m, s[0], s[-1], r)
                    else: _wire_fence(m, s[0], s[-1])
            fences += 1
        # clothes line beside the house, parallel to the road
        if r.random() < .45:
            p = clin((door[0] + px * r.uniform(3.5, 5.5), door[1] + py * r.uniform(3.5, 5.5)))
            ca, sa = math.cos(math.radians(math.degrees(math.atan2(vy, vx)) + 90)), math.sin(math.radians(math.degrees(math.atan2(vy, vx)) + 90))
            a = (p[0] - ca * 2.5, p[1] - sa * 2.5); bb = (p[0] + ca * 2.5, p[1] + sa * 2.5)
            ok = all(not R.in_lane(q[0], q[1], .5) and (bld is None or not shapely.covers(bld, Point(*q))) for q in (a, p, bb))
            if ok:
                _clothesline(m, p, math.degrees(math.atan2(vy, vx)) + 90, r)


def place(cell):
    r = rng(cell, "props")
    lines = _roads(cell)
    if not lines: return
    sf = surfaces(cell)
    bld = sf.get("building")
    # a bench and a bin at the gate of a few houses, turned to the road
    nb = 0
    for b in D.buildings:
        if b.cell != cell or b.kind == "shed" or nb >= 4: continue
        door = _door(b)
        d2, qx, qy, road = _near_line(lines, door[0], door[1])
        d = math.sqrt(d2)
        if not (5 < d < 26) or r.random() < .45: continue
        vx, vy = door[0] - qx, door[1] - qy
        n = math.hypot(vx, vy) or 1.0
        vx, vy = vx / n, vy / n
        px, py = -vy, vx
        bx, by = qx + vx * 3.8 + px * 1.7, qy + vy * 3.8 + py * 1.7
        if R.in_lane(bx, by, .3) or (bld is not None and shapely.covers(bld, Point(bx, by))): continue
        yield "furniture/bench", bx, by, ground(bx, by) + .06, math.degrees(math.atan2(vy, vx)) + 90, 1.0
        tx, ty = qx + vx * 3.0 - px * 1.5, qy + vy * 3.0 - py * 1.5
        if not R.in_lane(tx, ty, .3) and (bld is None or not shapely.covers(bld, Point(tx, ty))):
            yield "furniture/bin_stone", tx, ty, ground(tx, ty) + .06, r.uniform(0, 360), 1.0
        nb += 1
    # bench and picnic table at the wide spot where the second track joins Св. Крал
    g = lines[0][0]
    loc = g.project(Point(-5527, -857))
    q = g.interpolate(loc)
    q2 = g.interpolate(min(loc + 3, g.length))
    ang = math.degrees(math.atan2(q2.y - q.y, q2.x - q.x))
    for off, nm in ((3.2, "furniture/bench"), (5.0, "furniture/picnic_table")):
        pa = math.radians(ang + 90)
        x, y = q.x + math.cos(pa) * off, q.y + math.sin(pa) * off
        if R.in_lane(x, y, .3): continue
        yield nm, x, y, ground(x, y) + .06, ang + 90 + r.uniform(-8, 8), 1.0