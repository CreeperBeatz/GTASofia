"""c-15_04 - the villa quarter between Равнище, Буен поток and Лазурно утро (Gorna banya SE).

The map data for this cell is only houses, garages, trees and lamps. What real villages add,
and the generic modules leave empty, is here:
  build(cell, m, lod)
    - a worn earth path from every front door to the pavement (people do not walk on grass),
    - a gravel drive from each garage door to the street,
    - clothes lines in the side yards of every other house,
    - a little paved apron under each front door.
  place(cell)
    - a waste corner (two containers + bags) at the south end of Лазурно утро,
      where the street leaves the district,
    - two benches by the crossroads, a picnic table, fruit trees and shrubs in the gardens.

All sizes in metres; heights from ground(x, y); nothing in a traffic lane or inside a building.
"""
import math
import numpy as np
import shapely
from shapely.geometry import LineString, Point, Polygon
from ks import D, ground, rng, surfaces
from ks import roads as R

PATH_W = 1.15          # worn footpath, m
PATH_DZ = .10          # path surface above the terrain (grass sits at .06)
DRIVE_W = 3.0          # gravel drive in front of a garage
STEP = .8              # sampling step of a walk
PAD = 1.6              # paved apron under a front door, m
CL_H = 2.25            # clothes-line post height
CL_LEN = 6.0           # clothes-line length
GRASS = ("grass", "yard", "wood", "bare")
HARD = ("pavement", "path_paved", "path_unpaved", "cycleway", "steps")
BLOCK = ("building", "carriageway", "tram_bed", "water", "cut")
DZ = {"pavement": .13, "path_paved": .13, "cycleway": .13, "steps": .13,
      "path_unpaved": .02, "grass": .06, "yard": .06, "wood": .06, "bare": .06}


def _polys(g):
    if g is None or g.is_empty:
        return []
    return list(getattr(g, "geoms", [g]))


class _Land:
    """surface lookup for one cell: what may a person stand on, where must a path stop."""

    def __init__(self, cell):
        self.sf = surfaces(cell)
        self.buildings = [Polygon(b.ring) for b in D.in_cell("buildings", cell)]
        shapely.prepare(self.buildings) if isinstance(self.buildings, list) else None
        self._btree = None

    def _in(self, key, p):
        g = self.sf.get(key)
        return g is not None and g.contains(p)

    def cls(self, x, y):
        p = Point(x, y)
        for k in BLOCK + HARD + GRASS:
            if self._in(k, p):
                return k
        return None

    def blocked(self, p):
        for k in BLOCK:
            if self._in(k, p):
                return True
        for b in self.buildings:
            if b.contains(p):
                return True
        return False

    def stops(self, p):
        """path ends where the pavement or the carriageway begins"""
        return self._in("pavement", p) or self._in("carriageway", p) or self._in("path_paved", p)

    def z(self, x, y):
        return float(ground(x, y)) + DZ.get(self.cls(x, y) or "", 0.0)


def _door(b):
    """(point, outward normal, edge length) at the middle of the facade that faces the street."""
    e = b.main_edge()
    if not e:
        return None
    R_ = b.ring
    i = e["i"]
    p, q = np.asarray(R_[i], float), np.asarray(R_[(i + 1) % len(R_)], float)
    n = np.asarray(e.get("normal") or [0.0, 0.0], float)
    ln = math.hypot(*n)
    if ln < 1e-6:
        d = q - p
        n = np.array([d[1], -d[0]])
        ln = math.hypot(*n) or 1.0
    n = n / ln
    mid = (p + q) / 2
    return Point(*(mid + n * .5)), n, e["len"]


def _walk(land, a, direction, max_len, want_end=True):
    """Walk from a along direction until pavement/carriageway (stop) or a building (blocked).
    Returns (points, ended_at_road)."""
    pts = [a]
    d = np.asarray(direction, float)
    ln = math.hypot(*d)
    if ln < 1e-9:
        return pts, False
    d = d / ln
    t = STEP
    while t <= max_len:
        p = Point(a.x + d[0] * t, a.y + d[1] * t)
        if land.blocked(p):
            return pts, False
        if want_end and land.stops(p):
            return pts, True
        pts.append(p)
        t += STEP
    return pts, False


def _ribbon(m, pts, width, dz, mat="soil", color=None):
    if len(pts) < 2:
        return
    xy = [(p.x, p.y) for p in pts]
    m.ribbon(mat, xy, width, lambda xs, ys: ground(xs, ys) + dz, color)


def build(cell, m, lod):
    land = _Land(cell)
    r = rng(cell, "village")
    box = shapely.box(*D.cells[cell]["bounds"]).buffer(1.0)
    roads = [LineString(q["pts"]) for q in D.in_cell("roads", cell)]
    far = lod > 0
    # ---- worn paths from every front door to the pavement (garages get a drive instead)
    for b in D.in_cell("buildings", cell):
        if (b.get("kind") or "") == "shed":
            continue
        dr = _door(b)
        if not dr:
            continue
        a, n, elen = dr
        if land.blocked(a) or not box.contains(a):
            continue
        # nearest street: walk towards its centre line, stop at the pavement
        if not roads:
            continue
        g = min(roads, key=lambda q: q.distance(a))
        tp = g.interpolate(g.project(a))
        direction = (tp.x - a.x, tp.y - a.y)
        max_len = math.hypot(*direction) + 4
        pts, ended = _walk(land, a, direction, max_len)
        pts = [p for p in pts if box.contains(p)] or pts[:1]
        bad = sum(1 for p in pts if land.blocked(p))
        if not ended and (bad or len(pts) < 3):
            # a neighbour in the way: step sideways along the facade and try again
            best = None
            for side in (1, -1):
                pd = (-n[1] * side, n[0] * side)
                off = Point(a.x + pd[0] * (elen / 2 + 2.0), a.y + pd[1] * (elen / 2 + 2.0))
                if land.blocked(off) or not box.contains(off):
                    continue
                d2 = (tp.x - off.x, tp.y - off.y)
                p2, e2 = _walk(land, off, d2, math.hypot(*d2) + 4)
                p2 = [p for p in p2 if box.contains(p)]
                if e2 and p2 and (best is None or len(p2) < len(best[0])):
                    best = ([a, off] + p2[1:], True)
            if best is None:
                continue
            pts, ended = best
        # smooth: drop collinear points
        sm = [pts[0]]
        for p in pts[1:-1]:
            if abs((p.x - sm[-1].x) * (pts[-1].y - p.y) - (p.y - sm[-1].y) * (pts[-1].x - p.x)) > .05:
                sm.append(p)
        sm.append(pts[-1])
        _ribbon(m, sm, PATH_W, PATH_DZ)
        # paved apron under the door
        if not far:
            c = a
            m.drape("paving", Point(c.x, c.y).buffer(PAD / 2, resolution=1), PATH_DZ + .015, step=1.0)
    def _walk_clip(land, a, direction, max_len):
        """_walk, but stops at the cell box so nothing leaves the cell."""
        pts, ended = _walk(land, a, direction, max_len)
        return [p for p in pts if box.contains(p)] or pts[:1], ended

    # ---- gravel drives in front of the garage doors
    for b in D.in_cell("buildings", cell):
        if (b.get("kind") or "") != "shed":
            continue
        dr = _door(b)
        if not dr:
            continue
        a, n, elen = dr
        if elen < 2.7 or land.blocked(a) or not box.contains(a):
            continue
        if not roads:
            continue
        g = min(roads, key=lambda q: q.distance(a))
        tp = g.interpolate(g.project(a))
        d = (tp.x - a.x, tp.y - a.y)
        if math.hypot(*d) > 40:
            continue
        pts, ended = _walk_clip(land, a, d, math.hypot(*d) + 4)
        if not ended or len(pts) < 2:
            continue
        _ribbon(m, pts, DRIVE_W, PATH_DZ - .01, mat="gravel")
    # ---- clothes lines in side yards
    if not far:
        for b in D.in_cell("buildings", cell):
            if (b.get("kind") or "") in ("shed",) or b["levels"] < 2 or b["area"] < 55:
                continue
            if r.random() > .3:
                continue
            dr = _door(b)
            if not dr:
                continue
            a, n, elen = dr
            pd = (-n[1], n[0])                       # along the facade
            for side in (1, -1):
                c = Point(a.x + pd[0] * side * (elen / 2 + 3.2), a.y + pd[1] * side * (elen / 2 + 3.2))
                ok = True
                for k in range(5):
                    q = Point(c.x + pd[0] * (k / 4 - .5) * CL_LEN, c.y + pd[1] * (k / 4 - .5) * CL_LEN)
                    if not box.contains(q) or land.cls(q.x, q.y) not in GRASS:
                        ok = False
                        break
                if not ok:
                    continue
                z0 = float(ground(c.x, c.y))
                for s in (-1, 1):
                    p = (c.x + pd[0] * s * CL_LEN / 2, c.y + pd[1] * s * CL_LEN / 2)
                    m.tube("metal_dark", [(p[0], p[1], z0), (p[0], p[1], z0 + CL_H)], .03, 5, "#6d7276")
                p1 = (c.x - pd[0] * CL_LEN / 2, c.y - pd[1] * CL_LEN / 2, z0 + CL_H - .05)
                p2 = (c.x + pd[0] * CL_LEN / 2, c.y + pd[1] * CL_LEN / 2, z0 + CL_H - .05)
                pm = (c.x, c.y, z0 + CL_H - .18)
                m.tube("rail", [p1, pm, p2], .006, 4, "#8a8d90")
                break


def place(cell):
    land = _Land(cell)
    r = rng(cell, "props")
    bounds = D.cells[cell]["bounds"]
    box = shapely.box(bounds[0], bounds[1], bounds[2], bounds[3])
    roads = [(LineString(q["pts"]), q) for q in D.in_cell("roads", cell)]
    trees = [p for p in D.points.get("tree", []) if p.get("cell") == cell]
    out = []

    def road_dir(x, y):
        g, _ = min(roads, key=lambda t: t[0].distance(Point(x, y)))
        q = g.interpolate(g.project(Point(x, y)))
        p2 = g.interpolate(min(g.project(Point(x, y)) + 1.0, g.length))
        p1 = g.interpolate(max(g.project(Point(x, y)) - 1.0, 0.0))
        return math.degrees(math.atan2(p2.y - p1.y, p2.x - p1.x))

    def spot(need_road, min_road, tree_gap, tries=400):
        for _ in range(tries):
            x = r.uniform(bounds[0] + 4, bounds[2] - 4)
            y = r.uniform(bounds[1] + 4, bounds[3] - 4)
            p = Point(x, y)
            if not box.buffer(-3).contains(p):
                continue
            cl = land.cls(x, y)
            if cl not in GRASS:
                continue
            if R.in_lane(x, y):
                continue
            dg = min(g.distance(p) for g, _ in roads)
            if not (min_road <= dg <= max(min_road, need_road)):
                continue
            if any(math.hypot(t["x"] - x, t["y"] - y) < tree_gap for t in trees):
                continue
            return x, y, dg
        return None

    # ---- waste corner: containers + bags where the lane ends, near the junction
    for cand in ((-4697.0, -790.0), (-4686.0, -701.0), (-4762.0, -668.0), (-4645.0, -772.0)):
        x, y = cand
        if land.blocked(Point(x, y)) or land.cls(x, y) not in GRASS or R.in_lane(x, y):
            continue
        z = land.z(x, y)
        a = road_dir(x, y)
        # bags next to the containers, on the grass side (away from the asphalt)
        side = None
        for s in (1, -1):
            px, py = x - s * 1.3 * math.sin(math.radians(a)), y + s * 1.3 * math.cos(math.radians(a))
            if land.cls(px, py) in GRASS and not R.in_lane(px, py):
                side = (px, py)
                break
        out.append(("furniture/container", x, y, z, a + 90, 1.0))
        out.append(("furniture/container_green", x + 2.6 * math.cos(math.radians(a)), y + 2.6 * math.sin(math.radians(a)), z, a + 90, 1.0))
        bx, by = side if side else (x, y)
        for k in range(2):
            out.append(("furniture/trashbag", bx + k * .7 * math.cos(math.radians(a)), by + k * .7 * math.sin(math.radians(a)), z, r.uniform(0, 360), r.uniform(.8, 1.1)))
        break

    # ---- benches by the crossroads, on the grass, facing the street
    placed = []
    for cand in ((-4694.0, -649.5), (-4690.0, -706.5), (-4692.0, -647.0), (-4677.0, -699.0)):
        if len(placed) >= 2:
            break
        x, y = cand
        p = Point(x, y)
        if land.blocked(p) or R.in_lane(x, y) or land.cls(x, y) not in GRASS:
            continue
        if min(g.distance(p) for g, _ in roads) < 4.0:
            continue
        if any(bp.distance(p) < 15 for bp in placed):
            continue
        if any(p.distance(b.exterior) < 1.0 for b in land.buildings):
            continue
        out.append(("furniture/bench", x, y, land.z(x, y), road_dir(x, y), 1.0))
        placed.append(p)

    # ---- a picnic table in one of the bigger gardens
    s = spot(30, 6, 8)
    if s:
        out.append(("furniture/picnic_table", s[0], s[1], land.z(s[0], s[1]), r.uniform(0, 180), 1.0))

    # ---- fruit trees and shrubs in the gardens
    n = 0
    for _ in range(60):
        if n >= 7:
            break
        s = spot(60, 5, 7)
        if not s:
            continue
        out.append(("trees/fruit", s[0], s[1], float(ground(s[0], s[1])) + .06, r.uniform(0, 360), r.uniform(.85, 1.25)))
        n += 1
    n = 0
    for _ in range(80):
        if n >= 14:
            break
        s = spot(200, 4, 3)
        if not s:
            continue
        out.append(("trees/shrub", s[0], s[1], float(ground(s[0], s[1])) + .06, r.uniform(0, 360), r.uniform(.8, 1.4)))
        n += 1
    return out