"""c-6_-4 - the villa quarter on Klek street and the two tracks behind it (Gardova glava West).

Old garden suburb: 1-3 floor lime-wash and brick houses with tile roofs, deep back gardens with
fruit trees and vegetable plots, garage colonies on the service lanes, a kindergarten and a few
2000s infill blocks. The generic modules give lawn everywhere; this file adds what people actually
made there:
  - worn gravel / slab paths from the kerb to every front door, with a slab apron
  - gravel driveways from the street to the garage doors
  - low front fences (hedge / metal bars / picket) across the garden frontage, gate gap at the path
  - clipped hedges flanking the front paths
  - tilled vegetable plots, dry-grass patches, clothes lines in the back gardens
  - fruit trees, thujas and shrubs of the private gardens; a few cars parked in the yards (place)
Nothing in the traffic lanes, nothing inside the buildings: every flat surface is draped on the
terrain and every tall thing is kept clear of ALL building footprints.
"""
import math, functools
import numpy as np
import shapely
from shapely.geometry import LineString, Point, Polygon, box as SBox
from shapely.ops import nearest_points
from shapely.strtree import STRtree
from ks import D, ground, kit, rng, surfaces
from ks import roads as R

CELL = "c-6_-4"
PATH_DZ = .09          # above the yard surface (0.06), below the pavement (0.13)
YARD_DZ = .075
GRAVEL, SLAB, SOIL_TINT = "#b7ac97", "#b9b4a8", "#c4b294"
FENCE_COL = {"hedge": "#4a6b33", "bars": "#84898e", "picket": "#8fae94"}
CLOTH = ["#c8c2b4", "#8a97a0", "#a8524a", "#d9d2c0", "#5c6a72", "#7a8a6a", "#b08a5a"]
CAR_MIX = ["punto", "compact", "hatch", "hatch5", "logan", "suzuki", "saloon", "wagon", "tucson", "vaz", "minivan"]


# ---------------------------------------------------------------- cached cell facts
@functools.lru_cache(None)
def _facts():
    bx = D.cells[CELL]["bounds"]
    box = SBox(*bx)
    near = box.buffer(30)
    RL = []
    for r in R.drivable():
        if not r.get("tunnel") and not r.get("bridge"):
            L = LineString([p[:2] for p in r["pts"]])
            if L.intersects(near): RL.append((L, r["width"] / 2))
    tree = STRtree([L for L, _ in RL])
    lane = shapely.union_all([L.buffer(w - .1, cap_style=2) for L, w in RL]) if RL else Point(1e9, 1e9)
    hs = shapely.union_all([b.poly().buffer(-.3) for b in D.in_cell("buildings", CELL)] +
                           [b.poly().buffer(-.3) for b in D.buildings if b["cell"] != CELL and Polygon(b["ring"]).intersects(near)])
    shapely.prepare(lane); shapely.prepare(hs)
    sf = surfaces(CELL)
    recs = []
    for b in D.in_cell("buildings", CELL):
        P = Polygon(b["ring"])
        c = np.asarray(P.centroid.coords[0])
        i = int(np.ravel(tree.query_nearest(Point(c)))[0])
        L, hw = RL[i]
        pr = L.interpolate(L.project(Point(c)))
        rec = dict(b=b, P=P, c=c, road=L, hw=hw, rp=np.asarray([pr.x, pr.y]), dist=shapely.distance(L, P))
        recs.append(rec)
    return dict(box=box, lane=lane, hs=hs, pav=sf.get("pavement"), sf=sf, recs=recs)


def _front(b, road):
    """The edge that faces the street and the door point in front of it, with the outward normal."""
    es = [e for e in (b.get("edges") or []) if e.get("party", 0) < .5] or b.get("edges") or []
    if not es: return None
    Rr = b["ring"]
    def mid_normal(e):
        i = e["i"]; p, q = np.asarray(Rr[i], float), np.asarray(Rr[(i + 1) % len(Rr)], float)
        n = np.asarray(e.get("normal") or [q[1] - p[1], p[0] - q[0]], float); n = n / (np.linalg.norm(n) or 1)
        return (p + q) / 2, n
    if road is not None:
        e = min(es, key=lambda e: road.distance(Point(*mid_normal(e)[0])) - .35 * e["len"])
    else:
        e = max(es, key=lambda e: e["len"] * (2.2 if e.get("road_dist", 99) < 20 else 1.4 if "road_dist" in e else 1))
    m, n = mid_normal(e)
    return m + n * .55, n


def _ribbon(pts, w):
    """polygon strip of width w along a polyline: union of per-segment rectangles, so a
    sharp bend can never make the polygon self-intersect"""
    parts = []
    for a, b in zip(np.asarray(pts, float)[:-1], np.asarray(pts, float)[1:]):
        d = b - a; l = np.hypot(*d)
        if l < .05: continue
        u = d / l; n = np.array([-u[1], u[0]]) * w / 2
        parts.append(Polygon([tuple(a + n), tuple(b + n), tuple(b - n), tuple(a - n)]))
    return shapely.union_all(parts) if parts else Polygon()


def _blob(r, cx, cy, rad, n=9):
    a0 = r.random() * 6.28
    return [(cx + rad * (1 + .35 * (r.random() - .5)) * math.cos(a0 + 6.283 * k / n),
             cy + rad * (1 + .35 * (r.random() - .5)) * math.sin(a0 + 6.283 * k / n)) for k in range(n)]


def _clear(pts, box, lane, hs, gap, lanes=True, caps=2):
    """True if a buffer of half-width gap along pts stays inside the box, out of the traffic
    lanes and out of EVERY building footprint."""
    g = LineString(pts).buffer(gap, cap_style=caps, join_style=2)
    if not box.buffer(-1.5).contains(g): return False
    if g.intersects(hs): return False
    return not (lanes and g.intersects(lane))


# ---------------------------------------------------------------- fences and gates
def _fence(m, run, kind, h, lod, r, x0, y0, x1, y1):
    """One straight-ish fence run: hedge, metal bars or wooden picket."""
    if len(run) < 2: return
    P = np.asarray(run, float); z = np.array([ground(*p) + .05 for p in P])
    col = FENCE_COL[kind]
    if lod:                                                   # far: one flat strip, no posts
        for a, b in zip(P[:-1], P[1:]):
            m.quad("flat", (*a, ground(*a) + .05), (*b, ground(*b) + .05), (*b, ground(*b) + .05 + h), (*a, ground(*a) + .05 + h), col)
        return
    if kind == "hedge":
        kit.hedge(m, P, z, h, 0, r)
        return
    # metal bars or picket: rails along the run, posts / boards across it
    rails = (.45, h - .25) if kind == "bars" else (.3, h - .15)
    for hz in rails:
        m.tube("metal_dark", [(*(a), za + hz) for a, za in zip(P, z)], .014, 4, col)
    step = 1.4 if kind == "bars" else .3
    s = np.r_[0, np.cumsum(np.hypot(*np.diff(P, axis=0).T))]
    n = max(2, int(s[-1] / step) + 1); ss = np.linspace(0, s[-1], n)
    Q = np.column_stack([np.interp(ss, s, P[:, 0]), np.interp(ss, s, P[:, 1])])
    zz = np.interp(ss, s, z)
    t = np.gradient(Q, axis=0); t /= np.linalg.norm(t, axis=1, keepdims=True) + 1e-9
    ang = np.degrees(np.arctan2(t[:, 1], t[:, 0]))
    if kind == "bars":
        for q, qz, a in zip(Q, zz, ang):
            m.box("metal_dark", (q[0], q[1], qz + h / 2), (.05, .05, h), a, col)
    else:
        for q, qz, a in zip(Q[::2], zz[::2], ang[::2]):
            m.box("wood", (q[0], q[1], qz + h / 2 - .05), (.03, .12, h - .1), a, col)
        for q, qz, a in zip(Q[::max(1, n // 4)], zz[::max(1, n // 4)], ang[::max(1, n // 4)]):
            m.box("wood", (q[0], q[1], qz + h / 2), (.06, .06, h), a, "#6e5238")


def _gate(m, p, dirv, r):
    """concrete gate posts where the path crosses the front fence"""
    x, y = p
    hw = 1.05
    for s in (-1, 1):
        px, py = x + s * hw * dirv[0], y + s * hw * dirv[1]
        m.box("concrete", (px, py, ground(px, py) + .8), (.12, .12, 1.7), math.degrees(math.atan2(dirv[1], dirv[0])), "#b3aea5")


def _clothesline(m, v, t, r, box, lane, hs):
    """two posts, a wire and a few cloths"""
    if not _clear([v - t * 2.6, v + t * 2.6], box, lane, hs, .4): return
    zg = ground(*v)
    for sg in (-1, 1):
        p = v + t * sg * 2.4
        m.box("wood", (p[0], p[1], zg + 1.15), (.08, .08, 2.3), 0, "#7a6248")
    zt = zg + 2.22
    m.tube("metal_dark", [(*(v - t * 2.4), zt), (*(v + t * 2.4), zt)], .012, 3)
    for k2 in range(r.randint(2, 4)):
        u = r.uniform(-1.8, 1.8); hh = r.uniform(.9, 1.3); wd = r.uniform(.55, .85)
        col = CLOTH[r.randrange(len(CLOTH))]
        p0, p1 = v + t * u, v + t * (u + wd)
        m.quad("fabric", (*p0, zt - .03), (*p1, zt - .03), (*p1, zt - .03 - hh), (*p0, zt - .03 - hh), col)
        m.quad("fabric", (*p1, zt - .03), (*p0, zt - .03), (*p0, zt - .03 - hh), (*p1, zt - .03 - hh), col)


def _front_fence(m, f, perp, ring, r, lod, box, lane, hs, bid):
    """A low fence across a garden frontage with a gate gap at the path (s = 0)."""
    f = np.asarray(f, float); p = np.asarray(perp, float)
    lane7 = lane.buffer(.7)
    if lane7.contains(Point(f[0], f[1])): return
    s = (np.asarray(ring, float) - f) @ p
    lo, hi = s.min() - .3, s.max() + .3
    kind = r.choices(("hedge", "bars", "picket"), (45, 30, 25))[0]
    h = {"hedge": r.uniform(1.0, 1.25), "bars": r.uniform(1.5, 1.7), "picket": r.uniform(1.3, 1.5)}[kind]
    x0, y0, x1, y1 = box.bounds
    made = False
    def emit(run, sg):
        nonlocal made
        if len(run) < 2: return
        P = np.asarray(run, float)
        if sum(np.hypot(*(P[i + 1] - P[i])) for i in range(len(P) - 1)) < 2.0: return
        _fence(m, run, kind, h, lod, rng(bid, "fence", kind, sg), x0, y0, x1, y1)
        made = True
    step = .8 if not lod else 2.5
    for sg, (a, b) in enumerate(((-1.0, hi), (lo, -1.0))):   # gate gap +-1.0 m at the path
        if b - a < .5: continue
        run = []
        for t in np.linspace(a, b, max(2, int((b - a) / step)) + 1):
            x, y = f + t * p
            if (not (x0 + .3 < x < x1 - .3 and y0 + .3 < y < y1 - .3)
                    or hs.contains(Point(x, y)) or lane7.contains(Point(x, y))):
                emit(run, sg); run = []; continue
            run.append((x, y))
        emit(run, sg)
    if not lod and made: _gate(m, f, p, r)


# ---------------------------------------------------------------- build
def build(cell, m, lod):
    F = _facts(); box, lane, hs, pav = F["box"], F["lane"], F["hs"], F["pav"]
    for rec in F["recs"]:
        b, P, c = rec["b"], rec["P"], rec["c"]
        r = rng(b["id"], "yard")
        k = b.get("kind"); ut = k in ("garage", "shed", "warehouse") or (k == "yes" and b["area"] < 40)
        fr = _front(b, rec["road"])
        if fr is None: continue
        door, nrm = fr
        door = np.asarray(door, float); nrm = np.asarray(nrm, float)
        # ---- path from the kerb to the front door (only with room for it in front)
        if not ut and rec["hw"] + 1.6 < rec["dist"] < 30:
            rp = rec["rp"]
            dirn = door - rp; dirn /= np.linalg.norm(dirn) or 1
            curb = rp + dirn * (rec["hw"] + .3)
            lat = np.array([-dirn[1], dirn[0]])
            mid = (door + curb) / 2 + lat * r.uniform(-.9, .9)
            pts = [curb, mid, door]
            slab = r.random() < .35
            if _clear(pts, box, lane, hs, .7, lanes=False):
                mat, col = ("paving_slab", SLAB) if slab else ("gravel", GRAVEL)
                gg = _ribbon(pts, 1.25 if slab else 1.1).intersection(box)
                if not gg.is_empty: m.drape(mat, gg, PATH_DZ, 2.0 if not lod else 8.0, col)
                # slab apron at the door
                t = np.array([-nrm[1], nrm[0]])
                za, zb = door - t * .8 - nrm * .5, door + t * .8 - nrm * .5
                zc, zd = door + t * .8 + nrm * .6, door - t * .8 + nrm * .6
                m.quad("paving_slab", (*tuple(za), ground(*za) + PATH_DZ + .02), (*tuple(zb), ground(*zb) + PATH_DZ + .02),
                       (*tuple(zc), ground(*zc) + PATH_DZ + .02), (*tuple(zd), ground(*zd) + PATH_DZ + .02), SLAB)
                # clipped hedges flanking the path, set back behind the pavement on the plot
                if lod == 0 and r.random() < .55 and rec["dist"] > rec["hw"] + 4.3:
                    base = curb + dirn * r.uniform(2.7, 3.5)
                    sides = []
                    for sg in (-1, 1):
                        p0 = base + t * sg * 1.25; p1 = base + t * sg * r.uniform(2.8, 4.6)
                        pp = [p0 + dirn * r.uniform(-.25, .25), p1]
                        ok = _clear(pp, box, lane, hs, 1.0, caps=1)
                        if ok:
                            g = LineString(pp).buffer(.45, cap_style=1)
                            if pav is not None and g.intersects(pav): ok = False
                            if ok and LineString(pts).buffer(.75).intersects(g): ok = False
                        sides.append(pp if ok else None)
                    if all(sides):                                     # hedges as a pair, never a lonely stub
                        for sg, pp in zip((-1, 1), sides):
                            zz = [ground(*p) + .05 for p in pp]
                            kit.hedge(m, np.array(pp), zz, r.uniform(.8, 1.1), 0, rng(b["id"], "hedge", sg))
                # low front fence across the frontage, gate gap where the path comes out
                if math.dist(curb, door) > 4 and r.random() < .5:
                    _front_fence(m, curb, lat, b["ring"], r, lod, box, lane, hs, b["id"])
        # ---- driveway to garages and sheds
        elif ut and rec["dist"] < 26:
            rp = rec["rp"]
            dirn = c - rp; dirn /= np.linalg.norm(dirn) or 1
            curb = rp + dirn * (rec["hw"] + .3)
            inter = P.exterior.intersection(LineString([tuple(c), tuple(rp)]))
            pts_ = [tuple(g.coords[0]) for g in shapely.get_parts(inter)] if not inter.is_empty else []
            stop = min(pts_, key=lambda p: np.hypot(p[0] - rp[0], p[1] - rp[1])) if pts_ else c - dirn * 4
            stop = np.asarray(stop, float) - dirn * 1.4            # stop short of the wall
            pts = [curb, (curb + stop) / 2 + np.array([-dirn[1], dirn[0]]) * r.uniform(-.8, .8), stop]
            if _clear(pts, box, lane, hs, 1.55, lanes=False):
                gg = _ribbon(pts, 3.0).intersection(box)
                if not gg.is_empty: m.drape("gravel", gg, .08, 2.0 if not lod else 8.0, GRAVEL)
        # ---- garden colour: vegetable plot behind, dry grass patch anywhere
        away = -nrm
        if r.random() < .32 and b["area"] > 60:
            v = c + away * r.uniform(7, 13) + np.array([-nrm[1], nrm[0]]) * r.uniform(-5, 5)
            rad = r.uniform(2.4, 3.8)
            g = Polygon(_blob(r, v[0], v[1], rad)) & box.buffer(-2)
            if g.area > 6 and not g.intersects(hs) and not g.intersects(lane) and shapely.distance(g, rec["road"]) > rec["hw"] + 1:
                m.shape("soil", g, ground(*v) + YARD_DZ, "#6d5844" if r.random() < .5 else "#7a6248")
        if r.random() < .45:
            v = c + away * r.uniform(4, 12) + np.array([-nrm[1], nrm[0]]) * r.uniform(-6, 6)
            g = Polygon(_blob(r, v[0], v[1], r.uniform(1.6, 3.2), 8)) & box.buffer(-2)
            if g.area > 3 and not g.intersects(hs) and not g.intersects(lane):
                m.shape("grass_dry", g, ground(*v) + YARD_DZ, "#c9bd8a" if r.random() < .5 else "#bfae7e")
        # ---- clothes line in the back garden
        if lod == 0 and not ut and r.random() < .22 and b["area"] > 60:
            v = c + away * r.uniform(6, 11)
            t = np.array([-nrm[1], nrm[0]])
            _clothesline(m, v, t, r, box, lane, hs)


# ---------------------------------------------------------------- place
def place(cell):
    F = _facts(); box, lane, hs = F["box"], F["lane"], F["hs"]
    pav = F["pav"]
    def ok(x, y):
        """The exact point the checker will test (already rounded): inside the cell margin,
        and a safe metre away from lanes and from every building."""
        p = Point(x, y)
        return box.buffer(-3).contains(p) and lane.distance(p) > 1.0 and shapely.distance(hs, p) > 1.2
    cars = 0
    for rec in F["recs"]:
        b, c = rec["b"], rec["c"]
        r = rng(b["id"], "garden")
        ut = b.get("kind") in ("garage", "shed", "warehouse") or (b.get("kind") == "yes" and b["area"] < 40)
        if ut: continue
        fr = _front(b, rec["road"]); nrm = np.asarray(fr[1], float) if fr else np.array([0.0, 1.0])
        away = -nrm; t = np.array([-nrm[1], nrm[0]])
        n = r.choices([0, 1, 2], [.4, .45, .15])[0]
        for k in range(n):
            v = c + away * r.uniform(5, 14) + t * r.uniform(-7, 7)
            x, y = round(float(v[0]), 2), round(float(v[1]), 2)
            if not ok(x, y): continue
            h = r.uniform(3.2, 5.4)
            yield "trees/fruit", x, y, round(ground(x, y) + .06, 2), round(r.random() * 360), round(h / 5.5, 2)
        if r.random() < .22:
            v = c + away * r.uniform(6, 14) + t * r.uniform(-8, 8)
            x, y = round(float(v[0]), 2), round(float(v[1]), 2)
            if ok(x, y):
                yield "trees/thuja", x, y, round(ground(x, y) + .06, 2), round(r.random() * 360), round(r.uniform(.8, 1.2), 2)
        if r.random() < .15:
            v = c + away * r.uniform(4, 10) + t * r.uniform(-6, 6)
            x, y = round(float(v[0]), 2), round(float(v[1]), 2)
            if ok(x, y):
                yield "trees/shrub", x, y, round(ground(x, y) + .06, 2), round(r.random() * 360), round(r.uniform(.8, 1.3), 2)
        # ---- a car parked in the yard, by the side of the house facing the street
        if cars < 10 and r.random() < .3:
            rp = rec["rp"]
            dirn = c - rp; dirn /= np.linalg.norm(dirn) or 1
            perp = np.array([-dirn[1], dirn[0]])
            bp = b.poly().bounds
            span = max(bp[2] - bp[0], bp[3] - bp[1])
            for s in (1, -1):
                v = c + perp * (span / 2 + 1.8) * s - dirn * 1.5
                x, y = round(float(v[0]), 2), round(float(v[1]), 2)
                if not ok(x, y): continue
                if pav is not None and pav.contains(Point(x, y)): continue
                if lane.contains(Point(x, y)) or R.in_lane(x, y, .3): continue
                cars += 1
                yield "vehicles/" + CAR_MIX[r.randint(0, len(CAR_MIX) - 1)], x, y, round(ground(x, y) + .02, 2), \
                    round(math.degrees(math.atan2(dirn[1], dirn[0])) + r.uniform(-6, 6), 1), 1.0
                break