"""c01_-10 — villa quarter on the east slope of Boyana ( streets Ралевица, Брезите, Буките,
Севастократор Калоян ). 74 buildings, almost all 1-3 floor houses with deep gardens inside
fenced blocks. The generic modules leave the blocks as open lawn: this file adds what a person
who lives there knows —

  * a worn concrete-slab path from every front door to the garden fence, ending in a gate
    portal (two concrete posts with one leaf standing open into the garden) where the path
    crosses the fence line the barriers module builds along the pavement-side yard edges;
  * a small playground on the mapped point by the culverted stream at the Калоян junction:
    sand pad, swing, slide, seesaw, a bench and a bin;
  * clothes lines in the side gardens of the deeper plots.

Nothing here touches the roadways; heights always come from ground(x, y).
lod 1 and farther: nothing (the paths read as noise from above 700 m).
"""
import math
import numpy as np
import shapely
from shapely.geometry import Point, Polygon, LineString, MultiLineString
from shapely.ops import nearest_points
from ks import D, ground, rng, surfaces
from ks import roads as R

CELL = "c01_-10"
PATH_W = .55               # half width of a footpath
GATE_W = 2.5               # clear width between the gate posts
CONCRETE = "#a5a199"
CAPC = "#8f8b83"
SLABS = ("#b6b1a5", "#aca79b", "#bcb7ab", "#a29d92", "#b1aca0")     # sun-bleached slab tones
METAL = "#6d7073"
CLOTH = ("#b04a3c", "#4a6a8a", "#c8b45a", "#7a8a6a", "#dcd6c8")     # a sheet or two on the line
KINDS = ("house", "yes", "apartments", "semidetached_house")
PLAY = (-1583.08, -3580.31)          # mapped playground point, culverted stream, Калоян junction


def _polys(g):
    if g is None or getattr(g, "is_empty", True): return []
    return list(g.geoms) if g.geom_type in ("MultiPolygon", "GeometryCollection") else [g]


def _box():
    x0, y0, x1, y1 = D.cells[CELL]["bounds"]
    return shapely.box(x0 - 30, y0 - 30, x1 + 30, y1 + 30)


def _free(x, y, obs, lane_margin=.4):
    """True where a post / leaf may stand: out of the traffic lane and out of any building."""
    if R.in_lane(x, y, lane_margin): return False
    p = Point(x, y)
    return not any(o.buffer(-.3).contains(p) for o in obs)


def _inbox(x, y, margin=2.5):
    x0, y0, x1, y1 = D.cells[CELL]["bounds"]
    return x0 + margin < x < x1 - margin and y0 + margin < y < y1 - margin


def _fence_net(sf, hp):
    """The fence line barriers._gardens builds: yard boundaries on the pavement side.
    Same geometry rules, so the gate portals land exactly where a fence runs."""
    yards, pav = sf.get("yard"), sf.get("pavement")
    if yards is None or pav is None: return None
    pb = pav.buffer(.9)
    mapped = [LineString(l["pts"]) for l in D.in_cell("lines", CELL) if str(l["kind"]).startswith("barrier")]
    segs = []
    for y in _polys(yards):
        if y.geom_type != "Polygon" or y.area < 60: continue
        if not any(y.distance(h) < 14 for h in hp): continue
        bds = y.boundary
        for bl in (bds.geoms if bds.geom_type == "MultiLineString" else [bds]):
            if bl.geom_type != "LineString": continue
            cs = list(bl.coords)
            for p, q in zip(cs[:-1], cs[1:]):
                seg = LineString([p, q])
                if seg.intersection(pb).length <= 1.0: continue
                if any(seg.distance(mp) < 1.3 for mp in mapped): continue
                segs.append(seg)
    return MultiLineString(segs) if segs else None


def _path(m, b, pav, road, obs, fence, portals, r):
    """One worn footpath: door -> garden fence, gate portal where it crosses the fence line."""
    me = b.main_edge()
    if not me: return
    rd = me.get("road_dist")
    if rd is None or not (2.6 < rd < 27): return
    ring = b.ring; i = me["i"]; L = me["len"]
    if L < 2: return
    p = np.asarray(ring[i], float); q = np.asarray(ring[(i + 1) % len(ring)], float)
    n = np.asarray(me["normal"], float); n = n / (np.hypot(*n) or 1)
    t = (p + q) / 2
    ed = [e for e in (b.entrances or []) if e.get("edge") == i and e.get("at") is not None]
    if ed: t = p + (q - p) / L * min(max(ed[0]["at"], 1.0), L - 1.0)
    A = t + n * .35
    # march out from the wall
    pts = [A]; hit = False; s = .8
    tmax = min(rd + 9, 34)
    while s < tmax:
        u = A + n * s
        if pav is not None and pav.contains(Point(u[0], u[1])): hit = True; break
        if road is not None and road.contains(Point(u[0], u[1])): break
        if any(o.contains(Point(u[0], u[1])) for o in obs): return      # another house in the way
        pts.append(u); s += .8
    if len(pts) < 3: return
    ls = LineString(pts)
    cross = None
    if fence is not None:
        pa, pf = nearest_points(ls, fence)
        if ls.distance(fence) < .6:                 # the path meets the fence line: gate here
            c = pf
            s_c = ls.project(c)
            if s_c < ls.length - 1e-6:              # cut the slab run at the crossing
                acc = 0.0; k = 1
                while k < len(pts) - 1 and acc < s_c:
                    acc += math.dist(pts[k - 1], pts[k]); k += 1
                pts = pts[:k] + [(c.x, c.y)]
            else:                                   # end short of the fence: reach it
                pts = pts + [(c.x, c.y)]
            cross = c
    elif not hit:
        return                                    # path would run into the middle of nowhere
    # the slabs
    col = r.choice(SLABS)
    zz = .09
    for a, u in zip(pts[:-1], pts[1:]):
        w = PATH_W * r.uniform(.92, 1.08)
        c = np.array([-n[1], n[0]]) * w
        za, zu = ground(a[0], a[1]) + zz, ground(u[0], u[1]) + zz
        m.quad("paving_slab", (a[0] - c[0], a[1] - c[1], za), (u[0] - c[0], u[1] - c[1], zu),
               (u[0] + c[0], u[1] + c[1], zu), (a[0] + c[0], a[1] + c[1], za), col)
    if cross is None:
        # tuck the last slab just over the pavement edge
        u = pts[-1] + n * .6
        c = np.array([-n[1], n[0]]) * PATH_W
        m.quad("paving_slab", (pts[-1][0] - c[0], pts[-1][1] - c[1], ground(*pts[-1]) + zz),
               (u[0] - c[0], u[1] - c[1], ground(u[0], u[1]) + .15),
               (u[0] + c[0], u[1] + c[1], ground(u[0], u[1]) + .15),
               (pts[-1][0] + c[0], pts[-1][1] + c[1], ground(*pts[-1]) + zz), col)
        return
    # ---- gate portal on the fence line at the crossing
    c = cross
    cx, cy = c.x, c.y
    if not _inbox(cx, cy): return
    if any(math.dist((cx, cy), p0) < 2.2 for p0 in portals): return
    fdir = None; fd = 1e9
    for seg in fence.geoms:
        a = np.asarray(seg.coords[0]); bq = np.asarray(seg.coords[-1])
        d = bq - a; ln = math.hypot(*d) or 1
        tpar = min(max(np.dot(np.array([cx, cy]) - a, d) / (ln * ln), 0), 1)
        dd = math.dist((cx, cy), a + d * tpar)
        if dd < fd: fd = dd; fdir = d / ln
    if fdir is None: return
    fdir = np.asarray(fdir, float)
    portals.append((cx, cy))
    for sgn in (-1, 1):
        px, py = cx + fdir[0] * sgn * GATE_W / 2, cy + fdir[1] * sgn * GATE_W / 2
        if not _free(px, py, obs): continue
        zg = ground(px, py)
        m.box("concrete", (px, py, zg + .87), (.16, .16, 1.74), math.degrees(math.atan2(fdir[1], fdir[0])), CONCRETE)
        m.box("concrete", (px, py, zg + 1.78), (.2, .2, .06), 0, CAPC, bottom=False)   # cap
    # one leaf, hinged on a post, swung open into the garden (-n side)
    hinge = np.array([cx, cy]) - fdir * GATE_W / 2
    sgn = -1
    if not _free(hinge[0], hinge[1], obs):
        hinge = np.array([cx, cy]) + fdir * GATE_W / 2; sgn = 1
    if _free(hinge[0], hinge[1], obs):
        zh = ground(*hinge)
        leaf = -n * .55 + fdir * sgn * .84; leaf = leaf / (np.hypot(*leaf) or 1)
        w = GATE_W * .92
        tip = hinge + leaf * w
        zt = zh + 1.46
        m.tube("metal", [(hinge[0], hinge[1], zh + 1.42), (tip[0], tip[1], zt)], .022, 4, METAL)
        m.tube("metal", [(hinge[0], hinge[1], zh + .22), (tip[0], tip[1], zh + 1.30)], .02, 4, METAL)
        for k in (.28, .52, .76):
            bx, by = hinge[0] + leaf[0] * w * k, hinge[1] + leaf[1] * w * k
            m.tube("metal", [(bx, by, zh + .22 + 1.08 * k), (bx, by, zh + 1.30 + .06 * k)], .016, 4, METAL)


def _clothes(m, b, obs, r):
    """Two posts and a sagging line with a sheet or two, in the side garden."""
    me = b.main_edge()
    if not me or (me.get("road_dist") or 0) < 7: return
    ring = b.ring; i = me["i"]
    p = np.asarray(ring[i], float); q = np.asarray(ring[(i + 1) % len(ring)], float)
    n = np.asarray(me["normal"], float); n = n / (np.hypot(*n) or 1)
    d = np.array([-n[1], n[0]])
    c = np.asarray(b.poly().centroid.coords[0])
    sgn = 1 if r.random() < .5 else -1
    S = c + d * sgn * (math.dist(p, q) / 2 + 4.2) - n * r.uniform(1, 4)
    a = S - d * 1.6; u = S + d * 1.6
    x0, y0, x1, y1 = D.cells[CELL]["bounds"]
    for P in (a, u):
        if not (x0 + 3 < P[0] < x1 - 3 and y0 + 3 < P[1] < y1 - 3): return
    for P in (a, u):
        if not _free(P[0], P[1], obs): return
    za, zu = ground(*a), ground(*u)
    for P, z in ((a, za), (u, zu)):
        m.tube("metal", [(P[0], P[1], z - .05), (P[0], P[1], z + 2.25)], .03, 5, METAL)
    for sag, col in ((.16, None), (.2, r.choice(CLOTH) if r.random() < .7 else None)):
        m.tube("rail" if col is None else "fabric",
               [(a[0], a[1], za + 2.2), ((a[0] + u[0]) / 2, (a[1] + u[1]) / 2, (za + zu) / 2 + 2.2 - sag),
                (u[0], u[1], zu + 2.2)], .012 if col is None else .05, 4, col or "#c9c5ba")
    if r.random() < .6:                                 # a sheet hanging over the line
        k = r.uniform(.25, .65)
        sx, sy = a[0] + (u[0] - a[0]) * k, a[1] + (u[1] - a[1]) * k
        sz = za + (zu - za) * k + 2.2 - .18
        w = np.array([-d[1], d[0]]) * .55
        m.quad("fabric", (sx - w[0], sy - w[1], sz), (sx + w[0], sy + w[1], sz),
               (sx + w[0] + n[0] * .12, sy + w[1] + n[1] * .12, sz - .85),
               (sx - w[0] + n[0] * .12, sy - w[1] + n[1] * .12, sz - .85), r.choice(CLOTH))


def _playground(m):
    """Sand pad under the mapped playground point; sectors that would reach a lane are skipped."""
    px, py = PLAY
    z0 = ground(px, py) + .05
    for k in range(16):
        a0, a1 = 2 * math.pi * k / 16, 2 * math.pi * (k + 1) / 16
        rr = 4.4 * (1 + .10 * math.sin(3 * a0 + 1.2))
        ex, ey = px + rr * math.cos(a1), py + rr * math.sin(a1)
        if R.in_lane(ex, ey, .3): continue
        m.tri("sand", [(px, py, z0),
                       (px + rr * math.cos(a0), py + rr * math.sin(a0), ground(px + rr * math.cos(a0), py + rr * math.sin(a0)) + .05),
                       (ex, ey, ground(ex, ey) + .05)])


def build(cell, m, lod):
    if cell != CELL or lod >= 1: return
    sf = surfaces(cell)
    pav, road = sf.get("pavement"), sf.get("carriageway")
    bx = _box()
    obs = [Polygon(b.ring) for b in D.buildings]
    obs = [o for o in obs if o.intersects(bx)]
    hp = [Polygon(b.ring) for b in D.buildings if b.cell == CELL]
    fence = _fence_net(sf, hp)
    houses = [b for b in D.buildings if b.cell == CELL and b.kind in KINDS
              and (b.levels or 1) <= 3 and (b.area or 0) >= 38]
    portals = []
    for b in houses:
        r = rng(b.id, "cellpath")
        cen = Point(*b.poly().centroid.coords[0])
        try:
            _path(m, b, pav, road, [o for o in obs if not o.contains(cen)], fence, portals, r)
        except Exception:
            pass
    # clothes lines in the deeper side gardens
    n = 0
    for b in houses:
        if n >= 9: break
        r = rng(b.id, "line")
        if r.random() > .3: continue
        try:
            _clothes(m, b, obs, r); n += 1
        except Exception:
            pass
    _playground(m)


def place(cell):
    """Playground by the culverted stream at the Калоян junction."""
    if cell != CELL: return
    px, py = PLAY
    yield "furniture/swing", px - 1.6, py - .4, float(ground(px - 1.6, py - .4)) + .06, 205, 1.0
    yield "furniture/slide", px + 2.1, py + .8, float(ground(px + 2.1, py + .8)) + .06, 150, 1.0
    yield "furniture/seesaw", px - .3, py + 2.6, float(ground(px - .3, py + 2.6)) + .06, 115, .9
    yield "furniture/bench", px + .4, py - 3.4, float(ground(px + .4, py - 3.4)) + .06, 10, .95
    yield "furniture/bin_steel", px + 3.4, py - 2.6, float(ground(px + 3.4, py - 2.6)) + .06, 0, 1.0