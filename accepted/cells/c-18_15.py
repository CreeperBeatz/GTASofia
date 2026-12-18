"""c-18_15 (Suhodol, village streets Равнище / Веселин Бешевлиев): house yards.

What the ground modules do not know about: the gravel driveways from the street to
the doors, the worn slab strip where the drive crosses the pavement, the fences of
the houses whose yard is not mapped (ground.barriers only fences mapped yards), and
the small yard clutter (bins, shrubs, one car).  Where the ground module already
built a garden fence the drive stops at it as a forecourt and no second fence is
added.  Fences are a mix of metal tube fencing and low plaster walls, with a gate
gap at every driveway; houses whose front yard is too shallow get no fence.
"""
import math
import numpy as np
import shapely
from shapely.geometry import LineString, Point, Polygon
from ks import D, ground, rng, surfaces
from ks import roads as RO

# ---------------------------------------------------------------- small helpers (copied, cells stand alone)
def _cell_roads(cell):
    near = shapely.box(*D.cells[cell]["bounds"]).buffer(40)
    return [(r, RO.line(r)) for r in RO.drivable() if RO.line(r).intersects(near)]

def _frame(L, x, y):
    """(p0, t, n): closest point on the road line, unit tangent, unit normal pointing at (x, y)."""
    P = Point(x, y); s = L.project(P); p0 = L.interpolate(s)
    a, b = L.interpolate(max(0, s - .5)), L.interpolate(min(L.length, s + .5))
    t = np.array([b.x - a.x, b.y - a.y]); t = t / (np.hypot(*t) or 1)
    n = np.array([P.x - p0.x, P.y - p0.y]); ln = np.hypot(*n)
    n = n / ln if ln > 1e-6 else np.array([-t[1], t[0]])
    return np.array([p0.x, p0.y]), t, n

def _pav_out(cell, p0, n, d0, cache):
    """Metres from the road centre line to the outer edge of the pavement along n."""
    key = (round(p0[0]), round(p0[1]), round(n[0], 1), round(n[1], 1))
    if key in cache: return cache[key]
    sf = surfaces(cell).get("pavement")
    d = d0 + .5
    if sf is not None:
        shapely.prepare(sf)
        for q in np.arange(d0 + .2, d0 + 6., .25):
            if not sf.contains(Point(*(p0 + n * q))): d = q - .25; break
    cache[key] = d
    return d

def _wall_pt(b, p0, t, n, uc):
    """Point on the house wall on the line p0 + t*uc + n*, or the centre pushed out."""
    cx, cy = b["centre"]; c = np.array([cx, cy])
    lo, hi = 0.0, 40.0
    for _ in range(24):                                   # bisect: first d whose point is outside
        mid = (lo + hi) / 2
        q = p0 + t * uc + n * mid
        if b.poly().contains(Point(*q)): lo = mid
        else: hi = mid
    return p0 + t * uc + n * hi

def _fence(m, a, b, lod, kind, col):
    """Straight garden fence from a to b (2D). kind: bar | wall."""
    a = np.asarray(a, float); b = np.asarray(b, float)
    L = math.dist(a, b)
    if L < 1.2: return
    d = (b - a) / L; ang = math.degrees(math.atan2(d[1], d[0]))
    za, zb = ground(*a), ground(*b)
    if kind == "wall":
        m.box("plaster", ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2, min(za, zb) + .62), (L, .24, 1.5), rot=ang, color=col)
        return
    if lod == 1:                                          # far away: one rail line + posts
        m.box("metal_dark", ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2, min(za, zb) + 1.1), (L, .06, .06), rot=ang, color="#5d6165")
        return
    ns = max(1, round(L / 2.6))
    for i in range(ns + 1):
        p = a + (b - a) * i / ns; zg = ground(*p)
        m.box("metal_dark", (p[0], p[1], zg + .62), (.07, .07, 1.28), rot=ang, color="#5d6165", bottom=False)
    for h in (.42, .84, 1.22):
        m.tube("metal_dark", [(a[0], a[1], za + h), (b[0], b[1], zb + h)], .024, 4, color="#5d6165")

def _clip_box(a, b, box, step=.5):
    """Runs of the segment a-b that lie INSIDE box: [(t0, t1)] in 0..1."""
    runs = []; on = None; k = max(2, int(math.dist(a, b) / step))
    for i in range(k + 1):
        u = i / k; q = np.asarray(a) + (np.asarray(b) - np.asarray(a)) * u
        ok = box.contains(Point(*q))
        if ok and on is None: on = u
        if not ok and on is not None: runs.append((on, u)); on = None
    if on is not None: runs.append((on, 1.0))
    return runs

def _clip_outside(poly, a, b, step=.5):
    """Runs of the segment a-b that are NOT inside poly.buffer(-.3): [(t0, t1)] in 0..1."""
    L = math.dist(a, b); runs = []; on = None; k = max(2, int(L / step))
    for i in range(k + 1):
        u = i / k; q = np.asarray(a) + (np.asarray(b) - np.asarray(a)) * u
        ok = not poly.contains(Point(*q))
        if ok and on is None: on = u
        if not ok and on is not None: runs.append((on, u)); on = None
    if on is not None: runs.append((on, 1.0))
    return runs

def _ground_fenced(cell, poly, cache):
    """True when ground.barriers will build a garden fence along this house's yard
    (yard polygon >= 60 m2 whose boundary touches pavement.buffer(0.9)).  Those
    houses must not get a second fence from us, and our drive may not cross it:
    the mapped fences have no gate where no path is mapped."""
    if "fence_segs" not in cache:
        sf = surfaces(cell)
        yards, pav = sf.get("yard"), sf.get("pavement")
        segs = []
        if yards is not None and pav is not None:
            pb = pav.buffer(.9)
            for y in getattr(yards, "geoms", [yards]):
                if y.geom_type != "Polygon" or y.area < 60: continue
                bd = y.boundary
                for bl in (bd.geoms if bd.geom_type == "MultiLineString" else [bd]):
                    if bl.geom_type != "LineString": continue
                    cs = list(bl.coords)
                    for p, q in zip(cs[:-1], cs[1:]):
                        ls = LineString([p, q])
                        if ls.length >= 3 and ls.intersection(pb).length > 1.0: segs.append(ls)
        cache["fence_segs"] = segs
    return any(s.distance(poly) < 14 for s in cache["fence_segs"])

# ---------------------------------------------------------------- the yard of one house
def _yard(cell, m, b, R, pcache, lod, box):
    r = rng(b["id"], "yard")
    cx, cy = b["centre"]; poly = b.poly()
    rr, L = min(R, key=lambda rl: rl[1].distance(Point(cx, cy)))
    p0, t, n = _frame(L, cx, cy)
    d_road = rr["width"] / 2
    d_pav = _pav_out(cell, p0, n, d_road, pcache)
    # front wall distance along n through the centre
    line = LineString([tuple(p0), (cx, cy)]); hit = poly.boundary.intersection(line)
    pts = [hit] if hit.geom_type == "Point" else list(getattr(hit, "geoms", []))
    d_h = min([math.dist(p0, np.array(q.coords[0])) for q in pts], default=8.)
    if d_h < d_pav + 1.8: return                          # house sits on the pavement: no front yard
    d_f = d_pav + .35
    gf = _ground_fenced(cell, poly, pcache)      # ground.barriers fences this yard
    us = [(np.array(pt) - p0) @ t for pt in poly.exterior.coords]
    u0, u1 = min(us) - 1.0, max(us) + 1.0
    # driveway centre: the door if mapped, else the middle of the house
    uc = (np.array([cx, cy]) - p0) @ t
    for e in (b.get("entrances") or []):
        i = e["edge"]; ring = b["ring"]; aq = np.array(ring[i]); bq = np.array(ring[(i + 1) % len(ring)])
        dd = bq - aq; dd = dd / (np.hypot(*dd) or 1)
        q = aq + dd * e["at"]; uc = (q - p0) @ t; break
    uc = float(np.clip(uc, u0 + 2.2, u1 - 2.2))
    gate = 1.8
    # driveway: gravel from the wall over the yard to the pavement edge,
    # worn slab strip on top of the pavement where the drive crosses it.
    # When the ground module fences the yard the drive stops at that fence
    # (forecourt in front of the door) and no strip crosses the pavement.
    S = _wall_pt(b, p0, t, n, uc)
    E = p0 + n * (d_pav + (.15 if gf else .05))
    perp = np.array([-n[1], n[0]]); w = 3.0
    drive = Polygon([S - perp * w / 2, E - perp * w / 2, E + perp * w / 2, S + perp * w / 2]).intersection(box)
    m.drape("gravel", drive, .075, 4 if lod == 0 else 8)
    if not gf:
        c0, c1 = p0 + n * (d_road + .12), p0 + n * (d_pav + .05)
        cross = Polygon([c0 - perp * w / 2, c1 - perp * w / 2, c1 + perp * w / 2, c0 + perp * w / 2]).intersection(box)
        m.drape("paving_slab", cross, .14, 4 if lod == 0 else 8, "#d6d4ce")
    # fence in front of the yard, gate gap at the drive (not where ground already fenced)
    v = r.random()
    kind = None if gf else ("bar" if v < .5 else "wall" if v < .85 else None)
    if kind:
        col = r.choice(["#cfc8b8", "#b7b3a9", "#d8d2c2", "#a9a49a"]) if kind == "wall" else "#5d6165"
        for s0, s1 in ((u0, uc - gate), (uc + gate, u1)):
            if s1 - s0 < 1.2: continue
            a = p0 + t * s0 + n * d_f; bq = p0 + t * s1 + n * d_f
            for c0, c1 in _clip_outside(poly, a, bq):
                a2, b2 = a + (bq - a) * c0, a + (bq - a) * c1
                for k0, k1 in _clip_box(a2, b2, box):
                    _fence(m, a2 + (b2 - a2) * k0, a2 + (b2 - a2) * k1, lod, kind, col)
    return dict(p0=p0, t=t, n=n, uc=uc, d_road=d_road, d_h=d_h, d_f=d_f, r=r)

# ---------------------------------------------------------------- build
def build(cell, m, lod):
    R = _cell_roads(cell); pcache = {}
    box = shapely.box(*D.cells[cell]["bounds"]).buffer(1.5)
    for b in D.in_cell("buildings", cell):
        if b["kind"] not in ("house", "yes") or b["area"] > 250: continue
        _yard(cell, m, b, R, pcache, lod, box)

# ---------------------------------------------------------------- clutter on the ground (instanced props)
def place(cell):
    R = _cell_roads(cell); pcache = {}
    box = shapely.box(*D.cells[cell]["bounds"]).buffer(1.0)
    for b in D.in_cell("buildings", cell):
        if b["kind"] not in ("house", "yes") or b["area"] > 250: continue
        r = rng(b["id"], "clutter")
        cx, cy = b["centre"]; poly = b.poly()
        rr, L = min(R, key=lambda rl: rl[1].distance(Point(cx, cy)))
        p0, t, n = _frame(L, cx, cy)
        d_road = rr["width"] / 2
        d_pav = _pav_out(cell, p0, n, d_road, pcache)
        line = LineString([tuple(p0), (cx, cy)]); hit = poly.boundary.intersection(line)
        pts = [hit] if hit.geom_type == "Point" else list(getattr(hit, "geoms", []))
        d_h = min([math.dist(p0, np.array(q.coords[0])) for q in pts], default=8.)
        if d_h < d_pav + 2.5: continue
        gf = _ground_fenced(cell, poly, pcache)
        us = [(np.array(pt) - p0) @ t for pt in poly.exterior.coords]
        uc = float(np.clip((np.array([cx, cy]) - p0) @ t, min(us), max(us)))
        ang = math.degrees(math.atan2(n[1], n[0]))
        # a bin by the front wall, a shrub or two along it
        q = p0 + t * (uc + 2.3) + n * (d_h - .9)
        if not box.contains(Point(*q)): continue
        if not poly.contains(Point(*q)) and not RO.in_lane(*q):
            yield "furniture/bin_steel", q[0], q[1], ground(*q), ang + 90, 1
        for k in range(2 if r.random() < .6 else 1):
            u = uc + r.uniform(-4, 4); q = p0 + t * u + n * (d_pav + (2.0 if gf else 1.1))
            if poly.contains(Point(*q)) or RO.in_lane(*q) or not box.contains(Point(*q)): continue
            yield "trees/shrub", q[0], q[1], ground(*q), r.uniform(0, 360), r.uniform(.8, 1.3)
        # one car standing on the drive (not behind a fence with no gate)
        if not gf and r.random() < .4:
            q = p0 + t * uc + n * ((d_road + d_h) / 2)
            if not box.contains(Point(*q)) or RO.in_lane(*q): continue
            car = r.choice(["compact", "hatch", "logan", "saloon", "wagon"])
            yield "vehicles/" + car, q[0], q[1], ground(*q), ang, 1