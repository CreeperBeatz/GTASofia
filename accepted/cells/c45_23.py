"""c45_23: villa quarter of the 1950s-70s around Ген. Георги Вазов, Велбъжд, Селимица,
Хан Кардам and Лепенец. One- and two-storey houses with deep gardens behind a pavement.
What the generic modules leave empty here is filled with what a villa street really has:
worn slab/gravel paths from the pavement to every front door, gravel drives to the
garage rows, front-yard fences (metal railing, wire on wood posts, or a low plaster
wall) with gaps where the path and the drive come through, clothes lines in side
yards, and benches under the street trees.

Sizes are named constants below. Nothing stands in a traffic lane; heights come
from ground(x, y). lod 1 and 2 draw nothing (paths and fences are invisible far away).
"""
import math
import numpy as np
import shapely
from shapely.geometry import Point, LineString
from ks import D, ground, rng, surfaces
from ks import roads as R

CELL = "c45_23"

PATH_W = 1.1            # worn door path, m
PATH_DZ = .09           # above terrain: over the 0.06 grass, under the 0.13 pavement
DRIVE_W = 2.6           # garage drive, m
FENCE_STEP = 2.2        # fence post spacing, m
POST_H = 1.1            # metal railing / wire fence height, m
WALL_H = .62            # low plaster garden wall, m
CLOTH_H = 2.3           # clothes-line poles, m
BENCH_DZ = .06          # on grass / yard
PAVE_DZ = .13           # on pavement

PATH_MATS = ["paving_slab", "paving_slab", "gravel", "paving_slab", "gravel"]
DRIVE_MATS = ["gravel", "asphalt_old", "gravel", "gravel"]

# ---------------------------------------------------------------- helpers

def _roads_by_name():
    g = {}
    for r in D.roads:
        n = (r.get("tags") or {}).get("name")
        if n and len(r.get("pts", [])) > 1 and not r.get("tunnel"):
            g.setdefault(n, []).append((LineString([p[:2] for p in r["pts"]]), r["width"], r))
    return g


def _xy(g):
    """shapely Point -> numpy 2-tuple."""
    return np.asarray(g.coords[0], float)


def _street(b, names, max_dist=16.0):
    """Nearest street the building faces: (line, width, point on line, door point, unit to street)."""
    me = b.main_edge()
    if not me or not me.get("road") or (me.get("road_dist") or 99) > max_dist:
        return None
    ring = b["ring"]
    i = me["i"]
    door = ((ring[i][0] + ring[(i + 1) % len(ring)][0]) / 2, (ring[i][1] + ring[(i + 1) % len(ring)][1]) / 2)
    best = None
    for L, w, r in names.get(me["road"], []):
        s = L.project(Point(door))
        p = _xy(L.interpolate(s))
        d = math.dist(door, p)
        if best is None or d < best[0]:
            best = (d, L, w, p)
    if best is None or best[0] > 30:
        return None
    d, L, w, p = best
    v = np.array(p) - np.array(door)
    n = np.linalg.norm(v)
    if n < .5:
        return None
    return L, w, p, door, v / n



def _path_pts(st, Pav, Yard, r):
    """Polyline of the worn path: 0.5 m off the door to the pavement edge."""
    L, w, p, door, u = st
    pts = [np.array(door) + u * .5]
    q = pts[0]
    for _ in range(90):
        q = q + u * .3
        if L.distance(Point(q)) < w / 2 + .2:
            break
        if Pav.contains(Point(q)):
            break
        pts.append(q)
    if len(pts) < 3:
        return None
    # stop just before the pavement
    return pts


def _strip(m, mat, pts, wd, dz, color=None):
    """A worn strip along a polyline, draped on the terrain."""
    P = np.asarray(pts, float)
    if len(P) < 2:
        return
    d = np.gradient(P, axis=0)
    ln = np.linalg.norm(d, axis=1)
    ln[ln == 0] = 1
    nv = np.column_stack([-d[:, 1], d[:, 0]]) / ln[:, None]
    A = P - nv * (wd / 2)
    B = P + nv * (wd / 2)
    for i in range(len(P) - 1):
        za = float(ground(A[i, 0], A[i, 1])) + dz
        zb = float(ground(B[i, 0], B[i, 1])) + dz
        zc = float(ground(B[i + 1, 0], B[i + 1, 1])) + dz
        zd = float(ground(A[i + 1, 0], A[i + 1, 1])) + dz
        m.quad(mat, (A[i, 0], A[i, 1], za), (B[i, 0], B[i, 1], zb),
               (B[i + 1, 0], B[i + 1, 1], zc), (A[i + 1, 0], A[i + 1, 1], zd), color)


def _in_box(pt, bx, m=1.5):
    return bx[0] - m <= pt[0] <= bx[2] + m and bx[1] - m <= pt[1] <= bx[3] + m


# ---------------------------------------------------------------- fence kinds

def _fence(m, kind, pts, r, bx):
    """pts: [(x, y)] along the yard border. kind: rail | wire | wall."""
    if len(pts) < 2:
        return
    P = np.asarray(pts, float)
    if kind == "wall":
        for i in range(len(P) - 1):
            a, b = P[i], P[i + 1]
            ln = math.dist(a, b)
            if ln < .3:
                continue
            z = float(ground(*a))
            ang = math.degrees(math.atan2(b[1] - a[1], b[0] - a[0]))
            cx, cy = (a[0] + b[0]) / 2, (a[1] + b[1]) / 2
            m.box("plaster", (cx, cy, z + WALL_H / 2), (ln, .16, WALL_H), ang,
                  "#d8d2c4" if r.random() < .6 else "#c9c2b2")
            m.box("concrete", (cx, cy, z + WALL_H + .03), (ln + .06, .24, .06), ang, "#b3aea5")
        return
    # posts
    posts = []
    d = np.gradient(P, axis=0)
    ln = np.linalg.norm(d, axis=1)
    ln[ln == 0] = 1
    acc = 0.0
    cur = P[0]
    for i in range(len(P) - 1):
        acc += ln[i]
        if acc >= FENCE_STEP or i == len(P) - 2:
            posts.append(P[i + 1])
            acc = 0.0
    z0 = [float(ground(*p)) for p in posts]
    for p, z in zip(posts, z0):
        if kind == "rail":
            m.tube("metal", [(p[0], p[1], z - .1), (p[0], p[1], z + POST_H)], .03, 4, "#6d7073")
        else:
            m.box("wood", (p[0], p[1], z + POST_H / 2 - .1), (.07, .07, POST_H + .2), 0, "#7a6a56")
    for i in range(len(posts) - 1):
        a, b = posts[i], posts[i + 1]
        za, zb = z0[i], z0[i + 1]
        if math.dist(a, b) > 3.4:
            continue
        if kind == "rail":
            for h in (.95, .5):
                m.tube("metal", [(a[0], a[1], za + h), (b[0], b[1], zb + h)], .025, 4, "#6d7073")
        else:
            for h in (1.05, .72, .4):
                m.tube("metal_dark", [(a[0], a[1], za + h), (b[0], b[1], zb + h)], .008, 3, "#4c4a45")


def _split_gaps(pts, gaps, rad):
    """pts along a line; drop posts within rad of any gap point; return runs of consecutive pts."""
    keep = []
    for p in pts:
        ok = all(math.dist(p, g) > rad for g in gaps)
        keep.append(ok)
    runs, cur = [], []
    for p, ok in zip(pts, keep):
        if ok:
            cur.append(p)
        else:
            if len(cur) > 1:
                runs.append(cur)
            cur = []
    if len(cur) > 1:
        runs.append(cur)
    return runs


# ---------------------------------------------------------------- main build

def build(cell, m, lod):
    if lod:
        return
    bx = D.cells[cell]["bounds"]
    SF = surfaces(cell)
    Pav = SF.get("pavement") or shapely.GeometryCollection()
    Yard = shapely.union_all([SF[k] for k in ("yard", "grass") if k in SF and not SF[k].is_empty])
    BLD = shapely.union_all([b.poly() for b in D.buildings if b.poly().intersects(shapely.box(*bx).buffer(30))])
    names = _roads_by_name()
    r = rng(cell, "cells")

    paths, drives, cloths = [], [], []
    house_st = []
    for b in D.in_cell("buildings", cell):
        if b.get("kind") not in ("yes", "house", "apartments"):
            continue
        st = _street(b, names)
        if not st:
            continue
        L, w, p, door, u = st
        if not _in_box(door, bx):
            continue
        pts = _path_pts(st, Pav, Yard, r)
        if pts and len(pts) >= 3:
            pts = [q for q in pts if _in_box(q, bx, .5)]
            if len(pts) >= 3:
                paths.append((b, pts, r.choice(PATH_MATS)))
                house_st.append((b, st, pts[-1]))
    # garage drives
    for b in D.in_cell("buildings", cell):
        if b.get("kind") not in ("garage", "garages", "shed"):
            continue
        any_st = None
        for n_, lst in names.items():
            for L, w_, rr in lst:
                d = L.distance(Point(b["centre"]))
                if d < 26 and (any_st is None or d < any_st[0]):
                    any_st = (d, L, w_)
        if not any_st:
            continue
        d, L, w_ = any_st
        c = _xy(L.interpolate(L.project(Point(b["centre"]))))
        v = np.array(b["centre"]) - c
        nv = np.linalg.norm(v)
        if nv < 1:
            continue
        v /= nv
        q = c + v * (w_ / 2 + .1)
        start = None
        for _ in range(int(6 / .2)):
            if not Pav.contains(Point(q)):
                start = q
                break
            q = q + v * .2
        if start is None:
            continue
        poly = b.poly()
        end = _xy(poly.exterior.interpolate(poly.exterior.project(Point(start)))) if poly.exterior is not None else None
        if end is None:
            continue
        v2 = np.array(end) - start
        l2 = np.linalg.norm(v2)
        if l2 < 1.5 or l2 > 30:
            continue
        v2 /= l2
        npts = [start + v2 * t for t in np.arange(0, l2, .8)]
        npts.append(np.array(end))
        if all(_in_box(q, bx, .5) for q in npts):
            drives.append((npts, r.choice(DRIVE_MATS)))
            for q in npts:
                if _in_box(q, bx, 1.0):
                    pass

    # draw paths and drives
    for b, pts, mat in paths:
        _strip(m, mat, pts, PATH_W, PATH_DZ)
    for pts, mat in drives:
        _strip(m, mat, pts, DRIVE_W, PATH_DZ)

    gap_pts = [q for _, pts, _ in paths for q in (pts[-1],)] + \
              [q for pts, _ in drives for q in (pts[0],)]

    # front-yard fences
    for b, st, pend in house_st:
        r2 = rng(b.id, "fence")
        if r2.random() < .3:
            continue                                     # open yard, like a third of them
        kind = r2.choices(["rail", "wire", "wall"], [.5, .3, .2])[0]
        L, w, p, door, u = st
        ring = b["ring"]
        i = b.main_edge()["i"]
        a = np.array(ring[i]); bb = np.array(ring[(i + 1) % len(ring)])
        e = bb - a
        el = np.linalg.norm(e)
        if el < 3:
            continue
        e /= el
        a = a - e * 1.0
        total = el + 2.0
        border = []
        q = a.copy()
        while np.dot(q - a, e) <= total + 1e-6:
            c = _xy(L.interpolate(L.project(Point(q))))
            n = np.array(q) - c
            nn = np.linalg.norm(n)
            if nn > .2:
                n /= nn
                g = c + n * (w / 2 + .1)
                for _ in range(int(5 / .12)):
                    if Pav.contains(Point(g)):
                        g = g + n * .12
                    else:
                        break
                if (Yard.contains(Point(g)) and not BLD.buffer(.1).contains(Point(g))
                        and not R.in_lane(g[0], g[1], .2) and math.dist(g, q) < 7
                        and _in_box(g, bx, .5)):
                    border.append(g)
                else:
                    border.append(None)
            else:
                border.append(None)
            q = q + e * .5
        # resample border to post spacing and split at gaps
        ok = [q for q in border if q is not None]
        if len(ok) < 3:
            continue
        # densify: border points are .5 apart already
        runs = _split_gaps(ok, gap_pts, 1.15)
        for run in runs:
            if math.dist(run[0], run[-1]) < 2.5:
                continue
            _fence(m, kind, run, rng(b.id, "f"), bx)

    # clothes lines in side yards
    for b, st2, pend in house_st:
        if rng(b.id, "cloth").random() > .3:
            continue
        L, w, p, door, u = st2
        side = 1 if rng(b.id, "side").random() < .5 else -1
        v = np.array([-u[1], u[0]]) * side
        base = np.array(pts[-1]) - u * 2.0 + v * 2.6
        wdir = np.array(u)
        pa, pb = base - wdir * 1.6, base + wdir * 1.6
        ok = all(Yard.contains(Point(q)) and not BLD.buffer(.2).contains(Point(q))
                 and not R.in_lane(q[0], q[1], .2) and not Pav.contains(Point(q))
                 and _in_box(q, bx, .5) for q in (pa, pb))
        if not ok:
            continue
        za, zb = float(ground(*pa)), float(ground(*pb))
        for q, z in ((pa, za), (pb, zb)):
            m.tube("metal", [(q[0], q[1], z - .1), (q[0], q[1], z + CLOTH_H)], .035, 4, "#8b8f92")
        for h in (CLOTH_H, CLOTH_H - .35):
            m.tube("metal_dark", [(pa[0], pa[1], za + h), (pb[0], pb[1], zb + h)], .006, 3, "#55524c")
        cloths.append((pa, pb))


# ---------------------------------------------------------------- props

def place(cell):
    """Benches under the street trees, bins beside the garage rows."""
    bx = D.cells[cell]["bounds"]
    SF = surfaces(cell)
    Yard = shapely.union_all([SF[k] for k in ("yard", "grass") if k in SF and not SF[k].is_empty])
    Pav = SF.get("pavement") or shapely.GeometryCollection()
    BLD = shapely.union_all([b.poly() for b in D.buildings if b.poly().intersects(shapely.box(*bx).buffer(30))])
    names = _roads_by_name()
    trees = [p for p in D.points.get("tree", []) if p.get("cell") == cell and (p.get("crown") or 0) >= 8]
    n = 0
    for t in sorted(trees, key=lambda p: (p["x"], p["y"])):
        if n >= 6:
            break
        best = None
        for nm, lst in names.items():
            for L, w, r in lst:
                d = L.distance(Point(t["x"], t["y"]))
                if d < 22 and (best is None or d < best[0]):
                    best = (d, L, w)
        if not best:
            continue
        d, L, w = best
        c = _xy(L.interpolate(L.project(Point(t["x"], t["y"]))))
        v = np.array((t["x"], t["y"])) - c
        nv = np.linalg.norm(v)
        if nv < 2:
            continue
        v /= nv
        q = np.array((t["x"], t["y"])) + v * 1.4          # bench 1.4 m off the trunk, house side
        if R.in_lane(q[0], q[1], .2) or not _in_box(q, bx, 0):
            continue
        if BLD.buffer(.3).contains(Point(q)):
            continue
        on_pav = Pav.contains(Point(q))
        if not on_pav and not Yard.contains(Point(q)):
            continue
        z = float(ground(*q)) + (PAVE_DZ if on_pav else BENCH_DZ)
        rot = math.degrees(math.atan2(v[1], v[0])) + 90
        yield "furniture/bench", float(q[0]), float(q[1]), z, rot, 1.0
        n += 1
    # bins beside the garage rows: first open spot on a ring around the garage
    gar = [b for b in D.in_cell("buildings", cell) if b.get("kind") in ("garage", "garages")]
    for b in gar[::2]:
        ctr = np.array(b["centre"], float)
        rad = math.sqrt(b.poly().area / math.pi) + 1.1
        for k in range(12):
            a = math.radians(k * 30 + 15)
            q = ctr + np.array((math.cos(a), math.sin(a))) * rad
            if not _in_box(q, bx, 0) or R.in_lane(q[0], q[1], .2):
                continue
            if BLD.buffer(.2).contains(Point(q)):
                continue
            on_pav = Pav.contains(Point(q))
            if not on_pav and not Yard.contains(Point(q)):
                continue
            yield "furniture/bin_steel", float(q[0]), float(q[1]), \
                float(ground(*q)) + (PAVE_DZ if on_pav else BENCH_DZ), rng(b.id, "bin").uniform(0, 360), 1.0
            break