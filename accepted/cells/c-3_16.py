"""c-3_16 - the Тумба colony, Fakulteta south-west.

Winding residential lanes of self-built 1-2 floor houses with front gardens.
What the generic modules leave empty here:
  - garden fences along the lanes (metal tube, low brick-plaster wall, solid plaster wall)
    with gate openings aligned to the front door
  - worn front paths (concrete slabs or gravel) from gate to porch
  - side fences between neighbouring plots, clothes lines and raised vegetable beds
    in the backyards
  - the south green: a gravel shortcut from the service road, a flower bed, benches,
    bins and lamps (props)
Nothing is drawn at lod 1 (seen from far away the fences are noise); place() adds props.
"""
import math
import numpy as np
import shapely
from shapely.geometry import LineString, Point, Polygon
from shapely.ops import nearest_points
from shapely import get_parts

from ks import D, ground, rng, surfaces, kit
from ks import roads as R

CELL = "c-3_16"

# ---- fence geometry (metres)
POST_STEP = 2.6          # metal fence post spacing
METAL_H = 1.50           # metal tube fence height
WALL_H = 0.90            # low brick / plaster garden wall
SOLID_H = 1.90           # solid plaster wall
GATE_W = 2.8             # gate / drive opening
FENCE_BACK = 0.9         # fence keeps at least this far behind road centre + half width
FENCE_FRONT = 1.4        # fence sits this far in front of the facade
PATH_W = 1.25            # front path width
POST = .07               # square post section

METAL = ["#5d6266", "#666c70", "#515a5e", "#5c6468", "#6b6f6a"]        # faded garden fencing
WALLC = ["#cfc8b8", "#c9c2b2", "#d2cbba", "#c4bcaa", "#d6cfbf"]        # painted plaster over brick
BRICKW = ["#a87e64", "#9e755c", "#ab8268"]
STONEW = ["#a9a29a", "#b3aca2", "#9d968c"]
WOOD = "#6b4a33"


def _unit(v):
    n = math.hypot(v[0], v[1])
    return (v[0] / n, v[1] / n) if n > 1e-9 else (1.0, 0.0)


def _frames():
    """Drivable road lines near the cell with half width."""
    bx = shapely.box(*D.cells[CELL]["bounds"]).buffer(40)
    out = []
    for r in R.drivable():
        g = R.line(r)
        if g.intersects(bx) and g.length > 5:
            out.append((g, r["width"] / 2))
    return out


def _road_at(g, s):
    """Point and unit tangent of a road line at arc length s."""
    p = g.interpolate(min(max(s, 0.0), g.length))
    t1 = g.interpolate(min(s + .5, g.length))
    t0 = g.interpolate(max(s - .5, 0.0))
    return p, _unit((t1.x - t0.x, t1.y - t0.y))


def _offset_point(g, hw, loc, s, c, poly):
    """Point off the road line at arc offset s, towards the house side, just in
    front of the facade; returns (x, y, normal, offset)."""
    p, u = _road_at(g, loc + s)
    n = np.array([-u[1], u[0]])
    if (c.x - p.x) * n[0] + (c.y - p.y) * n[1] < 0:
        n = -n
    hit = LineString([(p.x, p.y), (p.x + n[0] * 40, p.y + n[1] * 40)]).intersection(poly)
    d = 40.0
    if not hit.is_empty:
        hp = shapely.get_coordinates(hit)
        if len(hp):
            d = float(np.min(np.hypot(hp[:, 0] - p.x, hp[:, 1] - p.y)))
    off = max(hw + FENCE_BACK, min(d - FENCE_FRONT, hw + 6.5))
    return p.x + n[0] * off, p.y + n[1] * off, (float(n[0]), float(n[1])), off


def _at(pts, s):
    """Point at arc length s along a 2D polyline."""
    acc = 0.0
    for a, b in zip(pts[:-1], pts[1:]):
        seg = math.hypot(b[0] - a[0], b[1] - a[1])
        if acc + seg >= s - 1e-9:
            t = (s - acc) / seg if seg > 0 else 0.0
            return a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t
        acc += seg
    return pts[-1][0], pts[-1][1]


def _sub(pts, s0, s1):
    """Part of the polyline between arc lengths s0..s1."""
    out, acc = [], 0.0
    for a, b in zip(pts[:-1], pts[1:]):
        seg = math.hypot(b[0] - a[0], b[1] - a[1])
        lo, hi = acc, acc + seg
        if hi >= s0 and lo <= s1 and seg > 1e-9:
            if not out:
                t = min(1.0, max(0.0, (s0 - lo) / seg))
                out.append((a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t))
            t = min(1.0, max(0.0, (s1 - lo) / seg))
            pt = (a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t)
            if not out or math.hypot(pt[0] - out[-1][0], pt[1] - out[-1][1]) > 1e-6:
                out.append(pt)                                  # no dupes when the cut lands on a vertex
        acc = hi
    return out if len(out) >= 2 else None


def _length(pts):
    return sum(math.hypot(b[0] - a[0], b[1] - a[1]) for a, b in zip(pts[:-1], pts[1:]))


def _green_amenities(cell):
    """The south-green grass part and the service road beside it."""
    sf = surfaces(cell)
    grass = sf.get("grass")
    if grass is None or grass.is_empty:
        return None, None, 0.0
    parts = get_parts(grass) if grass.geom_type.startswith("Multi") else [grass]
    zone = shapely.box(-2275, 1600, -2195, 1660)
    green = max(parts, key=lambda p: p.intersection(zone).area)
    if green.intersection(zone).area < 50:
        return None, None, 0.0
    best, hw = None, 0.0
    for g, w in _frames():
        d = g.distance(Point(-2196, 1620))
        if best is None or d < best[0]:
            best, hw = (d, g), w
    return green, best[1], hw


def _green_edge(green, svc, clear, lo=3.5, hi=9.0):
    """Points on the green's border beside the service road, clear of lanes and buildings."""
    out = []
    for x, y in list(green.exterior.coords)[:-1]:
        if not (lo <= svc.distance(Point(x, y)) <= hi) or not clear(x, y):
            continue
        out.append((x, y))
    return out


def _metal_fence(m, pts, gate, r, ok=None):
    """Tube fence: posts every POST_STEP, two rails; gate = (s0, s1) left open."""
    col = r.choice(METAL)
    segs = [pts] if gate is None else [q for q in (_sub(pts, -1, gate[0]), _sub(pts, gate[1], 1e9)) if q]
    for seg in segs:
        L = _length(seg)
        if L < .3:
            continue
        n_post = max(2, int(round(L / POST_STEP)) + 1)
        ang = math.degrees(math.atan2(seg[-1][1] - seg[0][1], seg[-1][0] - seg[0][0]))
        for i in range(n_post):
            x, y = _at(seg, L * i / (n_post - 1))
            if ok is not None and not ok(x, y):
                continue
            m.box("metal_dark", (x, y, ground(x, y) + METAL_H / 2 - .1), (POST, POST, METAL_H + .2), ang, bottom=False)
        for h in (.55, 1.40):
            m.tube("metal", [(x, y, ground(x, y) + h) for x, y in seg], .026, 4, color=col)
    if gate is not None:                        # two heavier gate posts
        for s in gate:
            x, y = _at(pts, s)
            if ok is not None and not ok(x, y):
                continue
            m.box("concrete", (x, y, ground(x, y) + .8), (.16, .16, 1.6), 0, "#b0aca3", bottom=False)


def _wall_fence(m, pts, gate, r, h, ok=None):
    """Low or solid wall swept along the polyline, gate left open."""
    mat = r.choices(["plaster", "plaster", "brick", "stone"], [.5, .2, .2, .1])[0]
    col = r.choice(WALLC) if mat == "plaster" else (r.choice(BRICKW) if mat == "brick" else r.choice(STONEW))
    w = .12
    prof = [(-w, 0), (w, 0), (w, h), (-w, h)]
    cop = [(-w - .03, h), (w + .03, h), (w + .03, h + .06), (-w - .03, h + .06)]
    segs = [pts] if gate is None else [q for q in (_sub(pts, -1, gate[0]), _sub(pts, gate[1], 1e9)) if q]
    z = lambda xs, ys: ground(xs, ys) - .05
    for seg in segs:
        # sweep segment by segment: a mitered join on a curving run would
        # swing the profile sideways into a house corner
        for a, b in zip(seg[:-1], seg[1:]):
            m.sweep(mat, prof, [a, b], z=z, closed=True, color=col)
            if h > 1.2:                                            # coping
                m.sweep("concrete", cop, [a, b], z=z, closed=True, color="#b3aea5")
    for e in (segs[0][0], segs[-1][-1]):     # end posts: walls must not end in thin air
        x, y = e
        if ok is not None and not ok(x, y):
            continue
        m.box("concrete", (x, y, ground(x, y) + (h + .08) / 2 - .1), (.18, .18, h + .08), 0, "#b0aca3", bottom=False)
    if gate is not None:
        for s in gate:
            x, y = _at(pts, s)
            if ok is not None and not ok(x, y):
                continue
            m.box("concrete", (x, y, ground(x, y) + .95), (.2, .2, 1.9), 0, "#b0aca3", bottom=False)


def build(cell, m, lod):
    if lod:
        return                                                # lod 1: seen from far, fences are noise
    frames = _frames()
    bs = D.in_cell("buildings", cell)
    houses = [b for b in bs if b.kind in ("house", "yes") and (b.levels or 1) <= 2]
    polys = {b.id: b.poly() for b in bs}
    allp = shapely.union_all(list(polys.values()))
    shapely.prepare(allp)
    bx = shapely.box(*D.cells[cell]["bounds"])
    near30 = bx.buffer(30)
    lane = shapely.union_all([R.line(r).buffer(r["width"] / 2 + .25, cap_style=2)
                              for r in R.drivable()
                              if not r["tunnel"] and not r["bridge"] and R.line(r).intersects(near30)])
    hs = shapely.union_all([b.poly() for b in D.buildings if b.poly().intersects(near30)])
    safe = bx.buffer(1.5)
    shapely.prepare(lane)
    shapely.prepare(hs)

    def clear(x, y):
        """True where fence geometry may stand: inside the cell, out of the lanes, out of the buildings."""
        p = Point(x, y)
        return safe.contains(p) and not lane.contains(p) and not hs.contains(p)

    # ---- which road each house fronts, and its frontage along that road
    front = {}
    for b in houses:
        poly = polys[b.id]
        c = poly.centroid
        best = min(((poly.distance(g), i) for i, (g, hw) in enumerate(frames)), default=None)
        if best is None or best[0] > 26:
            continue
        d0, fi = best
        g, hw = frames[fi]
        q = nearest_points(Point(c), g)[1]
        loc = g.project(q)
        _p, u = _road_at(g, loc)
        cs = np.array(poly.exterior.coords)
        s = (cs[:, 0] - q.x) * u[0] + (cs[:, 1] - q.y) * u[1]
        front[b.id] = [fi, q, loc, u, loc + float(s.min()) - .7, loc + float(s.max()) + .7, c, d0]

    # clamp fence ends at the middle towards neighbours on the same road side
    byroad = {}
    for bid, f in front.items():
        fi, q, loc, u, s0, s1, c, d0 = f
        side = 1.0 if (-u[1]) * (c.x - q.x) + u[0] * (c.y - q.y) >= 0 else -1.0
        byroad.setdefault((fi, side), []).append((loc, bid))
    clamped = {}
    for key, L in byroad.items():
        L.sort()
        for i, (sc, bid) in enumerate(L):
            _fi, q, loc, u, s0, s1, c, d0 = front[bid]
            a = (L[i - 1][0] + sc) / 2 if i else -1e9
            bb = (L[i + 1][0] + sc) / 2 if i + 1 < len(L) else 1e9
            clamped[bid] = (max(s0, a + .4), min(s1, bb - .4))

    for b in houses:
        f = front.get(b.id)
        if not f:
            continue
        fi, q, loc, u, _s0, _s1, c, d0 = f
        r = rng(b.id, "c16f")
        poly = polys[b.id]
        g, hw = frames[fi]
        s0, s1 = clamped[b.id]
        if s1 - s0 < 2.5:
            continue
        # the front door: from the data, else the middle of the facade edge nearest the road
        door = None
        for e in (b.entrances or []):
            ring = b.ring
            i = e["edge"] % len(ring)
            p0, p1 = np.array(ring[i]), np.array(ring[(i + 1) % len(ring)])
            seg = math.hypot(*(p1 - p0))
            if seg > .1:
                door = p0 + (p1 - p0) * min(1.0, max(0.0, e.get("at", 0) / seg))
                break
        if door is None:
            bd, door = 1e9, None
            ring = b.ring
            for i in range(len(ring)):
                e = LineString([ring[i], ring[(i + 1) % len(ring)]])
                if e.distance(Point(q)) < bd:
                    bd = e.distance(Point(q))
                    p = nearest_points(Point(q), e)[1]
                    door = np.array([p.x, p.y])
        if door is None:
            continue
        s_door = loc + float((door[0] - q.x) * u[0] + (door[1] - q.y) * u[1])
        gate = None
        if s0 + 1.5 < s_door < s1 - 1.5 and r.random() < .85:
            gate = (s_door - GATE_W / 2, s_door + GATE_W / 2)
        # fence polyline following the road curve; keep only the parts clear of
        # lanes, buildings and the cell border, split in runs. The gate ends
        # join the sample list so they are validated like every other point.
        n = max(2, int(math.ceil((s1 - s0) / 3.0)) + 1)
        s_all = [float(s) for s in np.linspace(s0, s1, n)]
        if gate is not None:
            s_all = sorted(s_all + [s for s in gate if all(abs(s - t) > .15 for t in s_all)])
        runs, cur = [], []
        for s in s_all:
            x, y, _n, _o = _offset_point(g, hw, 0.0, s, c, poly)
            if clear(x, y):
                cur.append((s, x, y))
            else:
                if len(cur) >= 2:
                    runs.append(cur)
                cur = []
        if len(cur) >= 2:
            runs.append(cur)
        kind = r.choices(["metal", "wall", "solid"], [.5, .3, .2])[0]
        drew_gate = False
        for run in runs:
            seg = [(x, y) for _s, x, y in run]
            if _length(seg) < 2.5:
                continue
            gs = None
            if gate is not None:
                acc = [0.0]                                             # gate in this run's own arc length
                for p, q in zip(seg[:-1], seg[1:]):
                    acc.append(acc[-1] + math.hypot(q[0] - p[0], q[1] - p[1]))
                ss = [t[0] for t in run]

                def arc_at(sv):
                    for k in range(len(ss) - 1):
                        if ss[k] <= sv <= ss[k + 1] and ss[k + 1] > ss[k]:
                            f = (sv - ss[k]) / (ss[k + 1] - ss[k])
                            return acc[k] + (acc[k + 1] - acc[k]) * f
                    return None

                g0, g1 = arc_at(gate[0]), arc_at(gate[1])
                if g0 is not None and g1 is not None and g1 - g0 > 1.0:
                    gs = (g0, g1)
            if kind == "metal":
                _metal_fence(m, seg, gs, r, clear)
            else:
                _wall_fence(m, seg, gs, r, SOLID_H if kind == "solid" else WALL_H, clear)
            drew_gate = drew_gate or gs is not None
        # worn path from the gate to the porch
        if drew_gate:
            gx, gy, _gn, _go = _offset_point(g, hw, 0.0, s_door, c, poly)
            path = [(gx, gy), ((gx + door[0]) / 2, (gy + door[1]) / 2), (float(door[0]), float(door[1]))]
            mat = "paving_slab" if r.random() < .6 else "gravel"
            m.ribbon(mat, path, PATH_W, lambda xs, ys: ground(xs, ys) + .09)

    # ---- side fences between neighbouring plots
    for i, b1 in enumerate(houses):
        p1 = polys[b1.id]
        for b2 in houses[i + 1:]:
            p2 = polys[b2.id]
            if p1.distance(p2) > 12:
                continue
            r = rng(min(b1.id, b2.id), max(b1.id, b2.id), "side")
            if r.random() < .4:
                continue                                 # some gaps stay open for cars
            a, bb = nearest_points(p1, p2)
            if p1.distance(p2) < 1.1:
                continue
            M = np.array([(a.x + bb.x) / 2, (a.y + bb.y) / 2])
            w = _unit((bb.x - a.x, bb.y - a.y))
            wv = np.array([-w[1], w[0]])
            s1p = (np.array(p1.exterior.coords) - M) @ wv
            s2p = (np.array(p2.exterior.coords) - M) @ wv
            lo, hi = max(s1p.min(), s2p.min()) + 1.0, min(s1p.max(), s2p.max()) - 1.0
            if hi - lo < 2.5:
                continue
            nn = max(2, int(math.ceil((hi - lo) / 1.2)) + 1)
            runs, cur = [], []
            for t in np.linspace(lo, hi, nn):
                x, y = M[0] + wv[0] * float(t), M[1] + wv[1] * float(t)
                if clear(x, y):
                    cur.append((x, y))
                else:
                    if len(cur) >= 2:
                        runs.append(cur)
                    cur = []
            if len(cur) >= 2:
                runs.append(cur)
            for seg in runs:
                if _length(seg) < 2.0:
                    continue
                if r.random() < .55:
                    _metal_fence(m, seg, None, r, clear)
                else:
                    _wall_fence(m, seg, None, r, WALL_H, clear)

    # ---- backyard clothes lines and vegetable beds
    for b in houses:
        r = rng(b.id, "c16y")
        poly = polys[b.id]
        c = poly.centroid
        f = front.get(b.id)
        if f:
            q = f[1]
            away = _unit((c.x - q.x, c.y - q.y))
        else:
            away = (0.0, 1.0)
        ray = LineString([(c.x, c.y), (c.x + away[0] * 60, c.y + away[1] * 60)])
        hit = ray.intersection(poly)
        coords = shapely.get_coordinates(hit)
        if len(coords) == 0:
            continue
        back = coords[int(np.argmax((coords[:, 0] - c.x) * away[0] + (coords[:, 1] - c.y) * away[1]))]
        wv = (-away[1], away[0])
        bx0, by0, bx1, by1 = D.cells[cell]["bounds"]
        if r.random() < .34:                             # clothes line 2 m behind the house
            p0 = (back[0] + wv[0] * 1.5 + away[0] * 2.0, back[1] + wv[1] * 1.5 + away[1] * 2.0)
            p1 = (back[0] - wv[0] * 2.5 + away[0] * 2.0, back[1] - wv[1] * 2.5 + away[1] * 2.0)
            if all(bx0 + 1 < p[0] < bx1 - 1 and by0 + 1 < p[1] < by1 - 1 for p in (p0, p1)) \
               and clear(*p0) and clear(*p1):
                for p in (p0, p1):
                    m.box("metal_dark", (p[0], p[1], ground(*p) + .85), (.06, .06, 1.9), 0, bottom=False)
                zm = ground(*p0)
                m.tube("metal_dark", [(p0[0], p0[1], zm + 1.72), ((p0[0] + p1[0]) / 2, (p0[1] + p1[1]) / 2, zm + 1.56),
                                      (p1[0], p1[1], zm + 1.72)], .012, 4)
        if r.random() < .14:                             # raised vegetable bed
            cc = (back[0] + wv[0] * r.uniform(-3, 3) + away[0] * r.uniform(3.5, 5.5),
                  back[1] + wv[1] * r.uniform(-3, 3) + away[1] * r.uniform(3.5, 5.5))
            rect = Polygon([(cc[0] + wv[0] * a + away[0] * b2, cc[1] + wv[1] * a + away[1] * b2)
                            for a, b2 in ((-2.2, -1.4), (2.2, -1.4), (2.2, 1.4), (-2.2, 1.4))])
            if bx.contains(rect) and not allp.intersects(rect) and not lane.intersects(rect) and not hs.intersects(rect):
                m.drape("soil", rect, .10, 2)
                aw = math.degrees(math.atan2(wv[1], wv[0]))
                aa = math.degrees(math.atan2(away[1], away[0]))
                for side, (a, b2), ln, ang in ((0, (0, -1.4), 4.4, aw), (1, (0, 1.4), 4.4, aw),
                                               (2, (-2.2, 0), 2.8, aa), (3, (2.2, 0), 2.8, aa)):
                    px = cc[0] + wv[0] * a + away[0] * b2
                    py = cc[1] + wv[1] * a + away[1] * b2
                    m.box("wood", (px, py, ground(px, py) + .16), (ln if side < 2 else .09, .09 if side < 2 else ln, .32), ang, WOOD, bottom=False)

    # ---- the south green: a worn gravel shortcut and a flower bed by the service road
    green, svc, _hw = _green_amenities(cell)
    if green is not None:
        cut = LineString([(-2208, 1642), (-2216, 1634), (-2229, 1629), (-2243, 1627), (-2256, 1626)])
        worn = cut.buffer(.65, cap_style=2).intersection(green)
        if not worn.is_empty and worn.area > 4:
            m.drape("gravel", worn, .07, 2)
        cands = _green_edge(green, svc, clear)
        if len(cands) >= 6:                               # a flower bed where the green bends
            x, y = cands[len(cands) // 3]
            bed = Point(x, y).buffer(1.8).intersection(green)
            if not bed.is_empty and bed.area > 3 and bed.geom_type == "Polygon" \
               and all(clear(px, py) for px, py in bed.exterior.coords):
                m.drape("soil", bed, .10, 2)
                ring = list(bed.exterior.coords)[:-1]
                if len(ring) > 4:
                    kit.hedge(m, ring, [ground(x, y) for x, y in ring], .5, 0, rng("bed", "c16"), half=.32)


def place(cell):
    """Fruit trees and shrubs in the gardens; benches, bins and lamps in the south green."""
    bx = shapely.box(*D.cells[cell]["bounds"])
    bs = [b for b in D.in_cell("buildings", cell) if b.kind in ("house", "yes")]
    frames = _frames()
    near30 = bx.buffer(30)
    lane = shapely.union_all([R.line(r).buffer(r["width"] / 2 - .1, cap_style=2)
                              for r in R.drivable()
                              if not r["tunnel"] and not r["bridge"] and R.line(r).intersects(near30)])
    hs = shapely.union_all([b.poly() for b in D.buildings if b.poly().intersects(near30)])
    safe = bx.buffer(1.5)
    shapely.prepare(lane)
    shapely.prepare(hs)

    def free(x, y):
        p = Point(x, y)
        return bx.contains(p) and not lane.contains(p) and not hs.contains(p)
    # ---- fruit trees and shrubs in the backyards
    n_tree = n_shrub = 0
    placed = []
    for b in bs:
        r = rng(b.id, "c16p")
        poly = b.poly()
        c = poly.centroid
        near = min(frames, key=lambda fw: poly.distance(fw[0]), default=None)
        if near is None:
            continue
        _d, g, hw = poly.distance(near[0]), near[0], near[1]
        q = nearest_points(Point(c), g)[1]
        away = _unit((c.x - q.x, c.y - q.y))
        wv = (-away[1], away[0])
        if n_tree < 26 and r.random() < .5:
            for _k in range(4):
                x = c.x + away[0] * r.uniform(6, 12) + wv[0] * r.uniform(-5, 5)
                y = c.y + away[1] * r.uniform(6, 12) + wv[1] * r.uniform(-5, 5)
                p = Point(x, y)
                if free(x, y) and all(math.hypot(x - px, y - py) > 3.5 for px, py in placed):
                    yield "trees/fruit", x, y, ground(x, y) + .06, r.uniform(0, 360), r.uniform(.85, 1.2)
                    placed.append((x, y))
                    n_tree += 1
                    break
        if n_shrub < 14 and r.random() < .3:
            x = c.x + away[0] * r.uniform(3.5, 6) + wv[0] * r.uniform(-4, 4)
            y = c.y + away[1] * r.uniform(3.5, 6) + wv[1] * r.uniform(-4, 4)
            p = Point(x, y)
            if free(x, y) and all(math.hypot(x - px, y - py) > 2.5 for px, py in placed):
                yield "trees/shrub", x, y, ground(x, y) + .06, 0, r.uniform(.8, 1.15)
                placed.append((x, y))
                n_shrub += 1
    # ---- south green: benches facing the service road, bins at the green's edge
    green, svc, _hw = _green_amenities(cell)
    if green is not None and svc is not None:
        cands = _green_edge(green, svc, free)
        cen = green.centroid
        rr = rng("green", "c16")
        if len(cands) >= 6:
            for pick in (1, len(cands) // 2, len(cands) - 2):
                x, y = cands[pick]
                dx, dy = _unit((cen.x - x, cen.y - y))
                x2, y2 = x + dx * 1.4, y + dy * 1.4
                if not free(x2, y2):
                    continue
                qp = svc.interpolate(svc.project(Point(x2, y2)))
                name = "furniture/bench" if rr.random() < .6 else "furniture/bench_iron"
                yield name, x2, y2, ground(x2, y2) + .06, math.degrees(math.atan2(qp.y - y2, qp.x - x2)) - 90, 1.0
            for pick in (2, len(cands) - 3):
                x, y = cands[pick]
                dx, dy = _unit((cen.x - x, cen.y - y))
                x2, y2 = x + dx * 1.0, y + dy * 1.0
                if free(x2, y2):
                    yield "furniture/bin_steel", x2, y2, ground(x2, y2) + .06, rr.uniform(0, 360), 1.0
    # ---- a few more lamps along the lanes where the colony is dark
    done = 0
    for g, hw in [fw for fw in frames if bx.intersects(fw[0])]:
        if done >= 4:
            break
        for s in np.arange(18, g.length - 12, 40):
            if done >= 4:
                break
            p, u = _road_at(g, float(s))
            n = (-u[1], u[0])
            for sg in (1, -1):
                px, py = p.x + n[0] * (hw + 1.1) * sg, p.y + n[1] * (hw + 1.1) * sg
                if not free(px, py):
                    continue
                yield "lights/lamp_conc", px, py, ground(px, py) + .06, math.degrees(math.atan2(-n[1] * sg, -n[0] * sg)), 1.0
                done += 1
                break