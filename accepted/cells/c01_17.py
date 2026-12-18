"""c01_17 - Факултета – югоизток: the front gardens of a one-floor villa quarter.

The map data has no fences, so the front yards are drawn here: every house that stands
back from the street gets a fence along the back of the pavement (weathered plaster /
brick / stone wall, metal pickets, corrugated sheet or wooden boards, with a 2.6 m gate
at the door), a worn dirt path from the gate to the door (some houses a paved drive),
hedges, clothes lines with laundry, wood piles and a barrel in the yard. The quarter
slopes ~4 %, so everything follows ground(x, y).
place() parks a few cars in the front yards and puts a bench and a bin on the boulevard.
"""
import math, functools
import numpy as np
import shapely
from shapely.geometry import LineString, Point
from ks import D, ground, rng, kit, surfaces
from ks import roads as RO

CELL = "c01_17"

# ---- muted village palette (weathered, dusty; saturated only on small bits of laundry) ----
PLASTERW = ["#b9b3a6", "#c2bcae", "#aca69b", "#b5ac9e", "#c5bfb1", "#9d968b", "#b0a897", "#c9c2b4"]
STONEW = ["#a9a29a", "#b3aca2", "#9d968c", "#b6b0a4", "#a49d92", "#b8b2a6"]
BRICKW = ["#a87e64", "#9e755c", "#96705a", "#ab8268", "#a07860"]
METALC = ["#7d8288", "#6f7a80", "#8a9298", "#5d666c", "#84898d", "#6d7073"]
SHEETC = ["#8a5a44", "#7d6a55", "#6e7276", "#5f6e74", "#77808a", "#6a7d84"]
WOODC = ["#7a6248", "#6d5138", "#8a7050", "#5f4a34", "#84705a"]
CLOTHC = ["#c8c8c2", "#9db4c0", "#b0564e", "#d8d2c4", "#7a8894", "#a8b0a0"]
DIRTC = ["#9a8d7a", "#8f8272", "#a3937d", "#948672"]
CONCC = ["#a8a49c", "#9d9a92", "#b0aca3"]
CAR = ["punto", "compact", "hatch", "hatch5", "logan", "suzuki", "saloon", "merc", "wagon", "tucson", "vaz", "minivan"]
GATE_W = 2.6


def _df(W, kind):
    """Distance of the fence line from the road centreline: just behind the pavement."""
    return W / 2 + (2.2 if kind == "tertiary" else 1.85)


@functools.lru_cache(1)
def _ctx():
    """Cell box, traffic-lane union, building union, named road segments near the box, tree points."""
    bx = shapely.box(*D.cells[CELL]["bounds"]); near = bx.buffer(30)
    R, L, T = RO._index()
    lanes, named = [], {}
    for i in T.query(near):
        r = R[i][1]
        if r.get("tunnel") or r.get("bridge"): continue
        lanes.append(L[i].buffer(r["width"] / 2 - .1, cap_style=2))
        nm = (r.get("tags") or {}).get("name")
        if nm: named.setdefault(nm, []).append((L[i], r["width"], r["kind"]))
    lane = shapely.union_all(lanes) if lanes else Point(1e7, 1e7)
    bs = [b for b in D.buildings if b.poly().intersects(near)]
    hs = shapely.union_all([b.poly().buffer(-.3) for b in bs] or [Point(1e7, 1e7)])
    shapely.prepare(lane); shapely.prepare(hs)
    trees = [(p["x"], p["y"]) for p in D.points.get("tree", []) if bx.buffer(6).contains(Point(p["x"], p["y"]))]
    return bx, lane, hs, named, trees


@functools.lru_cache(1)
def _fronts():
    """Street-facing edges of this cell's houses: dict(b, i, p, q, n, Lfac, ln, W, kind, d, Df)."""
    _, _, _, named, _ = _ctx()
    out = []
    for b in D.in_cell("buildings", CELL):
        if b["kind"] not in ("house", "yes", "apartment") or (b["area"] or 0) < 40: continue
        ring = b["ring"]
        for e in b["edges"]:
            if (e.get("party") or 0) >= .5: continue
            rd, nm = e.get("road_dist"), e.get("road")
            if rd is None or rd > 13 or not nm or nm not in named: continue
            i = e["i"]; p = np.array(ring[i], float); q = np.array(ring[(i + 1) % len(ring)], float)
            mid = (p + q) / 2
            best = None
            for ln, W, kind in named[nm]:
                d = ln.distance(Point(float(mid[0]), float(mid[1])))
                if d > 13.5: continue
                if best is None or d < best[0]: best = (d, ln, W, kind)
            if best is None: continue
            d, ln, W, kind = best
            if d < _df(W, kind) + 1.0: continue                      # house stands at the pavement: no front yard
            s = ln.project(Point(float(mid[0]), float(mid[1])))
            a = ln.interpolate(max(0, s - .4)); c = ln.interpolate(min(ln.length, s + .4))
            tdir = np.array([c.x - a.x, c.y - a.y]); tdir /= np.linalg.norm(tdir) or 1
            edir = q - p; Lfac = float(np.linalg.norm(edir)); edir /= Lfac or 1
            if abs(float(edir @ tdir)) < .5: continue                # side facade: no front fence
            n = np.array(e["normal"], float)                          # the data normal is outward (ring is counter-clockwise)
            n_geo = np.array([edir[1], -edir[0]])                     # geometric outward normal, as a cross-check
            if float(n @ n_geo) < 0: n = n_geo
            out.append(dict(b=b, i=i, p=p, q=q, n=n, Lfac=Lfac, ln=ln, W=W, kind=kind, d=d, Df=_df(W, kind)))
    return out


def _run(f):
    """Fence segment (A, B) parallel to the facade at the garden-side kerb line, and its depth fd; or None."""
    bx, lane, hs, _, _ = _ctx()
    ln, W, n, Df = f["ln"], f["W"], f["n"], f["Df"]
    p, q = f["p"], f["q"]
    ends, fds = [], []
    for pt in (p, q):
        dc = ln.distance(Point(float(pt[0]), float(pt[1])))
        if dc < W / 2 + 1.3: return None                             # a corner of the house is on the pavement
        fd = dc - Df
        if fd < .8: return None
        ends.append(pt + n * fd); fds.append(fd)
    A, B = ends
    for sh in (0.0, .08, .16, .25, .35, .45):                        # trim until clear of neighbours, lanes and the cell edge
        A2, B2 = A + (B - A) * sh, B - (B - A) * sh
        g = LineString([(float(A2[0]), float(A2[1])), (float(B2[0]), float(B2[1]))])
        if math.hypot(*(B2 - A2)) < 3.5: return None
        if g.buffer(.3).intersects(lane) or g.buffer(.3).intersects(hs) or not bx.buffer(1.8).covers(g): continue
        return A2, B2, float(np.mean(fds))
    return None


def _door_u(f):
    """Metres along the facade to the door, exactly where the house archetype puts it; None when there is no door."""
    b = f["b"]
    ed = b.get("entrances") or []
    me = ed[0]["edge"] if ed else (b.main_edge() or {}).get("i")
    if me != f["i"]: return None
    L = f["Lfac"]; nb = max(1, round(L / (3.4 + .8 * min(1, max(0, (b["area"] - 160) / 120)))))
    if nb < 3: return None                                           # the archetype draws a door only from 3 bays on
    s = L / nb
    return min(max((nb // 2) * s + (s - 1.0) / 2 + .5, 1.2), L - 1.2)


def _clear(g, pad=0.0):
    """True when a piece's footprint stays out of every traffic lane and out of every building."""
    _, lane, hs, _, _ = _ctx()
    g = g.buffer(pad)
    return not g.intersects(lane) and not g.intersects(hs)


# ---------------------------------------------------------------- fence pieces
def _solid(m, mat, a, b, h, t, color, cap=None, lod=0):
    """Swept rectangular wall following the terrain; cap = colour of a coping slab on top. lod1: cheap open profile."""
    a = np.asarray(a, float); b = np.asarray(b, float)
    step = 2.5 if not lod else 4.0
    k = max(2, int(math.hypot(*(b - a)) / step) + 1)
    pts = [(float(x), float(y)) for x, y in (a + (b - a) * u for u in np.linspace(0, 1, k))]
    z = lambda xs, ys: ground(xs, ys)
    if lod:
        m.sweep(mat, [(-t, -.05), (-t, h), (t, h), (t, -.05)], pts, z=z, caps=True, color=color)
        return
    m.sweep(mat, [(-t, -.06), (t, -.06), (t, h), (-t, h), (-t, -.06)], pts, z=z, caps=False, color=color)
    if cap:
        m.sweep(mat, [(-t - .06, h), (t + .06, h), (t + .06, h + .09), (-t - .06, h + .09), (-t - .06, h)], pts, z=z, caps=False, color=cap)


def _posts(m, a, b, h, step, mat, color, w=.09, hgt=None, ang=0.0):
    a = np.asarray(a, float); b = np.asarray(b, float)
    L = math.hypot(*(b - a)); n = max(1, int(L / step))
    for i in range(n + 1):
        x, y = a + (b - a) * (i / n)
        gz = float(ground(x, y)); hh = hgt or h
        m.box(mat, (float(x), float(y), gz + hh / 2 - .06), (w, w, hh), ang, color, bottom=False)


def _pickets(m, a, b, h, color):
    a = np.asarray(a, float); b = np.asarray(b, float)
    L = math.hypot(*(b - a)); n = max(1, int(L / .5))
    for i in range(n + 1):
        x, y = a + (b - a) * (i / n)
        m.box("metal_dark", (float(x), float(y), float(ground(x, y)) + h / 2 - .04), (.035, .035, h), 0, color, bottom=False)
    for hh in (.45, 1.12):                                           # two rails
        k = max(2, int(L / 3) + 1)
        pts = [(float(x), float(y), float(ground(x, y)) + hh) for x, y in (a + (b - a) * u for u in np.linspace(0, 1, k))]
        m.tube("metal_dark", pts, .022, 4, color)


def _fence(m, a, b, kind, cuts, gate_u, r, lod):
    """One fence run. cuts: [(u0, u1)] gaps in metres from a; gate_u: the gate gap (posts, maybe a leaf), or None."""
    a = np.asarray(a, float); b = np.asarray(b, float)
    L = math.hypot(*(b - a)); t = (b - a) / L; ang = math.degrees(math.atan2(t[1], t[0]))
    if kind == "wall":
        wk = r.random()
        if wk < .62: mat, mat_c = "plaster", r.choice(PLASTERW)
        elif wk < .84: mat, mat_c = "stone", r.choice(STONEW)
        else: mat, mat_c = "brick", r.choice(BRICKW)
    else:
        mat = {"picket": "metal", "sheet": "metal", "wood": "wood"}[kind]
        mat_c = r.choice({"picket": METALC, "sheet": SHEETC, "wood": WOODC}[kind])
    h = {"wall": .95 + r.random() * .2, "picket": 1.3, "sheet": 1.5 + r.random() * .25, "wood": 1.3 + r.random() * .15}[kind]
    cuts = sorted((max(0.0, min(u0, L)), min(L, max(u1, 0.0))) for u0, u1 in cuts)
    parts, u = [], 0.0
    for u0, u1 in cuts:
        if u0 - u > .3: parts.append((u, u0))
        u = max(u, u1)
    if L - u > .3: parts.append((u, L))
    if lod:                                                          # distance: plain low walls only
        for u0, u1 in parts: _solid(m, "plaster", a + t * u0, a + t * u1, 1.0, .05, mat_c, lod=1)
        return
    for u0, u1 in parts:
        pa, pb = a + t * u0, a + t * u1
        if kind == "wall":
            _solid(m, mat, pa, pb, h, .12, mat_c, cap=r.choice(STONEW))
            _posts(m, pa, pb, h + .12, 3.6, mat, mat_c, w=.3, hgt=h + .16, ang=ang)
        elif kind == "picket":
            _pickets(m, pa, pb, h, mat_c)
            _posts(m, pa, pb, h + .1, 2.8, "metal_dark", r.choice(METALC), w=.07, hgt=h + .12, ang=ang)
        elif kind == "sheet":
            _solid(m, "metal", pa, pb, h, .02, mat_c)
            _posts(m, pa, pb, h + .1, 3.0, "metal_dark", r.choice(METALC), w=.07, hgt=h + .12, ang=ang)
        else:
            _solid(m, "wood", pa, pb, h, .035, mat_c)
            _posts(m, pa, pb, h + .15, 2.2, "wood", r.choice(WOODC), w=.1, hgt=h + .18, ang=ang)
    if gate_u is not None:                                           # gate posts, sometimes a closed leaf
        u0, u1 = gate_u - GATE_W / 2, gate_u + GATE_W / 2
        if u0 < .2 or u1 > L - .2: return
        for u in (u0, u1):
            x, y = a + t * u
            m.box(mat if kind == "wall" else "metal_dark", (float(x), float(y), float(ground(x, y)) + (h + .3) / 2 - .06),
                  (.3, .3, h + .3) if kind == "wall" else (.09, .09, h + .3), ang,
                  r.choice(STONEW) if kind == "wall" else r.choice(METALC), bottom=False)
        if kind in ("sheet", "wood"):
            x, y = a + t * (u0 + u1) / 2
            m.box("metal" if kind == "sheet" else "wood", (float(x), float(y), float(ground(x, y)) + (h - .1) / 2),
                  (u1 - u0 - .15, .05, h - .1), ang, r.choice(SHEETC if kind == "sheet" else WOODC), bottom=False)


# ---------------------------------------------------------------- front-yard pieces
def _path(m, f, G, fp, udir, w, paved):
    """Worn dirt path from the gate G to the door point fp (or a paved drive), plus a concrete apron."""
    b = f["b"]
    c = [fp - udir * w / 2, fp + udir * w / 2, G + udir * w / 2, G - udir * w / 2]
    m.drape("concrete" if paved else "soil", shapely.Polygon([(float(x), float(y)) for x, y in c]),
            dz=.05 if paved else .03, color=rng(b["id"], "path").choice(CONCC if paved else DIRTC))
    if not paved:
        ap = [fp - udir * .9, fp + udir * .9, fp + f["n"] * 1.35 + udir * .9, fp + f["n"] * 1.35 - udir * .9]
        m.drape("concrete", shapely.Polygon([(float(x), float(y)) for x, y in ap]), dz=.06, color=rng(b["id"], "apron").choice(CONCC))


def _hedge(m, f, udir, u0, u1, r):
    """Low clipped hedge along the facade."""
    mid = (f["p"] + f["q"]) / 2
    P = np.array([mid + (f["q"] - f["p"]) * (u / f["Lfac"]) + f["n"] * .62 for u in np.linspace(u0, u1, 4)])
    kit.hedge(m, P, ground(P[:, 0], P[:, 1]), .7 + r.random() * .25, 0, r, half=.38)


def _clothes(m, f, udir, uc, fd, r):
    """Two posts, a wire and a few pieces of laundry, away from the gate."""
    o = min(fd - 1.1, 3.0)
    if o < 1.8: return
    mid = (f["p"] + f["q"]) / 2
    posts = []
    for du in (-2.1, 2.1):
        x, y = mid + udir * uc + f["n"] * o + udir * du
        gz = float(ground(x, y)); posts.append((float(x), float(y), gz))
        m.tube("wood", [(float(x), float(y), gz - .05), (float(x), float(y), gz + 2.15)], .035, 5, r.choice(WOODC))
    m.tube("metal_dark", [(posts[0][0], posts[0][1], posts[0][2] + 2.1), (posts[1][0], posts[1][1], posts[1][2] + 2.1)], .008, 4, "#4a4d50")
    for k in range(2 + int(r.random() * 3)):
        f0 = .18 + .3 * k + r.random() * .08
        if f0 > .82: break
        x = posts[0][0] + (posts[1][0] - posts[0][0]) * f0; y = posts[0][1] + (posts[1][1] - posts[0][1]) * f0
        zt = posts[0][2] + (posts[1][2] - posts[0][2]) * f0 + 2.08
        wd = .55 + r.random() * .25; hh = .75 + r.random() * .3; sw = (r.random() - .5) * .12
        c = r.choice(CLOTHC)
        q = [(x - wd / 2, y, zt), (x + wd / 2, y, zt), (x + wd / 2 + sw, y + .04, zt - hh), (x - wd / 2 + sw, y - .04, zt - hh)]
        m.quad("fabric", q[0], q[1], q[2], q[3], c)
        m.quad("fabric", q[3], q[2], q[1], q[0], c)


def _clutter(m, f, udir, uc, fd, ang, r, trees):
    """Wood pile and a barrel near one yard corner."""
    mid = (f["p"] + f["q"]) / 2
    x, y = mid + udir * uc + f["n"] * (fd - .85)
    if any(math.hypot(x - tx, y - ty) < 1.7 for tx, ty in trees): return
    gz = float(ground(x, y))
    for k in range(3 + int(r.random() * 3)):                         # stacked logs
        row, col = k % 2, k // 2
        lx, ly = x + col * .1, y + row * .36
        m.box("wood", (lx, ly, gz + .16 + row * .3), (1.15, .32, .29), ang + r.uniform(-6, 6), r.choice(WOODC), bottom=False)
    bx, by = x - udir[0] * 1.5, y - udir[1] * 1.5
    m.tube(r.choice(["plastic", "metal"]), [(bx, by, float(ground(bx, by)) - .03), (bx, by, float(ground(bx, by)) + .88)], .3, 8,
           r.choice(["#5a6a72", "#6b6257", "#4e5a52"]))


# ---------------------------------------------------------------- entry points
def build(cell, m, lod):
    if cell != CELL: return
    for f in _fronts():
        run = _run(f)
        if run is None: continue
        A, B, fd = run
        t = (B - A) / math.hypot(*(B - A)); Lf = math.hypot(*(B - A)); ang = math.degrees(math.atan2(t[1], t[0]))
        mid = (f["p"] + f["q"]) / 2; udir = (f["q"] - f["p"]) / f["Lfac"]
        r = rng(f["b"]["id"], "front")
        kind = r.choices(["wall", "picket", "sheet", "wood"], [.42, .2, .2, .18])[0]
        # the gate sits at the door (or somewhere sensible), measured along the fence
        u_fac = _door_u(f)
        if u_fac is None: u_fac = f["Lfac"] * (.3 + .4 * r.random())
        fp = mid + udir * (u_fac - f["Lfac"] / 2)                    # door point on the facade
        gate_u = min(max(float((fp - A) @ t), 1.4), Lf - 1.4)
        cuts = [(gate_u - GATE_W / 2, gate_u + GATE_W / 2)]
        for tx, ty in _ctx()[4]:                                     # trunks through the fence get a plain gap
            ln = LineString([(float(A[0]), float(A[1])), (float(B[0]), float(B[1]))])
            u = float(ln.project(Point(tx, ty)))
            e = np.array([tx, ty]) - (A + t * u)
            if math.hypot(*(A + t * u - [tx, ty])) < 1.05 and float(e @ f["n"]) < .35:
                cuts.append((u - .85, u + .85))
        # would a car be parked on this front? (same first draw as place()): then keep the yard clear of clutter and lines
        rc = rng(f["b"]["id"], "car")
        car_possible = rc.random() <= .32 and fd >= 3.4 and Lf >= 6
        _fence(m, A, B, kind, cuts, gate_u, r, lod)
        if lod: continue
        paved = r.random() < .22
        if fd >= 2.2 and _door_u(f) is not None:
            G = A + t * gate_u
            w = 2.4 if paved else 1.3
            c = [fp - udir * w / 2, fp + udir * w / 2, G + udir * w / 2, G - udir * w / 2]
            if _clear(shapely.Polygon([(float(x), float(y)) for x, y in c])):
                _path(m, f, G, fp, udir, w, paved)
        if fd >= 2.8 and r.random() < .35:
            s = 1 if u_fac < f["Lfac"] / 2 else -1
            u0, u1 = (u_fac + 1.5, f["Lfac"] - .5) if s > 0 else (.5, u_fac - 1.5)
            if u1 - u0 >= 1.6:
                hl = LineString([tuple(mid + udir * u0 + f["n"] * .62), tuple(mid + udir * u1 + f["n"] * .62)])
                if _clear(hl, .55): _hedge(m, f, udir, u0, u1, r)
        if fd >= 2.6 and r.random() < .28 and not car_possible:
            s = 1 if u_fac < f["Lfac"] / 2 else -1
            uc = min(max(u_fac + s * (2.8 + r.random() * 1.4), 2.4), f["Lfac"] - 2.4)
            o = min(fd - 1.1, 3.0)
            span = LineString([tuple(mid + udir * uc + f["n"] * o - udir * 2.1), tuple(mid + udir * uc + f["n"] * o + udir * 2.1)])
            if _clear(span, .55): _clothes(m, f, udir, uc, fd, r)
        if fd >= 2.4 and r.random() < .3 and not car_possible:
            uc = .9 if r.random() < .5 else f["Lfac"] - .9
            x, y = mid + udir * uc + f["n"] * (fd - .85)
            if all(_clear(Point(float(x + dx), float(y + dy)), .8) for dx, dy in ((0, 0), (-udir[0] * 1.5, -udir[1] * 1.5))):
                _clutter(m, f, udir, uc, fd, ang, r, _ctx()[4])


def place(cell):
    if cell != CELL: return
    bx, lane, hs, _, trees = _ctx()
    pav = surfaces(CELL).get("pavement")
    import ks.build as KB
    cars_at = [(o[1], o[2]) for o in KB.mod("props.vehicles").place(cell)]   # the kerb cars the vehicles module parks
    put = []
    for f in _fronts():
        r = rng(f["b"]["id"], "car")
        if r.random() > .32: continue
        run = _run(f)
        if run is None: continue
        A, B, fd = run
        t = (B - A) / math.hypot(*(B - A)); Lf = math.hypot(*(B - A))
        if fd < 3.4: continue
        u_fac = _door_u(f)
        if u_fac is None: u_fac = f["Lfac"] / 2
        u = u_fac + (1 if r.random() < .5 else -1) * (2.0 + r.random() * 3.0)
        if not (2.7 < u < Lf - 2.7): continue                        # the car (4.4 m long) fits between the fence ends
        o = min(max(fd - 1.07, 2.3), 4.6)
        fp = f["p"] + (f["q"] - f["p"]) * (u / f["Lfac"])
        x, y = fp + f["n"] * o
        if not bx.buffer(1.5).contains(Point(float(x), float(y))): continue
        if lane.contains(Point(float(x), float(y))) or hs.contains(Point(float(x), float(y))): continue
        if any(math.hypot(x - tx, y - ty) < 2.3 for tx, ty in trees): continue
        if any(math.hypot(x - px, y - py) < 5.5 for _, px, py, *_ in put): continue
        ang = math.degrees(math.atan2(t[1], t[0])) + r.uniform(-9, 9)
        put.append(("vehicles/" + r.choice(CAR), float(x), float(y), float(ground(x, y)), ang, 1.0))
    # a bench and a bin on the boulevard pavement, clear of the parked cars
    for ln, W, kind in _ctx()[3].get("бул. Възкресение", []):
        if kind != "tertiary": continue
        for s0, side in ((.32, 1), (.68, -1)):
            s = ln.length * s0; c = ln.interpolate(s)
            a2 = ln.interpolate(max(0, s - .5)); b2 = ln.interpolate(min(ln.length, s + .5))
            n = np.array([-(b2.y - a2.y), b2.x - a2.x]); n /= np.linalg.norm(n) or 1
            for off in (1.55, 2.35, 2.9):
                x, y = c.x + n[0] * side * (W / 2 + off), c.y + n[1] * side * (W / 2 + off)
                p = Point(float(x), float(y))
                if pav is None or not pav.contains(p): continue
                if lane.contains(p) or hs.contains(p): continue
                if any(math.hypot(x - tx, y - ty) < 2.0 for tx, ty in trees): continue
                if any(math.hypot(x - cx, y - cy) < 3.4 for cx, cy in cars_at): continue
                ang = math.degrees(math.atan2(b2.y - a2.y, b2.x - a2.x))
                put.append(("furniture/bench", float(x), float(y), float(ground(x, y)), ang, 1.0))
                put.append(("furniture/bin_steel", float(x + (b2.x - a2.x) / math.hypot(b2.x - a2.x, b2.y - a2.y) * 1.4),
                            float(y + (b2.y - a2.y) / math.hypot(b2.x - a2.x, b2.y - a2.y) * 1.4), float(ground(x, y)), ang, 1.0))
                break
    for o in put[:400]: yield o