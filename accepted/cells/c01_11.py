"""c01_11: the south side of бул. Линкълн - the metro Овча купел plaza, the Лайка courtyard,
the factored-out dealer lot "Автокъща Факт" and the 110 kV substation strip behind it.

The generic ground leaves these empty, so the module fills them:
  * the bare yard inside the metro plaza gets a slab apron around the diagonal hall;
  * the Лайka courtyard gets trimmed hedges along its south faces, soil beds under them and a
    worn gravel footpath from the courtyard to the boulevard edge;
  * the strip in front of w447094496 gets a paved forecourt with two planters;
  * the dealer lot gets its worn asphalt (the cars themselves come from place());
  * three transformer boxes stand on the industrial strip west of the machine hall.
Colours stay muted: sun-faded slab, dusty asphalt, galvanised steel.
"""
import math
import numpy as np
import shapely
from shapely.geometry import LineString, Point, Polygon, box as SBox
from shapely.geometry.polygon import orient
from ks import D, ground, rng, surfaces
from ks import roads as R

SLAB_TINT = "#c8c3b8"              # metro plaza slabs
FORE_TINT = "#c4bfb4"              # shop forecourt slabs
GRAVEL_TINT = "#c3bcae"            # worn footpath
ASPHALT = "#8a877f"                # dealer lot, twenty winters old
SOIL = "#7c6b57"
HEDGE, HEDGE_TOP = "#41603a", "#4d7038"
PLANTER = "#b3aea4"
STEEL, STEEL_DARK = "#6a7076", "#565c63"
CONC = "#a9a49b"

APRON_BOX = (-1586, 664, -1544, 696)          # the metro plaza, inside the hall
LAIKA = "w174921779"                          # the courtyard house on Линкълн
FORE_SHOP = "w447094496"                      # the retail block with the industrial strip
DEALER_FENCE = "w752835361"                   # "Автокъща Факт"
DEALER_DRIVE = "w996988795"                   # its service road
SUB_FENCE = "w263491181"                      # 110 kV substation fence
SUB_HALL = "w167323435"                       # the machine hall
TRANSFORMERS = ((-1507.0, 749.0), (-1508.0, 769.0), (-1509.0, 782.0))
BOULEVARD = "w437203954"                      # бул. Линкълн, tertiary w8.5
PLAZA_AVOID = [(-1543.3, 682.7), (-1555.7, 669.7), (-1569.4, 680.1), (-1556.9, 693.5),
               (-1562.1, 674.2), (-1550.2, 688.3)]     # elevators, entrances, stair heads
CAR_MIX = {"punto": 10, "compact": 10, "hatch": 13, "hatch5": 12, "logan": 7, "suzuki": 8,
           "saloon": 9, "merc": 8, "wagon": 9, "tucson": 9, "q7": 6, "minivan": 5, "vaz": 4,
           "ducato": 4, "taxi": 2}


def _ctx(cell):
    bx = D.cells[cell]["bounds"]
    near = SBox(*bx).buffer(30)
    roads = []
    for r in D.roads:
        pts = r.get("pts") or []
        if len(pts) < 2: continue
        g = LineString([p[:2] for p in pts])
        if g.intersects(near): roads.append((g, r))
    lane = shapely.union_all([g.buffer(r["width"] / 2 - .1, cap_style=2) for g, r in roads
                              if r["kind"] in R.DRIVE and not r.get("tunnel") and not r.get("bridge")] or [Point(1e7, 1e7)])
    bld = shapely.union_all([Polygon(b["ring"]) for b in D.buildings
                             if Polygon(b["ring"]).intersects(near)] or [Point(1e7, 1e7)])
    shapely.prepare(lane); shapely.prepare(bld)
    return bx, roads, lane, bld, surfaces(cell)


def _free(p, lane, bld, m_lane=.25, m_bld=.5):
    q = p if isinstance(p, Point) else Point(p)
    return not lane.buffer(m_lane).contains(q) and not bld.buffer(m_bld).contains(q)


def _parts(g, min_area=12):
    return [q for q in shapely.get_parts(g) if q.geom_type == "Polygon" and q.area >= min_area]


def _bezier(a, m, b, n=9):
    return [((1 - t / n) ** 2 * a[0] + 2 * (1 - t / n) * (t / n) * m[0] + (t / n) ** 2 * b[0],
             (1 - t / n) ** 2 * a[1] + 2 * (1 - t / n) * (t / n) * m[1] + (t / n) ** 2 * b[1]) for t in range(n + 1)]


def _ribbon(pts, w):
    left, right = [], []
    for i, p in enumerate(pts):
        q = pts[min(i + 1, len(pts) - 1)]; o = pts[max(i - 1, 0)]
        d = np.array([q[0] - o[0], q[1] - o[1]]); d = d / (np.hypot(*d) or 1)
        left.append((p[0] - d[1] * w / 2, p[1] + d[0] * w / 2)); right.append((p[0] + d[1] * w / 2, p[1] - d[0] * w / 2))
    return Polygon(left + right[::-1])


def _inner(q, step, k=.38):
    """edge midpoints pulled k of the way to the centroid - raw midpoints sit on the boundary
    and q.contains would reject every one of them"""
    cs = list(q.exterior.coords)[:-1]
    cx, cy = q.centroid.x, q.centroid.y
    for i in range(0, len(cs), step):
        a, b = cs[i], cs[(i + 1) % len(cs)]
        yield Point((1 - k) * (a[0] + b[0]) / 2 + k * cx, (1 - k) * (a[1] + b[1]) / 2 + k * cy)


def _planter(m, x, y, r):
    z = ground(x, y)
    m.box("concrete", (x, y, z + .27), (.95, .95, .5), r.uniform(-8, 8), PLANTER)
    rad = r.uniform(.42, .55)
    ringc = [(x + rad * math.cos(a), y + rad * math.sin(a)) for a in np.linspace(0, 2 * math.pi, 9)[:-1]]
    m.prism("hedge", ringc, z + .5, z + .5 + r.uniform(.3, .5), top_color=HEDGE_TOP, color=HEDGE)


# ------------------------------------------------------------------ the metro plaza apron
def _apron_parts(sf, bx):
    """the bare yard inside the plaza box: slab apron around the diagonal hall"""
    g = SBox(*APRON_BOX)
    for k, b in (("carriageway", .5), ("steps", .2), ("building", .05), ("pavement", .05), ("path_paved", .05)):
        if sf.get(k) is not None: g = g.difference(sf[k].buffer(b))
    g = g.intersection(SBox(*bx))
    return _parts(g, 12)


# ------------------------------------------------------------------ the Лайка courtyard
def _laika(m, sf, lane, bld, lod):
    """soil beds with trimmed hedges along the south faces, and a gravel path to the boulevard"""
    poly = orient(Polygon(D.by_id[LAIKA]["ring"]), 1.0)
    cs = list(poly.exterior.coords)[:-1]
    open_g = shapely.union_all([sf[k] for k in ("grass", "yard") if sf.get(k) is not None and not sf[k].is_empty])
    segs = []
    for i in range(len(cs)):
        a = np.array(cs[i]); b = np.array(cs[(i + 1) % len(cs)])
        d = b - a; L = float(np.hypot(*d))
        if L < 4: continue
        u = d / L; n = np.array([u[1], -u[0]])            # outward normal of a CCW ring
        if n[1] > -.4: continue
        segs.append((a, u, n, L))
    if not segs: return
    # ---- beds: ~3.6 m chunks with .8 m gaps, centre line 1.9 m out from the wall,
    #      a low stone curb so the bed reads as tended rather than dumped
    rr = rng(LAIKA, "beds")
    beds = []
    for a, u, n, L in segs:
        k = max(1, round(L / 4.0))
        cl = (L - .8 * (k - 1)) / k
        for j in range(k):
            s0 = j * (cl + .8) + .3
            o = a + n * 1.9
            c0 = o + u * s0 - n * .65; c1 = o + u * (s0 + cl) - n * .65
            c2 = o + u * (s0 + cl) + n * .65; c3 = o + u * s0 + n * .65
            bed = Polygon([tuple(c0), tuple(c1), tuple(c2), tuple(c3)])
            mid = bed.centroid
            if not open_g.contains(mid): continue
            if lane.buffer(.4).intersects(bed) or bld.buffer(.2).intersects(bed): continue
            if any(bed.intersects(b2) for b2 in beds): continue
            beds.append(bed)
    for bed in beds:
        m0 = bed.centroid
        z = ground(m0.x, m0.y)
        m.drape("soil", bed, .10, 2.5, SOIL)
        if not lod:
            outer = [(p[0], p[1]) for p in list(bed.exterior.coords)[:-1]]
            inner_r = [(p[0], p[1]) for p in list(bed.buffer(-.10).exterior.coords)[:-1]]
            m.prism("stone", outer, z + .02, z + .24, holes=[inner_r], color="#b6b1a6", top_color="#c0bbb0")
            hedge_r = [(p[0], p[1]) for p in list(bed.buffer(-.16).exterior.coords)[:-1]]
            m.prism("hedge", hedge_r, z + .10, z + .95, top_color=HEDGE_TOP, color=HEDGE)
    # ---- the worn footpath from the courtyard to the boulevard edge
    bou = None
    for r in D.roads:
        if r["id"] == BOULEVARD and len(r.get("pts") or []) > 1:
            bou = LineString([p[:2] for p in r["pts"]]); break
    if bou is None: return
    a, u, n, L = max(segs, key=lambda s: s[3])
    start = np.array([(a + u * (L / 2))[0] + n[0] * 3.6, (a + u * (L / 2))[1] + n[1] * 3.6])
    proj = bou.project(Point(start)); pp = np.array(bou.interpolate(proj).coords[0])
    away = start - pp; away = away / (np.hypot(*away) or 1)
    end = pp + away * (8.5 / 2 + 1.2)
    mid = (start + end) / 2 + np.array([-away[1], away[0]]) * rr.uniform(-2.5, 2.5)
    ribbon = _ribbon(_bezier(tuple(start), tuple(mid), tuple(end)), 1.8)
    clip = open_g.difference(bld.buffer(.3)).difference(lane.buffer(.2))
    if sf.get("carriageway") is not None: clip = clip.difference(sf["carriageway"].buffer(.3))
    if sf.get("pavement") is not None: clip = clip.difference(sf["pavement"].buffer(.1))
    for q in _parts(ribbon.intersection(clip), 3):
        m.drape("gravel", q, .09, 2.0 if not lod else 8.0, GRAVEL_TINT)


# ------------------------------------------------------------------ the shop forecourt
def _forecourt_parts(sf, lane):
    """the bare strip in front of w447094496 that deserves paving"""
    poly = Polygon(D.by_id[FORE_SHOP]["ring"])
    g = poly.buffer(9).difference(poly).difference(lane.buffer(.1))
    for k, b in (("carriageway", .3), ("pavement", .05), ("path_paved", .05)):
        if sf.get(k) is not None: g = g.difference(sf[k].buffer(b))
    return _parts(g, 15)


def _forecourt(m, sf, lane, bld, lod):
    parts = _forecourt_parts(sf, lane)
    for q in parts:
        m.drape("paving_slab", q, .12, 3.5 if not lod else 12.0, FORE_TINT)
    if not lod:
        rr = rng(FORE_SHOP, "fore")
        cands = []
        for q in sorted(parts, key=lambda q: -q.area):
            for p in _inner(q, 2):
                if not q.contains(p) or p.distance(q.boundary) < 1.2: continue
                if not _free(p, lane, bld, .4, .6): continue
                if any(math.hypot(p.x - c.x, p.y - c.y) < 5 for c in cands): continue
                cands.append(p)
            if len(cands) >= 2: break
        for p in cands[:2]:
            _planter(m, p.x, p.y, rr)
    return parts


# ------------------------------------------------------------------ the dealer lot
def _dealer_shapes():
    ring = next((r for r in D.lines if r["id"] == DEALER_FENCE), None)
    if ring is None or len(ring.get("pts") or []) < 3: return None, None
    lot = orient(Polygon([p[:2] for p in ring["pts"]]), 1.0)
    return lot, lot.buffer(-2.8)


def _dealer(m, sf, lod):
    lot, inner = _dealer_shapes()
    if inner is None or inner.is_empty: return
    g = inner
    if sf.get("carriageway") is not None: g = g.difference(sf["carriageway"].buffer(.3))
    for q in _parts(g, 30):
        m.drape("asphalt_old", q, .08, 4.0 if not lod else 12.0, ASPHALT)


# ------------------------------------------------------------------ the substation transformers
def _transformers(m, sf):
    fence = next((r for r in D.lines if r["id"] == SUB_FENCE), None)
    fp = Polygon([p[:2] for p in fence["pts"]]) if fence and len(fence.get("pts") or []) > 2 else None
    hall = Polygon(D.by_id[SUB_HALL]["ring"])
    ind = sf.get("industrial")
    for (x, y) in TRANSFORMERS:
        p = Point(x, y)
        if fp is not None and not fp.contains(p): continue
        if hall.buffer(1.0).contains(p): continue
        if ind is not None and not ind.contains(p): continue
        z = ground(x, y) + .02                        # the industrial strip sits at +2 cm
        m.box("concrete", (x, y, z + .14), (3.4, 2.4, .28), 0, CONC)          # base, top at +.30
        m.box("metal", (x, y, z + .30 + .95), (2.6, 1.7, 1.9), 0, STEEL)      # the tank
        m.box("metal_dark", (x, y, z + .30 + 1.9 + .04), (2.75, 1.85, .08), 0, STEEL_DARK)   # lid
        for dx in (-.8, 0, .8):                        # bushings climbing to +2.75
            m.tube("metal_dark", [(x + dx, y, z + 2.28), (x + dx, y, z + 2.75)], .06, 5, STEEL_DARK)


# ------------------------------------------------------------------ module entry
def build(cell, m, lod):
    bx, roads, lane, bld, sf = _ctx(cell)
    for q in _apron_parts(sf, bx):
        m.drape("paving_slab", q, .13, 3.5 if not lod else 12.0, SLAB_TINT)
    _laika(m, sf, lane, bld, lod)
    _forecourt(m, sf, lane, bld, lod)
    _dealer(m, sf, lod)
    _transformers(m, sf)


def place(cell):
    """bins at the two metro stops, benches and a bin on the plaza apron, a bin on the shop
    forecourt, and the dealer's stock parked on its own asphalt"""
    bx, roads, lane, bld, sf = _ctx(cell)
    rr = rng(cell, "place")
    out = []

    # ---- one bin per sheltered metro stop, a few paces along the road from the shelter
    for p in D.points.get("bus_stop", []):
        x, y = p["x"], p["y"]
        if not (bx[0] - 6 < x < bx[2] + 6 and bx[1] - 6 < y < bx[3] + 6): continue
        if (p.get("tags") or {}).get("shelter") != "yes": continue
        ang = math.radians(p.get("road_dir") or 0)
        u = (math.cos(ang), math.sin(ang))
        best = None
        for g, r in roads:
            if r["kind"] not in R.DRIVE: continue
            cp = g.interpolate(g.project(Point(x, y)))
            d = math.hypot(x - cp.x, y - cp.y)
            if best is None or d < best[0]: best = (d, cp.x, cp.y)
        if best is None: continue
        d, cx, cy = best
        v = np.array([x - cx, y - cy]); v = v / (np.hypot(*v) or 1)
        for s in (1, -1):
            for extra in (1.0, 1.8, .3):
                qx, qy = x + s * 3.6 * u[0] + extra * v[0], y + s * 3.6 * u[1] + extra * v[1]
                if not (3.2 <= math.hypot(qx - x, qy - y) <= 9): continue
                q = Point(qx, qy)
                if lane.buffer(.05).contains(q) or bld.buffer(.3).contains(q): continue
                pz = .13 if (sf.get("pavement") is not None and sf["pavement"].contains(q)) else .06
                out.append(("furniture/bin_steel", qx, qy, ground(qx, qy) + pz, rr.uniform(0, 360), 1.0))
                break
            else:
                continue
            break

    # ---- benches and a bin on the metro apron
    avoid = [Point(a[0], a[1]) for a in PLAZA_AVOID]
    stairs = [Point(-1562.1, 674.2), Point(-1550.2, 688.3)]
    hits = []
    for q in _apron_parts(sf, bx):
        for p in _inner(q, 2):
            if not q.contains(p) or p.distance(q.boundary) < 1.5: continue
            if any(p.distance(a) < 3.0 for a in avoid): continue
            if lane.contains(p) or bld.contains(p): continue
            if any(math.hypot(p.x - h[0], p.y - h[1]) < 2.5 for h in hits): continue
            hits.append((p.x, p.y))
            if len(hits) >= 3: break
        if len(hits) >= 3: break
    for i, (x, y) in enumerate(hits[:2]):
        st = min(stairs, key=lambda s: math.hypot(s.x - x, s.y - y))
        rot = math.degrees(math.atan2(st.y - y, st.x - x)) + rr.uniform(-8, 8)
        out.append(("furniture/bench_iron", x, y, ground(x, y) + .13, rot, 1.0))
    if len(hits) >= 3:
        x, y = hits[2]
        out.append(("furniture/bin_steel", x, y, ground(x, y) + .13, rr.uniform(0, 360), 1.0))

    # ---- a bin on the shop forecourt
    for q in _forecourt_parts(sf, lane):
        for p in _inner(q, 2):
            if not q.contains(p) or p.distance(q.boundary) < 1.4: continue
            if lane.contains(p) or bld.contains(p): continue
            if any(math.hypot(p.x - o[1], p.y - o[2]) < 2.5 for o in out): continue
            out.append(("furniture/bin_stone", p.x, p.y, ground(p.x, p.y) + .12, rr.uniform(0, 360), 1.0))
            break
        else:
            continue
        break

    # ---- the dealer's stock, parked in rows on its own asphalt
    lot, inner = _dealer_shapes()
    if inner is not None and not inner.is_empty:
        cs = list(lot.exterior.coords)[:-1]
        bl, ang = max(((math.dist(cs[i], cs[(i + 1) % len(cs)]), i) for i in range(len(cs))), key=lambda t: t[0])
        a = np.array(cs[ang]); b = np.array(cs[(ang + 1) % len(cs)])
        u = (b - a) / np.hypot(*(b - a)); v = np.array([-u[1], u[0]])
        th = math.degrees(math.atan2(u[1], u[0]))
        drive = next((LineString([p[:2] for p in r["pts"]]) for r in D.roads if r["id"] == DEALER_DRIVE), None)
        names = list(CAR_MIX); wts = [CAR_MIX[n] for n in names]
        n_cars = 0
        # rows parallel to the fence: scan the lot's own frame, the shape test does the rest
        c = np.array(inner.centroid.coords[0])
        bx0, by0, bx1, by1 = inner.bounds
        rad = max(math.hypot(px - c[0], py - c[1]) for px, py in ((bx0, by0), (bx1, by0), (bx0, by1), (bx1, by1)))
        for s in np.arange(-rad, rad, 5.4):
            for t in np.arange(-rad, rad, 4.9):
                if n_cars >= 24: break
                p = Point(c + u * s + v * t)
                if not inner.contains(p): continue
                if rr.random() > .88: continue
                if drive is not None and p.distance(drive) < 5.5: continue
                if lane.contains(p) or bld.contains(p): continue
                nm = rr.choices(names, wts)[0]
                rot = th + rr.uniform(-5, 5) + (180 if rr.random() < .35 else 0)
                out.append((f"vehicles/{nm}", p.x, p.y, ground(p.x, p.y) + .08, rot, 1.0))
                n_cars += 1
            if n_cars >= 24: break

    for o in out: yield o