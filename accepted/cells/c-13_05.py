"""c-13_05 — village lanes by the Lyulinski stream gorge (Velik Zavet, Buen Potok, 736-ta).

What the maps do not carry: the front gardens. Every house here sits behind a low
garden boundary — clipped hedge, concrete-post fence or a 1 m plaster wall — with a
worn gravel path from the kerb to the door. This file draws those boundaries, the
paths and a door slab; place() adds the fruit trees and shrubs of the yards.
Heights all come from ground(x, y); everything stays out of the traffic lanes.
"""
import math
import numpy as np
from shapely.geometry import Point, LineString, Polygon
from ks import Mesh, Wall, Opening, D, ground, rng, kit, cell_box
from ks import roads as R

KERB_GAP = 0.7            # path starts this far outside the carriageway edge
FENCE_M = 0.9            # keep fences this far from any road centre line + half width
GATE_W = 1.8              # opening in the boundary where the path comes through
CELL_MARGIN = 1.5
_BOX = None               # cell box shrunk by CELL_MARGIN; set in build()
from shapely.geometry import box as _sbox


def _clip(poly):
    """Clip a drape polygon to the shrunken cell box so nothing crosses the cell bounds."""
    if poly is None or poly.is_empty or _BOX is None:
        return poly
    out = poly.intersection(_BOX)
    return None if out.is_empty else out


def _residential(b):
    k = (b.get("kind") or "").lower()
    if k in ("shed", "garage", "garages", "warehouse", "commercial", "retail", "construction"):
        return False
    return (b.get("levels") or 1) <= 3 and b["area"] < 300


def _houses(cell):
    return [b for b in D.in_cell("buildings", cell) if _residential(b)]


def _free(pt, bpolys, margin=0.5):
    """True where a garden object may stand: out of the lanes, out of buildings, in the cell."""
    x, y = pt.x, pt.y
    if _BOX is not None and not (_BOX.bounds[0] <= x <= _BOX.bounds[2] and _BOX.bounds[1] <= y <= _BOX.bounds[3]):
        return False
    if R.in_lane(x, y, margin):
        return False
    for poly in bpolys:
        if poly.buffer(margin).contains(pt):
            return False
    return True


def _road_side(pt, roads):
    """(nearest road, distance to its centre line) for a point."""
    best = None
    for rd in roads:
        d = R.line(rd).distance(pt)
        if best is None or d < best[1]:
            best = (rd, d)
    return best


def _path(m, h, r, bpolys, roads, bx):
    """Worn gravel path from the kerb to the front door. Returns the kept polyline or None."""
    e = h.main_edge()
    if not e or e["len"] < 2.5:
        return None
    p, q = np.array(h.ring[e["i"]][:2]), np.array(h.ring[(e["i"] + 1) % len(h.ring)][:2])
    n = np.array(e["normal"], float)
    mid = (p + q) / 2
    door = mid + n * 0.35
    rd, dist = _road_side(Point(*mid), roads)
    if rd is None or dist > 45:
        return None
    ln = R.line(rd)
    kerb = ln.interpolate(ln.project(Point(*mid)))
    hw = rd["width"] / 2
    start = np.array(kerb.coords[0]) + (mid - np.array(kerb.coords[0])) / (np.linalg.norm(mid - np.array(kerb.coords[0])) or 1) * (hw + KERB_GAP)
    pts = [start]
    L = np.linalg.norm(door - start)
    for f in (0.35, 0.7):                       # a worn path is never straight
        base = start + (door - start) * f
        side = np.array([-n[1], n[0]])
        pts.append(base + side * r.uniform(-0.9, 0.9))
    pts.append(door)
    pts = np.array(pts)
    line = LineString(pts)
    # cut the path where it would cross another building
    keep = [pts[0]]
    for t in np.linspace(0, 1, 24)[1:]:
        pt = line.interpolate(t, normalized=True)
        if not _free(pt, bpolys, 0.45):
            break
        keep.append(np.array(pt.coords[0]))
    if len(keep) < 2:
        return None
    poly = LineString(keep).buffer(r.uniform(0.5, 0.62), cap_style=1, join_style=1)
    poly = _clip(poly)
    if poly is not None:
        m.drape("gravel", poly, dz=0.10, step=1.2)
    slab = _clip(Point(door).buffer(0.75))     # concrete slab at the door
    if slab is not None:
        m.drape("paving", slab, dz=0.13, step=1.0)
    return np.array(keep)


def _boundary(m, h, r, bpolys, roads, bx):
    """Low garden boundary along the street front: hedge, post fence or plaster wall.
    Returns the garden depth used, or None when the plot is too narrow (houses on the kerb)."""
    e = h.main_edge()
    if not e or e["len"] < 3:
        return None
    p, q = np.array(h.ring[e["i"]][:2]), np.array(h.ring[(e["i"] + 1) % len(h.ring)][:2])
    n = np.array(e["normal"], float)
    t = (q - p) / (np.linalg.norm(q - p) or 1)
    mid = (p + q) / 2
    rd, dist = _road_side(Point(*mid), roads)
    kerb = None
    if rd is not None and dist < 45:
        kerb = np.array(R.line(rd).interpolate(R.line(rd).project(Point(*mid))).coords[0])
        dn = float((kerb - mid) @ n)            # wall → kerb measured along the garden normal
        room = dn - 1.3
    else:
        dn, room = 99, 99
    gd = min(20.0, max(2.5, room))
    if room < 3.0:
        return None                             # front yard too shallow for a boundary line
    a = p + n * gd - t * 1.2
    b = q + n * gd + t * 1.2
    ln = LineString([a, b])
    # gate gap where the path crosses
    gap = None
    if kerb is not None:
        cross = ln.intersection(LineString([kerb, mid + n * 0.35]))
        if cross is not None and not cross.is_empty:
            pts = getattr(cross, "geoms", [cross])
            if pts:
                gap = ln.project(Point(pts[0].coords[0]))
    kind = r.random()
    hcol = r.choice(["#4a6b33", "#52713a", "#465f30"])
    wcol = r.choice(["#ddd5c2", "#e4dcc8", "#d6cdb8"])
    step = 1.6
    ns = max(2, int(ln.length / step))
    samples = []
    for k in range(ns + 1):
        s = ln.length * k / ns
        pt = ln.interpolate(s)
        ok = (bx[0] + CELL_MARGIN < pt.x < bx[2] - CELL_MARGIN and bx[1] + CELL_MARGIN < pt.y < bx[3] - CELL_MARGIN)
        if ok and rd is not None:
            ok = R.line(rd).distance(pt) > rd["width"] / 2 + FENCE_M
        if ok:
            ok = _free(pt, bpolys, 0.5)
        samples.append((s, np.array(pt.coords[0]), ok))
    if kind < 0.42:                             # clipped hedge
        run = []
        for s, pt, ok in samples:
            if ok and (gap is None or abs(s - gap) > GATE_W / 2):
                run.append(pt)
            else:
                if len(run) > 1:
                    _hedge(m, run, r, hcol)
                run = []
        if len(run) > 1:
            _hedge(m, run, r, hcol)
    elif kind < 0.75:                           # concrete posts + two rails
        _post_fence(m, samples, gap, r)
    else:                                       # low plaster wall with coping
        _low_wall(m, samples, gap, r, wcol)
    _returns(m, (a, b), (p, q), bpolys, r, kind, hcol, wcol)
    return gd


def _returns(m, ab, pq, bpolys, r, kind, hcol, wcol):
    """Short side runs closing the garden at both ends, from the boundary back to the house."""
    for (o, w) in zip(ab, pq):
        run = [o + (w - o) * f for f in np.linspace(0.15, 0.95, 5)]
        if not all(_free(Point(*pt), bpolys, 0.6) for pt in run):
            continue
        if kind < 0.42:
            _hedge(m, run, r, hcol)
        elif kind < 0.75:
            _post_fence(m, [(0, pt, True) for pt in run], None, r)
        else:
            _low_wall(m, [(0, pt, True) for pt in run], None, r, wcol)


def _path_hedges(m, keep, r, bpolys):
    """Narrow plots: two hedge rows alongside the path instead of a front boundary."""
    if keep is None or len(keep) < 2:
        return
    line = LineString(keep)
    a = np.array(line.interpolate(0.12, normalized=True).coords[0])
    b = np.array(line.interpolate(0.92, normalized=True).coords[0])
    d = b - a
    L = np.linalg.norm(d)
    if L < 2.5:
        return
    u = d / L
    side = np.array([-u[1], u[0]])
    for sgn in (-1, 1):
        run = []
        for f in np.linspace(0, 1, 6):
            pt = a + d * f + side * sgn * r.uniform(0.85, 1.05)
            if _free(Point(*pt), bpolys, 0.5):
                run.append(pt)
            elif len(run) > 1:
                _hedge(m, run, r, "#4a6b33")
                run = []
        if len(run) > 1:
            _hedge(m, run, r, "#4a6b33")


def _hedge(m, run, r, hcol):
    P = np.array(run)
    z = np.array([ground(x, y) + 0.04 for x, y in P])
    kit.hedge(m, P, z, r.uniform(1.0, 1.3), 0, r, half=0.3)


def _runs(samples, gap):
    """Split the sample list into valid runs, leaving the gate open."""
    out, run = [], []
    for s, pt, ok in samples:
        if ok and (gap is None or abs(s - gap) > GATE_W / 2):
            run.append((s, pt))
        else:
            if len(run) > 1:
                out.append(run)
            run = []
    if len(run) > 1:
        out.append(run)
    return out


def _post_fence(m, samples, gap, r):
    for run in _runs(samples, gap):
        P = np.array([pt for _, pt in run])
        for i in range(len(P) - 1):
            a, b = P[i], P[i + 1]
            d = np.linalg.norm(b - a)
            if d < 0.2:
                continue
            ang = math.degrees(math.atan2(b[1] - a[1], b[0] - a[0]))
            mid = (a + b) / 2
            z0 = min(ground(*a), ground(*b))
            m.box("concrete", (mid[0], mid[1], z0 + 0.18), (d + 0.05, 0.1, 0.08), ang, "#b3afa2")   # lower rail
            m.box("concrete", (mid[0], mid[1], z0 + 0.5), (d + 0.05, 0.1, 0.08), ang, "#b3afa2")
            m.box("concrete", (mid[0], mid[1], z0 + 0.85), (d + 0.05, 0.1, 0.08), ang, "#b3afa2")  # top rail
        for _, pt in run:
            zg = ground(*pt)
            m.box("concrete", (pt[0], pt[1], zg + 0.55), (0.13, 0.13, 1.1), 0, "#b9b5a8")


def _low_wall(m, samples, gap, r, wcol):
    for run in _runs(samples, gap):
        P = np.array([pt for _, pt in run])
        for i in range(len(P) - 1):
            a, b = P[i], P[i + 1]
            d = np.linalg.norm(b - a)
            if d < 0.2:
                continue
            ang = math.degrees(math.atan2(b[1] - a[1], b[0] - a[0]))
            mid = (a + b) / 2
            z0 = min(ground(*a), ground(*b))
            m.box("plaster", (mid[0], mid[1], z0 + 0.45), (d + 0.04, 0.24, 0.9), ang, wcol)
            m.box("concrete", (mid[0], mid[1], z0 + 0.93), (d + 0.06, 0.32, 0.07), ang, "#a8a49a")
        for _, pt in run:                        # pier posts at the ends
            zg = ground(*pt)
            m.box("plaster", (pt[0], pt[1], zg + 0.55), (0.3, 0.3, 1.1), 0, wcol)
            m.box("concrete", (pt[0], pt[1], zg + 1.12), (0.36, 0.36, 0.06), 0, "#a8a49a")


def _place_trees(m, cell, out):
    """Fruit trees and shrubs in the front yards (collected by place())."""
    bx = D.cells[cell]["bounds"]
    bpolys = [b.poly() for b in D.in_cell("buildings", cell)]
    roads = R.drivable()
    for h in _houses(cell):
        r = rng(h.id, "plants")
        e = h.main_edge()
        if not e or e["len"] < 3:
            continue
        p, q = np.array(h.ring[e["i"]][:2]), np.array(h.ring[(e["i"] + 1) % len(h.ring)][:2])
        n = np.array(e["normal"], float)
        t = (q - p) / (np.linalg.norm(q - p) or 1)
        mid = (p + q) / 2
        for sgn in (-1, 1):
            if r.random() < 0.55:
                continue
            off = r.uniform(0.35, 0.5) * e["len"] * sgn
            pt = mid + n * r.uniform(2.6, 4.2) + t * off
            if not (bx[0] + 3 < pt[0] < bx[2] - 3 and bx[1] + 3 < pt[1] < bx[3] - 3):
                continue
            pp = Point(pt)
            if not _free(pp, bpolys, 1.2):
                continue
            out.append(("trees/fruit", pt[0], pt[1], ground(*pt), r.uniform(0, 360), r.uniform(0.85, 1.15)))
        if r.random() < 0.6:                     # a shrub by the corner of the house
            pt = p + n * r.uniform(1.2, 2.0) - t * 0.8
            pp = Point(pt)
            if _free(pp, bpolys, 1.0):
                out.append((r.choice(["trees/shrub", "trees/shrub_b"]), pt[0], pt[1], ground(*pt), r.uniform(0, 360), r.uniform(0.8, 1.3)))


def build(cell, m, lod):
    if lod >= 1:
        return
    global _BOX
    bx = D.cells[cell]["bounds"]
    _BOX = _sbox(bx[0] + CELL_MARGIN, bx[1] + CELL_MARGIN, bx[2] - CELL_MARGIN, bx[3] - CELL_MARGIN)
    bpolys = [b.poly() for b in D.in_cell("buildings", cell)]
    roads = R.drivable()
    for h in _houses(cell):
        try:
            r = rng(h.id, "garden")
            keep = _path(m, h, r, bpolys, roads, bx)
            gd = _boundary(m, h, rng(h.id, "fence"), bpolys, roads, bx)
            if gd is None:
                _path_hedges(m, keep, rng(h.id, "phedge"), bpolys)
        except Exception:
            continue


def place(cell):
    out = []
    _place_trees(None, cell, out)
    for o in out:
        yield o