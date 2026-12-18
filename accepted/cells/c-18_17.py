"""Cell c-18_17, Suhodol centre: villa streets of the old village.
Garden fences with gates and worn paths along Градина and Банска Бистрица, the yard of
ОУ "Христо Ботев" (fence, main gate, paved walk, flower beds, flagpole), clothes lines
in the back gardens, worn corners, benches and bins. Heights from ground(x, y).
Lod 0 only (lod 1 draws nothing, the fences are too thin to read from 700 m)."""
import math
import numpy as np
import shapely
from shapely.geometry import LineString, Point, Polygon, box as sbox
from ks import D, ground, rng, surfaces
from ks import roads as R

# ---- named sizes (m) ----
PW_SHEET, PW_POST = 2.6, 2.8       # fence panel / post spacing
H_SHEET, H_WIRE, H_BRICK = 1.8, 1.7, 0.5
H_SCHOOL = 1.9                     # school yard fence
GATE_W, SCHOOL_GATE = 2.4, 3.6
PATH_W, SCHOOL_PATH_W = 1.2, 2.0
Z_PATH, Z_SLAB = 0.075, 0.09       # worn path / paved walk above ground
FENCE_MIN, FENCE_MAX = 4.6, 8.0    # fence line distance from road centre
NO_FENCE_BELOW = 5.6               # houses this close to the road open onto the pavement
FLAG_H = 8.5

SHEET = ["#8d8578", "#7f5638", "#6e7d84", "#94897b", "#7c6a54", "#5d666c"]   # rusted / faded sheet
PLANK = ["#8a6a42", "#7a5c3a", "#96705a", "#6b4a33"]
CONC, BRICKC, WIREC = "#a8a49a", "#a87e64", "#565b5f"
POSTC = "#8f8a80"                        # weathered concrete posts, not bright white
GREENS = ["#557d49", "#4c6e42", "#5d7060", "#6a7a45"]
CLOTH = ["#c8d3d6", "#d6c8c8", "#cfd6c8", "#e0d8c0", "#b9c2b0"]

_ROADL = {}
def _road_line(name):
    if name not in _ROADL:
        _ROADL[name] = [LineString([p[:2] for p in r["pts"]]) for r in D.roads
                        if (r.get("tags") or {}).get("name") == name and len(r.get("pts", [])) > 1]
    return _ROADL[name]

def _n(v):
    v = np.asarray(v, float); L = math.hypot(*v) or 1.0
    return (v[0] / L, v[1] / L)

def _tangent(line, s):
    s2 = min(s + 0.6, line.length); s1 = max(s - 0.6, 0.0)
    a, b = line.interpolate(s1), line.interpolate(s2)
    return _n((b.x - a.x, b.y - a.y))

# ---------------------------------------------------------------- fence pieces
def _post(m, p, zg, h, w=0.10, col=POSTC):
    m.box("concrete", (p[0], p[1], zg + h / 2), (w, w, h), color=col)

def _rails(m, p1, p2, zg, v0, v1):
    for v in (v0, (v0 + v1) / 2, v1):
        m.tube("metal_dark", [(p1[0], p1[1], zg + v), (p2[0], p2[1], zg + v)], 0.028, 4)

def _panel(m, p1, p2, kind, r):
    ang = math.degrees(math.atan2(p2[1] - p1[1], p2[0] - p1[0]))
    L = math.dist(p1, p2)
    uc = ((p1[0] + p2[0]) / 2, (p1[1] + p2[1]) / 2)
    zg = ground(*uc)
    if kind == "sheet":
        m.box("metal", (uc[0], uc[1], zg + H_SHEET / 2 - .02), (L, .05, H_SHEET), rot=ang, color=r.choice(SHEET))
    elif kind == "plank":
        m.box("wood", (uc[0], uc[1], zg + (H_SHEET - .1) / 2 - .02), (L, .06, H_SHEET - .1), rot=ang, color=r.choice(PLANK))
    elif kind == "bricklow":
        m.box("brick", (uc[0], uc[1], zg + H_BRICK / 2), (L, .24, H_BRICK), rot=ang, color=BRICKC)
        _rails(m, p1, p2, zg, H_BRICK + .1, H_WIRE + H_BRICK - .1)
        _post(m, p1, zg, H_WIRE + H_BRICK)
    else:                                                  # wire on posts, low curb underneath
        m.box("concrete", (uc[0], uc[1], zg + .10), (L - .05, .15, .20), rot=ang, color="#9b968c")
        _rails(m, p1, p2, zg, .5, H_WIRE)
        _post(m, p1, zg, H_WIRE)

def _fence_run(m, X, u0, u1, gaps, kind, r, bad, placed=None, dedup=0.0, gh=None):
    """Panels along X(u) for u0..u1, leaving gaps open; gate posts at the gap edges."""
    step = PW_POST if kind in ("wire", "bricklow") else PW_SHEET
    u = u0
    while u < u1 - .4:
        a, b = u, min(u + step, u1)
        uc = (a + b) / 2
        if not any(a < g1 and b > g0 for g0, g1 in gaps):
            p1, p2 = X(a), X(b)
            ok = not bad(p1) and not bad(p2)
            if ok and placed is not None:
                c = X(uc)
                ok = all(math.dist(c, q) > dedup for q in placed)
                if ok: placed.append(c)
            if ok: _panel(m, p1, p2, kind, r)
        u += step
    for g0, g1 in gaps:
        for gu in (g0, g1):
            p = X(gu)
            if not bad(p): _post(m, p, ground(*p), gh or H_WIRE + .15, .12)

# ---------------------------------------------------------------- houses
def _house_streets(m, b, bad, r, placed):
    es = [e for e in b["edges"] if e.get("road") and e["party"] < .5]
    if not es: return
    e = min(es, key=lambda e: e["road_dist"])
    lines = _road_line(e["road"])
    if not lines: return
    ring = b["ring"]
    poly = shapely.Polygon(ring)
    line = min(lines, key=lambda L: L.distance(poly))
    p, q = ring[e["i"]], ring[(e["i"] + 1) % len(ring)]
    mid = ((p[0] + q[0]) / 2, (p[1] + q[1]) / 2)
    s = line.project(Point(mid))
    fp = line.interpolate(s)
    t = _tangent(line, s)
    nv = _n((mid[0] - fp.x, mid[1] - fp.y))
    X = lambda u, off: (fp.x + t[0] * u + nv[0] * off, fp.y + t[1] * u + nv[1] * off)
    us = [(v[0] - fp.x) * t[0] + (v[1] - fp.y) * t[1] for v in ring]
    u0, u1 = min(us) - 1.2, max(us) + 1.2
    door = (mid[0] - nv[0] * .4, mid[1] - nv[1] * .4)
    ug = (door[0] - fp.x) * t[0] + (door[1] - fp.y) * t[1]
    gaps = [(ug - GATE_W / 2, ug + GATE_W / 2)]
    sd = e["road_dist"]
    if sd >= NO_FENCE_BELOW:
        off = min(max(sd - 1.2, FENCE_MIN), FENCE_MAX)
        kind = r.choice(["sheet", "sheet", "plank", "wire", "bricklow", "wire"])
        _fence_run(m, lambda u: X(u, off), u0, u1, gaps, kind, r, bad, placed, .8)
    else:
        off = 4.2
    # worn path door -> gate (or pavement edge)
    a = (mid[0] - nv[0] * .2, mid[1] - nv[1] * .2)
    bpt = X(ug, off)
    jit = ((a[0] + bpt[0]) / 2 - nv[0] * .0 + t[0] * r.uniform(-.8, .8),
           (a[1] + bpt[1]) / 2 - nv[1] * .0 + t[1] * r.uniform(-.8, .8))
    _ribbon(m, [a, jit, bpt], PATH_W, "soil", Z_PATH, "#a5906f", bad)

def _ribbon(m, pts, w, mat, z, color, bad=None):
    if bad and any(bad(p) for p in pts): return
    m.ribbon(mat, pts, w, lambda xs, ys: ground(xs, ys) + z, color)

# ---------------------------------------------------------------- school yard
def _school_yard(m, cell, bad, r):
    rec = None
    for a in D.in_cell("areas", cell):
        if a["kind"] == "amenity=school": rec = a
    if rec is None: return
    g = shapely.Polygon(rec["ring"]).intersection(sbox(*D.cells[cell]["bounds"]))
    if g.is_empty: return
    if g.geom_type != "Polygon":
        g = max(g.geoms, key=lambda p: p.area)
    ext = list(g.exterior.coords)[:-1]
    b = D.by_id["w176526880"]
    e3 = b["edges"][3]
    p, q = b["ring"][3], b["ring"][0]
    ent = ((p[0] + q[0]) / 2 + e3["normal"][0] * .6, (p[1] + q[1]) / 2 + e3["normal"][1] * .6)
    bnd = shapely.Polygon(rec["ring"]).exterior          # the real yard boundary, not the clip
    G = bnd.interpolate(bnd.project(Point(ent)))
    G = (G.x, G.y)
    box = sbox(*D.cells[cell]["bounds"])
    # fence the real boundary edges, clipped to this cell (the seam stays open for the neighbour)
    ring = list(rec["ring"])
    for i in range(len(ring)):
        seg = LineString([ring[i], ring[(i + 1) % len(ring)]]).intersection(box)
        if seg.is_empty or seg.geom_type != "LineString" or seg.length < 1.5: continue
        cs = list(seg.coords)
        for j in range(len(cs) - 1):
            a_, b_ = cs[j], cs[j + 1]
            La = math.dist(a_, b_)
            if La < 1.0: continue
            t_ = _n((b_[0] - a_[0], b_[1] - a_[1]))
            X = lambda u: (a_[0] + t_[0] * u, a_[1] + t_[1] * u)
            gu = (G[0] - a_[0]) * t_[0] + (G[1] - a_[1]) * t_[1]
            gp = [(gu - SCHOOL_GATE / 2, gu + SCHOOL_GATE / 2)] if 0 < gu < La else []
            _fence_run(m, X, 0.0, La, gp, "bricklow", r, bad, None, 0, gh=H_SCHOOL)
    # paved walk gate -> entrance
    _ribbon(m, [G, ((G[0] + ent[0]) / 2, (G[1] + ent[1]) / 2), ent], SCHOOL_PATH_W, "paving_slab", Z_SLAB, None, None)
    # worn shortcut inside the yard, gate -> towards the pitches
    cen = g.centroid
    _ribbon(m, [G, (G[0] + (cen.x - G[0]) * .45, G[1] + (cen.y - G[1]) * .45)], 1.0, "soil", Z_PATH, "#a5906f", None)
    # flower beds flanking the walk near the entrance + flagpole (all outside the wall)
    n3 = e3["normal"]; t3 = (-n3[1], n3[0])
    for side in (1, -1):
        cx, cy = ent[0] + t3[0] * side * 3.4 + n3[0] * 1.6, ent[1] + t3[1] * side * 3.4 + n3[1] * 1.6
        if bad((cx, cy)): continue
        _bed(m, cx, cy, 3.6, 1.4, math.degrees(math.atan2(t3[1], t3[0])), r)
    fx, fy = ent[0] + t3[0] * 6.0 + n3[0] * 1.2, ent[1] + t3[1] * 6.0 + n3[1] * 1.2
    if not bad((fx, fy)):
        zg = ground(fx, fy)
        m.tube("metal", [(fx, fy, zg), (fx, fy, zg + FLAG_H)], .05, 6)
        for col, zz in (("#f0efe8", FLAG_H - .5), ("#5d9484", FLAG_H - .95), ("#a84a36", FLAG_H - 1.4)):
            a_ = (fx + .05 * n3[0], fy + .05 * n3[1], zg + zz)
            b_ = (fx - t3[0] * 1.8 + .05 * n3[0], fy - t3[1] * 1.8 + .05 * n3[1], zg + zz)
            c_ = (b_[0], b_[1], zg + zz - .45)
            d_ = (a_[0], a_[1], zg + zz - .45)
            m.quad("fabric", a_, b_, c_, d_, color=col)

def _bed(m, cx, cy, L, W, ang, r):
    a = math.radians(ang); t = (math.cos(a), math.sin(a)); n = (-t[1], t[0])
    ring = [(cx + t[0] * su * L / 2 + n[0] * sn * W / 2, cy + t[1] * su * L / 2 + n[1] * sn * W / 2)
            for su, sn in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    m.polygon("soil", ring, lambda xs, ys: ground(xs, ys) + .03)
    for i in range(4):
        p1, p2 = ring[i], ring[(i + 1) % 4]
        zg = ground(*p1)
        m.box("concrete", ((p1[0] + p2[0]) / 2, (p1[1] + p2[1]) / 2, zg + .09),
              (math.dist(p1, p2), .1, .18), rot=math.degrees(math.atan2(p2[1] - p1[1], p2[0] - p1[0])))
    for k in range(6):
        sx = cx + t[0] * (k / 5 - .5) * (L - .8) + n[0] * r.uniform(-.2, .2)
        sy = cy + t[1] * (k / 5 - .5) * (L - .8) + n[1] * r.uniform(-.2, .2)
        zg = ground(sx, sy); h = r.uniform(.45, .7)
        col = r.choice(GREENS)
        for dx, dy in ((1, 0), (0, 1)):
            m.quad("leaf", (sx - dx * .35, sy - dy * .35, zg), (sx + dx * .35, sy + dy * .35, zg),
                   (sx + dx * .3, sy + dy * .3, zg + h), (sx - dx * .3, sy - dy * .3, zg + h),
                   color=col, uv=[(0, 0), (1, 0), (1, 1), (0, 1)])

# ---------------------------------------------------------------- back gardens
def _clothes_lines(m, cell, bad, r):
    hs = [b for b in D.in_cell("buildings", cell)
          if b["kind"] in ("house", "yes") and (b.get("levels") or 0) <= 2
          and max(e.get("road_dist", 0) for e in b["edges"]) >= 9]
    hs.sort(key=lambda b: b["id"])
    r.shuffle(hs)
    n = 0
    for b in hs[:8]:
        if n >= 4: break
        es = [e for e in b["edges"] if e["party"] < .5 and e["len"] > 4 and e.get("road")]
        if not es: continue
        e = max(es, key=lambda e: e.get("road_dist", 0))
        ring = b["ring"]; p, q = ring[e["i"]], ring[(e["i"] + 1) % len(ring)]
        mid = ((p[0] + q[0]) / 2, (p[1] + q[1]) / 2)
        lines = _road_line(e["road"]) if e.get("road") else []
        if not lines: continue
        ln = min(lines, key=lambda L: L.distance(shapely.Polygon(ring)))
        fp = ln.interpolate(ln.project(Point(mid)))
        away = _n((mid[0] - fp.x, mid[1] - fp.y))
        base = (mid[0] + away[0] * 2.0, mid[1] + away[1] * 2.0)
        t = _n((q[0] - p[0], q[1] - p[1]))
        p1 = (base[0] - t[0] * 2.4, base[1] - t[1] * 2.4)
        p2 = (base[0] + t[0] * 2.4, base[1] + t[1] * 2.4)
        if bad(p1) or bad(p2): continue
        z1, z2 = ground(*p1), ground(*p2)
        m.tube("wood", [(p1[0], p1[1], z1), (p1[0], p1[1], z1 + 1.7)], .04, 5)
        m.tube("wood", [(p2[0], p2[1], z2), (p2[0], p2[1], z2 + 1.7)], .04, 5)
        m.tube("metal_dark", [(p1[0], p1[1], z1 + 1.68), (p2[0], p2[1], z2 + 1.68)], .008, 4)
        for k in range(3):
            f = .25 + k * .25
            cx = p1[0] + (p2[0] - p1[0]) * f; cy = p1[1] + (p2[1] - p1[1]) * f
            cz = z1 + (z2 - z1) * f + 1.66
            w, h = r.uniform(.4, .6), r.uniform(.55, .75)
            m.quad("fabric", (cx - w / 2, cy, cz), (cx + w / 2, cy, cz), (cx + w / 2, cy, cz - h), (cx - w / 2, cy, cz - h), color=r.choice(CLOTH))
        n += 1

def _corner_paths(m, cell, bad, r):
    # worn shortcuts across the grass near the two streets
    cand = [((-5272, 1862), (-5262, 1872)), ((-5238, 1902), (-5228, 1912)), ((-5300, 1846), (-5290, 1852))]
    for a, b in cand:
        if any(bad(p) for p in (a, ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2), b)): continue
        _ribbon(m, [a, ((a[0] + b[0]) / 2 + r.uniform(-1, 1), (a[1] + b[1]) / 2 + r.uniform(-1, 1)), b], .9, "soil", Z_PATH, "#a5906f", None)

# ---------------------------------------------------------------- entry points
def build(cell, m, lod):
    if lod > 0: return
    box = sbox(*D.cells[cell]["bounds"])
    near = box.buffer(30)
    blds = shapely.union_all([shapely.Polygon(b["ring"]).buffer(-.3)
                              for b in D.buildings if shapely.Polygon(b["ring"]).intersects(near)])
    def bad(p):
        return (not box.buffer(-.4).contains(Point(p))) or blds.contains(Point(p)) or R.in_lane(p[0], p[1])
    r = rng(cell, "detail")
    placed = []
    for b in D.in_cell("buildings", cell):
        if b["kind"] in ("house", "yes", "apartments"):
            _house_streets(m, b, bad, r, placed)
    _school_yard(m, cell, bad, r)
    _clothes_lines(m, cell, bad, r)
    _corner_paths(m, cell, bad, r)

def place(cell):
    box = sbox(*D.cells[cell]["bounds"])
    rec = next((a for a in D.in_cell("areas", cell) if a["kind"] == "amenity=school"), None)
    if rec is None: return
    g = shapely.Polygon(rec["ring"]).intersection(box)
    if g.is_empty: return
    if g.geom_type != "Polygon": g = max(g.geoms, key=lambda p: p.area)
    b = D.by_id["w176526880"]
    e3 = b["edges"][3]; p, q = b["ring"][3], b["ring"][0]
    ent = ((p[0] + q[0]) / 2 + e3["normal"][0] * .6, (p[1] + q[1]) / 2 + e3["normal"][1] * .6)
    G = g.exterior.interpolate(g.exterior.project(Point(ent)))
    tt = _n((ent[0] - G.x, ent[1] - G.y)); nn = (-tt[1], tt[0])
    def z(p, on_pav=False):
        return ground(*p) + (.13 if on_pav else .06)
    # benches inside the yard, facing the gate
    for f, side in ((.30, 1), (.55, -1)):
        bx = G.x + (ent[0] - G.x) * f + nn[0] * side * 4.5
        by = G.y + (ent[1] - G.y) * f + nn[1] * side * 4.5
        yield "furniture/bench", round(bx, 2), round(by, 2), round(z((bx, by)), 2), round(math.degrees(math.atan2(-nn[1] * side, -nn[0] * side)), 1), 1.0
    # bins: one by the school gate outside, one by a house on Банска Бистрица
    ox, oy = G.x - nn[0] * 2.0, G.y - nn[1] * 2.0
    if box.buffer(-.5).contains(Point(ox, oy)) and not R.in_lane(ox, oy):
        yield "furniture/bin_steel", round(ox, 2), round(oy, 2), round(z((ox, oy)), 2), 0.0, 1.0
    hb = next((b for b in D.in_cell("buildings", cell) if b["id"] == "w533191341"), None)
    if hb:
        e = min([e for e in hb["edges"] if e.get("road")], key=lambda e: e["road_dist"])
        ring = hb["ring"]; pm, qm = ring[e["i"]], ring[(e["i"] + 1) % len(ring)]
        mid = ((pm[0] + qm[0]) / 2, (pm[1] + qm[1]) / 2)
        ln = _road_line(e["road"])[0]
        fp = ln.interpolate(ln.project(Point(mid)))
        nv = _n((mid[0] - fp.x, mid[1] - fp.y))
        bx, by = mid[0] + nv[0] * 1.2, mid[1] + nv[1] * 1.2
        pav = surfaces(cell).get("pavement")
        on = pav is not None and not pav.is_empty and shapely.Point(bx, by).within(pav)
        if not R.in_lane(bx, by):
            yield "furniture/bin_steel", round(bx, 2), round(by, 2), round(z((bx, by), on), 2), 90.0, 1.0