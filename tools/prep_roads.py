"""Makes the roads drivable. python tools/prep_roads.py [FOLDER]   one data folder (default: data/)
                        python tools/prep_roads.py --city /srv/krasno/city [--jobs 10] [--only r0_0,r1_0]   all region folders
The height data comes from contour lines, so raw roads climb in steps and the underpasses are ragged pits.
One least-squares problem for the WHOLE network gives every road a smooth height profile (shared at junctions); each folder's 2 m terrain is then pressed to
the same profiles, so both sides of a region border get the same heights. Underpasses get their own floor below the terrain and a hole above their open ramps,
bridges get enough room above what they cross. Always starts from the *_raw copies, so it can be rerun; a terrain.npy written by somebody else becomes the new raw.
Writes terrain.npy, roadnet.pkl, surfaces.pkl and refreshes every stored z; all files of a folder are swapped in together."""
import sys, os, json, math, pickle, shutil, time, collections, heapq, hashlib, glob, multiprocessing as mp
import numpy as np, scipy.sparse as sp, scipy.sparse.linalg as sla, shapely
from scipy.ndimage import gaussian_filter, map_coordinates
from shapely.geometry import LineString, Point, box
from shapely.ops import unary_union, substring
from shapely.strtree import STRtree
DRIVE = set("motorway trunk primary secondary tertiary unclassified residential living_street service motorway_link trunk_link primary_link secondary_link tertiary_link busway road".split())
# bumps shorter than this (m) are smoothed away
WAVE = dict(motorway=220, trunk=190, primary=150, secondary=140, tertiary=120, residential=95, unclassified=95, road=95, living_street=80, motorway_link=120, trunk_link=110, primary_link=90, secondary_link=90, tertiary_link=90, service=60, busway=120, cycleway=60, rail_tram=160)
STEP, CLEAR, RAMP, RAMP_MAX, SIDE = 3.0, 5.2, .075, .14, .6        # sample distance; underpass depth below the street above; ramp grade; steepest ramp; lane edge to wall
NEED = {"service": 4.4, "cycleway": 3.4, "rail_tram": 5.9, "rail": 7.0, "rail_light_rail": 6.0}; NEED_ROAD = 5.5        # road surface to road surface where one road crosses above another
WALK = {"primary": 1.6, "secondary": 1.6, "tertiary": 1.5, "residential": 1.3, "unclassified": 1.2, "living_street": 1.2}      # as in ks/roads.py: the deck covers exactly what is cut out
STEEP = dict(service=.20, residential=.17, living_street=.17, unclassified=.17, road=.17, tertiary=.14, secondary=.11, primary=.09, trunk=.08, motorway=.07, rail_tram=.08, cycleway=.15)
GAP_RAIL = {"rail", "rail_light_rail", "rail_narrow_gauge", "rail_rail"}
t0 = time.time(); say = lambda *a: print(*a, f"[{time.time() - t0:.0f} s]", flush=True)
L_ = lambda d, n: json.load(open(d + n, encoding="utf-8")); md5 = lambda p: hashlib.md5(open(p, "rb").read()).hexdigest()
smooth_step = lambda t: (lambda u: u * u * (3 - 2 * u))(np.clip(t, 0, 1)); lam = lambda L: (L / 2 / math.pi) ** 4; R2 = lambda v: round(float(v), 2)
def samp(Z, T, x, y): return map_coordinates(Z, [(np.asarray(y, float) - T["y0"]) / T["step"], (np.asarray(x, float) - T["x0"]) / T["step"]], order=1, mode="nearest")
def use_raw(d):
    """terrain_raw.npy / surfaces_raw.pkl = the state before this tool. If the data builder wrote new files, they become the raw ones."""
    st = json.load(open(d + "roads_done.json")) if os.path.exists(d + "roads_done.json") else {}
    for f in ("terrain.npy", "surfaces.pkl"):
        raw = d + f.replace(".", "_raw.")
        if not os.path.exists(raw) or st.get(f) != md5(d + f): shutil.copy(d + f, raw + ".new"); os.replace(raw + ".new", raw)

# ================================================================= stage 1: one solution for the whole network
def collect(d): use_raw(d); return [r for r in L_(d, "roads.json") if len(r["pts"]) > 1 and (r["kind"] in WAVE or r["kind"] in GAP_RAIL)], L_(d, "meta.json")["terrain"]
def heights(a):
    """Blurred raw terrain at the points inside the folder, with the distance to the folder's edge (the folder that knows a point best wins)."""
    d, T, x, y = a; W, H = (T["cols"] - 1) * T["step"], (T["rows"] - 1) * T["step"]; e = np.minimum.reduce([x - T["x0"], T["x0"] + W - x, y - T["y0"], T["y0"] + H - y]); k = np.flatnonzero(e >= 0)
    if not len(k): return k, None, None
    Z = np.load(d + "terrain_raw.npy").astype("f4"); return k, samp(gaussian_filter(Z, 2.0), T, x[k], y[k]), e[k]
class Win:
    """Small pieces of raw terrain across folders."""
    def __init__(s, dirs, Ts): s.f = [(np.load(d + "terrain_raw.npy", mmap_mode="r"), T) for d, T in zip(dirs, Ts)]
    def __call__(s, i0, j0, n, m, st=2):             # posts numbered from x = i*2, y = j*2
        O, B = np.full((m, n), np.nan), np.full((m, n), -1.0)
        for Z, T in s.f:
            a, b = i0 - round(T["x0"] / st), j0 - round(T["y0"] / st); u0, u1, v0, v1 = max(0, -a), min(n, T["cols"] - a), max(0, -b), min(m, T["rows"] - b)
            if u0 >= u1 or v0 >= v1: continue
            jj, ii = np.mgrid[v0 + b:v1 + b, u0 + a:u1 + a]; e = np.minimum.reduce([ii, T["cols"] - 1 - ii, jj, T["rows"] - 1 - jj]); q = e > B[v0:v1, u0:u1]; O[v0:v1, u0:u1][q] = Z[v0 + b:v1 + b, u0 + a:u1 + a][q]; B[v0:v1, u0:u1][q] = e[q]
        return np.where(np.isnan(O), np.nanmean(O) if (~np.isnan(O)).any() else 0, O)
def floor_spread(start, gr, nb, top):
    """Lowest height along the network: start heights plus grade times distance, until the ramp reaches the surface."""
    best, src = dict(start), {a: a for a in start}; hq = [(h, a) for a, h in start.items()]; heapq.heapify(hq)
    while hq:
        h, a = heapq.heappop(hq)
        if h > best[a] or h > top[a] + .3: continue
        for b, e in nb[a]:
            g = h + e * (gr[src[a]] if b not in start else .06)
            if g < best.get(b, 1e9): best[b] = g; src[b] = src[a]; heapq.heappush(hq, (g, b))
    return best
def solve(dirs, pool):
    roads, Ts, rail = {}, [], {}
    for R, T in pool.imap(collect, dirs):
        Ts.append(T)
        for r in R: (rail if r["kind"] in GAP_RAIL else roads).setdefault(r["id"], r)
    ids_ = sorted(roads); say("roads", len(roads), "in", len(dirs), "folders")
    # ---- sample points of the network; OSM nodes are shared between roads
    X, Y, idx, CH = [], [], {}, {}                   # CH[road id] = (sample numbers, metres along the road)
    def node(p):
        k = (round(p[0], 2), round(p[1], 2))
        if k not in idx: idx[k] = len(X); X.append(p[0]); Y.append(p[1])
        return idx[k]
    for i in ids_:
        P = roads[i]["pts"]; ids, s, d = [node(P[0])], [0.0], 0.0
        for a, b in zip(P, P[1:]):
            L = math.dist(a[:2], b[:2])
            if L < .02: continue
            n = max(1, round(L / STEP))
            for k in range(1, n): X.append(a[0] + (b[0] - a[0]) * k / n); Y.append(a[1] + (b[1] - a[1]) * k / n); ids.append(len(X) - 1); s.append(d + L * k / n)
            d += L; ids.append(node(b)); s.append(d)
        if len(ids) > 1: CH[i] = (np.array(ids), np.array(s))
    X, Y = np.array(X), np.array(Y); N = len(X); half, isb, onroad = np.zeros(N), np.zeros(N, bool), np.zeros(N, bool); say("samples", N)
    for i, (q, s) in CH.items():
        r = roads[i]; half[q] = np.maximum(half[q], r["width"] / 2)
        if r["bridge"]: isb[q] = True
        if r["kind"] in DRIVE: onroad[q] = True
    surf0, best_e = np.zeros(N), np.full(N, -1.0)
    for k, v, e in pool.imap(heights, [(d, T, X, Y) for d, T in zip(dirs, Ts)]):
        if len(k): m = e > best_e[k]; surf0[k[m]] = v[m]; best_e[k[m]] = e[m]
    out = best_e < 0
    if out.any():                                    # ways that run out of all folders: keep the last known height
        for i, (q, s) in CH.items():
            o = out[q]
            if o.any() and not o.all(): surf0[q[o]] = np.interp(s[o], s[~o], surf0[q[~o]])
    say("terrain sampled; outside all folders:", int(out.sum()))

    # ---- underpasses: the floor follows the street above at depth CLEAR, the ramps climb outwards along the network with a fixed grade
    TUN = [i for i in CH if roads[i]["layer"] < 0 and roads[i]["tunnel"] and roads[i]["kind"] in DRIVE - {"service"}]; inT = np.zeros(N, bool); nb = collections.defaultdict(list)
    for i in TUN: inT[CH[i][0]] = True
    for i, (q, s) in CH.items():
        if roads[i]["kind"] in DRIVE and not roads[i]["bridge"]:
            for a, b, d in zip(q.tolist(), q[1:].tolist(), np.diff(s).tolist()): nb[a].append((b, d)); nb[b].append((a, d))
    def crossing(a):
        """A level junction: an arm leaves the main direction by more than 40 degrees."""
        E = [((X[b] - X[a]), (Y[b] - Y[a])) for b, _ in nb[a]]
        return len(E) > 2 and any(all(abs(u[0] * v[0] + u[1] * v[1]) < .77 * math.hypot(*u) * math.hypot(*v) for j, v in enumerate(E) if j != i) for i, u in enumerate(E))
    def spread(start, limit, stop=False):
        best, src = {a: 0.0 for a in start}, {a: a for a in start}; hq = [(0.0, a) for a in start]; heapq.heapify(hq); found = {}
        while hq:
            h, a = heapq.heappop(hq)
            if h > best[a]: continue
            if stop and h > 0 and crossing(a): found[src[a]] = min(found.get(src[a], 1e9), h); continue
            for b, e in nb[a]:
                if h + e < min(limit, best.get(b, 1e9)): best[b] = h + e; src[b] = src[a]; heapq.heappush(hq, (h + e, b))
        return best, found
    T_ = [int(a) for a in np.flatnonzero(inT)]; target, under, FILLS, gr = surf0.copy(), np.zeros(N, bool), [], {}
    if T_:                                           # surface without the pits: a smooth membrane over the corridor of the ramps
        best, _ = spread(T_, 200); _, found = spread(T_, 200, True); win = Win(dirs, Ts); cor = unary_union([Point(X[a], Y[a]).buffer(half[a] + (11 if d < 95 else 5)) for a, d in best.items() if d < 125])
        for g in getattr(cor, "geoms", [cor]):
            bx = g.bounds; i0, j0, i1, j1 = int(bx[0] // 2) - 14, int(bx[1] // 2) - 14, int(bx[2] // 2) + 15, int(bx[3] // 2) + 15; Z = win(i0, j0, i1 - i0, j1 - j0)
            jj, ii = np.mgrid[j0:j1, i0:i1]; m = shapely.contains_xy(g, ii * 2.0, jj * 2.0); n = int(m.sum()); k = -np.ones(Z.shape, int); k[m] = np.arange(n); rr, cc, vv, bb = [], [], [], np.zeros(n)
            for dj, di in ((0, 1), (1, 0), (0, -1), (-1, 0)):
                q = np.roll(k, (-dj, -di), (0, 1))[m]; zz = np.roll(Z, (-dj, -di), (0, 1))[m]; inn = q >= 0; rr.append(k[m][inn]); cc.append(q[inn]); vv.append(-np.ones(inn.sum())); bb[k[m][~inn]] += zz[~inn]
            A = sp.csc_matrix((np.r_[np.concatenate(vv), np.full(n, 4.0)], (np.r_[np.concatenate(rr), np.arange(n)], np.r_[np.concatenate(cc), np.arange(n)])), (n, n)); Z[m] = sla.spsolve(A, bb); FILLS.append((i0, j0, Z.astype("f4"), m))
            k = np.flatnonzero((X > i0 * 2 + 20) & (X < i1 * 2 - 22) & (Y > j0 * 2 + 20) & (Y < j1 * 2 - 22)); surf0[k] = samp(gaussian_filter(Z, 2.0), dict(x0=i0 * 2, y0=j0 * 2, step=2), X[k], Y[k])
        target = surf0.copy(); gr = {a: float(np.clip(CLEAR / max(1, found.get(a, 1e9) - 6), RAMP, RAMP_MAX)) for a in T_}
        for a, f in floor_spread({a: float(surf0[a]) - CLEAR for a in T_}, gr, nb, surf0).items():
            if f < target[a] - .05: target[a] = f; under[a] = True
    say("road tunnels", len(TUN), "underpass samples", int(under.sum()), "ramps steeper than normal", sorted({round(v, 3) for v in gr.values() if v > RAMP})[-8:])

    # ---- least squares: stay near the ground, change grade slowly, agree where surfaces overlap
    R_, C_, V_, B_, W_ = [], [], [], [], []; ne = 0
    def eqs(ix, co, b, w):                           # ix, co: arrays (n, k); b, w: numbers or arrays (n)
        nonlocal ne; n, k = ix.shape; R_.append(np.repeat(np.arange(ne, ne + n), k)); C_.append(ix.ravel()); V_.append(co.ravel()); B_.append(np.broadcast_to(b, n).astype(float)); W_.append(np.broadcast_to(w, n).astype(float)); ne += n
    w_d = np.zeros(N)
    for i, (q, s) in CH.items(): h = np.diff(s); np.add.at(w_d, q[:-1], h / 2); np.add.at(w_d, q[1:], h / 2)
    endb = [Point(*p[:2]) for i in CH if roads[i]["bridge"] for p in (roads[i]["pts"][0], roads[i]["pts"][-1])]; allp = shapely.points(X, Y)
    if endb: w_d[np.unique(STRtree(endb).query(allp, predicate="dwithin", distance=9)[0])] *= .02      # the banks slope down next to a bridge: the road doesn't
    w_d[isb] = 1e-4; eqs(np.arange(N)[:, None], np.ones((N, 1)), target, np.maximum(w_d, 1e-4) * np.where(under, 3, 1))
    def bend(a, b, c, h1, h2, l):                    # change of grade at b
        ok = (a != c) & (np.minimum(h1, h2) >= .02)
        if ok.any(): a, b, c, h1, h2, l = a[ok], b[ok], c[ok], h1[ok], h2[ok], np.broadcast_to(l, ok.shape)[ok]; eqs(np.column_stack([a, b, c]), np.column_stack([1 / h1, -1 / h1 - 1 / h2, 1 / h2]), 0, l * 2 / (h1 + h2))
    ends = collections.defaultdict(list); lu = lam(45); E5 = []
    for i, (q, s) in CH.items():
        l = lam(WAVE[roads[i]["kind"]]); h = np.diff(s); bend(q[:-2], q[1:-1], q[2:], h[:-1], h[1:], np.where(under[q[1:-1]], lu, l))
        ends[int(q[0])].append((int(q[1]), h[0], l)); ends[int(q[-1])].append((int(q[-2]), h[-1], l))
    for b, E in ends.items():                        # roads that continue straight through a shared node
        for x in range(len(E)):
            for y in range(x + 1, len(E)):
                (a, h1, l1), (c, h2, l2) = E[x], E[y]; u, v = (X[a] - X[b], Y[a] - Y[b]), (X[c] - X[b], Y[c] - Y[b])
                if (u[0] * v[0] + u[1] * v[1]) / (math.hypot(*u) * math.hypot(*v) + 1e-9) < -.77: E5.append((a, b, c, h1, h2, lu if under[b] else min(l1, l2)))
    if E5: q = np.array(E5); bend(q[:, 0].astype(int), q[:, 1].astype(int), q[:, 2].astype(int), q[:, 3], q[:, 4], q[:, 5])
    tree = STRtree(allp); nc = 0; lines = {i: LineString(np.column_stack([X[q], Y[q]])) for i, (q, s) in CH.items()}
    for i, (q, s) in CH.items():                     # a sample inside another road's surface has that road's height: flat junctions, tracks level with the street
        r = roads[i]
        if r["kind"] not in DRIVE or r["bridge"] or r["layer"] < 0: continue
        hit = tree.query(lines[i], predicate="dwithin", distance=r["width"] / 2 + .8); hit = hit[~np.isin(hit, q) & ~isb[hit] & ~under[hit]]
        if not len(hit): continue
        d = shapely.line_locate_point(lines[i], allp[hit]); k = np.clip(np.searchsorted(s, d) - 1, 0, len(q) - 2); t = np.clip((d - s[k]) / np.maximum(s[k + 1] - s[k], 1e-6), 0, 1); ok = (d > .01) & (d < s[-1] - .01) & ~under[q[k]]
        if ok.any(): hit, k, t = hit[ok], k[ok], t[ok]; eqs(np.column_stack([hit, q[k], q[k + 1]]), np.column_stack([np.ones(len(t)), t - 1, -t]), 0, 60.0); nc += len(t)
    def run():
        A = sp.csr_matrix((np.concatenate(V_), (np.concatenate(R_), np.concatenate(C_))), (ne, N)); w = np.concatenate(W_); return sla.splu((A.T @ sp.diags(w) @ A).tocsc(), permc_spec="MMD_AT_PLUS_A", diag_pivot_thresh=.1, options=dict(SymmetricMode=True)).solve(A.T @ (w * np.concatenate(B_)))
    z = run(); say("solved", ne, "equations,", nc, "couplings; moved p50/p99/max m", np.percentile(np.abs(z - surf0)[onroad & ~under & ~isb], [50, 99, 100]).round(2).tolist())
    # ---- room under bridges
    keys = list(CH); LT = STRtree([lines[i] for i in keys]); RR = list(rail.values()); RL = [LineString([p[:2] for p in r["pts"]]) for r in RR]; RT = STRtree(RL or [LineString([(1e7, 0), (1e7, 1)])]); X_, why = [], []; W0 = Win(dirs, Ts)
    def locate(i, p): q, s = CH[i]; d = lines[i].project(p); k = int(np.clip(np.searchsorted(s, d) - 1, 0, len(q) - 2)); return int(q[k]), int(q[k + 1]), float(np.clip((d - s[k]) / max(s[k + 1] - s[k], 1e-6), 0, 1))
    pts_of = lambda g: [p for p in getattr(g, "geoms", [g]) if p.geom_type == "Point"]
    for i in keys:
        r = roads[i]
        if not r["bridge"]: continue
        for j in LT.query(lines[i], predicate="crosses"):
            o = roads[keys[j]]
            if o["layer"] < r["layer"] or not o["bridge"] and o["layer"] <= r["layer"]:
                for p in pts_of(lines[i].intersection(lines[keys[j]])):
                    if min(lines[i].project(p), lines[i].length - lines[i].project(p)) > .5 or not set(CH[i][0][[0, -1]].tolist()) & set(CH[keys[j]][0].tolist()): X_.append((locate(i, p), locate(keys[j], p), NEED.get(o["kind"], NEED_ROAD), None)); why.append((i, r['kind'], r['layer'], keys[j], o['kind'], o['layer'], o['tunnel'], round(p.x), round(p.y)))
        for j in RT.query(lines[i], predicate="crosses") if RR else []:
            if RR[j].get("tunnel") or RR[j]["bridge"] and RR[j]["layer"] >= r["layer"]: continue
            X_ += [(locate(i, p), None, NEED["rail"], p) for p in pts_of(lines[i].intersection(RL[j]))]
    ea = np.concatenate([q[:-1] for q, _ in CH.values()]); eb = np.concatenate([q[1:] for q, _ in CH.values()]); eh = np.concatenate([np.diff(s) for _, s in CH.values()]); eg = np.concatenate([np.full(len(q) - 1, STEEP.get(roads[i]["kind"], .13) if roads[i]["kind"] in DRIVE else 9.0) for i, (q, _) in CH.items()]); eo = ~(under[ea] | under[eb]) & (eh > .3)
    for it in range(5):
        bad = 0; gr_ = (z[eb] - z[ea]) / np.maximum(eh, .01); k = eo & (np.abs(gr_) > eg * 1.04); k2 = np.flatnonzero(k)      # raw heights can be wrong: no street is steeper than its class allows
        if len(k2) and it < 4: eqs(np.column_stack([ea[k2], eb[k2]]), np.column_stack([-1 / eh[k2], 1 / eh[k2]]), np.sign(gr_[k2]) * eg[k2], eh[k2] * 4000)
        for a, b, need, p in X_:
            zb = z[a[0]] * (1 - a[2]) + z[a[1]] * a[2]; zl = z[b[0]] * (1 - b[2]) + z[b[1]] * b[2] if b else float(np.mean(W0(int(p.x // 2), int(p.y // 2), 2, 2)))
            if zb - zl > need - .05: continue
            bad += 1; eqs(np.array([[a[0], a[1], b[0], b[1]]]) if b else np.array([[a[0], a[1]]]), np.array([[1 - a[2], a[2], b[2] - 1, -b[2]]]) if b else np.array([[1 - a[2], a[2]]]), need + .05 + (0 if b else zl), 4e3)
        if len(dirs) == 1 and it == 0: print(why)
        say("crossings below bridges", len(X_), "too low", bad, "; too steep m", round(float(eh[k2].sum())))
        if not bad and eh[k2].sum() < 30 or it == 4: break
        z = run()
    return dict(X=X, Y=Y, z=z, surf0=surf0, hole=under & (surf0 - z > .12) | inT, CH=CH, nodes=set(idx.values()), TUN=set(TUN), FILLS=FILLS)

# ================================================================= stage 2: every folder by itself
def apply(d):
    X, Y, z, hole, CH, TUN = (NET[k] for k in ("X", "Y", "z", "hole", "CH", "TUN")); T = L_(d, "meta.json")["terrain"]; ST, GX, GY = T["step"], T["x0"], T["y0"]; RAW = np.load(d + "terrain_raw.npy").astype("f4"); FILL = RAW.copy(); roads = L_(d, "roads.json"); H, W = RAW.shape; x1, y1 = GX + (W - 1) * ST, GY + (H - 1) * ST
    for i0, j0, Z, m in NET["FILLS"]:
        a, b = i0 - round(GX / 2), j0 - round(GY / 2); u0, u1, v0, v1 = max(0, -a), min(Z.shape[1], W - a), max(0, -b), min(Z.shape[0], H - b)
        if u0 < u1 and v0 < v1: q = m[v0:v1, u0:u1]; FILL[v0 + b:v1 + b, u0 + a:u1 + a][q] = Z[v0:v1, u0:u1][q]
    # ---- press the roads into the terrain
    num, den, core = (np.zeros(RAW.shape, "f8") for _ in range(3)); gx, gy = GX + np.arange(W) * ST, GY + np.arange(H) * ST
    BR = [r for r in roads if r["id"] in CH and r["bridge"]]; BL = {r["id"]: LineString(np.column_stack([X[CH[r["id"]][0]], Y[CH[r["id"]][0]]])) for r in BR}; BT = STRtree([BL[r["id"]] for r in BR] or [Point(1e7, 1e7)])
    free = {r["id"]: [sum(BR[j]["id"] != r["id"] for j in BT.query(Point(X[a], Y[a]), predicate="dwithin", distance=.6)) == 0 for a in (CH[r["id"]][0][0], CH[r["id"]][0][-1])] for r in BR}; bank = {int(CH[i][0][k]) for i, f in free.items() for k, e in zip((0, -1), f) if e}        # ends that rest on the ground
    for r in sorted((r for r in roads if r["id"] in CH), key=lambda r: r["id"]):
        q, _ = CH[r["id"]]; car = r["kind"] in DRIVE
        if r["bridge"]: continue
        c = r["width"] / 2 + (1.5 if car else .5); R = c + (5.0 if car else 2.5); hw, sv = r["width"] / 2, .5 if r["kind"] == "service" else 1
        for a, b in zip(q.tolist(), q[1:].tolist()):
            if hole[a] and hole[b]: continue
            xa, ya, xb, yb = X[a], Y[a], X[b], Y[b]; i0, i1 = max(0, int((min(xa, xb) - R - GX) // ST)), int((max(xa, xb) + R - GX) // ST) + 2; j0, j1 = max(0, int((min(ya, yb) - R - GY) // ST)), int((max(ya, yb) + R - GY) // ST) + 2
            if i0 >= W or j0 >= H or i1 <= 0 or j1 <= 0: continue
            v = np.s_[j0:j1, i0:i1]; px, py = gx[None, i0:i1], gy[j0:j1, None]; dx, dy = xb - xa, yb - ya; L2 = dx * dx + dy * dy or 1; u = ((px - xa) * dx + (py - ya) * dy) / L2; t = np.clip(u, 0, 1); e = np.hypot(px - xa - t * dx, py - ya - t * dy)
            if a in bank: e = np.where(u * math.sqrt(L2) < -.6, R, e)          # the road ends square at the bridge, the bank falls away
            if b in bank: e = np.where((u - 1) * math.sqrt(L2) > .6, R, e)
            o = np.clip(1 - e / R, 0, 1) ** 4 / (e / hw + .15) ** 2 * sv * math.sqrt(L2); num[v] += o * (z[a] + (z[b] - z[a]) * t); den[v] += o; core[v] = np.maximum(core[v], smooth_step(1 - (e - c) / (R - c)))
    NEW = np.where(den > 1e-12, FILL * (1 - core) + num / np.maximum(den, 1e-12) * core, FILL).astype("f4"); strips = []
    # ---- approach slabs: how far every deck is carried on along the street at its ends (2.6 m, more where the mapped bridge ends above the road below)
    ENDS, keep, slab = {}, set(), {}                     # keep: samples next to a bridge whose solved height counts, not the 2 m terrain grid
    for r in roads:
        if r["id"] in CH and not r["bridge"] and r["kind"] in DRIVE:
            q = CH[r["id"]][0]; ENDS.setdefault(int(q[0]), []).append((r, q[:6])); ENDS.setdefault(int(q[-1]), []).append((r, q[::-1][:6]))
    GR = [r for r in roads if r["id"] in CH and not r["bridge"] and (r["kind"] in DRIVE or r["kind"] in ("rail_tram", "rail_rail")) and len(CH[r["id"]][0]) > 1]; GL = [LineString(np.column_stack([X[CH[r["id"]][0]], Y[CH[r["id"]][0]]])) for r in GR]; GT = STRtree(GL or [Point(1e7, 1e7)])
    def below(r, i, P):                                  # distance to the middle of road i and its height there
        s = shapely.line_locate_point(GL[i], P); return shapely.distance(GL[i], P), np.interp(s, CH[GR[i]["id"]][1], z[CH[GR[i]["id"]][0]])
    low = []
    for r in BR:
        if r["kind"] not in DRIVE: continue
        slab[r["id"]] = [[0.0, 0.0], [0.0, 0.0]]
        for e_, (k, ok) in enumerate(zip((0, -1), free[r["id"]])):
            q = CH[r["id"]][0]; a, b = int(q[k]), int(q[1 if k == 0 else -2]); ux, uy = X[a] - X[b], Y[a] - Y[b]; l = math.hypot(ux, uy) or 1; ux, uy = ux / l, uy / l
            for o, e in ENDS.get(a, []) if ok else []:
                ex, ey, ez = X[e], Y[e], z[e]; l = math.hypot(ex[1] - ex[0], ey[1] - ey[0]); es = np.r_[0, np.cumsum(np.hypot(np.diff(ex), np.diff(ey)))]
                if l < .5 or ((ex[1] - ex[0]) * ux + (ey[1] - ey[0]) * uy) / l < .9: continue
                u = np.arange(0, min(8.4, es[-1] - .5) + .01, .4); cx, cy, cz = np.interp(u, es, ex), np.interp(u, es, ey), np.interp(u, es, ez); need = 0.0
                for i in GT.query(Point(X[a], Y[a]), predicate="dwithin", distance=r["width"] + 14):
                    if GR[i] is o: continue
                    for side in (-.5, -.25, 0, .25, .5):
                        dd, zz = below(r, i, shapely.points(cx - uy * side * r["width"], cy + ux * side * r["width"])); hit = (dd < GR[i]["width"] / 2 + .9) & (cz - zz > 2.2)
                        if hit.any(): need = max(need, float(u[np.flatnonzero(hit)[-1]]) + .4)
                S = min(need + 2.6, es[-1]); slab[r["id"]][e_] = [round(S, 2), round(need, 2)]; keep.update(int(v) for v, w in zip(e, es) if w <= S + 2); low.append((r, a, ux, uy, need, S, e, es)); break
    for r in BR:                                     # nothing sticks through a bridge deck
        q, s = CH[r["id"]]; l = BL[r["id"]]; hw = r["width"] / 2 + 2.2; a0, a1 = (3.0 if k else 0.0 for k in free[r["id"]]); bx = l.bounds; i0, i1 = max(0, int((bx[0] - hw - GX) // ST)), min(W, int((bx[2] + hw - GX) // ST) + 2); j0, j1 = max(0, int((bx[1] - hw - GY) // ST)), min(H, int((bx[3] + hw - GY) // ST) + 2)
        if r["kind"] in DRIVE | {"cycleway"}: strips += [substring(l, u0, u1).buffer(r["width"] / 2 + (WALK.get(r["kind"], .5) - .1 if r["kind"] in DRIVE else .1), cap_style=2) for u0, u1, k, e_ in ((0, min(3.2, s[-1]), free[r["id"]][0], 0), (max(0, s[-1] - 3.2), s[-1], free[r["id"]][1], 1)) if k and u1 - u0 > .3 and not slab.get(r["id"], [[0, 0]] * 2)[e_][1]]
        if i0 >= i1 or j0 >= j1 or s[-1] < 7: continue
        jj, ii = np.mgrid[j0:j1, i0:i1]; P = shapely.points(GX + ii.ravel() * ST, GY + jj.ravel() * ST); e = shapely.distance(l, P); al = shapely.line_locate_point(l, P); k = (e < hw) & (al >= a0 - 1e-6) & (al <= s[-1] - a1 + 1e-6) & (core[jj.ravel(), ii.ravel()] < .3); ja, ia = jj.ravel()[k], ii.ravel()[k]; NEW[ja, ia] = np.minimum(NEW[ja, ia], np.interp(al[k], s, z[q]) - 1.3)
    for r, a, ux, uy, need, S, e, es in low:             # the ground under a slab must not stick out of it, nor stand in the road below
        el = LineString(np.column_stack([X[e], Y[e]])); strips.append(substring(el, max(0, need - .2) if need else 0, S).buffer(r["width"] / 2 + WALK.get(r["kind"], .5) - .1, cap_style=2)); hw = r["width"] / 2 + 1; m_ = hw + S + 4; i0, i1 = max(0, int((X[a] - m_ - GX) // ST)), min(W, int((X[a] + m_ - GX) // ST) + 2); j0, j1 = max(0, int((Y[a] - m_ - GY) // ST)), min(H, int((Y[a] + m_ - GY) // ST) + 2)
        if i0 >= i1 or j0 >= j1: continue
        px, py = np.meshgrid(gx[i0:i1], gy[j0:j1]); u = (px - X[a]) * ux + (py - Y[a]) * uy; w = np.abs(-(px - X[a]) * uy + (py - Y[a]) * ux); V = NEW[j0:j1, i0:i1]; m = (u > -.8) & (u < S + 1.6) & (w < hw); V[m] = np.minimum(V[m], np.interp(u, es, z[e])[m])
        if not need: continue
        P = shapely.points(px, py)
        for i in GT.query(Point(X[a], Y[a]), predicate="dwithin", distance=r["width"] + 14):
            dd, zz = below(r, i, P); m = (dd < GR[i]["width"] / 2 + 1.5) & (z[a] - zz > 2.2) & ((u < need + .5) | (w > hw)) & (np.hypot(px - X[a], py - Y[a]) < m_); V[m] = np.minimum(V[m], zz[m])
    # ---- profiles and underpass holes
    g = lambda x, y: samp(NEW, T, np.atleast_1d(x), np.atleast_1d(y)); prof, und, openp, roof = {}, {}, [], []; KEEP = np.fromiter(keep, int, len(keep)); polys = lambda G: [p for p in getattr(G, "geoms", [G]) if p.geom_type == "Polygon" and p.area > 3]
    for r in roads:
        i = r["id"]
        if i not in CH: continue
        q, s = CH[i]; h = hole[q]; far = (X[q] < GX + 8) | (X[q] > x1 - 8) | (Y[q] < GY + 8) | (Y[q] > y1 - 8); prof[i] = (s.round(3), (z[q] if r["bridge"] else np.where(h | far | np.isin(q, KEEP), z[q], g(X[q], Y[q]))).round(3)); k = np.flatnonzero(h)
        if r["kind"] not in DRIVE or r["bridge"] or len(k) < 2 or s[k[-1]] - s[k[0]] < 1: continue
        s0, s1 = float(s[k[0]]), float(s[k[-1]]); und[i] = dict(s0=s0, s1=s1, tunnel=i in TUN)
        (roof if i in TUN else openp).append(substring(LineString(np.column_stack([X[q], Y[q]])), s0, s1).buffer(r["width"] / 2 + SIDE, cap_style=2, join_style=2))
    tunnels = unary_union(roof); opened = unary_union(polys(unary_union(openp).buffer(.3, join_style=2).buffer(-.3, join_style=2).difference(tunnels)))
    if not opened.is_empty:                          # streets and paths that cross above an open ramp: the roof reaches below them where there is enough height
        OT = []
        for r in roads:
            if len(r["pts"]) < 2 or r["id"] in und or r["bridge"] or r["tunnel"] or r["layer"] < 0 or r["kind"].startswith("rail_sub"): continue
            l = LineString([p[:2] for p in r["pts"]]); x = l.intersection(opened)
            for p in getattr(x, "geoms", [x]):
                if p.length > 3: OT.append(p.buffer(r["width"] / 2 + (2.4 if r["kind"] in DRIVE and r["kind"] != "service" else .6), cap_style=3))
        deep = unary_union([substring(LineString(np.column_stack([X[CH[i][0]], Y[CH[i][0]]])), a, b).buffer(9, cap_style=2) for i in und for a, b in [(s0, s1) for q, s in [CH[i]] for k in [np.flatnonzero(hole[q] & (NET["surf0"][q] - z[q] > 3.75))] if len(k) > 1 for s0, s1 in [(float(s[k[0]]), float(s[k[-1]]))]]] or [Point(1e7, 1e7).buffer(1)])
        more = unary_union(polys(unary_union(OT).intersection(opened).intersection(deep))) if OT else None
        if more is not None and not more.is_empty: opened = unary_union(polys(opened.difference(more.buffer(.02)))); tunnels = unary_union([tunnels, more]).buffer(.05, join_style=2).buffer(-.05, join_style=2)
    strips = unary_union(strips)
    SF = pickle.load(open(d + "surfaces_raw.pkl", "rb")); cells = L_(d, "cells.json")         # class 'cut' = exactly the open ramps
    for c, e in SF.items():
        if c not in cells: continue
        b = box(*cells[c]["bounds"])
        if not strips.is_empty and strips.intersects(b):     # no ground below the first metres of a deck: abutments close the gap
            for k in list(e):
                e[k] = unary_union(polys(shapely.make_valid(e[k].difference(strips))) or [Point(0, 0)])
                if e[k].area < .05: e.pop(k)
        if "cut" not in e and not opened.intersects(b): continue
        cut = opened.intersection(b); old = e.pop("cut", None)
        for k in list(e):
            e[k] = unary_union([p for p in shapely.get_parts(shapely.make_valid(e[k].difference(cut))) if p.geom_type in ("Polygon", "MultiPolygon")])
            if e[k].is_empty or e[k].area < .05: e.pop(k)
        if old is not None and old.difference(cut).area > .05: e["carriageway"] = unary_union([e["carriageway"], old.difference(cut)]) if "carriageway" in e else old.difference(cut)
        if cut.area > .05: e["cut"] = cut
    # ---- junctions: nodes where 3 or more road arms meet. clear = metres along the arm until it has left the crossing roads
    arms, JN = collections.defaultdict(list), []
    for r in roads:
        i = r["id"]
        if i not in CH or r["kind"] not in DRIVE: continue
        q, s = CH[i]
        for k, a in enumerate(q.tolist()):
            if a not in NET["nodes"] or not (GX < X[a] < x1 and GY < Y[a] < y1): continue
            for sgn in (1, -1):
                js = range(k + 1, len(q)) if sgn == 1 else range(k - 1, -1, -1)
                if not len(js): continue
                j = next((j for j in js if math.hypot(X[q[j]] - X[a], Y[q[j]] - Y[a]) > 4), js[-1]); dx, dy = X[q[j]] - X[a], Y[q[j]] - Y[a]; l = math.hypot(dx, dy)
                if l > .1: arms[a].append((i, float(s[k]), sgn, dx / l, dy / l, r["width"], r["kind"]))
    for a, R in arms.items():
        if len(R) < 3: continue
        out = []
        for i, s, sgn, dx, dy, w0, k in R:
            cl = 0.0
            for i2, s2, g2, ex, ey, w2, _ in R:
                sn, cs = abs(dx * ey - dy * ex), dx * ex + dy * ey
                if (i2, s2, g2) != (i, s, sgn) and sn > .3: cl = max(cl, min(28.0, w2 / 2 / sn + (w0 / 2 * cs / sn if cs > 0 else 0)))
            out.append(dict(road=i, s=s, sign=sgn, dir=[round(dx, 4), round(dy, 4)], width=w0, kind=k, clear=round(cl, 2)))
        JN.append(dict(x=float(X[a]), y=float(Y[a]), z=float(z[a]), arms=out))
    # ---- refresh stored heights, then swap all files in
    NEWF = []
    def put(n, o):
        p = d + n + ".new"; NEWF.append(n)
        if n.endswith("json"):
            with open(p, "w", encoding="utf-8") as f: json.dump(o, f, ensure_ascii=False, separators=(",", ":"))
        else:
            with open(p, "wb") as f: np.save(f, o) if n.endswith("npy") else pickle.dump(o, f)
    for r in roads:
        p = np.array(r["pts"], float); s = np.r_[0, np.cumsum(np.hypot(*np.diff(p[:, :2], axis=0).T))]; r["z"] = [R2(v) for v in (np.interp(s, *prof[r["id"]]) if r["id"] in prof else g(p[:, 0], p[:, 1]))]
    B, P, TR, LN, AR = (L_(d, n + ".json") if os.path.exists(d + n + ".json") else None for n in ("buildings", "points", "tram", "lines", "areas"))
    for b in B or []: c = np.array(b["ring"]); q = g(c[:, 0], c[:, 1]); b["ground_min"], b["ground_max"] = R2(q.min()), R2(q.max())
    for v in (P or {}).values():
        if v:
            for p, h in zip(v, g([p["x"] for p in v], [p["y"] for p in v])): p["z"] = R2(h)
    for t in (TR or []) + (LN or []):
        if t.get("pts"): c = np.array(t["pts"], float); t["z"] = [R2(v) for v in g(c[:, 0], c[:, 1])]
    for a in AR or []: a["z"] = R2(g(*np.mean(np.array(a["ring"], float)[:, :2], axis=0))[0])
    net = dict(prof=prof, under=und, holes=[list(p.exterior.coords)[:-1] for p in polys(opened)], roofs=[list(p.exterior.coords)[:-1] for p in polys(tunnels)], junctions=JN, slab=slab)
    for n, o in (("terrain.npy", NEW), ("roadnet.pkl", net), ("surfaces.pkl", SF), ("roads.json", roads), ("buildings.json", B), ("points.json", P), ("tram.json", TR), ("lines.json", LN), ("areas.json", AR)):
        if o is not None: put(n, o)
    put("roads_done.json", {n: md5(d + n + ".new") for n in ("terrain.npy", "surfaces.pkl")})
    for n in NEWF: os.replace(d + n + ".new", d + n)
    # ---- report
    def stat(Zt, after):
        j, c, gr = [], [], []
        for r in roads:
            i = r["id"]
            if i not in prof or r["kind"] not in DRIVE: continue
            q, s = CH[i]; special = r["bridge"] or hole[q].any()
            if s[-1] < 12 or special and not after or X[q].min() < GX or X[q].max() > x1 or Y[q].min() < GY or Y[q].max() > y1: continue
            t = np.arange(0, s[-1], 2.0); x, y = np.interp(t, s, X[q]), np.interp(t, s, Y[q]); k = np.diff(np.interp(t, *prof[i]) if special else samp(Zt, T, x, y)) / 2; j += list(np.abs(np.diff(k)) * 100); gr += list(np.abs(k) * 100)
            if not special: dx, dy = np.gradient(x), np.gradient(y); l = np.hypot(dx, dy) + 1e-9; h = max(.4, r["width"] / 2 - .5); c += list(np.abs(samp(Zt, T, x - dy / l * h, y + dx / l * h) - samp(Zt, T, x + dy / l * h, y - dx / l * h)) / (2 * h) * 100)
        f = lambda a: np.percentile(a, [50, 99, 99.9]).round(2).tolist() if a else None; return dict(bend=f(j), cross=f(c), grade=f(gr))
    return dict(dir=d, junctions=len(JN), cut_m2=round(opened.area), roof_m2=round(tunnels.area), posts=int((np.abs(NEW - RAW) > .02).sum()), max_change=R2(np.abs(NEW - RAW).max()), before=stat(RAW, False), after=stat(NEW, True))
NET = None
def main():
    global NET; a = sys.argv[1:]; opt = lambda k, v: a[a.index(k) + 1] if k in a else v
    if "--city" in a: dirs = [d for d in sorted(glob.glob(opt("--city", "") + "/regions/r*/")) if os.path.exists(d + "terrain.npy") and os.path.exists(d + "surfaces.pkl")]
    else: dirs = [os.path.abspath(a[0]) + "/" if a else os.path.dirname(os.path.dirname(os.path.abspath(__file__))) + "/data/"]
    jobs = min(len(dirs), int(opt("--jobs", 10))); ctx = mp.get_context("fork")
    with ctx.Pool(jobs) as p: NET = solve(dirs, p)
    only = opt("--only", None); todo = [d for d in dirs if not only or os.path.basename(d[:-1]) in only.split(",")]; rep = []
    with ctx.Pool(jobs) as p:
        for r in p.imap_unordered(apply, todo): rep.append(r); say(json.dumps(r) if len(dirs) < 4 else f'{os.path.basename(r["dir"][:-1])}: junctions {r["junctions"]}, max change {r["max_change"]}, after {r["after"]}')
    if "--city" in a: json.dump(rep, open(opt("--city", "") + "/roads_report.json", "w"))
    say("done")
if __name__ == "__main__": main()
