"""Cell c-4_-4: the panel estate at the corner of Юри Буков and the Boyana swamp edge
(Боянско блато) - two apartment blocks, a row of family houses on a winding service lane,
and the wetland with its little pond in the middle of the cell.

What the generic modules leave empty here: worn paths from the houses' doors to the service
lane, clothes lines in the back yards, a dirt footpath from the lane north to the pond with
a bench and an info board facing the water, and bins plus a container group at the two
blocks' street walls.
"""
import math
import numpy as np
import shapely
from shapely.geometry import Polygon, Point, LineString
from shapely.ops import nearest_points
from ks import D, ground, rng, surfaces, cell_box
from ks import roads as R

PATH_W, PATH_DZ = 1.3, .10          # worn footpath: width, height above the terrain
TRACK_W, TRACK_DZ = 1.4, .06        # the dirt footpath to the pond
TRACK_C = "#a89f90"                 # dusty grey soil; the raw soil material is much redder
POLE_H = 2.3                        # clothes-line poles
_DZ = {"pavement": .13, "path_paved": .13, "path_unpaved": .02, "grass": .06, "wood": .06, "yard": .02}


def _strip(a, b, w):
    """Rectangle polygon from a to b, w metres wide."""
    a, b = np.asarray(a, float), np.asarray(b, float)
    d = b - a; L = float(np.hypot(*d))
    if L < 1e-6: return None
    n = np.array([-d[1], d[0]]) / L * w / 2
    return Polygon([a - n, b - n, b + n, a + n])


def _cls(sf, x, y):
    p = Point(x, y)
    for k, g in sf.items():
        if g is not None and shapely.covers(g, p): return k
    return None


def _road_lines(cell):
    """[(LineString, record)] of every non-tunnel road that passes within 80 m of the cell."""
    cb = cell_box(cell).buffer(80)
    out = []
    for r in D.roads:
        pts = [p[:2] for p in r["pts"]]
        if len(pts) < 2 or r.get("tunnel") or r.get("bridge"): continue
        L = LineString(pts)
        if L.intersects(cb): out.append((L, r))
    return out


def _hs(cell):
    """building footprints shrunk 30 cm - nothing may stand inside them"""
    near = cell_box(cell).buffer(30)
    return [Polygon(b.ring).buffer(-.3) for b in D.buildings if Polygon(b.ring).intersects(near)]


def build(cell, m, lod):
    if lod > 0: return                              # paths and lines are close-up detail
    cb = cell_box(cell)
    sf = surfaces(cell)
    roads = _road_lines(cell)
    hs = _hs(cell)

    def free(p, gap=.3):
        return not R.in_lane(p[0], p[1], gap) and not any(h.contains(Point(p)) for h in hs)

    # ---- front paths from the houses' doors to the service lane
    for b in D.in_cell("buildings", cell):
        if b.kind in ("industrial", "office", "retail", "commercial"): continue
        if (b.area or 0) > 430 or (b.levels or 0) > 4: continue
        E = [e for e in (b.edges or []) if e.get("road") and e.get("party", 0) <= .5 and e.get("len", 0) >= 1.2]
        if not E: continue
        e = min(E, key=lambda e: e.get("road_dist", 99))
        p = np.asarray(b.ring[e["i"]], float)
        L, rec = min(roads, key=lambda t: t[0].distance(Point(p)))
        w_road = rec.get("width") or 6.0
        r = rng(b.id, "door")
        ring = b.ring; i = e["i"]
        p, q = np.asarray(ring[i], float), np.asarray(ring[(i + 1) % len(ring)], float)
        d = p + (q - p) * (.38 + .24 * r.random())               # the front door
        n = np.asarray(e["normal"], float)
        s = L.project(Point(d)); rp = np.array(L.interpolate(s).coords[0])
        t1 = float(np.hypot(*(d - rp))) - w_road / 2 - .35
        if t1 < 1.2 or t1 > 18: continue
        g = _strip(d + n * .25, d + n * t1, PATH_W).intersection(cb)
        if g.is_empty or g.area < 1.0: continue
        if any(Polygon(bb.ring).buffer(.4).intersects(g) for bb in D.in_cell("buildings", cell) if bb.id != b.id): continue
        m.drape("paving", g, PATH_DZ, 2)

    # ---- paved paths from the two blocks' street walls down to the road
    for bid in ("w174497764", "w174497862"):
        b = D.by_id.get(bid)
        if not b: continue
        e = b.main_edge()
        ring = b.ring; i = e["i"]
        p, q = np.asarray(ring[i], float), np.asarray(ring[(i + 1) % len(ring)], float)
        mid = (p + q) / 2; n = np.asarray(e["normal"], float)
        L, rec = min(roads, key=lambda t: t[0].distance(Point(mid)))
        rp = np.array(L.interpolate(L.project(Point(mid))).coords[0])
        t1 = float(np.hypot(*(mid - rp))) - (rec.get("width") or 6.0) / 2 - .35
        if not (1.5 < t1 < 25): continue
        g = _strip(mid + n * .3, mid + n * t1, 1.6).intersection(cb)
        if g.is_empty or g.area < 1.0: continue
        if any(Polygon(bb.ring).buffer(.4).intersects(g) for bb in D.in_cell("buildings", cell) if bb.id != b.id): continue
        m.drape("paving", g, PATH_DZ, 2)

    # ---- clothes lines in the back yards of the four houses
    for b in D.in_cell("buildings", cell):
        if (b.area or 0) > 300 or (b.levels or 0) > 2: continue
        E = [e for e in (b.edges or []) if e.get("road") and e.get("party", 0) <= .5]
        if not E: continue
        e = min(E, key=lambda e: e.get("road_dist", 99))
        r = rng(b.id, "line")
        if r.random() > .5: continue
        c0 = np.asarray(b.centre, float)
        Lc = min(roads, key=lambda t: t[0].distance(Point(c0)))[0]
        rp = np.array(Lc.interpolate(Lc.project(Point(c0))).coords[0])
        dirv = c0 - rp; dn = float(np.hypot(*dirv))
        if dn < 1e-6: continue
        c = c0 + dirv / dn * (max(b.box) / 2 + 4.0 + r.random() * 3)   # back yard, away from the lane
        if not cb.buffer(-5).contains(Point(c).buffer(3.2)): continue
        t = np.array([-dirv[1], dirv[0]]) / dn
        spots = [c + t * s * 2.4 for s in (-1, 1)]
        if any(not free(p, 1.0) for p in spots): continue
        for p in spots:                                      # two wooden poles
            zb = ground(p[0], p[1]); top = zb + POLE_H; a = .05
            for (u0, v0), (u1, v1) in (((-a, -a), (a, -a)), ((a, -a), (a, a)), ((a, a), (-a, a)), ((-a, a), (-a, -a))):
                m.quad("wood", (p[0] + u0, p[1] + v0, zb), (p[0] + u1, p[1] + v1, zb),
                       (p[0] + u1, p[1] + v1, top), (p[0] + u0, p[1] + v0, top))
        A, B = spots                                        # two clothes lines
        for h in (2.18, 1.72):
            za, zb2 = ground(A[0], A[1]) + h, ground(B[0], B[1]) + h
            nn = np.array([t[1], -t[0]]) * .012
            m.quad("metal_dark", (A[0] - nn[0], A[1] - nn[1], za), (B[0] - nn[0], B[1] - nn[1], zb2),
                   (B[0] + nn[0], B[1] + nn[1], zb2 + .03), (A[0] + nn[0], A[1] + nn[1], za + .03))
            m.quad("metal_dark", (B[0] - nn[0], B[1] - nn[1], zb2), (A[0] - nn[0], A[1] - nn[1], za),
                   (A[0] + nn[0], A[1] + nn[1], za + .03), (B[0] + nn[0], B[1] + nn[1], zb2 + .03))

    # ---- the dirt footpath from the service lane north to the pond
    water = sf.get("water")
    if water is not None and not water.is_empty:
        lane = min((L for L, rec in roads if rec.get("kind") == "service"),
                   key=lambda L: L.distance(water), default=None)
        if lane is not None:
            lp, wp = nearest_points(lane, water)
            start = np.array(lp.coords[0])                     # lane point closest to the pond
            end = np.array(wp.coords[0])                       # ...and the water's edge
            v = end - start
            d = float(np.hypot(*v))
            if 8 < d < 120:
                # a few gentle bends so the track does not look ruled
                r = rng("c-4_-4", "pondtrack")
                nrm = np.array([-v[1], v[0]]) / d
                m1 = start + v * .35 + nrm * (1.5 + 2.5 * r.random()) * (1 if r.random() < .5 else -1)
                m2 = start + v * .7 + nrm * (1.5 + 2.5 * r.random()) * (1 if r.random() < .5 else -1)
                line = LineString([start, m1, m2, tuple(end)])
                blocks = shapely.union_all([Polygon(b.ring).buffer(.5) for b in D.buildings
                                            if Polygon(b.ring).intersects(cb)])
                g = line.buffer(TRACK_W / 2, cap_style=2).difference(blocks).intersection(cb)
                if not g.is_empty and g.area > 4:
                    m.drape("soil", g, TRACK_DZ, 2, TRACK_C)


def place(cell):
    """Bins and containers at the two blocks' street walls; a bench and an info board at the
    pond end of the footpath, facing the water."""
    S = surfaces(cell)
    cb = cell_box(cell).buffer(-6)
    hs = _hs(cell)

    def ok(x, y):
        if not cb.contains(Point(x, y)) or R.in_lane(x, y, .3): return False
        p = Point(x, y)
        return not any(h.contains(p) for h in hs)

    def z(x, y):
        return float(ground(x, y)) + _DZ.get(_cls(S, x, y), .02)

    for bid in ("w174497764", "w174497862"):
        b = D.by_id.get(bid)
        if not b: continue
        e = b.main_edge()
        ring = b.ring; i = e["i"]
        p, q = np.asarray(ring[i], float), np.asarray(ring[(i + 1) % len(ring)], float)
        n = np.asarray(e["normal"], float)
        mid = (p + q) / 2
        c = mid + n * 2.5
        if ok(*c):
            yield "furniture/bin_steel", c[0] + n[1] * 3.0, c[1] - n[0] * 3.0, z(*(c + np.array([n[1], -n[0]]) * 3.0)), 0.0, 1.0
        # container group at the first free corner of the yard
        r = rng(bid, "wd")
        roads = _road_lines(cell)
        for v in b.ring:
            vp = np.asarray(v, float)
            dirv = vp - np.asarray(b.centre, float)
            dd = float(np.hypot(*dirv))
            if dd < 1e-6: continue
            c2 = vp + dirv / dd * 5.0
            if not ok(*c2) or _cls(S, *c2) in ("water", "carriageway", "pavement", "wood"): continue
            L = min(roads, key=lambda t: t[0].distance(Point(c2)))[0]
            s = L.project(Point(c2))
            a1, a2 = L.interpolate(s), L.interpolate(min(L.length, s + 2))
            ang = math.degrees(math.atan2(a2.y - a1.y, a2.x - a1.x))
            ca, sa = math.cos(math.radians(ang)), math.sin(math.radians(ang))
            for k in range(1 + (r.random() < .6)):
                xx, yy = c2[0] + ca * 1.7 * k, c2[1] + sa * 1.7 * k
                if ok(xx, yy):
                    yield "furniture/container_green" if r.random() < .25 else "furniture/container", \
                          xx, yy, z(xx, yy), ang + r.uniform(-4, 4), 1.0
            break
    # bench and info board at the pond, both facing the water
    water = S.get("water")
    if water is not None and not water.is_empty:
        wc = np.asarray(water.centroid.coords[0], float)
        roads = _road_lines(cell)
        lane = min((L for L, rec in roads if rec.get("kind") == "service"),
                   key=lambda L: L.distance(water), default=None)
        if lane is not None:
            lp, wp = nearest_points(lane, water)
            ve = np.array(wp.coords[0])                       # the water's edge
            start = np.array(lp.coords[0])
            v = ve - start; d = float(np.hypot(*v))
            if 8 < d < 120:
                p = ve - v / d * 3.2                          # 3 m back from the water's edge
                if ok(*p):
                    yield "furniture/bench", p[0], p[1], z(*p), math.degrees(math.atan2(v[1], v[0])), 1.0
                    q = p + np.array([-v[1], v[0]]) / d * 2.2
                    if ok(*q):                                # the board faces the path, not the pond
                        yield "furniture/info_board", q[0], q[1], z(*q), math.degrees(math.atan2(-v[1], -v[0])), 1.0