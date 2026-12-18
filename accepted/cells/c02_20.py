"""Cell c02_20 - village-type self-built quarter at the foot of Vitoza (Zapaden park side), Sofia.

Map facts: 244 mostly single-storey houses with tile roofs, small outbuildings, gardens
without mapped parcel fences, one mapped parking strip at the north edge, gentle slope
down to the north.  No photos of this quarter exist, so the look follows the village
quarters of Sofia around it: whitewashed / lime-wash houses, red tile and metal roofs,
fruit trees and shrubs in every garden, worn earth paths from the street to the door
where no paved path is mapped, low thuja hedges with a gap at the path, bags of waste
by the side of the house, a few cars in the yards.  build() adds the worn paths and the
front-yard hedges (flat drapes and clipped hedges, nothing a car would hit);
place() adds the garden planting and the yard life.
"""
import math
import numpy as np
import shapely
from shapely.geometry import LineString, Point, Polygon, box
from ks import Mesh, D, ground, rng, surfaces, cell_box, kit
from ks.build import arch_of
from ks import roads as R

PATH_W = 0.9            # worn earth path, m
PATH_Z = 0.09           # above the terrain: over grass (0.06) and mapped paths (0.02), below 0.2 (lane check)
PATH_COL = "#d3ccbe"    # foot-worn dust over gravel: a shade under the mapped pale gravel paths
HEDGE_H = 1.15          # clipped thuja hedge across the front yard, m
HEDGE_P = 0.6           # share of houses with a hedge row


def _outward(b, e):
    """Unit outward normal of edge i of b and its midpoint (edges store 'normal', checked against the centroid)."""
    R = b.ring; i = e["i"]; p, q = np.array(R[i]), np.array(R[(i + 1) % len(R)])
    n = np.array(e.get("normal") or [q[1] - p[1], -(q[0] - p[0])], float)
    n /= max(1e-9, np.hypot(*n))
    c = np.array(Polygon(R).centroid.coords[0]); mid = (p + q) / 2
    if np.dot(n, mid - c) < 0: n = -n
    return n, mid


def _nearest(roads, pt):
    """(distance to the driving edge, point on the centre line, road, line) of the nearest road."""
    best = None
    pt = pt if hasattr(pt, "geom_type") else Point(pt)
    px, py = pt.x, pt.y
    for rd, ln in roads:
        q = ln.interpolate(ln.project(pt))
        d = math.dist((px, py), (q.x, q.y)) - rd["width"] / 2
        if best is None or d < best[0]: best = (d, np.array([q.x, q.y]), rd, ln)
    return best


def _frontage(b, roads, e=None):
    """The street side of a house: door edge (or the edge facing the nearest street), the
    point in front of it, and the road, direction and offset frame (u along the road,
    v from the road centre to the house)."""
    if e is None: e = b.main_edge()
    if not e or e["len"] < 1.2: return None
    n, mid = _outward(b, e)
    start = mid + n * 0.55
    best = _nearest(roads, tuple(start))
    if best is None: return None
    d, q, rd, ln = best
    if not 1.0 < d < 20: return None
    t = ln.project(Point(start))
    a, bb = ln.interpolate(max(0, t - .1)), ln.interpolate(min(ln.length, t + .1))
    u = np.array([bb.x - a.x, bb.y - a.y]); u /= max(1e-9, np.hypot(*u))
    c = np.array(Polygon(b.ring).centroid.coords[0])
    v = (c - q) / max(1e-9, np.hypot(*(c - q)))
    return dict(q=q, u=u, v=v, rd=rd, ln=ln, start=start, d=d, c=c)


def build(cell, m, lod):
    """Worn earth paths from the street side of each house to the road edge, and a low
    clipped hedge across the front yard with a gap where the path crosses.  All flat or
    clipped: nothing stands in a traffic lane, nothing more than 3 m under the ground."""
    if lod >= 2: return
    x0, y0, x1, y1 = cell_box(cell).bounds
    inner = box(x0 + 2.5, y0 + 2.5, x1 - 2.5, y1 - 2.5)
    roads = [(r, LineString(r["pts"])) for r in D.roads if LineString(r["pts"]).intersects(box(x0 - 30, y0 - 30, x1 + 30, y1 + 30))]
    houses = [b for b in D.in_cell("buildings", cell) if arch_of(b) == "house"]
    sf = surfaces(cell)
    parts = [g for g in (sf.get("path_paved"), sf.get("path_unpaved")) if g is not None and not g.is_empty]
    mapped = shapely.union_all(parts).buffer(1.3) if parts else None
    hsg = shapely.union_all([Polygon(b.ring) for b in D.in_cell("buildings", cell)]).buffer(0.3)
    keep = shapely.union_all([g for g in (sf.get(k) for k in ("carriageway", "parking", "pavement", "path_paved", "path_unpaved"))
                              if g is not None and not g.is_empty]).buffer(0.25)
    front, paths = {}, {}
    for b in houses:                                                    # ---- worn paths, then the front frame
        f = _frontage(b, roads)
        if f is None: continue
        front[b.id] = f
        r = rng(b.id, "path")
        if r.random() < 0.35 or mapped is None: continue                # not every door has a worn path
        if mapped.contains(Point(f["start"])): continue
        q, rd = f["q"], f["rd"]
        dirv = q - np.array(f["start"])
        dirv /= max(1e-9, np.hypot(*dirv))
        end = q - dirv * (rd["width"] / 2 + 0.25)
        mid_p = (np.array(f["start"]) + end) / 2 + np.array([dirv[1], -dirv[0]]) * r.uniform(-.5, .5)
        pts = [np.array(f["start"]), mid_p, end]
        if not all(inner.contains(Point(p)) for p in pts): continue
        samples = pts + [(a + b2) / 2 for a, b2 in zip(pts[:-1], pts[1:])]
        if any(hsg.contains(Point(p)) for p in samples): continue       # not through a neighbour's wall
        paths[b.id] = [tuple(p) for p in pts]
        m.ribbon("gravel", paths[b.id], PATH_W, lambda xs, ys: ground(xs, ys) + PATH_Z, PATH_COL)
    if lod: return                                                      # lod 1: paths only, no hedges
    for b in houses:                                                    # ---- hedge across the front yard
        r = rng(b.id, "hedge")
        if r.random() > HEDGE_P: continue
        es = [e for e in b.edges if e["party"] < .5 and e["len"] >= 1.2]
        f = _frontage(b, roads, min(es, key=lambda e: e.get("road_dist", 1e9)) if es else None)
        if f is None: continue
        q, u, v, rd = f["q"], f["u"], f["v"], f["rd"]
        ring = np.array(b.ring, float)
        su = (ring - q) @ u; sv = (ring - q) @ v
        fv = sv.min()                                                   # road centre to house front
        if fv - rd["width"] / 2 < 3.5: continue                         # front yard too shallow
        h_off = min(max(3.6, 0.55 * fv), fv - 1.0)                      # row: past the lane, before the wall
        while h_off < fv - 1.0 and keep.contains(Point(*(q + v * h_off))): h_off += 0.4   # ... or past the pavement
        if h_off >= fv - 1.0: continue
        a0, a1 = max(su.min() + 0.6, -6.5), min(su.max() - 0.6, 6.5)
        if a1 - a0 < 2.5: continue
        cuts = []
        ps = paths.get(b.id)
        if ps:
            ts = float((np.array(ps[0]) - q) @ u)                       # gap at the worn path
            if a0 + 1.2 < ts < a1 - 1.2: cuts += [ts - 0.9, ts + 0.9]
        n = max(3, int(math.ceil((a1 - a0) / 1.0)))
        ts_ = np.linspace(a0, a1, n + 1)
        ok = [inner.contains(Point(q + u * t + v * h_off)) and not keep.contains(Point(q + u * t + v * h_off))
              and not hsg.contains(Point(q + u * t + v * h_off)) for t in ts_]
        for c in cuts:                                                  # split at the path gap
            i = int(np.searchsorted(ts_, c))
            if 0 < i < n: ok[i] = False
        runs = []                                                       # consecutive free stations -> runs
        cur = []
        for t, o in zip(ts_, ok):
            if o: cur.append(t)
            elif cur: runs.append(cur); cur = []
        if cur: runs.append(cur)
        for run in runs:
            if run[-1] - run[0] < 1.5: continue
            P = np.array([q + u * t + v * h_off for t in run])
            mm = Mesh()
            kit.hedge(mm, P, ground(P[:, 0], P[:, 1]), HEDGE_H + r.uniform(-.08, .12), 0, rng(b.id, "hedge", round(run[0], 1)))
            m.add(mm)


def place(cell):
    """Garden life: fruit trees, shrubs and thujas on the grass of each plot, waste bags
    by the house side, a few cars parked in the yards.  Nothing in lanes or inside buildings."""
    sf = surfaces(cell)
    plant = shapely.union_all([g for g in (sf.get("grass"), sf.get("yard"), sf.get("grass_dry"))
                               if g is not None and not g.is_empty]) if any(sf.get(k) is not None for k in ("grass", "yard", "grass_dry")) else None
    if plant is None: return
    keep = shapely.union_all([g for g in (sf.get("carriageway"), sf.get("parking"), sf.get("pavement"),
                                          sf.get("path_paved"), sf.get("path_unpaved"), sf.get("building"))
                              if g is not None and not g.is_empty])
    keep = keep.buffer(0.8)
    lane = shapely.union_all([R.line(r).buffer(r["width"] / 2 + 0.4, cap_style=2) for r in R.drivable()
                              if not r["tunnel"] and not r["bridge"]])
    hsg = shapely.union_all([Polygon(b.ring) for b in D.in_cell("buildings", cell)]).buffer(2.2)
    trees = [(p["x"], p["y"]) for p in D.points.get("tree", []) if p["cell"] == cell]
    tg = shapely.union_all([Point(x, y).buffer(2.5) for x, y in trees]) if trees else None
    n_cars = 0
    for b in D.in_cell("buildings", cell):
        if arch_of(b) != "house": continue
        r = rng(b.id, "garden")
        x0, y0, x1, y1 = Polygon(b.ring).bounds
        for _ in range(14):                                             # rejection sampling for a free garden spot
            x, y = r.uniform(x0 - 9, x1 + 9), r.uniform(y0 - 9, y1 + 9)
            pt = Point(x, y)
            if not plant.contains(pt) or keep.contains(pt) or lane.contains(pt) or hsg.contains(pt): continue
            if tg is not None and tg.contains(pt): continue
            k = r.random()
            if k < 0.45:
                yield "trees/fruit", x, y, ground(x, y), r.uniform(0, 360), r.uniform(.9, 1.1)
            elif k < 0.72:
                for _ in range(1 + (r.random() < 0.5)):
                    xx, yy = x + r.uniform(-1.2, 1.2), y + r.uniform(-1.2, 1.2)
                    q = Point(xx, yy)
                    if plant.contains(q) and not keep.contains(q) and not lane.contains(q) and not hsg.contains(q):
                        yield "trees/shrub", xx, yy, ground(xx, yy), r.uniform(0, 360), r.uniform(.85, 1.15)
            elif k < 0.84:
                yield "trees/thuja", x, y, ground(x, y), r.uniform(0, 360), r.uniform(.9, 1.05)
            break
        if r.random() < 0.22:                                           # waste bag / bag of garden waste by the house
            es = [e for e in b.edges if e["party"] < .5 and e["len"] >= 1.2]
            e = es[0] if es else b.main_edge()                          # a side, not the street face
            if e:
                n, mid = _outward(b, e)
                p = mid + n * r.uniform(1.6, 3.0) + np.array([r.uniform(-2, 2), r.uniform(-2, 2)])
                pt = Point(p)
                if plant.contains(pt) and not keep.contains(pt) and not lane.contains(pt) and not hsg.buffer(-1.6).contains(pt):
                    yield "furniture/trashbag", p[0], p[1], ground(p[0], p[1]), r.uniform(0, 360), 1.0
        if n_cars < 10 and r.random() < 0.06:                           # one car in the yard, nose to the street
            e = b.main_edge()
            if e:
                n, mid = _outward(b, e)
                p = mid + n * r.uniform(2.5, 4.5)
                pt = Point(p)
                ang = math.degrees(math.atan2(n[1], n[0]))
                if plant.contains(pt) and not keep.contains(pt) and not lane.contains(pt) and not hsg.contains(pt):
                    yield r.choice(["vehicles/saloon", "vehicles/hatch", "vehicles/logan", "vehicles/compact"]), p[0], p[1], ground(p[0], p[1]), ang + r.uniform(-8, 8), 1.0
                    n_cars += 1