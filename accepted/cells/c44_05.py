"""c44_05 - garage rows below bul. Асен Йорданов, Христо Смирненски юг.

Nine single-storey garage blocks in parallel 45-degree rows between the wood and the
service roads, on ground falling to the south-east. The generic modules build the boxes
and leave the yards empty. This file adds what a garage complex actually has:
worn concrete aprons in front of the shutter doors, gravel links to the roads, dirt
tracks between the rows towards the wood, two fenced side plots with a shed each,
a clothes line, and the small stuff - parked cars nose-in at the doors, bins and
waste containers by the rows, bags, shrubs, one bench at the wood edge.
"""
import math
import numpy as np
import shapely
from shapely.geometry import Polygon, LineString, Point
from shapely.ops import unary_union
from ks import D, ground, rng, surfaces, cell_box
from ks import roads as R

CAR_MODEL = ["punto", "hatch", "hatch5", "logan", "compact", "wagon", "suzuki", "merc", "vaz", "tucson", "minivan", "ducato"]
APRON_C = ["#a9a59b", "#b0aca1", "#9d9990", "#a5a196", "#aca79c"]
BIN_AT = ("w166110258", "w166109931", "w438467631", "w438467630")     # rows with bins at the door ends
PLOT_OF = ("w438467634", "w438467630")                                # two garages with a fenced side plot
LINE_OF = "w166109931"                                                # clothes line at this row


# ---------------------------------------------------------------- shared helpers (copied, cells stand alone)
def _ccw(ring):
    a = sum(ring[i][0] * ring[(i + 1) % len(ring)][1] - ring[(i + 1) % len(ring)][0] * ring[i][1] for i in range(len(ring)))
    return ring if a > 0 else ring[::-1]


def _walls(ring, holes, z0, z1):
    from ks import Wall
    R_ = _ccw(ring); out = []
    for i in range(len(R_)):
        out.append(Wall(R_[i], R_[(i + 1) % len(R_)], z0, z1))
    for h in holes or []:
        a = sum(h[i][0] * h[(i + 1) % len(h)][1] - h[(i + 1) % len(h)][0] * h[i][1] for i in range(len(h)))
        h = h if a < 0 else h[::-1]
        for i in range(len(h)):
            out.append(Wall(h[i], h[(i + 1) % len(h)], z0, z1))
    return out


def _door_wall(b, ws, min_len=2.7):
    """The wall the garage doors face: free, long enough, closest to a street (as arch/utility)."""
    from ks import Wall
    E = {e["i"]: e for e in b.get("edges") or []}
    if not E:
        return max(ws, key=lambda w: w.L)
    def same(w1, w2):
        return np.allclose(w1.p, w2.p, atol=1e-6) and np.allclose(w1.q, w2.q, atol=1e-6)
    def roomy(e, i):
        return e["party"] < .5 and i < len(ws) and ws[i].L >= min_len
    for cond in (lambda e, i: roomy(e, i) and e.get("road_dist", 99) < 60, roomy, lambda e, i: e["party"] < .5):
        cand = [(e, i) for i, e in E.items() if cond(e, i)]
        if cand:
            e = min(cand, key=lambda t: t[0].get("road_dist", 99))[0]
            if e["i"] < len(ws):
                return ws[e["i"]]
    e = min(E.items(), key=lambda t: t[1].get("road_dist", 99))[1]
    return ws[e["i"]] if e["i"] < len(ws) else None


_PLAN = None


def _plan():
    """Everything both build() and place() need, computed once: aprons, paths, plots, line, prop spots."""
    global _PLAN
    if _PLAN:
        return _PLAN
    box = cell_box("c44_05")
    srf = surfaces("c44_05")
    wood = srf.get("wood")
    drive = [(LineString([p[:2] for p in r["pts"]]), r["width"], r) for r in D.in_cell("roads", "c44_05")
             if r["kind"] in ("service", "residential", "tertiary", "unclassified") and len(r["pts"]) > 1]
    roadpoly = unary_union([g.buffer(w / 2 + .3) for g, w, _ in drive]) if drive else Polygon()
    bpolys = {b["id"]: Polygon(_ccw(b["ring"])).buffer(.1) for b in D.in_cell("buildings", "c44_05")}
    allb = unary_union(list(bpolys.values()))

    plan = {"aprons": {}, "paths": [], "plots": [], "line": None, "cars": [], "bins": [], "bags": [],
            "containers": [], "shrubs": [], "bench": None}

    def free(poly):
        """Clip to the cell, off roads and buildings; None if nothing is left."""
        if poly.is_empty:
            return None
        q = poly.intersection(box).difference(roadpoly).difference(allb)
        q = shapely.make_valid(q)
        return q if (not q.is_empty and q.area > 3) else None

    for b in D.in_cell("buildings", "c44_05"):
        r = rng(b["id"], "yard")
        w = _door_wall(b, _walls(b["ring"], b.get("holes") or [], b.z0, b.z1))
        if w is None or w.L < 3:
            continue
        n = np.array(w.n); p0 = np.array(w.p[:2]); d = np.array(w.d[:2])
        depth = r.uniform(3.4, 4.8)
        quad = Polygon([p0 + n * .12, p0 + d * w.L + n * .12, p0 + d * w.L + n * depth, p0 + n * depth])
        q = free(quad)
        if q is None:
            continue
        mat = "concrete" if r.random() < .62 else "gravel"
        plan["aprons"][b["id"]] = {"wall": w, "n": n, "d": d, "p0": p0, "depth": depth, "poly": q, "mat": mat,
                                   "color": None if mat == "gravel" else r.choice(APRON_C)}
        # gravel link from the apron outer edge to the nearest road
        mid = p0 + d * (w.L / 2) + n * (depth + .2)
        best = None
        for g, wd, _ in drive:
            s = g.project(Point(mid)); rp = np.array(g.interpolate(s).coords[0][:2])
            if best is None or np.hypot(*(rp - mid)) < best[0]:
                best = (float(np.hypot(*(rp - mid))), rp)
        if best and 3 < best[0] < 30:
            a = mid; bpt = best[1]
            link = LineString([a, (a + bpt) / 2 + np.array([r.uniform(-1.5, 1.5), r.uniform(-1.5, 1.5)]), bpt]).buffer(.85)
            q2 = free(link)
            if q2 is not None:
                plan["paths"].append({"poly": q2, "mat": "gravel", "dz": .095})
        # dirt track towards the wood, if the wood lies that way and no road is crossed
        if wood is not None and n[1] > .3:
            seed = p0 + d * (w.L / 2) + n * (depth + .5)
            hit = None
            for t in np.arange(2, 55, 2.0):
                q3 = seed + n * t
                if wood.contains(Point(q3)):
                    hit = q3; break
            if hit is not None:
                seg = LineString([seed, hit])
                if not seg.crosses(roadpoly):
                    m2 = (seed + hit) / 2 + np.array([r.uniform(-2, 2), r.uniform(-2, 2)])
                    track = LineString([seed, m2, hit]).buffer(.8)
                    q4 = free(track)
                    if q4 is not None:
                        plan["paths"].append({"poly": q4, "mat": "soil", "dz": .095})
                        plan["bench"] = (hit[0] - n[0] * 1.6, hit[1] - n[1] * 1.6, math.degrees(math.atan2(-n[1], -n[0])))

    # worn tracks between neighbouring rows (people cut across the grass)
    aps = list(plan["aprons"].items())
    for i in range(len(aps)):
        for j in range(i + 1, len(aps)):
            (ida, A), (idb, B) = aps[i], aps[j]
            ma = A["p0"] + A["d"] * (A["wall"].L / 2) + A["n"] * (A["depth"] * .5)
            mb = B["p0"] + B["d"] * (B["wall"].L / 2) + B["n"] * (B["depth"] * .5)
            dist = float(np.hypot(*(mb - ma)))
            if 18 < dist < 55 and rng(ida + idb, "track").random() < .6:
                seg = LineString([ma, mb])
                if not seg.crosses(roadpoly) and not seg.intersects(allb):
                    r5 = rng(ida, "trk")
                    m3 = (ma + mb) / 2 + np.array([r5.uniform(-2, 2), r5.uniform(-2, 2)])
                    q6 = free(LineString([ma, m3, mb]).buffer(.7))
                    if q6 is not None:
                        plan["paths"].append({"poly": q6, "mat": "soil", "dz": .095})

    # fenced side plots with a shed: longest free wall with open grass in front
    for bid in PLOT_OF:
        b = D.by_id[bid]
        ring = _ccw(b["ring"]); rev = ring is not b["ring"]
        ws = _walls(b["ring"], b.get("holes") or [], b.z0, b.z1)
        E = b.get("edges") or []
        best = None
        for i, w in enumerate(ws):
            e = E[(len(E) - 1 - i) % len(E)] if rev and E else (E[i] if i < len(E) else {})
            if e.get("party", 0) > .5 or w.L < 9:
                continue
            nrm = np.array(w.n); mid = (np.array(w.p[:2]) + np.array(w.q[:2])) / 2 + nrm * 3.5
            if roadpoly.contains(Point(mid)) or allb.contains(Point(mid)):
                continue
            if best is None or w.L > best[1].L:
                best = (i, w)
        if best is None:
            continue
        i, w = best
        r7 = rng(bid, "plot")
        nrm = np.array(w.n); p0 = np.array(w.p[:2]); d = np.array(w.d[:2])
        u0 = r7.uniform(.3, max(.4, w.L - 10.5)); Lp = r7.uniform(8.5, min(11.5, w.L - u0)); dep = r7.uniform(4.5, 5.5)
        rect = Polygon([p0 + d * u0 + nrm * .2, p0 + d * (u0 + Lp) + nrm * .2,
                        p0 + d * (u0 + Lp) + nrm * dep, p0 + d * u0 + nrm * dep]).intersection(box)
        plan["plots"].append({"wall": w, "u0": u0, "L": Lp, "dep": dep, "rect": rect, "bid": bid})
        for k in range(2):
            sp = p0 + d * (u0 + r7.uniform(1.5, Lp - 1.5)) + nrm * r7.uniform(1.5, dep - 1)
            plan["shrubs"].append((sp[0], sp[1], r7.uniform(.8, 1.25)))

    # clothes line along one long door wall
    if LINE_OF in plan["aprons"]:
        A = plan["aprons"][LINE_OF]
        w = A["wall"]
        if w.L > 12:
            u1, u2 = w.L * .12, w.L * .12 + 6.0
            off = A["depth"] - .7
            plan["line"] = {"u1": u1, "u2": u2, "off": off, "apron": A}

    # a bench at the wood edge, facing back over the yards
    if plan["bench"] is None and wood is not None and not wood.is_empty:
        c = Point(7118, -513)
        wparts = [g for g in getattr(wood, "geoms", [wood]) if g.geom_type == "Polygon"]
        if wparts:
            ext = max(wparts, key=lambda g: g.length).exterior
            p = ext.interpolate(ext.project(c))
            inward = np.array(wood.representative_point().coords[0]) - np.array(p.coords[0])
            inward /= np.hypot(*inward) or 1
            bp = np.array(p.coords[0]) + inward * 2.0
            plan["bench"] = (bp[0], bp[1], math.degrees(math.atan2(-inward[1], -inward[0])))

    # mapped trees: nothing parks, bins or stands within a trunk's reach
    bx0, by0, bx1, by1 = box.bounds
    trees = [(p["x"], p["y"]) for p in D.points.get("tree", [])
             if bx0 - 8 < p["x"] < bx1 + 8 and by0 - 8 < p["y"] < by1 + 8]

    def clear_of_trees(x, y, rad):
        return all((x - tx) ** 2 + (y - ty) ** 2 > rad * rad for tx, ty in trees)

    # cars nose-in at the doors
    for bid, A in plan["aprons"].items():
        r8 = rng(bid, "cars")
        w = A["wall"]; ndoor = max(1, round(w.L / 3.2))
        ncar = r8.randint(0, min(ndoor, max(1, int(w.L / 7))))
        bays = r8.sample(range(ndoor), ncar) if ncar else []
        for k in bays:
            u = (k + .5) * w.L / ndoor
            pos = A["p0"] + A["d"] * u + A["n"] * (A["depth"] - .9)
            if roadpoly.contains(Point(pos)) or R.in_lane(pos[0], pos[1]):
                continue
            if not clear_of_trees(pos[0], pos[1], 2.6):
                continue
            if plan["line"] and plan["line"]["apron"] is A and plan["line"]["u1"] - 1 < u < plan["line"]["u2"] + 1:
                continue
            plan["cars"].append((pos[0], pos[1], math.degrees(math.atan2(-A["n"][1], -A["n"][0])), r8.choice(CAR_MODEL)))
    # bins at the ends of the door walls of some rows
    for bid in BIN_AT:
        A = plan["aprons"].get(bid)
        if not A:
            continue
        w = A["wall"]; r9 = rng(bid, "bin")
        side = r9.choice([-1.1, w.L + 1.1])
        pos = A["p0"] + A["d"] * side + A["n"] * 1.4
        if not roadpoly.contains(Point(pos)) and not allb.contains(Point(pos)) and clear_of_trees(pos[0], pos[1], 1.6):
            plan["bins"].append((pos[0], pos[1], math.degrees(math.atan2(A["n"][1], A["n"][0])) + 180))
            for k in range(r9.randint(0, 2)):
                g2 = pos + np.array([r9.uniform(-1, 1), r9.uniform(-1, 1)])
                if R.in_lane(g2[0], g2[1], .4):
                    g2 = pos - A["n"] * .8            # keep bags off the road, toward the garages
                if not R.in_lane(g2[0], g2[1], .3):
                    plan["bags"].append((g2[0], g2[1], r9.uniform(0, 360)))
    # waste containers by the road where there is shoulder
    seen = 0
    for g, wd, rec in drive:
        for s in np.arange(8, g.length - 6, 14.0):
            c = np.array(g.interpolate(s).coords[0][:2]); t = np.array(g.interpolate(min(g.length, s + 1)).coords[0][:2]) - c
            t /= np.hypot(*t) or 1
            nrm = np.array([t[1], -t[0]])
            for sgn in (1, -1):
                pos = c + nrm * sgn * (wd / 2 + 2.6)
                if seen >= 2 or roadpoly.contains(Point(pos)) or allb.contains(Point(pos)) or R.in_lane(*pos):
                    continue
                if not box.contains(Point(pos)):
                    continue
                plan["containers"].append((pos[0], pos[1], math.degrees(math.atan2(t[1], t[0]))))
                seen += 1
    _PLAN = plan
    return plan


# ---------------------------------------------------------------- geometry
def build(cell, m, lod):
    if lod:                                    # lod 1: nothing, the boxes carry the silhouette
        return
    plan = _plan()
    box = cell_box(cell)

    for A in plan["aprons"].values():
        m.drape(A["mat"], A["poly"], .11, 2.0, color=A["color"])   # over the terrain's yard patches (+.08)
    for P in plan["paths"]:
        m.drape(P["mat"], P["poly"], P["dz"], 2.0)

    for pl in plan["plots"]:
        _fence(m, pl, box)
        _shed(m, pl)

    L = plan["line"]
    if L:
        A = L["apron"]; w = A["wall"]
        zbase = ground(*A["p0"])
        for u in (L["u1"], L["u2"]):
            p = A["p0"] + A["d"] * u + A["n"] * L["off"]
            zg = ground(p[0], p[1])
            m.tube("metal_dark", [(p[0], p[1], zg), (p[0], p[1], zg + 2.4)], .04, 5, "#565a5c")
        a = A["p0"] + A["d"] * L["u1"] + A["n"] * L["off"]
        b = A["p0"] + A["d"] * L["u2"] + A["n"] * L["off"]
        za, zb = ground(*a) + 2.28, ground(*b) + 2.28
        m.tube("metal", [(a[0], a[1], za), (b[0], b[1], zb)], .018, 3, "#6f7270")
        r10 = rng(LINE_OF, "laundry")
        ang = math.degrees(math.atan2(b[1] - a[1], b[0] - a[0]))
        for k in range(4):
            t = .14 + .24 * k + r10.uniform(-.04, .04)
            p = a + (b - a) * t
            zt = za + (zb - za) * t
            hgt = r10.uniform(.55, .85); wd = r10.uniform(.36, .55)
            col = r10.choice(["#c9c4b6", "#93a2a8", "#a56a52", "#d8d4c8", "#77808a", "#b3ac9c"])
            # hung across the line, each with its own twist: cloth, not a poster on the door
            m.box("fabric", (p[0], p[1], zt - hgt / 2 - .04), (wd, .025, hgt), ang + r10.uniform(-55, 55), col)
            if r10.random() < .5:   # a pegged towel below, half again as long
                h2 = hgt * r10.uniform(1.2, 1.5)
                m.box("fabric", (p[0], p[1], zt - h2 / 2 - .04), (wd * .8, .02, h2), ang + r10.uniform(-45, 45),
                      r10.choice(["#c4beb0", "#8d9aa0", "#cdd3d2"]))


def _fence(m, pl, box):
    """Low wire fence on three sides of a side plot: steel posts, two barbed wires, one plain."""
    w = pl["wall"]; p0 = np.array(w.p[:2]); d = np.array(w.d[:2]); nrm = np.array(w.n)
    u0, Lp, dep = pl["u0"], pl["L"], pl["dep"]
    corners = [p0 + d * u0 + nrm * .2, p0 + d * (u0 + Lp) + nrm * .2,
               p0 + d * (u0 + Lp) + nrm * dep, p0 + d * u0 + nrm * dep]
    runs = [(corners[3], corners[2]), (corners[2], corners[1])]      # outer + two ends (wall side open)
    r11 = rng(pl["bid"], "fence")
    col = r11.choice(["#6a6d66", "#5f6259", "#747064"])
    for a, b in runs:
        seg = np.hypot(*(b - a)); nstep = max(2, int(seg / 2.4)); step = seg / nstep
        za, zb = ground(*a), ground(*b)
        for k in range(nstep + 1):
            t = k / nstep; p = a + (b - a) * t; zg = za + (zb - za) * t
            m.tube("metal_dark", [(p[0], p[1], zg - .05), (p[0], p[1], zg + 1.15)], .032, 5, "#5c5f5a")
        for hgt, rad in ((1.1, .014), (.68, .012), (.32, .012)):
            m.tube("metal", [(a[0], a[1], za + hgt), (b[0], b[1], zb + hgt)], rad, 3, col)


def _shed(m, pl):
    """Small mono-roof shed in a plot: plastered box, sheet roof leaning to the back."""
    w = pl["wall"]; p0 = np.array(w.p[:2]); d = np.array(w.d[:2]); nrm = np.array(w.n)
    r12 = rng(pl["bid"], "shed")
    u = pl["u0"] + r12.uniform(1.2, max(1.3, pl["L"] - 4.2))
    c = p0 + d * (u + 1.3) + nrm * (pl["dep"] - 1.4)
    ang = math.degrees(math.atan2(d[1], d[0]))
    L, W, H = 2.7, 2.3, 2.15
    ca, sa = math.cos(math.radians(ang)), math.sin(math.radians(ang))
    def loc(uu, vv):
        return (c[0] + uu * ca - vv * sa, c[1] + uu * sa + vv * ca)
    zg = min(ground(*loc(-L / 2, -W / 2)), ground(*loc(L / 2, W / 2)))
    rise = .35
    ring = [loc(-L / 2, -W / 2), loc(L / 2, -W / 2), loc(L / 2, W / 2), loc(-L / 2, W / 2)]
    m.prism("plaster", ring, zg - .1, zg + H, color=r12.choice(["#b5b1a4", "#aca89c", "#bcb7aa"]))
    # lean-to sheet roof: high at the wall side, low at the back
    h1, h2 = zg + H + rise, zg + H
    m.quad("roof_metal", (*loc(-L / 2 - .15, -W / 2 - .15), h2), (*loc(L / 2 + .15, -W / 2 - .15), h2),
           (*loc(L / 2 + .15, W / 2 + .15), h1), (*loc(-L / 2 - .15, W / 2 + .15), h1), "#6f7a76")
    m.tri("plaster", [(*loc(-L / 2, -W / 2), zg + H), (*loc(L / 2, -W / 2), zg + H), (*loc(L / 2, -W / 2), h2)], None, "#a9a59b")
    m.tri("plaster", [(*loc(-L / 2, W / 2), zg + H), (*loc(L / 2, W / 2), zg + H), (*loc(-L / 2, W / 2), h1)], None, "#a9a59b")


# ---------------------------------------------------------------- props
def _z(x, y, on_apron=False):
    """Prop height: over my aprons (+.11) and the terrain's yard patches (+.08)."""
    srf = surfaces("c44_05")
    if not on_apron:
        for cls in ("pavement",):
            g = srf.get(cls)
            if g is not None and not g.is_empty and g.contains(Point(x, y)):
                return ground(x, y) + .15
    return ground(x, y) + (.13 if on_apron else .10)


def place(cell):
    plan = _plan()
    for x, y, rot, model in plan["cars"]:
        yield "vehicles/" + model, x, y, _z(x, y, True), rot, 1.0
    for x, y, rot in plan["bins"]:
        yield "furniture/bin_steel", x, y, _z(x, y), rot, 1.0
    for x, y, rot in plan["bags"]:
        yield "furniture/trashbag", x, y, _z(x, y), rot, 1.0
    for x, y, rot in plan["containers"]:
        yield "furniture/container", x, y, _z(x, y), rot, 1.0
    for x, y, sc in plan["shrubs"]:
        yield "trees/shrub", x, y, _z(x, y), (x * 37 + y * 13) % 360, sc
    if plan["bench"]:
        x, y, rot = plan["bench"]
        yield "furniture/bench_iron", x, y, _z(x, y), rot, 1.0