"""Place details of c-11_00 (Gorna banya south-east, the Бял нарцис / Доброволец hillside).

A loose villa quarter: 1-3 floor houses with tile roofs, a few 4-floor co-ops, garage rows.
The generic modules leave the plots empty, so this file adds the things a resident leaves behind:
  - worn dirt / gravel paths from each front door to the pavement edge (never through a lane),
  - low hedges flanking some of those paths, the way the small front gardens are trimmed,
  - clothes lines with a bit of laundry in the back yards,
  - benches under the big roadside trees, bins by the garage rows and the two shops.
Everything is placed from map facts (door edge, road lines, tree points); heights from ground().
"""
import math
import numpy as np
from shapely.geometry import LineString, Point, Polygon
from ks import D, ground, rng, kit
from ks import roads as R

CELL = "c-11_00"
BOX = (-4000.0, -1600.0, -3800.0, -1400.0)          # x0, y0, x1, y1
PAD = 40.0                                          # look this far into neighbour cells
SOIL, GRAVEL = "soil", "gravel"
PATH_W = (1.15, 1.5)
HEDGE_H = (0.6, 0.9)


def _roads():
    """[(name, LineString, half_width, kind)] of drivable / foot ways near the cell."""
    from shapely.geometry import box
    W = box(BOX[0] - PAD, BOX[1] - PAD, BOX[2] + PAD, BOX[3] + PAD)
    out = []
    for r in D.roads:
        k = r.get("kind")
        if k not in ("residential", "service", "footway", "path"): continue
        g = LineString([p[:2] for p in r["pts"]])
        if not g.intersects(W): continue
        out.append(((r.get("tags") or {}).get("name") or k, g, (r.get("width") or 6.0) / 2, k))
    return out


def _buildings():
    """[(Polygon, id)] of every building whose centroid is near the cell (also next region edge)."""
    out = []
    for b in D.buildings:
        c = b.get("centre")
        if not c: continue
        if BOX[0] - PAD < c[0] < BOX[2] + PAD and BOX[1] - PAD < c[1] < BOX[3] + PAD:
            try: out.append((b.poly(), b["id"]))
            except Exception: pass
    return out


def _free(p, polys, skip=None, lane=.25, clear=0.0):
    """True where a point may stand: no building (except skip) within `clear` m, no traffic lane."""
    if R.in_lane(p[0], p[1], lane): return False
    q = Point(float(p[0]), float(p[1]))
    for poly, bid in polys:
        if bid == skip: continue
        if clear > 0:
            if poly.distance(q) < clear: return False
        elif poly.buffer(-.25).contains(q): return False
    return True


def _path(m, r, start, target, polys, skip, lod):
    """A worn footpath: start at the door, end at the pavement edge; cut at anything in the way."""
    s = np.asarray(start, float); t = np.asarray(target, float)
    d = t - s; L = float(np.hypot(*d))
    if L < 2.5: return
    u = d / L; n = np.array([-u[1], u[0]])
    k = max(2, int(L / 3.0))
    pts = [s]
    for i in range(1, k):
        f = i / k
        q = s + d * f + n * r.uniform(-.9, .9) * math.sin(math.pi * f)
        pts.append(q)
    pts.append(t)
    # resample every ~0.8 m and cut where it stops being walkable
    line = LineString(pts)
    keep = [tuple(pts[0])]
    for s_i in np.arange(.8, line.length, .8):
        q = line.interpolate(s_i)
        if not _free((q.x, q.y), polys, None): break
        keep.append((q.x, q.y))
    if len(keep) < 2: return
    end = line.interpolate(line.length)
    if _free((end.x, end.y), polys, None): keep.append((end.x, end.y))
    mat = GRAVEL if r.random() < .3 else SOIL
    w = r.uniform(*PATH_W)
    tint = r.choice([None, "#c2b49b", "#b0a289", "#a2937c"])
    m.ribbon(mat, keep, w, lambda x, y: ground(x, y) + .025, tint)


def _hedges(m, r, start, u, polys, lod):
    """Two trimmed hedge rows flanking the first metres of a path (front garden edges)."""
    s = np.asarray(start, float); n = np.array([-u[1], u[0]])
    for sg in (-1, 1):
        if r.random() < .5: continue
        L = r.uniform(2.0, 3.5); off = sg * r.uniform(.95, 1.25)
        p0 = s + u * r.uniform(.8, 1.6) + n * off
        p1 = p0 + u * L                            # along the path direction
        pts = [tuple(p0), tuple(p0 + (p1 - p0) * .5 + n * r.uniform(-.15, .15)), tuple(p1)]
        # every half metre of the row must stay clear of buildings and lanes
        line = LineString(pts)
        if not all(_free((q.x, q.y), polys, None, .1, 1.0) for q in
                   (line.interpolate(t) for t in np.arange(0, line.length + .01, .5))): continue
        zz = [float(ground(x, y)) for x, y in ((q.x, q.y) for q in (line.interpolate(t) for t in np.arange(0, line.length + .01, 1.0)))]
        PP = np.array([(q.x, q.y) for q in (line.interpolate(t) for t in np.arange(0, line.length + .01, 1.0))])
        kit.hedge(m, PP, np.array(zz), r.uniform(*HEDGE_H), lod, r, .3)


def _clothesline(m, r, c, away, polys, skip):
    """Poles + two lines with a little faded laundry, behind the house."""
    c = np.asarray(c, float); a = np.asarray(away, float)
    a = a / (np.hypot(*a) or 1)
    L = r.uniform(4.0, 6.0)
    n = np.array([-a[1], a[0]])
    p0 = c + a * r.uniform(3.5, 5.5) - n * L / 2
    p1 = c + a * r.uniform(3.5, 5.5) + n * L / 2
    ok = all(_free(p, polys, skip, .1) for p in (p0, (p0 + p1) / 2, p1))
    if not ok: return
    z0 = float(ground(*p0)); z1 = float(ground(*p1))
    for p, z in ((p0, z0), (p1, z1)):
        m.tube("metal_dark", [[p[0], p[1], z], [p[0], p[1], z + 2.15]], .03, 5)
    for h in (1.55, 1.95):
        pts = []
        for f in np.linspace(0, 1, 5):
            x = p0[0] + (p1[0] - p0[0]) * f; y = p0[1] + (p1[1] - p0[1]) * f
            z = z0 + (z1 - z0) * f + h - .12 * math.sin(math.pi * f)
            pts.append([x, y, z])
        m.tube("metal_dark", pts, .011, 4)
        if r.random() < .75:                                    # a couple of things hanging
            for f in [r.uniform(.2, .7) for _ in range(r.choice((2, 2, 3)))]:
                i = min(3, int(f * 4)); j = i + 1
                x = pts[i][0] + (pts[j][0] - pts[i][0]) * .5; y = pts[i][1] + (pts[j][1] - pts[i][1]) * .5
                z = pts[i][2] + (pts[j][2] - pts[i][2]) * .5
                wd = r.uniform(.5, .9); hh = r.uniform(.6, 1.0)
                col = r.choice(["#c8c2b4", "#aeb6ba", "#b9a48e", "#8f9aa5", "#c4b7a0", "#7d8a91"])
                m.quad("fabric", [x - wd / 2, y, z], [x + wd / 2, y, z], [x + wd / 2, y, z - hh], [x - wd / 2, y, z - hh], col)


def build(cell, m, lod):
    if cell != CELL: return
    r = rng(cell, "details")
    roads = _roads(); polys = _buildings()
    skip = {b["id"] for b in D.in_cell("buildings", cell)}
    npath = 0
    for b in D.in_cell("buildings", cell):
        ring = b.get("ring")
        if not ring or len(ring) < 3: continue
        lv = b.get("levels") or 1
        e = b.main_edge()
        if not e: continue
        i = e["i"]; p, q = ring[i], ring[(i + 1) % len(ring)]
        L = math.dist(p, q)
        if L < 3: continue
        u = (q[0] - p[0]) / L, (q[1] - p[1]) / L
        nrm = (u[1], -u[0])                                       # outward for a CCW ring
        # nearest road to the wall midpoint
        mid = np.array([(p[0] + q[0]) / 2, (p[1] + q[1]) / 2])
        best = None
        for nm, g, hw, kind in roads:
            d = g.distance(Point(mid))
            if best is None or d < best[0]: best = (d, nm, g, hw, kind)
        if best is None or best[0] > 34: continue
        d0, nm, g, hw, kind = best
        # door: point of this wall nearest the road centre, kept off the corners
        cp = g.interpolate(g.project(Point(mid)))
        # walk along the wall to the point closest to the road
        su = float(np.clip(np.dot(np.array(cp.coords[0]) - np.array(p), u), .15 * L, .85 * L))
        door = np.array(p) + np.array(u) * su
        # outward side: towards the road
        to_road = np.array(cp.coords[0]) - door
        if np.dot(to_road, nrm) < 0: nrm = (-nrm[0], -nrm[1])
        nrm = np.array(nrm, float)
        start = door + nrm * 1.0
        # target: road edge + 1.2 m (pavement), on the door side
        side = door - np.array(cp.coords[0])
        side = side / (np.hypot(*side) or 1)
        target = np.array(cp.coords[0]) + side * (hw + 1.1)
        if not (BOX[0] - 5 < target[0] < BOX[2] + 5 and BOX[1] - 5 < target[1] < BOX[3] + 5): continue
        poly = polys and next((pp for pp, bid in polys if bid == b["id"]), None)
        _path(m, r, start, target, polys, b["id"], lod)
        npath += 1
        if lod == 0 and npath % 2 == 0 and d0 < 26:
            _hedges(m, r, start, np.array(u), polys, lod)
        # clothes line behind the house, away from the road
        if lod == 0 and lv >= 1 and r.random() < .3:
            c = np.array(b["centre"][:2], float)
            _clothesline(m, r, c, c - np.array(cp.coords[0]), polys, None)
    return


def place(cell):
    """Benches under the big roadside trees, bins by the garage rows and the shops."""
    if cell != CELL: return
    r = rng(cell, "props")
    roads = _roads(); polys = _buildings()
    skip = {b["id"] for b in D.in_cell("buildings", cell)}

    # ---- benches: biggest trees within 25 m of a road get a bench facing it
    trees = [p for p in D.points.get("tree", []) if p.get("cell") == CELL and (p.get("crown") or 0) >= 8.5]
    trees.sort(key=lambda p: -(p.get("crown") or 0))
    seated = 0
    for p in trees:
        if seated >= 5: break
        x, y = p["x"], p["y"]
        best = None
        for nm, g, hw, kind in roads:
            d = g.distance(Point(x, y))
            if best is None or d < best[0]: best = (d, g)
        if best is None or best[0] > 25: continue
        g = best[1]
        cp = np.array(g.interpolate(g.project(Point(x, y))).coords[0])
        v = np.array([x, y]) - cp
        if np.hypot(*v) < 1: continue
        v /= np.hypot(*v)
        bq = np.array([x, y]) + v * 2.6                        # between tree and road
        bx, by = float(bq[0]), float(bq[1])
        if not _free((bx, by), polys, None, .3): continue
        rot = math.degrees(math.atan2(cp[1] - by, cp[0] - bx))   # faces the road
        yield "furniture/bench" if r.random() < .5 else "furniture/bench_iron", bx, by, float(ground(bx, by)) + .06, rot + r.uniform(-6, 6), .95 + .1 * r.random()
        seated += 1

    # ---- waste containers beside the garage rows and the shops
    for b in D.in_cell("buildings", cell):
        kind = (b.get("kind") or "") + "/" + str((b.get("use") or ""))
        use = str(((b.get("tags") or {}).get("building") or ""))
        if b["id"] not in ("w442498372", "w442677887", "w442491622", "w442491579", "w442491603", "w442491616"): continue
        c = np.array(b["centre"][:2], float)
        best = None
        for nm, g, hw, kk in roads:
            d = g.distance(Point(c))
            if best is None or d < best[0]: best = (d, g, hw, kk)
        if best is None: continue
        d0, g, hw, kk = best
        cp = np.array(g.interpolate(g.project(Point(c))).coords[0])
        v = c - cp; v = v / (np.hypot(*v) or 1)
        ang = math.degrees(math.atan2(g.coords[0][1] - g.coords[1][1], g.coords[0][0] - g.coords[1][0]))
        ring = b.get("ring") or []
        rad = max(math.dist(c, tuple(q)) for q in ring) if ring else 4
        for k in range(2 if b["id"] in ("w442498372", "w442677887") else 1):
            bx, by = c + v * (rad + 1.6) + np.array([math.cos(math.radians(ang)), math.sin(math.radians(ang))]) * (1.8 * k - .9)
            if R.in_lane(bx, by, .3):
                q = R.push_out(bx, by, .6)
                if q is None: continue
                bx, by = q
            if not _free((bx, by), polys, b["id"], .2): continue
            nm = "furniture/container" if r.random() < .7 else "furniture/container_green"
            yield nm, bx, by, float(ground(bx, by)) + .06, ang + r.uniform(-5, 5), 1.0