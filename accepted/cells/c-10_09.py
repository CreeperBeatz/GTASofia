"""Gorna banya east, cell c-10_09: a villa quarter of 1-3 floor houses on generous plots,
three narrow residential streets (640-та, 641-ва, 670-та) threading between them.

The generic ground leaves every plot an empty lawn. What lives here instead:
  build(): gravel driveways and worn paths from kerb to front door, low garden
    fences with a gate where the drive crosses, clothes lines in side yards,
    gravel aprons in front of the garage rows and sheds.
  place(): a few benches and young trees on the empty grass slopes between the
    streets, and cars parked at the ends of the driveways and at the garages.
Nothing goes into a traffic lane, into a building or outside the cell box.
"""
import math
import numpy as np
import shapely
from shapely.geometry import LineString, Point, Polygon
from ks import D, ground, rng, surfaces, cell_box
from ks import roads as R

FENCE_COL = ["#5a6b5d", "#6d7073", "#7a5a44", "#5e6970"]      # weathered tube-fence greens/greys/rust
CLOTH = ["#b3564a", "#4a6b8a", "#c9c2b0", "#7a8a6a", "#a8946f"]
TREE_MIX = ["lime", "chestnut", "maple", "fruit", "spruce", "lime_b"]
TREE_H = {"lime": 16.2, "lime_b": 14.4, "chestnut": 15.4, "maple": 12.7, "fruit": 5.5, "spruce": 18.2}
DRIVE_DZ, PATH_DZ, WORN_DZ = .09, .12, .08                    # gravel / paving / worn earth above terrain
BOX = {}                                                      # cell box cache


def _box(cell):
    if cell not in BOX: BOX[cell] = cell_box(cell)
    return BOX[cell]


def _drives():
    return [(LineString([p[:2] for p in r["pts"]]), r) for r in R.drivable() if len(r["pts"]) > 1]


def _nearest(x, y, lst, dmax):
    p = Point(x, y); best = None
    for ln, r in lst:
        d = ln.distance(p)
        if d < dmax and (best is None or d < best[0]): best = (d, ln, r)
    return best


def _road_dir(ln, x, y):
    s = ln.project(Point(x, y))
    a, b = ln.interpolate(max(0, s - 1)), ln.interpolate(min(ln.length, s + 1))
    d = np.asarray(b.coords[0]) - np.asarray(a.coords[0])
    return d / max(float(np.hypot(*d)), 1e-6)


def _obstacles(cell):
    """building polygons and tree points near this cell, for the keep-out checks."""
    b = _box(cell).buffer(30)
    polys = [Polygon(x.ring) for x in D.buildings if b.intersects(Point(x.centre))]
    trees = [Point(p["x"], p["y"]) for p in D.points.get("tree", []) if b.contains(Point(p["x"], p["y"]))]
    return polys, trees


def _strip_poly(a, c, width):
    """rectangle polygon from a to c, width across."""
    a, c = np.asarray(a, float), np.asarray(c, float)
    d = c - a; L = float(np.hypot(*d))
    if L < .3: return None
    u = d / L; v = np.array([-u[1], u[0]]) * width / 2
    return Polygon([a + v, c + v, c - v, a - v])


def _free(g, polys, trees, box, pad=.15):
    if not box.contains(g): return False
    for p in polys:
        if p.buffer(pad).intersects(g): return False
    for t in trees:
        if t.distance(g) < .4: return False
    return True


def _fence(m, run, col, d0):
    """posts + two rails along a run of free points (x, y)."""
    base = [(x, y, ground(x, y)) for x, y in run]
    ang = math.degrees(math.atan2(d0[1], d0[0]))
    for x, y, z in base:
        m.box("metal", (x, y, z + .58), (.05, .05, 1.16), ang, col)
    for h in (1.0, .55):
        if len(base) > 1: m.tube("rail", [(x, y, z + h) for x, y, z in base], .022, 4, col)


def _street_frame(b, drives, dmax=42):
    """the wall face that looks at the nearest street: (M, n, L, E, ln, rec) or None.
    main_edge() is not enough here: houses stand deep in their plots and turn their
    longest side to an empty yard, while the street is on another face."""
    ring = b.ring; best = None
    for i, e in enumerate(b.edges):
        p, q = np.asarray(ring[i]), np.asarray(ring[(i + 1) % len(ring)])
        L = float(np.hypot(*(q - p)))
        if L < 3: continue
        u = (q - p) / L; n = np.array([u[1], -u[0]])
        M = (p + q) / 2
        nd = _nearest(M[0], M[1], drives, dmax)
        if nd is None: continue
        dist, ln, rec = nd
        c = np.asarray(ln.interpolate(ln.project(Point(M))).coords[0])
        to = c - M; d = float(np.hypot(*to))
        if d < .5: continue
        dot = float(np.dot(n, to / d))
        if dot < .15: continue
        score = dot * L + (dmax - dist)
        if best is None or score > best[0]:
            best = (score, i, M, n, L, ln, rec)
    if best is None: return None
    _, i, M, n, L, ln, rec = best
    d0 = _road_dir(ln, *np.asarray(ln.interpolate(ln.project(Point(M))).coords[0]))
    c = np.asarray(ln.interpolate(ln.project(Point(M))).coords[0])
    perp = np.array([-d0[1], d0[0]])
    side = 1 if float(np.dot(M - c, perp)) >= 0 else -1
    w2 = (rec.get("width") or 6) / 2
    E = c + perp * side * (w2 + .25)
    return M, n, L, E, ln, rec, i


def build(cell, m, lod):
    if lod: return                                              # lod 1: nothing, the lawns read the same from far
    box = _box(cell)
    sf = surfaces(cell)
    pave = sf.get("pavement")
    polys, trees = _obstacles(cell)
    drives = _drives()

    for b in D.in_cell("buildings", cell):
        if b.kind in ("utility", "retail"): continue
        fr = _street_frame(b, drives)
        if fr is None: continue
        M, n, L, E, ln, rec, _ei = fr
        r = rng(b.id, "lot")
        d0 = _road_dir(ln, *np.asarray(ln.interpolate(ln.project(Point(M))).coords[0]))
        T = M + n * .25
        seg = T - E; dE = float(np.hypot(*seg))
        if dE < 1.2 or dE > 30: continue
        # start outside the pavement so the strip tucks under its edge, not on top of it
        s0 = 0.0
        if pave is not None:
            for t in np.arange(0, 1.01, .04):
                if not pave.buffer(.02).contains(Point(*(E + seg * t))): s0 = max(0, t - .06); break
        A = E + seg * s0
        kind = r.random()
        drive = None
        g = _strip_poly(A, T, 3.0 if kind < .45 else 1.2)
        if g is not None and _free(g, polys, trees, box):
            if kind < .45:                                       # gravel driveway
                m.drape("gravel", g, DRIVE_DZ, 2.0, "#b9b4a6")
                drive = (A, T)
            elif kind < .75:                                     # paved path to the door
                m.drape("paving", g, PATH_DZ, 2.0, "#c4bfae")
            else:                                                # worn earth path
                m.drape("gravel", g, WORN_DZ, 2.0, "#b5aa97")
        # ---- low garden fence parallel to the street, gate where the drive crosses
        if r.random() < .55 and L > 6 and dE > 3:
            sb = min(max(dE * .55, 3.0), 8.0, max(dE - 1.2, 0.0))
            if sb < 1.5: sb = None
        else:
            sb = None
        if sb is not None:
            F0 = M + (E - M) / dE * sb
            hl = min((L + 3) / 2, 8.0)
            cuts = [-hl, hl]
            if drive is not None:                                # gate gap at the driveway
                xc = float(np.dot((drive[0] + drive[1]) / 2 - F0, d0))
                cuts = [-hl, xc - 1.7, xc + 1.7, hl]
            segs = [(cuts[0], cuts[1]), (cuts[2], cuts[3])] if len(cuts) == 4 else [(cuts[0], cuts[1])]
            col = r.choice(FENCE_COL)
            bpolys = [pp.buffer(.25) for pp in polys]
            for a, bb in segs:
                if bb - a < 1.5: continue
                run = []                                         # valid stretches: not in a building, lane or outside
                for k in range(int((bb - a) / .5) + 1):
                    uu = a + k * .5
                    x, y = F0 + d0 * uu
                    ok = box.buffer(-1).contains(Point(x, y)) and not R.in_lane(x, y) and not any(pp.contains(Point(x, y)) for pp in bpolys)
                    if ok: run.append((x, y))
                    elif run:
                        if len(run) >= 3: _fence(m, run, col, d0)
                        run = []
                if len(run) >= 3: _fence(m, run, col, d0)
        # ---- clothes line in a side yard
        if r.random() < .3:
            ring = b.ring
            free = [i for i in range(len(ring)) if (b.edges[i].get("party") or 0) < .5
                    and math.dist(ring[i], ring[(i + 1) % len(ring)]) > 4]
            if free:
                i2 = r.choice(free)
                p2, q2 = np.asarray(ring[i2]), np.asarray(ring[(i2 + 1) % len(ring)])
                u2 = (q2 - p2) / max(float(np.hypot(*(q2 - p2))), 1e-6)
                n2 = np.array([u2[1], -u2[0]])
                a = (p2 + q2) / 2 + n2 * 2.2 - u2 * 1.6
                bb = a + u2 * 3.2
                ok = all(box.buffer(-1).contains(Point(x, y)) and not R.in_lane(x, y)
                         and not any(pp.contains(Point(x, y)) for pp in polys) for x, y in (a, bb))
                if ok:
                    za, zb = ground(*a), ground(*bb)
                    for (x, y, z) in ((a[0], a[1], za), (bb[0], bb[1], zb)):
                        m.tube("metal", [(x, y, z), (x, y, z + 1.9)], .03, 5, "#8b8d8f")
                    m.tube("metal_dark", [(a[0], a[1], za + 1.85), (bb[0], bb[1], zb + 1.85)], .012, 4, "#3a3d40")
                    for k in range(2):                           # a couple of hung cloths
                        t = .3 + .4 * k
                        x, y = a + (bb - a) * t; z = za + (zb - za) * t + 1.83
                        m.quad("fabric", (x, y - .3, z), (x, y - .3, z - .7), (x, y + .3, z - .7), (x, y + .3, z), r.choice(CLOTH))

    # ---- gravel aprons in front of garages and sheds
    for b in D.in_cell("buildings", cell):
        if b.kind != "utility": continue
        fr = _street_frame(b, drives, 25)
        if fr is None: continue
        M, n, L, E, ln, rec, _ei = fr
        ring = b.ring
        p, q = np.asarray(ring[_ei]), np.asarray(ring[(_ei + 1) % len(ring)])
        g = Polygon([p + n * .2, q + n * .2, q + n * 3.2, p + n * 3.2])
        if _free(g, polys, trees, box, pad=.05):
            m.drape("gravel", g, DRIVE_DZ, 2.0, "#b3ada0")


# ================================================================= props
def _lot_points(cell, seed, min_road=5.0, min_bld=5.0, min_tree=6.0, step=9.0):
    """free grass spots inside the cell: far from roads, buildings, pavement and existing trees."""
    box = _box(cell); sf = surfaces(cell)
    pave = sf.get("pavement"); road = sf.get("carriageway")
    polys, trees = _obstacles(cell)
    drives = _drives()
    out = []
    x0, y0, x1, y1 = box.bounds
    r = rng(seed)
    for x in np.arange(x0 + 6, x1 - 6, step):
        for y in np.arange(y0 + 6, y1 - 6, step):
            xx, yy = x + r.uniform(-2, 2), y + r.uniform(-2, 2)
            p = Point(xx, yy)
            if not box.buffer(-4).contains(p): continue
            if pave is not None and pave.buffer(.5).contains(p): continue
            if road is not None and road.buffer(1).contains(p): continue
            if any(ln.distance(p) < min_road for ln, _ in drives): continue
            if any(pp.buffer(min_bld).contains(p) for pp in polys): continue
            if any(t.distance(p) < min_tree for t in trees): continue
            out.append((xx, yy))
    return out


def place(cell):
    r = rng(cell, "cellprops")
    # benches on the slopes between the streets
    spots = _lot_points(cell, "bench", min_road=6.5, min_bld=4.0)
    r.shuffle(spots)
    taken = []
    for x, y in spots:
        if len(taken) >= 3: break
        if any(math.hypot(x - a, y - bb) < 25 for a, bb in taken): continue
        taken.append((x, y))
        yield "furniture/bench", x, y, ground(x, y) + .04, r.uniform(0, 360), 1.0
    # a few young trees so the big lawns are not bare
    spots = _lot_points(cell, "tree", min_road=4.5, min_bld=6.0, min_tree=7.0, step=14)
    r.shuffle(spots)
    taken = []
    for x, y in spots:
        if len(taken) >= 8: break
        if any(math.hypot(x - a, y - bb) < 9 for a, bb in taken): continue
        taken.append((x, y))
        n = r.choice(TREE_MIX); h = r.uniform(9, 15)
        yield "trees/" + n, x, y, ground(x, y), r.uniform(0, 360), h / TREE_H[n]
    # rows of street trees on the grass verge between the kerb and the front gardens
    box = _box(cell); polys, trees = _obstacles(cell); drives = _drives()
    pave = surfaces(cell).get("pavement")
    poles = [Point(p["x"], p["y"]) for p in D.points.get("light_pole", [])
             if box.contains(Point(p["x"], p["y"]))]
    r3 = rng(cell, "streettrees")
    planted = []
    for rec in R.drivable():
        if len(planted) >= 16: break
        ln = LineString([p[:2] for p in rec["pts"]])
        if ln.length < 25: continue
        w2 = (rec.get("width") or 6) / 2
        side = 1 if r3.random() < .5 else -1
        for t in np.arange(.05, 1.0, 13.0 / ln.length):
            if len(planted) >= 16: break
            c = np.asarray(ln.interpolate(t).coords[0])
            c2 = np.asarray(ln.interpolate(min(1, t + .01)).coords[0])
            c1 = np.asarray(ln.interpolate(max(0, t - .01)).coords[0])
            d0 = c2 - c1; d0 = d0 / max(float(np.hypot(*d0)), 1e-6)
            perp = np.array([-d0[1], d0[0]]) * side
            x, y = c + perp * (w2 + 1.3)
            p = Point(x, y)
            if not box.buffer(-2).contains(p) or R.in_lane(x, y): continue
            if pave is not None and pave.buffer(.3).contains(p): continue
            if any(pp.buffer(1.2).contains(p) for pp in polys): continue
            if any(dd.distance(p) < 2.2 for dd, _ in drives): continue    # drives and gates stay clear
            if any(t2.distance(p) < 7 for t2 in trees): continue
            if any(po.distance(p) < 1.5 for po in poles): continue
            if any(math.hypot(x - a, y - b2) < 11 for a, b2 in planted): continue
            planted.append((x, y))
            n = "lime" if r3.random() < .7 else r3.choice(["chestnut", "maple"])
            yield "trees/" + n, x, y, ground(x, y), r3.uniform(0, 360), r3.uniform(12.5, 16.0) / TREE_H[n]
    # cars at the driveways
    for b in D.in_cell("buildings", cell):
        if b.kind in ("utility", "retail"): continue
        fr = _street_frame(b, drives)
        if fr is None: continue
        M, n, L, E, ln, rec, _ei = fr
        if L < 5: continue
        r2 = rng(b.id, "car")
        if r2.random() > .4: continue
        off = min(2.4, .6 * float(np.hypot(*(E - M))))     # never step out into the carriageway
        d0 = _road_dir(ln, *np.asarray(ln.interpolate(ln.project(Point(M))).coords[0]))
        wstrip = 3.0 if rng(b.id, "lot").random() < .45 else 1.2
        lat = (wstrip / 2 + 1.3) * (1 if r2.random() < .5 else -1)   # park beside the drive, not across it
        x, y = M + n * off + d0 * lat
        pp = Point(x, y)
        if not box.buffer(-1).contains(pp) or R.in_lane(x, y): continue
        if any(poly.buffer(.4).contains(pp) for poly in polys): continue
        if any(t.distance(pp) < 2.5 for t in trees): continue
        ang = math.degrees(math.atan2(n[1], n[0])) + (180 if r2.random() < .5 else 0)
        yield "vehicles/" + r2.choice(["hatch", "saloon", "wagon", "compact", "logan", "suzuki"]), x, y, ground(x, y), ang, 1.0
    # two cars at the garage row
    for b in D.in_cell("buildings", cell):
        if b.id != "w399124685": continue
        fr = _street_frame(b, drives)
        if fr is None: continue
        M, n, L, E, ln, rec, _ei = fr
        ring = b.ring
        p, q = np.asarray(ring[_ei]), np.asarray(ring[(_ei + 1) % len(ring)])
        for t in (.3, .7):
            x, y = p + (q - p) * t + n * 2.2
            pp = Point(x, y)
            if not box.contains(pp) or R.in_lane(x, y) or any(poly.buffer(.4).contains(pp) for poly in polys): continue
            yield "vehicles/hatch", x, y, ground(x, y), math.degrees(math.atan2(n[1], n[0])), 1.0