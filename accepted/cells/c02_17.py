"""c02_17 - "Fakulteta Southeast", a dense self-built village between Лвов, Медковец,
Георги Папанчев and 318-та.  122 one- and two-floor houses in big shared yards.

The generic ground already lays the yard dirt, the pavement strips and (in barriers)
the low garden fences along the pavement-side yard edges.  What this file adds:
  - worn front paths (slabs or gravel) from the door to the pavement / road edge,
    skipped where a garden fence run blocks the way (the fences here have no gates:
    reported in review.json)
  - side fences between neighbouring plots (metal tubes or low plaster wall)
  - backyard clothes lines, raised vegetable beds and wood piles
  - the south-west pocket green: a worn gravel shortcut, a flower bed with hedge
    edging, benches and a bin (props)
  - a refuse-container corner by the garage cluster at the west end
Nothing is drawn at lod 1 (seen from far away the fences are noise); place() adds props.
"""
import math
import numpy as np
import shapely
from shapely.geometry import LineString, Point, Polygon
from shapely.ops import nearest_points

from ks import D, ground, rng, surfaces, kit
from ks import roads as R
from ks.build import arch_of

CELL = "c02_17"

# ---- geometry (metres)
POST_STEP = 2.6          # fence post spacing
METAL_H = 1.50           # metal tube fence
WALL_H = 0.90            # low plaster garden wall
GATE_W = 2.8             # (kept for reference; our fences have no gates here)
PATH_W = 1.2             # worn front path
POST = .07

METAL = ["#5d6266", "#666c70", "#515a5e", "#5c6468", "#6b6f6a"]
WALLC = ["#cfc8b8", "#c9c2b2", "#d2cbba", "#c4bcaa", "#d6cfbf"]
WOOD = "#6b4a33"
LOG = "#7a6248"

GREEN_AT = (-1301.2, 1815.4)          # the pocket green at the Лвов / Медковец corner
PAD_ANCHORS = [(-1372.0, 1841.0), (-1261.0, 1879.0), (-1257.0, 1961.0), (-1299.0, 1857.0)]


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


def _at(pts, s):
    acc = 0.0
    for a, b in zip(pts[:-1], pts[1:]):
        seg = math.hypot(b[0] - a[0], b[1] - a[1])
        if acc + seg >= s - 1e-9:
            t = (s - acc) / seg if seg > 0 else 0.0
            return a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t
        acc += seg
    return pts[-1][0], pts[-1][1]


def _length(pts):
    return sum(math.hypot(b[0] - a[0], b[1] - a[1]) for a, b in zip(pts[:-1], pts[1:]))


def _polys(g):
    if g is None:
        return []
    if g.geom_type == "Polygon":
        return [g]
    return [q for sub in getattr(g, "geoms", []) for q in _polys(sub)]


def _chain_segments(segs):
    """Chain (p, q) segments into polylines by shared endpoints (as in ground/barriers)."""
    ends = {}
    for i, (a, b) in enumerate(segs):
        ends.setdefault(a, []).append((i, b))
        ends.setdefault(b, []).append((i, a))
    used = [False] * len(segs)
    runs = []
    for i, (a, b) in enumerate(segs):
        if used[i]:
            continue
        used[i] = True
        run = [a, b]
        for which in (1, 0):
            while True:
                p = run[-1] if which else run[0]
                step = None
                for j, q in ends.get(p, ()):
                    if not used[j]:
                        step = (j, q)
                        break
                if step is None:
                    break
                j, q = step
                used[j] = True
                if which:
                    run.append(q)
                else:
                    run.insert(0, q)
        runs.append(run)
    return runs


def _garden_runs(cell, houses):
    """The fence runs ground/barriers._gardens builds here, as LineStrings.

    Mirrors that module exactly (yard polygons >= 60 m2 touching a house, boundary
    segments crossing pavement.buffer(0.9), chained, >= 3 m, not already fenced),
    so the front paths know where a fence blocks the way.
    """
    sf = surfaces(cell)
    yards, pav = sf.get("yard"), sf.get("pavement")
    if yards is None or pav is None:
        return []
    hp = [Polygon(b.ring) for b in houses]
    pb = pav.buffer(0.9)
    mapped = [LineString(l["pts"]) for l in D.in_cell("lines", cell) if l["kind"].startswith("barrier")]
    accepted = []
    for y in _polys(yards):
        if y.geom_type != "Polygon" or y.area < 60:
            continue
        if not any(y.distance(h) < 14 for h in hp):
            continue
        segs = []
        bds = y.boundary
        for bl in (bds.geoms if bds.geom_type == "MultiLineString" else [bds]):
            if bl.geom_type != "LineString":
                continue
            cs = list(bl.coords)
            for p, q in zip(cs[:-1], cs[1:]):
                if LineString([p, q]).intersection(pb).length > 1.0:
                    segs.append((p, q))
        if not segs:
            continue
        for run in _chain_segments(segs):
            ls = LineString(run)
            if ls.length < 3:
                continue
            if any(ls.distance(mp) < 1.3 for mp in mapped):
                continue
            if any(ls.distance(acc) < 1.2 for acc in accepted):
                continue
            accepted.append(ls)
    return accepted


def _door(b, q):
    """Front-door point of a building: from the data, else the facade edge nearest q."""
    ring = b.ring
    for e in (b.entrances or []):
        i = e["edge"] % len(ring)
        p0, p1 = np.array(ring[i]), np.array(ring[(i + 1) % len(ring)])
        seg = math.hypot(*(p1 - p0))
        if seg > .1:
            return p0 + (p1 - p0) * min(1.0, max(0.0, e.get("at", 0) / seg))
    bd, door = 1e9, None
    for i in range(len(ring)):
        e = LineString([ring[i], ring[(i + 1) % len(ring)]])
        if e.distance(Point(q)) < bd:
            bd = e.distance(Point(q))
            p = nearest_points(Point(q), e)[1]
            door = np.array([p.x, p.y])
    return door


def _pad_rect(cx, cy, ang):
    """8 x 4.5 m gravel pad rectangle rotated by ang radians."""
    c, s = math.cos(ang), math.sin(ang)
    return Polygon([(cx + u * c - v * s, cy + u * s + v * c) for u, v in ((-4, -2.25), (4, -2.25), (4, 2.25), (-4, 2.25))])


def _pad_spot(clear):
    """First free spot for the refuse containers: a small scan around each anchor
    near the garages, 2 m steps out to 10 m, anchors in fixed order."""
    for ax, ay in PAD_ANCHORS:
        for rad in (0.0, 3.0, 5.0, 7.0, 9.0, 10.0):
            for k in range(1 if rad == 0 else 12):
                a = 2 * math.pi * k / 12
                x, y = ax + rad * math.cos(a), ay + rad * math.sin(a)
                rect = _pad_rect(x, y, 0.0)
                if all(clear(px, py) for px, py in rect.exterior.coords):
                    return (x, y, 0.0)
    return None


def _green(cell):
    sf = surfaces(cell)
    grass = sf.get("grass")
    if grass is None or grass.is_empty:
        return None
    parts = [p for p in _polys(grass) if p.area > 50]
    if not parts:
        return None
    return max(parts, key=lambda p: -p.distance(Point(*GREEN_AT)))


def _metal_fence(m, pts, r):
    col = r.choice(METAL)
    L = _length(pts)
    if L < .3:
        return
    n_post = max(2, int(round(L / POST_STEP)) + 1)
    ang = math.degrees(math.atan2(pts[-1][1] - pts[0][1], pts[-1][0] - pts[0][0]))
    for i in range(n_post):
        x, y = _at(pts, L * i / (n_post - 1))
        m.box("metal_dark", (x, y, ground(x, y) + METAL_H / 2 - .1), (POST, POST, METAL_H + .2), ang, bottom=False)
    for h in (.55, 1.40):
        m.tube("metal", [(x, y, ground(x, y) + h) for x, y in pts], .026, 4, color=col)


def _wall_fence(m, pts, r, h):
    mat = r.choices(["plaster", "plaster", "brick"], [.55, .2, .25])[0]
    col = r.choice(WALLC) if mat == "plaster" else "#a87e64"
    w = .12
    prof = [(-w, 0), (w, 0), (w, h), (-w, h)]
    z = lambda xs, ys: ground(xs, ys) - .05
    for a, b in zip(pts[:-1], pts[1:]):
        m.sweep(mat, prof, [a, b], z=z, closed=True, color=col)
        if h > 1.2:
            m.sweep("concrete", [(-w - .03, h), (w + .03, h), (w + .03, h + .06), (-w - .03, h + .06)],
                    [a, b], z=z, closed=True, color="#b3aea5")
    for e in (pts[0], pts[-1]):
        m.box("concrete", (e[0], e[1], ground(*e) + (h + .08) / 2 - .1), (.18, .18, h + .08), 0, "#b0aca3", bottom=False)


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
    fences = _garden_runs(cell, [b for b in bs if arch_of(b) == "house"])
    sf = surfaces(cell)
    pav = sf.get("pavement")
    greenu = _green(cell) or shapely.Point(1e7, 1e7)
    shapely.prepare(greenu)

    def clear(x, y):
        p = Point(x, y)
        return safe.contains(p) and not lane.contains(p) and not hs.contains(p)

    def dry(x, y):
        """Backyard ground: not the pavement, not the pocket green, not a lane or a house."""
        p = Point(x, y)
        return clear(x, y) and (pav is None or not pav.contains(p)) and not greenu.contains(p)

    def fenced(x0, y0, x1, y1):
        seg = LineString([(x0, y0), (x1, y1)])
        return any(seg.intersects(f.buffer(.45)) for f in fences)

    # ---- which road each house fronts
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
        front[b.id] = (fi, q, hw, d0)

    # ---- worn front paths (skipped where a garden fence blocks the way)
    for b in houses:
        f = front.get(b.id)
        if not f:
            continue
        fi, q, hw, d0 = f
        r = rng(b.id, "c17p")
        door = _door(b, q)
        if door is None:
            continue
        # target: the pavement in front if there is one, else the road edge
        tgt = None
        if pav is not None and not pav.is_empty and d0 < 22:
            np_ = nearest_points(Point(door), pav)[1]
            if np_.distance(Point(q)) < hw + 8:
                tgt = (np_.x, np_.y)
        if tgt is None:
            u = _unit((q.x - float(door[0]), q.y - float(door[1])))
            tgt = (q.x + u[0] * (hw + .45), q.y + u[1] * (hw + .45))
        if math.hypot(tgt[0] - door[0], tgt[1] - door[1]) < 2.0:
            continue
        if fenced(float(door[0]), float(door[1]), tgt[0], tgt[1]):
            continue                                        # a garden fence stands in the way (no gate)
        if greenu.contains(Point((door[0] + tgt[0]) / 2, (door[1] + tgt[1]) / 2)):
            continue                                        # not across the pocket green
        path = [(float(door[0]), float(door[1])),
                ((door[0] + tgt[0]) / 2 + r.uniform(-.4, .4), (door[1] + tgt[1]) / 2 + r.uniform(-.4, .4)),
                tgt]
        if any(not safe.contains(Point(x, y)) for x, y in path):   # paths may graze the lane edge
            continue
        mat = "paving_slab" if r.random() < .55 else "gravel"
        m.ribbon(mat, path, PATH_W * r.uniform(.9, 1.1), lambda xs, ys: ground(xs, ys) + .09)

    # ---- side fences between neighbouring plots
    for i, b1 in enumerate(houses):
        p1 = polys[b1.id]
        for b2 in houses[i + 1:]:
            p2 = polys[b2.id]
            if p1.distance(p2) > 12:
                continue
            r = rng(min(b1.id, b2.id), max(b1.id, b2.id), "c17s")
            if r.random() < .45:
                continue                                    # gaps stay open for cars and wood
            a, bb = nearest_points(p1, p2)
            if p1.distance(p2) < 1.1:
                continue
            Mx = np.array([(a.x + bb.x) / 2, (a.y + bb.y) / 2])
            w = _unit((bb.x - a.x, bb.y - a.y))
            wv = np.array([-w[1], w[0]])
            s1p = (np.array(p1.exterior.coords) - Mx) @ wv
            s2p = (np.array(p2.exterior.coords) - Mx) @ wv
            lo, hi = max(s1p.min(), s2p.min()) + 1.0, min(s1p.max(), s2p.max()) - 1.0
            if hi - lo < 2.5:
                continue
            nn = max(2, int(math.ceil((hi - lo) / 1.2)) + 1)
            runs, cur = [], []
            for t in np.linspace(lo, hi, nn):
                x, y = Mx[0] + wv[0] * float(t), Mx[1] + wv[1] * float(t)
                if clear(x, y) and not greenu.contains(Point(x, y)):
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
                    _metal_fence(m, seg, r)
                else:
                    _wall_fence(m, seg, r, WALL_H)

    # ---- backyard clothes lines, vegetable beds, wood piles
    for b in houses:
        r = rng(b.id, "c17y")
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
        if r.random() < .38:                                # clothes line 2 m behind the house
            p0 = (back[0] + wv[0] * 1.5 + away[0] * 2.0, back[1] + wv[1] * 1.5 + away[1] * 2.0)
            p1 = (back[0] - wv[0] * 2.5 + away[0] * 2.0, back[1] - wv[1] * 2.5 + away[1] * 2.0)
            if dry(*p0) and dry(*p1):
                for p in (p0, p1):
                    m.box("metal_dark", (p[0], p[1], ground(*p) + .85), (.06, .06, 1.9), 0, bottom=False)
                zm = ground(*p0)
                m.tube("metal_dark", [(p0[0], p0[1], zm + 1.72), ((p0[0] + p1[0]) / 2, (p0[1] + p1[1]) / 2, zm + 1.56),
                                      (p1[0], p1[1], zm + 1.72)], .012, 4)
        if r.random() < .22:                                # raised vegetable bed
            cc = (back[0] + wv[0] * r.uniform(-3, 3) + away[0] * r.uniform(3.5, 5.5),
                  back[1] + wv[1] * r.uniform(-3, 3) + away[1] * r.uniform(3.5, 5.5))
            rect = Polygon([(cc[0] + wv[0] * a + away[0] * b2, cc[1] + wv[1] * a + away[1] * b2)
                            for a, b2 in ((-2.2, -1.4), (2.2, -1.4), (2.2, 1.4), (-2.2, 1.4))])
            if bx.contains(rect) and not allp.intersects(rect) and not lane.intersects(rect) \
               and not hs.intersects(rect) and (pav is None or not pav.intersects(rect)) \
               and not greenu.intersects(rect):
                m.drape("soil", rect, .10, 2)
                aw = math.degrees(math.atan2(wv[1], wv[0]))
                aa = math.degrees(math.atan2(away[1], away[0]))
                for side, (a, b2), ln, ang in ((0, (0, -1.4), 4.4, aw), (1, (0, 1.4), 4.4, aw),
                                               (2, (-2.2, 0), 2.8, aa), (3, (2.2, 0), 2.8, aa)):
                    px = cc[0] + wv[0] * a + away[0] * b2
                    py = cc[1] + wv[1] * a + away[1] * b2
                    m.box("wood", (px, py, ground(px, py) + .16),
                          (ln if side < 2 else .09, .09 if side < 2 else ln, .32), ang, WOOD, bottom=False)
        if r.random() < .12:                                # wood pile against the back wall
            cc = (back[0] + wv[0] * r.uniform(-2.5, 2.5) + away[0] * 1.2,
                  back[1] + wv[1] * r.uniform(-2.5, 2.5) + away[1] * 1.2)
            ang = math.degrees(math.atan2(wv[1], wv[0]))
            if all(dry(cc[0] + dx, cc[1] + dy) for dx, dy in ((-.8, 0), (.8, 0), (0, -.5), (0, .5))):
                for k, (du, dz) in enumerate(((-.5, .14), (.5, .14), (0, .42))):
                    px = cc[0] + wv[0] * du
                    py = cc[1] + wv[1] * du
                    m.box("wood", (px, py, ground(px, py) + dz), (1.5, .34, .3), ang,
                          LOG if k < 2 else "#8a7256", bottom=False)

    # ---- the pocket green: worn gravel shortcut and a flower bed
    green = _green(cell)
    if green is not None:
        cut = LineString([(-1310.0, 1820.0), (-1301.0, 1815.2), (-1293.0, 1810.5)])
        worn = cut.buffer(.7, cap_style=2).intersection(green)
        if not worn.is_empty and worn.area > 4:
            m.drape("gravel", worn, .07, 2)
        bp = nearest_points(Point(-1306.5, 1818.5), green.boundary)[1]
        bed = Point(bp).buffer(1.7).intersection(green)
        if not bed.is_empty and bed.area > 3 and bed.geom_type == "Polygon" \
           and all(clear(px, py) for px, py in bed.exterior.coords):
            m.drape("soil", bed, .10, 2)
            ring = list(bed.exterior.coords)[:-1]
            if len(ring) > 4:
                kit.hedge(m, ring, [ground(x, y) for x, y in ring], .5, 0, rng("bed", "c17"), half=.32)

    # ---- refuse-container corner by the garages
    spot = _pad_spot(clear)
    if spot:
        m.drape("gravel", _pad_rect(spot[0], spot[1], spot[2]), .07, 2)


def place(cell):
    """Fruit trees and shrubs in the backyards; benches, bins by the green;
    refuse containers on the pad; a few cars on the road shoulders."""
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
    trees = [(p["x"], p["y"]) for p in D.points.get("tree", []) if p["cell"] == cell]

    def free(x, y):
        p = Point(x, y)
        return safe.contains(p) and not lane.contains(p) and not hs.contains(p)

    # ---- fruit trees and shrubs in the backyards (clear of the street trees)
    n_tree = n_shrub = 0
    placed = []
    for b in bs:
        r = rng(b.id, "c17t")
        poly = b.poly()
        c = poly.centroid
        near = min(frames, key=lambda fw: poly.distance(fw[0]), default=None)
        if near is None:
            continue
        _d, g, hw = poly.distance(near[0]), near[0], near[1]
        q = nearest_points(Point(c), g)[1]
        away = _unit((c.x - q.x, c.y - q.y))
        wv = (-away[1], away[0])
        if n_tree < 22 and r.random() < .45:
            for _k in range(4):
                x = c.x + away[0] * r.uniform(6, 12) + wv[0] * r.uniform(-5, 5)
                y = c.y + away[1] * r.uniform(6, 12) + wv[1] * r.uniform(-5, 5)
                if free(x, y) and all(math.hypot(x - px, y - py) > 4.0 for px, py in trees + placed):
                    yield "trees/fruit", x, y, ground(x, y) + .06, r.uniform(0, 360), r.uniform(.85, 1.2)
                    placed.append((x, y))
                    n_tree += 1
                    break
        if n_shrub < 12 and r.random() < .3:
            x = c.x + away[0] * r.uniform(3.5, 6) + wv[0] * r.uniform(-4, 4)
            y = c.y + away[1] * r.uniform(3.5, 6) + wv[1] * r.uniform(-4, 4)
            if free(x, y) and all(math.hypot(x - px, y - py) > 2.5 for px, py in trees + placed):
                yield "trees/shrub", x, y, ground(x, y) + .06, 0, r.uniform(.8, 1.15)
                placed.append((x, y))
                n_shrub += 1

    # ---- the pocket green: benches facing the bed, a bin at its edge
    green = _green(cell)
    if green is not None:
        rr = rng("green", "c17")
        bp = nearest_points(Point(-1306.5, 1818.5), green.boundary)[1]
        cen = green.centroid
        dx, dy = _unit((cen.x - bp.x, cen.y - bp.y))
        bx1, by1 = bp.x + dx * 1.6, bp.y + dy * 1.6
        if free(bx1, by1):
            yield "furniture/bench", bx1, by1, ground(bx1, by1) + .06, \
                math.degrees(math.atan2(bp.y - by1, bp.x - bx1)) - 90, 1.0
        bx2, by2 = bp.x + dx * 3.2 + dy * 2.0, bp.y + dy * 3.2 - dx * 2.0
        if free(bx2, by2):
            yield "furniture/bench_iron", bx2, by2, ground(bx2, by2) + .06, \
                math.degrees(math.atan2(bp.y - by2, bp.x - bx2)) - 90, 1.0
        if free(bp.x - dx * 1.5, bp.y - dy * 1.5):
            yield "furniture/bin_steel", bp.x - dx * 1.5, bp.y - dy * 1.5, ground(bp.x - dx * 1.5, bp.y - dy * 1.5) + .06, \
                rr.uniform(0, 360), 1.0

    # ---- refuse containers on the gravel pad
    spot = _pad_spot(lambda x, y: free(x, y))
    if spot:
        cx, cy, ang = spot
        c, s = math.cos(ang), math.sin(ang)
        r = rng("containers", "c17")
        for du, name in ((-2.0, "furniture/container"), (1.6, "furniture/container_green")):
            x, y = cx + du * c, cy + du * s
            if free(x, y):
                yield name, x, y, ground(x, y) + .06, math.degrees(ang) + (180 if r.random() < .3 else 0), 1.0

    # ---- a few cars on the shoulders of Лвов and Медковец
    r = rng("cars", "c17")
    names = ["punto", "hatch", "logan", "compact", "wagon", "saloon"]
    anchors = [(-1276.0, 1893.0), (-1310.0, 1941.0), (-1246.0, 1862.0), (-1330.0, 1830.0), (-1295.0, 1930.0)]
    n = 0
    for ax, ay in anchors:
        if n >= 5:
            break
        g, hw = min(((gg.distance(Point(ax, ay)), gg, w) for gg, w in frames), key=lambda t: t[0])[1:]
        s = g.project(Point(ax, ay))
        p = g.interpolate(s)
        p2 = g.interpolate(min(g.length, s + 1.0))
        p0 = g.interpolate(max(0.0, s - 1.0))
        tx, ty = p2.x - p0.x, p2.y - p0.y
        tn = math.hypot(tx, ty) or 1.0
        nx, ny = -ty / tn, tx / tn
        if (ax - p.x) * nx + (ay - p.y) * ny < 0:
            nx, ny = -nx, -ny
        x, y = p.x + nx * (hw - .95), p.y + ny * (hw - .95)   # car half inside the carriageway edge, never on the pavement
        if not safe.contains(Point(x, y)) or hs.contains(Point(x, y)):
            continue
        yield "vehicles/" + names[n % len(names)], x, y, ground(x, y) + .05, \
            math.degrees(math.atan2(ty, tx)) + (180 if r.random() < .5 else 0), 1.0
        n += 1