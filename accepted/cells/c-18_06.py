"""Courtyard and street details of the Gorna banya West villa quarter, cell c-18_06.

What the shared modules leave empty here is filled in: concrete and gravel drives from
the street to each house and garage (sloping down to the kerb), garden fences with a gate
gap where the drive passes (wire, picket, low brick), clothes lines between house and
shed, a worn soil trail from the mapped path into the wood, and the handful of benches
and bins a villa street needs. Everything is placed from the map data; lod 1 draws nothing.
"""
import math
import numpy as np
import shapely
from shapely.geometry import Point, LineString
from ks import D, ground, rng, surfaces, cell_box
from ks import roads as R

CELL = "c-18_06"

# ---- muted colours of this quarter
CONC = ["#a8a49a", "#9e9a90", "#b0aca2", "#96928a"]            # poured drives
GRAVEL = ["#c9c2b4", "#d0c9bb", "#bfb8aa"]                     # gravel drives
POST = "#6a6f72"                                               # galvanised fence posts
WIRE = "#787d80"
PICKET = ["#b7a888", "#a8946f", "#c2b292", "#9c8a68"]          # sun-bleached boards
BRICKW = ["#b09880", "#a89078", "#bca48c"]                     # low garden walls
CLOTH = ["#c8c2b4", "#a8b0b8", "#b8a898", "#8a94a0", "#c0b0a0", "#a0a890"]
SOIL = "#c7bda9"                                               # worn trail, light tint of soil

_DZ = {"pavement": .13, "path_paved": .13, "cycleway": .13, "steps": .13, "path_unpaved": .02,
       "grass": .06, "wood": .06, "yard": .06, "playground": .06, "bare": .02, "industrial": .0}
_ROADY = ("residential", "service", "tertiary", "tertiary_link", "unclassified")


def _cls(sf, x, y):
    pt = Point(x, y)
    for k in ("building", "cut", "carriageway", "tram_bed", "water"):
        g = sf.get(k)
        if g is not None and shapely.covers(g, pt): return k
    for k, g in sf.items():
        if g is not None and shapely.covers(g, pt): return k
    return None


def _z(sf, x, y):
    return float(ground(x, y)) + _DZ.get(_cls(sf, x, y), 0.0)


def _roads_near(cell):
    bx = cell_box(cell).buffer(45)
    out = []
    for r in R.drivable():
        if r["kind"] not in _ROADY or r.get("bridge"): continue
        ln = LineString([p[:2] for p in r["pts"]])
        if ln.intersects(bx): out.append((ln, r["width"]))
    return out


def _houses(cell):
    return [b for b in D.in_cell("buildings", cell) if b["kind"] in ("house", "detached", "yes", "apartments") and b["area"] >= 40]


def _utils(cell):
    return [b for b in D.in_cell("buildings", cell) if b["kind"] in ("shed", "garages", "garage", "carport") or (b.get("cad") or {}).get("use") in (180, 470)]


def _outward(b, a, n):
    """flip an edge normal if it points into the building"""
    p = b.poly()
    return n if not p.contains(Point(a[0] + n[0] * .4, a[1] + n[1] * .4)) else (-n[0], -n[1])


def _dist(g, x, y):
    return shapely.distance(g, Point(x, y))


def _push_out(p, away_from, blds):
    """step a point away from a centroid until it stands clear of every building footprint"""
    if blds is None or not shapely.contains(blds, Point(p)): return p
    v = np.array([p[0] - away_from.x, p[1] - away_from.y]); v /= np.hypot(*v) or 1
    q = p
    for _ in range(14):
        q = (q[0] + v[0] * .5, q[1] + v[1] * .5)
        if not shapely.contains(blds, Point(q)): return q
    return q


def _free_runs(a, bq, dlines, blds=None):
    """fractions of the fence line a..bq that are not crossed by a drive or a neighbour building"""
    L = math.dist(a, bq)
    cuts = []
    for _, s, hw in dlines:
        inter = s.intersection(LineString([a, bq]))
        if inter.is_empty: continue
        for p in shapely.get_coordinates(inter):
            t = math.dist(a, p) / L
            cuts.append((t - hw * 1.2 / L, t + hw * 1.2 / L))
    if blds is not None:
        inter = blds.intersection(LineString([a, bq]))
        if not inter.is_empty:
            for p in shapely.get_coordinates(inter):
                t = math.dist(a, p) / L
                cuts.append((t - .45 / L, t + .45 / L))
    free = [(0.0, 1.0)]
    for c0, c1 in sorted(cuts):
        nf = []
        for f0, f1 in free:
            if c1 <= f0 or c0 >= f1: nf.append((f0, f1)); continue
            if c0 > f0: nf.append((f0, c0))
            if c1 < f1: nf.append((c1, f1))
        free = nf
    return [(f0, f1) for f0, f1 in free if f1 - f0 > .1]


# ---------------------------------------------------------------- drives
def _drives(cell, m, sf, houses, roads, box):
    """concrete / gravel drive from the street to the front door or garage, sloping to the kerb"""
    paved = [sf[k] for k in ("path_paved", "path_unpaved") if k in sf]
    paved = shapely.union_all(paved) if paved else None
    nb = [b.poly() for b in D.buildings if b["cell"] != CELL and b.poly().intersects(box.buffer(10))]
    nb = shapely.union_all(nb) if nb else None
    lines = []
    for b in houses:
        e = b.main_edge(); rd = e.get("road_dist") or 99
        if not 3 < rd < 32: continue
        Rr = b.ring; A, B = Rr[e["i"]], Rr[(e["i"] + 1) % len(Rr)]
        P0 = ((A[0] + B[0]) / 2, (A[1] + B[1]) / 2)
        ln, w = min(roads, key=lambda t: t[0].distance(Point(P0)))
        if ln.distance(Point(P0)) > 34: continue
        c = ln.interpolate(ln.project(Point(P0)))
        u = np.array([P0[0] - c.x, P0[1] - c.y]); L = np.hypot(*u)
        if L < .5: continue
        u /= L
        end = np.array([c.x, c.y]) + u * (w / 2 - .3)          # ends at the kerb, inside the lane edge
        start = np.array(P0) + u * .35
        seg = LineString([tuple(start), tuple(end)])
        if nb and seg.intersects(nb): continue
        if paved and paved.distance(Point(P0)) < 2.2: continue          # a mapped path already serves it
        r = rng(b["id"], "drive")
        hw = r.uniform(1.2, 1.65)
        clip = seg.intersection(box.buffer(max(.05, 1.85 - hw)))
        if clip.is_empty or clip.length < 3: continue
        pts = list(clip.coords) if clip.geom_type == "LineString" else [clip.geoms[0].coords[0], clip.geoms[-1].coords[-1]]
        Lc = math.dist(pts[0], pts[-1])
        def zq(x, y, pts=pts, Lc=Lc):
            x = np.asarray(x, float); y = np.asarray(y, float)
            t = np.clip(np.hypot(x - pts[0][0], y - pts[0][1]) / Lc, 0, 1)
            return np.asarray(ground(x, y)) + np.where(t < .62, .16, .16 - .14 * (t - .62) / .38)
        mat, tint = ("concrete", r.choice(CONC)) if r.random() < .62 else ("gravel", r.choice(GRAVEL))
        m.ribbon(mat, pts, hw * 2, zq, color=tint)
        lines.append((b["id"], LineString([pts[0], pts[-1]]), hw))
    return lines


# ---------------------------------------------------------------- garden fences
def _fences(cell, m, houses, box, dlines, blds):
    r = rng(CELL, "fence")
    cand = [b for b in houses if 6 < (b.main_edge().get("road_dist") or 99) < 24 and b["area"] >= 70]
    r.shuffle(cand)
    made = 0
    for b in cand:
        if made >= 4: break
        e = b.main_edge(); Rr = b.ring
        A, B = Rr[e["i"]], Rr[(e["i"] + 1) % len(Rr)]
        n = _outward(b, A, e["normal"])
        off = r.uniform(1.8, 2.4)
        a = (A[0] + n[0] * off, A[1] + n[1] * off); bq = (B[0] + n[0] * off, B[1] + n[1] * off)
        L = math.dist(a, bq)
        if L < 4: continue
        a = (a[0] + (bq[0] - a[0]) * .06 / L, a[1] + (bq[1] - a[1]) * .06 / L)
        bq = (bq[0] - (bq[0] - a[0]) * .06 / L, bq[1] - (bq[1] - a[1]) * .06 / L)
        if not all(box.buffer(1.5).covers(Point(p)) for p in (a, bq)): continue
        runs = _free_runs(a, bq, dlines, blds)
        if not runs: continue
        style = r.choice(["wire", "wire", "picket", "brick"])
        w = np.array([bq[0] - a[0], bq[1] - a[1]]); w /= np.hypot(*w)
        if style == "brick":
            col = r.choice(BRICKW)
            for f0, f1 in runs:
                p0 = (a[0] + w[0] * L * f0, a[1] + w[1] * L * f0); p1 = (a[0] + w[0] * L * f1, a[1] + w[1] * L * f1)
                m.sweep("plaster", [(-.13, -.15), (-.13, .52), (.13, .52), (.13, -.15)], [p0, p1],
                        z=lambda x, y: ground(x, y), closed=True, color=col)
        elif style == "picket":
            boards = r.sample(PICKET, 2)
            for f0, f1 in runs:
                p0 = (a[0] + w[0] * L * f0, a[1] + w[1] * L * f0); p1 = (a[0] + w[0] * L * f1, a[1] + w[1] * L * f1)
                for h in (.45, .95):
                    m.tube("wood", [(p0[0], p0[1], ground(*p0) + h), (p1[0], p1[1], ground(*p1) + h)], .03, 4, color=boards[0])
                for k in np.arange(0, L * (f1 - f0) - .12, .21):
                    x, y = p0[0] + w[0] * k, p0[1] + w[1] * k
                    x2, y2 = x + w[0] * .13, y + w[1] * .13
                    z1 = float(ground(x, y)) - .12; z2 = float(ground(x2, y2)) - .12
                    q = ((x, y, z1), (x2, y2, z2), (x2, y2, z2 + 1.24), (x, y, z1 + 1.24))
                    col = boards[r.randrange(2)]
                    m.quad("wood", *q, color=col)
                    m.quad("wood", q[0], q[3], q[2], q[1], color=col)
        else:
            for f0, f1 in runs:
                Lr = L * (f1 - f0)
                npost = max(2, int(Lr / 1.9) + 1)
                pts = [(a[0] + w[0] * L * (f0 + (f1 - f0) * i / (npost - 1)), a[1] + w[1] * L * (f0 + (f1 - f0) * i / (npost - 1))) for i in range(npost)]
                gz = [float(ground(x, y)) for x, y in pts]
                for (x, y), z in zip(pts, gz):
                    m.tube("metal_dark", [(x, y, z - .05), (x, y, z + 1.15)], .028, 5, color=POST)
                for h in (.3, .6, .9, 1.1):
                    m.tube("metal_dark", [(x, y, z + h) for (x, y), z in zip(pts, gz)], .014, 4, color=WIRE)
        made += 1


# ---------------------------------------------------------------- clothes lines
def _clothes(cell, m, houses, utils, box, sf, blds):
    r = rng(CELL, "line")
    made = 0
    for b in houses:
        if made >= 3: break
        bc = b.poly().centroid
        near = sorted((u for u in utils if 6 < u.poly().centroid.distance(bc) < 30),
                      key=lambda t: t.poly().centroid.distance(bc))
        for u in near[:3]:
            uc = u.poly().centroid

            def face(poly, target):
                best, bp = 1e9, None
                for x, y in poly.exterior.coords:
                    d = math.dist((x, y), (target.x, target.y))
                    if d < best: best, bp = d, (x, y)
                n = np.array([bp[0] - target.x, bp[1] - target.y]); n /= np.hypot(*n) or 1
                return (bp[0] + n[0] * 1.1, bp[1] + n[1] * 1.1)
            p1 = face(b.poly(), uc); p2 = face(u.poly(), bc)
            p1 = _push_out(p1, bc, blds); p2 = _push_out(p2, uc, blds)   # no post may stand in a wing of the plan
            mid = ((p1[0] + p2[0]) / 2, (p1[1] + p2[1]) / 2)
            if not box.buffer(1.0).covers(Point(mid)): continue
            bad = False
            for k in np.arange(.05, .96, .05):                   # the span may clip the corner of the two end buildings only
                x, y = p1[0] + (p2[0] - p1[0]) * k, p1[1] + (p2[1] - p1[1]) * k
                if _cls(sf, x, y) in ("building", "carriageway", "cut", "water") \
                   and math.dist((x, y), p1) > 2.2 and math.dist((x, y), p2) > 2.2: bad = True; break
            if bad: continue
            z1, z2 = float(ground(*p1)), float(ground(*p2))
            m.tube("metal_dark", [(p1[0], p1[1], z1), (p1[0], p1[1], z1 + 2.25)], .035, 5, color=POST)
            m.tube("metal_dark", [(p2[0], p2[1], z2), (p2[0], p2[1], z2 + 2.25)], .035, 5, color=POST)
            m.tube("metal_dark", [(p1[0], p1[1], z1 + 2.15), (p2[0], p2[1], z2 + 2.15)], .007, 4, color=WIRE)
            w = np.array([p2[0] - p1[0], p2[1] - p1[1]]); L = np.hypot(*w)
            if L < 3: continue
            w /= L
            for k in r.sample([.25, .4, .55, .7, .85], r.randrange(2, 5)):
                x, y = p1[0] + w[0] * L * k, p1[1] + w[1] * L * k
                if _cls(sf, x, y) in ("building", "carriageway"): continue   # no laundry over a roof or the road
                z = z1 + (z2 - z1) * k + 2.15
                h = r.uniform(.75, 1.0); wd = r.uniform(.3, .42)
                col = r.choice(CLOTH)
                m.quad("fabric", (x - w[0] * wd, y - w[1] * wd, z), (x + w[0] * wd, y + w[1] * wd, z),
                       (x + w[0] * wd, y + w[1] * wd, z - h), (x - w[0] * wd, y - w[1] * wd, z - h), color=col)
                m.quad("fabric", (x + w[0] * wd, y + w[1] * wd, z), (x - w[0] * wd, y - w[1] * wd, z),
                       (x - w[0] * wd, y - w[1] * wd, z - h), (x + w[0] * wd, y + w[1] * wd, z - h), color=col)
            made += 1
            break


# ---------------------------------------------------------------- worn trail into the wood
def _trail(cell, m, sf, box):
    wood = sf.get("wood")
    if wood is None: return
    wg = shapely.union_all(list(wood.geoms) if wood.geom_type == "MultiPolygon" else [wood])
    wg = wg.intersection(box.buffer(1.0))
    if wg.is_empty: return
    for k in ("path_paved", "path_unpaved"):
        g = sf.get(k)
        if g is None: continue
        parts = list(g.geoms) if g.geom_type == "MultiPolygon" else [g]
        for p in parts:
            if p.area < 3: continue
            best, bp = 1e9, None
            for x, y in p.exterior.coords:
                d = _dist(wg, x, y)
                if d < best: best, bp = d, (x, y)
            if bp is None or best > 6: continue
            r = rng(CELL, "trail", round(bp[0]), round(bp[1]))
            ang = math.atan2(wg.centroid.y - bp[1], wg.centroid.x - bp[0]) + r.uniform(-.35, .35)
            dirv = np.array([math.cos(ang), math.sin(ang)])
            seg = LineString([bp, (bp[0] + dirv[0] * 34, bp[1] + dirv[1] * 34)]).intersection(box.buffer(-1.5))
            if seg.is_empty: continue
            pts = list(seg.coords) if seg.geom_type == "LineString" else [seg.geoms[0].coords[0], seg.geoms[-1].coords[-1]]
            if math.dist(pts[0], pts[-1]) < 6: continue
            m.ribbon("soil", pts, r.uniform(.8, 1.2), lambda x, y: ground(x, y) + .09, color=SOIL)
            return


# ---------------------------------------------------------------- entry
def build(cell, m, lod):
    if lod >= 1 or cell != CELL: return
    box = cell_box(cell)
    sf = surfaces(cell)
    houses = _houses(cell)
    roads = _roads_near(cell)
    dlines = _drives(cell, m, sf, houses, roads, box)
    blds = [b.poly() for b in D.buildings if b.poly().intersects(box.buffer(25))]
    blds = shapely.union_all(blds) if blds else None
    _fences(cell, m, houses, box, dlines, blds)
    _clothes(cell, m, houses, _utils(cell), box, sf, blds)
    _trail(cell, m, sf, box)


def place(cell):
    """benches and bins where people actually stand: at the bus stop, by the garages, at the wood edge"""
    if cell != CELL: return
    sf = surfaces(cell); box = cell_box(cell)
    roads = _roads_near(cell)
    out = []

    def ok(x, y, kinds):
        if not box.buffer(1.0).covers(Point(x, y)): return False
        return _cls(sf, x, y) in kinds and not R.in_lane(x, y, .25)

    def z(x, y): return _z(sf, x, y)

    # bus stop: a bench and a bin a few metres along the pavement
    for p in [q for q in D.points.get("bus_stop", []) if q.get("cell") == CELL]:
        ln, w = min(roads, key=lambda t: t[0].distance(Point(p["x"], p["y"])))
        s = ln.project(Point(p["x"], p["y"]))
        for side in (7.0, -7.0, 12.0, -12.0):
            q = ln.interpolate(min(max(s + side, 0), ln.length))
            q2 = ln.interpolate(min(max(s + side - 1, 0), ln.length)); q3 = ln.interpolate(min(max(s + side + 1, 0), ln.length))
            nv = np.array([-(q3.y - q2.y), q3.x - q2.x]); nv /= np.hypot(*nv) or 1
            for sgn in (1, -1):
                x, y = q.x + nv[0] * sgn * (w / 2 + 1.5), q.y + nv[1] * sgn * (w / 2 + 1.5)
                if not ok(x, y, ("pavement", "path_paved")): continue
                rot = math.degrees(math.atan2(q.y - y, q.x - x))
                out.append(("furniture/bench", x, y, z(x, y), rot, 1.0))
                xb, yb = q2.x + nv[0] * sgn * (w / 2 + 1.5), q2.y + nv[1] * sgn * (w / 2 + 1.5)
                if ok(xb, yb, ("pavement", "path_paved")):
                    out.append(("furniture/bin_steel", xb, yb, z(xb, yb), 0, 1.0))
                break
            else:
                continue
            break

    # garages and shed clusters: a bin at the yard entrance
    utils = _utils(cell)
    for b in utils:
        if b["kind"] not in ("garages", "shed"): continue
        if b["kind"] == "shed" and not any(o is not b and o.poly().centroid.distance(b.poly().centroid) < 16 for o in utils): continue
        c = b.poly().centroid
        ln, w = min(roads, key=lambda t: t[0].distance(c))
        q = ln.interpolate(ln.project(c)); u = np.array([c.x - q.x, c.y - q.y]); u /= np.hypot(*u) or 1
        for dist in (4.0, 6.0, 8.0, 2.5):
            d = max(1.5, ln.distance(c) - dist)
            x, y = c.x + u[0] * d, c.y + u[1] * d
            if ok(x, y, ("yard", "grass", "pavement", "path_unpaved", "bare", "grassy")):
                out.append(("furniture/bin_steel", x, y, z(x, y), 0, 1.0))
                break

    # wood edge: a bench and a bin where the trail starts
    wood = sf.get("wood")
    if wood is not None:
        wg = shapely.union_all(list(wood.geoms) if wood.geom_type == "MultiPolygon" else [wood])
        wg = wg.intersection(box.buffer(1.0))
        if not wg.is_empty:
            g = shapely.union_all([sf[k] for k in ("path_paved", "path_unpaved") if k in sf]) if any(k in sf for k in ("path_paved", "path_unpaved")) else None
            src = g if g is not None else wg
            srcs = list(src.geoms) if src.geom_type == "MultiPolygon" else [src]
            bp, bd = None, 1e9
            for s in srcs:
                for x, y in s.exterior.coords:
                    d = _dist(wg, x, y)
                    if d < bd: bd, bp = d, (x, y)
            if bp and bd < 8:
                u = np.array([wg.centroid.x - bp[0], wg.centroid.y - bp[1]]); u /= np.hypot(*u) or 1
                x, y = bp[0] - u[0] * 2.6, bp[1] - u[1] * 2.6
                if ok(x, y, ("grass", "wood", "yard", "path_unpaved")):
                    rot = math.degrees(math.atan2(bp[1] - y, bp[0] - x))
                    out.append(("furniture/bench", x, y, z(x, y), rot, 1.0))
                    bx, by = x + u[1] * 2.0, y - u[0] * 2.0
                    if ok(bx, by, ("grass", "wood", "yard")):
                        out.append(("furniture/bin_steel", bx, by, z(bx, by), 0, 1.0))
    return out