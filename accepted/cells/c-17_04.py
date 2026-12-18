"""c-17_04 - Св. Крал street, Gorna banya south-west: a hillside villa plot.

What the shared modules leave empty here, filled by hand:
  * worn dirt paths from the road verge to every front door (the one mapped
    path in the data is 113 m2 - people here walk cross-lot);
  * low garden fences on the road side of yards that have no pavement (the
    barriers module only fences pavement-side edges): plaster wall, metal
    rail or hedge, with a gate gap where the path crosses;
  * backyards: clothes lines with laundry, small fenced kitchen gardens
    (gradini) with soil beds, picnic tables, a bench under the big trees;
  * gravel aprons in front of the garage / shed doors.
Everything follows ground(x, y); nothing in a traffic lane, nothing in a
building, nothing outside the cell box.  lod 1 draws nothing (far view).
"""
import math
import numpy as np
import shapely
from shapely.geometry import LineString, Point, Polygon, box as sbox
from ks import D, ground, rng, surfaces, kit
from ks import roads as R
from ks.classify import arch

PATH_W = 1.05            # worn path width
FENCE_INSET = 0.35       # fence stands this far inside the yard boundary
GATE_W = 1.9             # gate gap where a path crosses the fence
WALL_H = (.65, .95)      # low plaster garden wall
RAIL_H = (1.35, 1.65)    # metal tube fence
HEDGE_H = 1.15
WALLC = ["#b6ae9f", "#c2bbab", "#a9a296", "#bdb3a1", "#b0a894"]     # sun-faded garden walls
RAILC = ["#5f6a70", "#6e7a80", "#575f66"]                            # weathered metal
WOOD = "#6b4a33"
LAUNDRY = ["#d8d4c6", "#9db2c0", "#b0644a", "#7a8b9c", "#c9b896", "#86ad86"]
SOILBED = 3              # beds in a kitchen garden


def _polys(g):
    if g is None or g.is_empty: return []
    return list(g.geoms) if g.geom_type.startswith("Multi") else [g]


def _gz(x, y):
    return float(ground(float(x), float(y)))


def _seg(m, a, b, h, t, mat, color, step=3.0):
    """One straight wall run a->b in plan: boxes whose bottom sinks 0.35 into the slope."""
    a = np.asarray(a, float); b = np.asarray(b, float)
    L = math.dist(a, b)
    if L < .3: return
    n = max(1, math.ceil(L / step))
    ang = math.degrees(math.atan2(b[1] - a[1], b[0] - a[0]))
    ux, uy = (b - a) / L
    for i in range(n):
        p = a + ux * (L * i / n); q = a + ux * (L * (i + 1) / n)
        mid = (p + q) / 2
        zg = _gz(mid[0], mid[1])
        m.box(mat, (mid[0], mid[1], zg + (h - .35) / 2), (math.dist(p, q) + .02, t, h + .35), ang, color)


def _caprun(m, a, b, h, color="#b3aea5"):
    """Concrete coping on a wall run (top level, follows slope)."""
    a = np.asarray(a, float); b = np.asarray(b, float)
    L = math.dist(a, b)
    if L < .3: return
    n = max(1, math.ceil(L / 2.5))
    ang = math.degrees(math.atan2(b[1] - a[1], b[0] - a[0]))
    ux, uy = (b - a) / L
    for i in range(n):
        p = a + ux * (L * i / n); q = a + ux * (L * (i + 1) / n)
        mid = (p + q) / 2
        m.box("concrete", (mid[0], mid[1], _gz(mid[0], mid[1]) + h + .035), (math.dist(p, q) + .03, .34, .07), ang, color)


def _fence_run(m, pts, kind, r, h):
    """pts: plan polyline [(x, y), ...] of one fence run; kind: wall | rail | hedge."""
    P = [np.asarray(p, float) for p in pts]
    if kind == "hedge":
        zz = np.array([_gz(p[0], p[1]) for p in P])
        kit.hedge(m, np.array(P), zz, h + r.uniform(-.04, .06), 0, r)
        return
    if kind == "wall":
        c = r.choice(WALLC)
        for a, b in zip(P[:-1], P[1:]):
            _seg(m, a, b, h, .24, "plaster", c)
            _caprun(m, a, b, h)
        return
    # metal rail: posts every ~2.4 m + three rails
    s = np.r_[0., np.cumsum([math.dist(P[i], P[i + 1]) for i in range(len(P) - 1)])]
    if s[-1] < .5: return
    n = max(2, math.ceil(s[-1] / 2.4))
    col = r.choice(RAILC)
    tp = [tuple(np.asarray([np.interp(t, s, [p[0] for p in P]), np.interp(t, s, [p[1] for p in P])])) for t in np.linspace(0, s[-1], n + 1)]
    for p in tp:
        m.box("metal_dark", (p[0], p[1], _gz(p[0], p[1]) + h / 2 - .25), (.07, .07, h + .25), 0, col)
    for vr in (.38, .82, h - .12):
        m.tube("metal_dark", [(p[0], p[1], _gz(p[0], p[1]) + vr) for p in tp], .021, 4, col)


def _split_gaps(L, gaps):
    """(a, b) gap intervals along a run of length L -> fence pieces between them."""
    merged = []
    for a, b in sorted(gaps):
        if merged and a < merged[-1][1] + .6: merged[-1][1] = max(merged[-1][1], b)
        else: merged.append([a, b])
    pieces = []
    t0 = 0.
    for a, b in merged:
        if a > t0 + .8: pieces.append((t0, a))
        t0 = max(t0, b)
    if L > t0 + .8: pieces.append((t0, L))
    return pieces


def _front_run(m, run, kind, r, h, mypath, pathg, bad):
    """One front fence run along consecutive plan points; gates where a path crosses."""
    ls = LineString(run)
    if ls.length < 3: return
    gaps = []
    for g, bw in ((mypath, PATH_W / 2 + .25), (pathg, .5)):
        if g is None: continue
        hit = ls.intersection(g.buffer(bw))
        parts = list(hit.geoms) if hit.geom_type in ("MultiPoint", "MultiLineString", "GeometryCollection") else [hit]
        for p in parts:
            if p.is_empty: continue
            t = ls.project(p.centroid)
            gaps.append((max(0., t - GATE_W / 2), min(ls.length, t + GATE_W / 2)))
    for a1, b1 in _split_gaps(ls.length, gaps):
        n = max(2, math.ceil((b1 - a1) / 1.0))
        line = [tuple(ls.interpolate(t).coords[0]) for t in np.linspace(a1, b1, n + 1)]
        for sub in R.clear([(x, y, 0.) for x, y in line], margin=.5):
            if len(sub) < 2: continue
            if any(bad((p[0], p[1]), .3, .45) for p in sub): continue
            _fence_run(m, [(p[0], p[1]) for p in sub], kind, r, h)


def build(cell, m, lod):
    if lod: return                                            # far view: nothing extra
    cbox = sbox(*D.cells[cell]["bounds"])
    inner = cbox.buffer(-1.5)
    sf = surfaces(cell)
    roads = [r for r in R.drivable() if R.line(r).intersects(cbox)]
    lane_buf = shapely.union_all([R.line(r).buffer(r["width"] / 2 - .1) for r in roads]) if roads else None

    def bad(p, gap_b=.8, gap_l=.45):
        """True where no garden geometry may stand."""
        p = Point(p[0], p[1])
        if not inner.contains(p): return True
        if lane_buf is not None and lane_buf.buffer(gap_l).contains(p): return True
        if allb.buffer(gap_b).contains(p): return True
        return False

    pav = sf.get("pavement")
    pathg = shapely.union_all([g for g in (sf.get("path_paved"), sf.get("path_unpaved"))
                               if g is not None and not g.is_empty]) if (sf.get("path_paved") is not None or sf.get("path_unpaved") is not None) else None
    yards = _polys(sf.get("yard"))
    blds = D.in_cell("buildings", cell)
    bpoly = {b["id"]: Polygon(b.ring) for b in blds}
    allb = shapely.union_all(list(bpoly.values()))
    house_paths = {}                                           # id -> LineString of the worn path
    fenced = set()

    def cls_at(x, y):
        p = Point(x, y)
        for k, g in sf.items():
            if g is not None and not g.is_empty and g.contains(p): return k
        return None

    for b in blds:
        r = rng(cell, "plot", b["id"])
        poly = bpoly[b["id"]]
        c = np.asarray(poly.centroid.coords[0])
        is_house = arch(b) == "house"
        if not roads: continue
        rd = min(roads, key=lambda q: R.line(q).distance(poly))
        ln = R.line(rd); w = rd.get("width") or 6.0
        d_c = ln.distance(Point(c))
        q = ln.interpolate(ln.project(Point(c)))
        away = c - np.asarray([q.x, q.y])
        na = np.linalg.norm(away)
        u = away / na if na > .3 else np.asarray([0.0, 1.0])

        # ---- worn path to the front door
        if is_house and d_c > 7:
            ed = b.get("entrances") or []
            if ed:
                e = ed[0]["edge"]; p0 = np.asarray(b.ring[e], float); p1 = np.asarray(b.ring[(e + 1) % len(b.ring)], float)
                door = p0 + (p1 - p0) * (ed[0].get("at", 0) + .5) / max(.1, math.dist(p0, p1))
            else:
                e = (b.main_edge() or {}).get("i", 0)
                p0 = np.asarray(b.ring[e], float); p1 = np.asarray(b.ring[(e + 1) % len(b.ring)], float)
                door = (p0 + p1) / 2
            dd = np.linalg.norm(door - np.asarray([q.x, q.y]))
            start = np.asarray([q.x, q.y]) + (door - np.asarray([q.x, q.y])) / max(.1, dd) * (w / 2 + .35)
            near_path = pathg is not None and pathg.distance(Point(door)) < 2.5
            mid = (start + door) / 2
            perp = np.asarray([-(door - start)[1], (door - start)[0]]); perp /= max(.1, np.linalg.norm(perp))
            mid = mid + perp * r.uniform(-1.4, 1.4)
            if not near_path and math.dist(start, door) > 4.5:
                end = door + (start - door) / max(.1, np.linalg.norm(start - door)) * .9   # stop in front of the door
                strip = LineString([start, mid, end]).buffer(PATH_W / 2, cap_style=1).intersection(cbox.buffer(-.4))
                strip = strip.difference(allb.buffer(.2))
                if not strip.is_empty and strip.area > 3:
                    m.drape("soil", strip, .035, 2.0, "#cbb9a0")
                    house_paths[b["id"]] = LineString([start, mid, end])

        # ---- front fence on the road side of the yard (only where no pavement)
        if is_house and inner.contains(poly.representative_point()):
            yd = [y for y in yards if y.distance(poly) < 2.5 and y.area > 40]
            if yd:
                y = max(yd, key=lambda g: g.area)
                yb = y.buffer(-FENCE_INSET).boundary
                ybl = _polys(yb) if yb.geom_type.startswith("Multi") else [yb]
                kind = r.choice(["wall", "wall", "rail", "rail", "hedge"])
                h = r.uniform(*WALL_H) if kind == "wall" else r.uniform(*RAIL_H) if kind == "rail" else HEDGE_H + r.uniform(-.05, .1)
                segs = [LineString([p, q]) for bl in ybl for p, q in zip(list(bl.coords)[:-1], list(bl.coords)[1:])]
                mypath = house_paths.get(b["id"])
                got = False
                for sgm in segs:
                    if sgm.length < 2.5: continue
                    if sgm.distance(poly) < 1.8: continue                       # not along the house wall
                    midp = sgm.interpolate(.5, normalized=True)
                    mp = (midp.x, midp.y)
                    if ln.distance(midp) > d_c + 1.5: continue                    # not on the road side
                    if ln.distance(midp) > w / 2 + 7: continue                    # too deep in the plot
                    if pav is not None and pav.buffer(.7).contains(midp): continue    # barriers module owns those
                    if bad(mp, .3, .45): continue
                    # gate gap where my path crosses
                    gaps = []
                    if mypath is not None:
                        hit = sgm.intersection(mypath.buffer(PATH_W / 2 + .25))
                        parts = list(hit.geoms) if hit.geom_type in ("MultiPoint", "MultiLineString", "GeometryCollection") else [hit]
                        for g in parts:
                            if g.is_empty: continue
                            t = sgm.project(g.centroid)
                            gaps.append((max(0., t - GATE_W / 2), min(sgm.length, t + GATE_W / 2)))
                    pieces = []
                    if gaps:
                        gaps.sort()
                        t0 = 0.
                        for a1, b1 in gaps:
                            if a1 > t0 + .8: pieces.append((t0, a1))
                            t0 = max(t0, b1)
                        if sgm.length > t0 + .8: pieces.append((t0, sgm.length))
                    else:
                        pieces = [(0., sgm.length)]
                    for a1, b1 in pieces:
                        n = max(2, math.ceil((b1 - a1) / 1.0))
                        line = [(sgm.interpolate(t).x, sgm.interpolate(t).y) for t in np.linspace(a1, b1, n + 1)]
                        # cut away the part that would stand in a traffic lane
                        for sub in R.clear([(x, y, 0.) for x, y in line], margin=.5):
                            if len(sub) < 2: continue
                            if any(bad((p[0], p[1]), .3, .45) for p in sub): continue
                            _fence_run(m, [(p[0], p[1]) for p in sub], kind, r, h)
                            got = True
                if got: fenced.add(b["id"])

        # ---- front garden fence along the street for houses whose yard has none
        if is_house and b["id"] not in fenced and d_c < 45:
            q2 = ln.interpolate(ln.project(Point(c)))
            s0 = ln.project(Point(c))
            tng = np.asarray(ln.interpolate(min(s0 + .5, ln.length)).coords[0]) - np.asarray(ln.interpolate(max(0., s0 - .5)).coords[0])
            tng = tng / max(.1, np.linalg.norm(tng))
            nrm = c - np.asarray([q2.x, q2.y])
            nrm = nrm / max(.1, np.linalg.norm(nrm))
            base = np.asarray([q2.x, q2.y]) + nrm * (w / 2 + 2.0)
            pr = [(np.asarray(p) - np.asarray([q2.x, q2.y])) @ tng for p in b.ring]
            hl = min(9., max(4.5, (max(pr) - min(pr)) / 2 + 2.5))
            e1 = base - tng * hl; e2 = base + tng * hl
            kind = r.choice(["wall", "wall", "rail", "rail", "hedge"])
            h = r.uniform(*WALL_H) if kind == "wall" else r.uniform(*RAIL_H) if kind == "rail" else HEDGE_H + r.uniform(-.05, .1)
            n_s = max(2, math.ceil(math.dist(e1, e2) / .8))
            pts = [e1 + (e2 - e1) * t for t in np.linspace(0, 1, n_s + 1)]
            okc = [cls_at(p[0], p[1]) in (None, "grass", "yard", "bare") and inner.contains(Point(*p))
                   and not allb.buffer(.5).contains(Point(*p)) for p in pts]
            mypath = house_paths.get(b["id"])
            run = []
            for p, o in zip(pts, okc):
                if o: run.append(p)
                else:
                    if len(run) > 3: _front_run(m, run, kind, r, h, mypath, pathg, bad)
                    run = []
            if len(run) > 3: _front_run(m, run, kind, r, h, mypath, pathg, bad)

        # ---- backyard: clothes line or kitchen garden
        if is_house and r.random() < .62:
            back = c + u * min(7.5, max(3.5, d_c / 3))
            bp = Point(back)
            free = (inner.buffer(-2.5).contains(bp) and not allb.buffer(1.8).contains(bp)
                    and not (lane_buf is not None and lane_buf.buffer(.8).contains(bp))
                    and (pathg is None or not pathg.buffer(.8).contains(bp)))
            if free:
                side = np.asarray([-u[1], u[0]])
                if r.random() < .55:
                    # clothes line: two posts, sagging wire, a few pieces of laundry
                    span = r.uniform(3.6, 5.0)
                    p1 = back + side * span / 2; p2 = back - side * span / 2
                    if not any(bad(p, 1.0, .5) for p in (p1, p2)):
                        zg = _gz(back[0], back[1])
                        for p in (p1, p2):
                            m.box("wood", (p[0], p[1], zg + 1.0), (.09, .09, 2.35), 0, WOOD)
                        top1 = _gz(p1[0], p1[1]) + 2.1; top2 = _gz(p2[0], p2[1]) + 2.1
                        sag = (back[0], back[1], (top1 + top2) / 2 - .22)
                        m.tube("metal_dark", [(p1[0], p1[1], top1), sag, (p2[0], p2[1], top2)], .012, 4, "#4a4a48")
                        for t in r.sample(range(1, 10), r.randint(1, 4)):
                            f = t / 10.
                            lp = p1 + (p2 - p1) * f
                            lz = top1 + (top2 - top1) * f - .44 * f * (1 - f)
                            lw = r.uniform(.55, .85); lh = r.uniform(.7, 1.05)
                            nrm = np.asarray([-side[1], side[0]]) * .03
                            col = r.choice(LAUNDRY)
                            m.quad("fabric", (lp[0] - side[0] * lw / 2 + nrm[0], lp[1] - side[1] * lw / 2 + nrm[1], lz),
                                   (lp[0] + side[0] * lw / 2 + nrm[0], lp[1] + side[1] * lw / 2 + nrm[1], lz),
                                   (lp[0] + side[0] * lw / 2 - nrm[0], lp[1] + side[1] * lw / 2 - nrm[0], lz - lh),
                                   (lp[0] - side[0] * lw / 2 - nrm[0], lp[1] - side[1] * lw / 2 - nrm[0], lz - lh), col)
                else:
                    # kitchen garden: low wire fence, soil beds
                    gl, gw = r.uniform(4.5, 6.0), r.uniform(3.0, 4.0)
                    cor = [back + side * sx * gw / 2 + u * sy * gl / 2 for sx, sy in ((1, 1), (-1, 1), (-1, -1), (1, -1), (1, 1))]
                    if not any(bad(p, 1.0, .5) for p in cor):
                        for k in range(4):
                            a, bq = cor[k], cor[k + 1]
                            Lg = math.dist(a, bq)
                            npo = max(2, math.ceil(Lg / 1.8))
                            for i in range(npo + 1):
                                p = a + (bq - a) * i / npo
                                m.box("wood", (p[0], p[1], _gz(p[0], p[1]) + .15), (.06, .06, 1.0), 0, "#7a6a52")
                            for vr in (.45, .82):
                                pts = [(a[0] + (bq[0] - a[0]) * t, a[1] + (bq[1] - a[1]) * t, _gz(*(a + (bq - a) * t)) + vr) for t in (0., .5, 1.)]
                                m.tube("metal_dark", pts, .008, 4, "#6a6a66")
                        for i in range(SOILBED):
                            f = (i + .5) / SOILBED
                            ctr = cor[0] + (cor[3] - cor[0]) * f + (cor[1] - cor[0]) * .5
                            bl, bw = gl / SOILBED * .72, gw * .8
                            ang = math.degrees(math.atan2(u[1], u[0]))
                            m.box("soil", (ctr[0], ctr[1], _gz(ctr[0], ctr[1]) + .02), (bw, bl, .16), ang + 90, "#6a5138")

        # ---- gravel apron in front of garages and sheds
        if not is_house:
            eds = [e for e in b["edges"] if e.get("road")] or b["edges"]
            if eds:
                e = min(eds, key=lambda e: e.get("road_dist", 99))
                p0 = np.asarray(b.ring[e["i"]], float); p1 = np.asarray(b.ring[(e["i"] + 1) % len(b.ring)], float)
                nrm = np.asarray(e["normal"], float)
                q0 = p0 + nrm * 4.2; q1 = p1 + nrm * 4.2
                apr = Polygon([p0, p1, q1, q0]).intersection(cbox.buffer(-.5)).difference(allb.buffer(.2))
                if not apr.is_empty and apr.area > 6:
                    m.drape("gravel", apr, .025, 2.0, "#b9b2a4")


# ------------------------------------------------------------------ props
def place(cell):
    cbox = sbox(*D.cells[cell]["bounds"])
    sf = surfaces(cell)
    roads = [r for r in R.drivable() if R.line(r).intersects(cbox)]
    blds = D.in_cell("buildings", cell)
    allb = shapely.union_all([Polygon(b.ring) for b in blds])
    pav = sf.get("pavement")

    def z_at(x, y):
        z = _gz(x, y)
        return z + (.13 if pav is not None and pav.contains(Point(x, y)) else 0.)

    def ok(x, y, gap=.6):
        p = Point(x, y)
        if not cbox.buffer(-2).contains(p): return False
        if R.in_lane(x, y, .35): return False
        if allb.buffer(gap).contains(p): return False
        return True

    # benches under the biggest trees, turned to the street
    trees = [p for p in D.points.get("tree", []) if p.get("cell") == cell and (p.get("crown") or 0) >= 8]
    nb = 0
    for p in trees[::6]:
        if nb >= 8: break
        x, y = p["x"], p["y"]
        if not roads: continue
        rd = min(roads, key=lambda q: R.line(q).distance(Point(x, y)))
        ln = R.line(rd); w = rd.get("width") or 6.
        q = ln.interpolate(ln.project(Point(x, y)))
        vx, vy = q.x - x, q.y - y
        vl = math.hypot(vx, vy)
        if vl < 4: continue
        bx, by = x + vx / vl * 2.7, y + vy / vl * 2.7
        if not ok(bx, by) or ln.distance(Point(bx, by)) < w / 2 + 1.6: continue
        rot = math.degrees(math.atan2(vy, vx))
        yield "furniture/" + ("bench" if nb % 2 else "bench_iron"), bx, by, z_at(bx, by), rot, .95 + .1 * (nb % 3)
        nb += 1

    # picnic tables at three of the biggest houses
    big = sorted([b for b in blds if arch(b) == "house" and b["area"] > 150], key=lambda b: -b["area"])[:3]
    for b in big:
        poly = Polygon(b.ring); c = poly.centroid
        if not roads: continue
        rd = min(roads, key=lambda q: R.line(q).distance(poly))
        ln = R.line(rd)
        q = ln.interpolate(ln.project(c))
        vx, vy = c.x - q.x, c.y - q.y
        vl = math.hypot(vx, vy)
        if vl < 3: continue
        px, py = c.x + vx / vl * min(8., vl / 3), c.y + vy / vl * min(8., vl / 3)
        if not ok(px, py, 1.2): continue
        yield "furniture/picnic_table", px, py, z_at(px, py), rng(b["id"], "ptab").uniform(0, 180), 1.0

    # waste bins where paths meet the road
    n = 0
    for b in blds:
        if n >= 4: break
        if rng(b["id"], "bin").random() > .18: continue
        poly = Polygon(b.ring)
        if not roads: continue
        rd = min(roads, key=lambda q: R.line(q).distance(poly))
        ln = R.line(rd); w = rd.get("width") or 6.
        c = poly.centroid
        q = ln.interpolate(ln.project(c))
        vx, vy = c.x - q.x, c.y - q.y
        vl = math.hypot(vx, vy)
        if vl < 5: continue
        bx, by = q.x + vx / vl * (w / 2 + 1.4), q.y + vy / vl * (w / 2 + 1.4)
        if not ok(bx, by, .8) or R.in_lane(bx, by, 1.2): continue
        yield "furniture/bin_steel", bx, by, z_at(bx, by), rng(b["id"], "binrot").uniform(0, 360), 1.0
        n += 1