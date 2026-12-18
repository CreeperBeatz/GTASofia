"""c47_15: a villa quarter on numbered streets (512-та, 513-та, 525-та, ул. Владимир Минков-Лотко),
south of the school. One-floor and two-floor houses of the 1950s-2000s with deep gardens,
garage sheds behind, a school to the south and one shop. What the shared modules leave empty:
the garden fences and gates that face the street, the worn paths from gate to front door,
gravel drives to the garage sheds, clothes lines, a few hedges, and the school yard
(fence, walk, flag pole, benches, bike rack, swing and slide).

Heights everywhere from ground(x, y); nothing in the traffic lanes (R.in_lane)."""
import math
import numpy as np
import shapely
from shapely.geometry import Polygon, LineString, Point
from ks import D, ground, rng, surfaces, cell_box, kit
from ks import roads as R

# ------------------------------------------------------------------ palette
PANEL = ["#a9a59c", "#b5b1a8", "#9d9a92", "#bcb8ae", "#a4a099", "#8fa08f"]     # precast garden slabs, a few green
BRICKW = ["#a87e64", "#9e755c", "#96705a", "#ab8268"]
WOOD = ["#8a7a68", "#9a8a72", "#7a6a56", "#a09078"]
METAL = "#5d666c"
POST = "#b0aca3"
FENCE_H = dict(panel=1.7, mesh=1.6, wood=1.55, brick=1.45)


def _lerp(a, b, t):
    return (a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t)


def _post(m, p, h, z, col=POST, w=.13):
    if _HS is not None and _HS.distance(Point(*p)) < .12: return
    m.box("concrete", (p[0], p[1], z + h / 2 - .05), (w, w, h), 0, col)


def _rail(m, a, b, z, h, r=.022):
    m.tube("metal", [(a[0], a[1], z + h), (b[0], b[1], z + h)], r, 4, METAL)


def _clip(a, b):
    """Clip the segment a→b to the cell box; returns (a', b') or None if fully outside."""
    g = LineString([a, b]).intersection(CB)
    if g.is_empty: return None
    if g.geom_type == "LineString": return g.coords[0], g.coords[-1]
    if g.geom_type == "MultiLineString":
        best = max(g.geoms, key=lambda s: s.length)
        return best.coords[0], best.coords[-1] if best.length > .3 else None
    return None


def _fence_run(m, a, b, style, r, lod, h=None):
    """One straight fence run from a to b (x, y), clipped to the cell and around buildings."""
    cl = _clip(a, b)
    if cl is None: return
    a, b = cl
    if _HS is not None:
        g = LineString([a, b]).difference(_HS.buffer(.06))
        pieces = list(g.geoms) if g.geom_type.startswith("Multi") else ([g] if not g.is_empty else [])
    else:
        pieces = [LineString([a, b])]
    for pc in pieces:
        if pc.is_empty or pc.geom_type != "LineString" or pc.length < .4: continue
        _fence_piece(m, pc.coords[0], pc.coords[-1], style, r, lod, h)


def _fence_piece(m, a, b, style, r, lod, h):
    """Draw one fence segment; z from ground at each end."""
    h = h or FENCE_H[style]
    L = math.dist(a, b)
    if L < .4: return
    n = max(1, round(L / 2.3)); seg = L / n
    col = r.choice(PANEL) if style == "panel" else r.choice(WOOD) if style == "wood" else r.choice(BRICKW)
    za, zb = ground(*a), ground(*b)
    if style == "mesh":
        np_ = max(1, round(L / 2.4))
        for k in range(np_ + 1):
            p = _lerp(a, b, k / np_); _post(m, p, h, ground(*p), "#8b8e91", .07)
        for k in range(np_):
            p0 = _lerp(a, b, k / np_); p1 = _lerp(a, b, (k + 1) / np_)
            for f in (.5, .85, 1.0):
                _rail(m, p0, p1, ground(*p0), h * f)
        return
    for k in range(n):
        p0 = _lerp(a, b, (k + .03) / n); p1 = _lerp(a, b, (k + .97) / n)
        z0, z1 = ground(*p0), ground(*p1)
        if style == "panel":
            m.quad("concrete", (*p0, z0 - .05), (*p1, z1 - .05), (*p1, z1 + h), (*p0, z0 + h), col)
            if lod == 0 and k % 2 == 0:
                pk = _lerp(a, b, k / n); _post(m, pk, h + .1, ground(*pk))
        elif style == "wood":
            m.quad("wood", (*p0, z0 - .05), (*p1, z1 - .05), (*p1, z1 + h), (*p0, z0 + h), col)
            if lod == 0: _post(m, p0, h + .12, z0)
        else:                                                            # brick wall with a coping
            m.quad("brick", (*p0, z0 - .05), (*p1, z1 - .05), (*p1, z1 + h), (*p0, z0 + h), col)
            if lod == 0:
                m.quad("concrete", (*p0, z0 + h), (*p1, z1 + h), (*p1, z1 + h + .07), (*p0, z0 + h + .07), "#b3aea5")
    if lod == 0:
        _post(m, b, h + .1, zb)


def _gate(m, p, ang, lod):
    """Two posts and a closed metal gate leaf across an opening at p, fence direction ang (deg)."""
    d = (math.cos(math.radians(ang)), math.sin(math.radians(ang)))
    n = (-d[1], d[0])
    posts = [(p[0] + n[0] * s * .95, p[1] + n[1] * s * .95) for s in (-1, 1)]
    if any(not CB.contains(Point(*q)) for q in posts): return
    if _HS is not None and any(_HS.distance(Point(*q)) < .15 for q in posts): return
    for q in posts:
        _post(m, q, 1.85, ground(*q), POST, .15)
    if lod == 0:
        a = (p[0] - n[0] * .9, p[1] - n[1] * .9); b = (p[0] + n[0] * .9, p[1] + n[1] * .9)
        z = ground(*a)
        m.quad("metal", (*a, z + .05), (*b, z + .05), (*b, z + 1.25), (*a, z + 1.25), METAL)


# ------------------------------------------------------------------ house plots
def _lane_d_at(x0, y0, nx, ny, lim=40.0):
    """Distance from (x0, y0) outward along (nx, ny) to the near edge of the roadway, or None."""
    prev, o = 0.0, .5
    while o <= lim:
        if R.in_lane(x0 + nx * o, y0 + ny * o, 0):
            lo, hi = prev, o
            for _ in range(8):
                mid = (lo + hi) / 2
                if R.in_lane(x0 + nx * mid, y0 + ny * mid, 0): hi = mid
                else: lo = mid
            return hi
        prev, o = o, o + .5
    return None


def _lane_d(p, q, nx, ny, n=5):
    """Worst-case (smallest) distance from the wall line p→q to the roadway along the normal."""
    best = None
    for k in range(n + 1):
        t = k / n
        d = _lane_d_at(p[0] + (q[0] - p[0]) * t, p[1] + (q[1] - p[1]) * t, nx, ny)
        if d is not None and (best is None or d < best): best = d
    return best


def _front_edge(b):
    """(road_dist, edge record) of the edge that faces a street, or None."""
    best = None
    for e in b.get("edges") or []:
        rd = e.get("road_dist")
        if rd is None or e.get("party", 0) > .5: continue
        if 4.5 <= rd <= 18 and (best is None or rd < best[0]): best = (rd, e)
    return best


def _house_fence(m, b, lod):
    fe = _front_edge(b)
    if fe is None: return
    rd, e = fe
    i = e["i"]; ring = b["ring"]; p = ring[i]; q = ring[(i + 1) % len(ring)]
    nx, ny = e["normal"]
    ld = _lane_d(p, q, nx, ny)
    d = (ld - 1.2) if ld is not None else rd - 3.0
    if d < 2.0: return
    a = (p[0] + nx * d, p[1] + ny * d); bq = (q[0] + nx * d, q[1] + ny * d)
    if R.in_lane((a[0] + bq[0]) / 2, (a[1] + bq[1]) / 2, .3): return
    r = rng(b["id"], "fence")
    style = r.choices(["panel", "mesh", "wood", "brick", "hedge"], [.34, .26, .16, .14, .10])[0]
    L = math.dist(p, q)
    ang = math.degrees(math.atan2(q[1] - p[1], q[0] - p[0]))
    # gate where the front door is
    du = L / 2
    ent = [en for en in b.get("entrances") or [] if en.get("edge") == i]
    if ent: du = float(ent[0].get("at", L / 2))
    elif (b.main_edge() or {}).get("i") == i: du = L / 2
    du = max(1.4, min(L - 1.4, du))
    gw = 1.0
    gu0, gu1 = du - gw, du + gw
    t0, t1 = gu0 / L, gu1 / L
    # gate centre in world
    gmid = _lerp(a, bq, du / L)
    if not lod:
        if style == "hedge":
            hs2 = _HS.buffer(.45) if _HS is not None else None
            for (s0, s1) in ((0.0, t0), (t1, 1.0)):
                p0 = _lerp(a, bq, s0); p1 = _lerp(a, bq, s1)
                seg = LineString([p0, p1]).intersection(CB)
                if seg.is_empty: continue
                if hs2 is not None: seg = seg.difference(hs2)
                pieces = list(seg.geoms) if seg.geom_type.startswith("Multi") else ([seg] if not seg.is_empty else [])
                for pc in pieces:
                    if pc.is_empty or pc.geom_type != "LineString" or pc.length < 1: continue
                    pts = [pc.coords[0], pc.coords[-1]]
                    zz = [ground(*p) - .05 for p in pts]
                    kit.hedge(m, pts, zz, 1.15, lod, rng(b["id"], "hedge"), .3)
        else:
            for (s0, s1) in ((0.0, t0), (t1, 1.0)):
                p0 = _lerp(a, bq, s0); p1 = _lerp(a, bq, s1)
                _fence_run(m, p0, p1, style, r, lod)
            if lod == 0: _gate(m, gmid, ang, lod)
        # side returns towards the house, short
        rs = style if style in FENCE_H else "mesh"
        for (c0, c1) in ((a, p), (bq, q)):
            rl = math.dist(c0, c1)
            if rl > 2.2 and rl < 8:
                _fence_run(m, c0, c1, rs, r, lod, min(FENCE_H[rs], 1.6))
    # worn path gate -> front door
    door = (p[0] + (q[0] - p[0]) * du / L, p[1] + (q[1] - p[1]) * du / L)
    g0 = (gmid[0] - nx * .4, gmid[1] - ny * .4)
    ln = LineString([g0, door])
    g = ln.buffer(.55, cap_style=2).intersection(CB)
    if g.area > .5:
        m.drape("paving", g, .09, 2 if lod == 0 else 4, "#c9c5bb")


# ------------------------------------------------------------------ garage drives
def _drives(m, blds, lod):
    for b in blds:
        if b["kind"] not in ("utility", "service"): continue
        best = None
        for e in b.get("edges") or []:
            rd = e.get("road_dist")
            if rd is None or e.get("party", 0) > .5: continue
            if rd < 30 and (best is None or rd < best[0]): best = (rd, e)
        if best is None: continue
        rd, e = best
        i = e["i"]; ring = b["ring"]; p = ring[i]; q = ring[(i + 1) % len(ring)]
        nx, ny = e["normal"]; cx, cy = b["centre"]
        mx, my = (p[0] + q[0]) / 2, (p[1] + q[1]) / 2
        ld = _lane_d_at(mx, my, nx, ny)
        s = (ld - .6) if ld is not None else min(rd - 3.0, 12)
        if s < 1.0: continue
        a = (mx + nx * s, my + ny * s)
        if R.in_lane(a[0], a[1], .3): continue
        r = rng(b["id"], "drive")
        ln = LineString([a, (cx, cy)]).buffer(1.25, cap_style=2).intersection(CB)
        ln = ln.difference(_BUILD)
        if ln.area > 1:
            m.drape("gravel", ln, .05, 2 if lod == 0 else 4, "#b9b5ac" if r.random() < .5 else "#aca79c")


# ------------------------------------------------------------------ clothes lines, hedges
def _yards(m, blds, lod):
    if lod: return
    for b in blds:
        if b["kind"] not in ("house", "yes"): continue
        r = rng(b["id"], "yard")
        if r.random() > .3: continue
        fe = _front_edge(b)
        if fe is None: continue
        i0 = fe[1]["i"]; ring = b["ring"]; n = len(ring)
        sides = [e for e in b.get("edges") or [] if e.get("party", 0) <= .5 and e["i"] in ((i0 + 1) % n, (i0 - 1) % n) and e["len"] > 5]
        if not sides: continue
        e = r.choice(sides); i = e["i"]
        p = ring[i]; q = ring[(i + 1) % n]
        nx, ny = e["normal"]
        m1 = ((p[0] + q[0]) / 2, (p[1] + q[1]) / 2)
        a = (m1[0] + nx * 1.3, m1[1] + ny * 1.3)
        ang = math.atan2(q[1] - p[1], q[0] - p[0])
        u = (math.cos(ang), math.sin(ang))
        p0 = (a[0] - u[0] * 1.6, a[1] - u[1] * 1.6); p1 = (a[0] + u[0] * 1.6, a[1] + u[1] * 1.6)
        if any(_BUILD.contains(Point(*p)) for p in (p0, p1)): continue
        if R.in_lane(*p0, .3) or R.in_lane(*p1, .3): continue
        if not (CB.contains(Point(*p0)) and CB.contains(Point(*p1))): continue
        z0 = ground(*p0); z1 = ground(*p1)
        m.box("metal", (p0[0], p0[1], z0 + 1.1), (.06, .06, 2.2), 0, "#7d8288")
        m.box("metal", (p1[0], p1[1], z1 + 1.1), (.06, .06, 2.2), 0, "#7d8288")
        m.tube("rail", [(p0[0], p0[1], z0 + 2.15), (p1[0], p1[1], z1 + 2.15)], .012, 4, "#c9c5bb")
        if r.random() < .5:                                            # a sheet or two hanging
            t = r.uniform(.3, .7); hx = p0[0] + (p1[0] - p0[0]) * t; hy = p0[1] + (p1[1] - p0[1]) * t
            hz = z0 + (z1 - z0) * t + 2.1
            m.quad("fabric", (hx - .35, hy, hz), (hx + .35, hy, hz), (hx + .33, hy, hz - .8), (hx - .33, hy, hz - .8), r.choice(["#d8d4c6", "#b9cfb4", "#c7d3dc"]))


# ------------------------------------------------------------------ school yard
def _school(m, b, lod):
    ring = b["ring"]; n = len(ring)
    edges = [e for e in b.get("edges") or [] if e.get("party", 0) <= .5 and (e.get("road_dist") or 99) <= 20]
    if not edges: return
    r = rng(b["id"], "school")
    front = None
    for e in edges:
        if front is None or e["road_dist"] < front[1]["road_dist"]: front = (None, e)
    for e in edges:
        i = e["i"]; p = ring[i]; q = ring[(i + 1) % n]
        nx, ny = e["normal"]; rd = e["road_dist"]
        ld = _lane_d(p, q, nx, ny)
        d = (ld - 1.2) if ld is not None else rd - 3.0
        if d < 3.0: continue
        a = (p[0] + nx * d, p[1] + ny * d); bq = (q[0] + nx * d, q[1] + ny * d)
        if R.in_lane((a[0] + bq[0]) / 2, (a[1] + bq[1]) / 2, .3): continue
        L = math.dist(p, q)
        if e is front[1]:
            du = max(2, min(L - 2, L / 2)); gw = 1.6
            gu0, gu1 = du - gw, du + gw
            if not lod:
                for (s0, s1) in ((0.0, gu0 / L), (gu1 / L, 1.0)):
                    _fence_run(m, _lerp(a, bq, s0), _lerp(a, bq, s1), "mesh", r, lod, 1.8)
                gmid = _lerp(a, bq, du / L)
                if lod == 0:
                    _gate(m, gmid, math.degrees(math.atan2(q[1] - p[1], q[0] - p[0])), lod)
                    _flag(m, gmid, (nx, ny), b)
            # walk inside the fence, along the yard
            wo = d - 1.6
            ln = LineString([(p[0] + nx * wo, p[1] + ny * wo), (q[0] + nx * wo, q[1] + ny * wo)])
            g = ln.buffer(.9, cap_style=2).intersection(CB).difference(_BUILD)
            if g.area > 1: m.drape("paving", g, .09, 2, "#c9c5bb")
        else:
            if not lod: _fence_run(m, a, bq, "mesh", r, lod, 1.8)


def _flag(m, gmid, n, b):
    """A flag pole at the school gate with the tricolour: white / green / red."""
    x = gmid[0] - n[0] * 3.0; y = gmid[1] - n[1] * 3.0
    if _BUILD.contains(Point(x, y)) or R.in_lane(x, y, .3): return
    if _HS is not None and _HS.distance(Point(x, y)) < .5: return
    z = ground(x, y)
    m.tube("metal", [(x, y, z), (x, y, z + 9)], .06, 6, "#b9b5ac")
    m.box("concrete", (x, y, z + .25), (.5, .5, .5), 0, "#b3aea5")
    # flag hangs to the side opposite the road, three stripes
    d = (-n[0], -n[1]); w = 1.5
    a = (x + d[0] * .06, y + d[1] * .06)
    for k, (c, z0, z1) in enumerate((("#e8e6e0", 7.6, 8.4), ("#3f7d4e", 8.4, 9.0), ("#b23a30", 9.0, 9.6))):
        m.quad("fabric", (*a, z + z0), (a[0] + d[0] * w, a[1] + d[1] * w, z + z0),
               (a[0] + d[0] * w, a[1] + d[1] * w, z + z1), (*a, z + z1), c)


# ------------------------------------------------------------------ spots for props
def _spots(b):
    """(bench1, bench2, bike, bin, swing, slide) in the school yard strip between wall and fence."""
    ring = b["ring"]; n = len(ring)
    edges = [e for e in b.get("edges") or [] if e.get("party", 0) <= .5 and (e.get("road_dist") or 99) <= 20]
    front = min(edges, key=lambda e: e["road_dist"]) if edges else None
    if front is None: return None
    i = front["i"]; p = ring[i]; q = ring[(i + 1) % n]
    nx, ny = front["normal"]; L = math.dist(p, q)
    u = ((q[0] - p[0]) / L, (q[1] - p[1]) / L)
    ld = _lane_d(p, q, nx, ny)
    rd = front["road_dist"] or 14
    d = (ld - 1.2) if ld is not None else rd - 3.0
    if d < 6: return None
    at = lambda t, o: (p[0] + u[0] * L * t + nx * o, p[1] + u[1] * L * t + ny * o)
    rot = math.degrees(math.atan2(u[1], u[0]))               # props' long axis parallel to the fence
    return [at(.20, d - 1.1), at(.80, d - 1.1), at(.40, d - 1.2), at(.60, d - 1.5), at(.30, 5.0), at(.66, 5.0)], rot


# ------------------------------------------------------------------ build / place
CB = None
_BUILD = None
_HS = None


def _build_shapes(cell):
    global CB, _BUILD, _HS
    CB = cell_box(cell)
    blds = list(D.in_cell("buildings", cell))
    _BUILD = shapely.unary_union([Polygon(b["ring"]) for b in blds])
    near = CB.buffer(30)
    _HS = shapely.union_all([b.poly().buffer(-.3) for b in D.buildings if b.poly().intersects(near)] or [shapely.Point(1e9, 1e9)])
    return blds


def build(cell, m, lod):
    blds = _build_shapes(cell)
    for b in blds:
        if b["kind"] in ("house", "yes", "apartments") and (b.get("levels") or 1) <= 3:
            _house_fence(m, b, lod)
    _drives(m, blds, lod)
    _yards(m, blds, lod)
    for b in blds:
        if b["kind"] == "school": _school(m, b, lod)


def place(cell):
    blds = _build_shapes(cell)
    for b in blds:
        if b["kind"] != "school": continue
        sp = _spots(b)
        if sp is None: continue
        (b1, b2, bike, bin_, sw, sl), rot = sp
        z = lambda p: ground(*p) + .06
        ok = lambda p: (not _BUILD.contains(Point(*p))) and CB.contains(Point(*p)) and not R.in_lane(p[0], p[1], .5)
        for nm, p, ro in (("furniture/bench", b1, rot), ("furniture/bench", b2, rot),
                          ("furniture/bike_rack", bike, rot - 90), ("furniture/bin_steel", bin_, 0),
                          ("furniture/swing", sw, rot), ("furniture/slide", sl, rot)):
            if ok(p): yield nm, p[0], p[1], z(p), ro, 1.0