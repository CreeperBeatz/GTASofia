"""Main streets whose default width puts mapped houses into a driving lane: the kerb goes to .3 m from the wall there, only on the stretch concerned, with smooth ends (10 m, longer where the street moves over by more than 1 m). Writes a plan for street_fix.py stage.
  street_width.py OUT.json [PLAN_TO_ADD_TO.json]      (the second plan = buildings that come back or change, see buildings_restore.py)
Width left: what the houses allow, at least 5 m two-way and 3 m one-way; where that does not fit on one side the street moves over to the other; places with less than 3 m between houses are listed (noroom)."""
import sys, os, json, math, collections
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np, shapely
from shapely.geometry import Polygon, LineString, Point, box
from shapely.ops import unary_union, substring
import street_fix as F
GAP, TAPER, SIDE = .3, 10.0, 2.5; U = lambda L: unary_union(L or [Polygon()]); MAIN = ("motorway", "trunk", "primary", "secondary", "tertiary")
oneway = lambda q: q["tags"].get("oneway") in ("yes", "1", "true", "-1") or q["tags"].get("junction") in ("roundabout", "circular")
def stations(l): n = max(2, int(math.ceil(l.length)) + 1); return np.linspace(0, l.length, n)
def frame(l, S):
    X = shapely.get_coordinates(shapely.line_interpolate_point(l, S)); a, b = (shapely.get_coordinates(shapely.line_interpolate_point(l, np.clip(S + d, 0, l.length))) for d in (-.8, .8)); t = b - a; t /= np.maximum(np.hypot(*t.T), 1e-9)[:, None]; return X, np.column_stack([-t[:, 1], t[:, 0]])
def _walls(a):
    """{way: [(station, left end, right end of the free strip, house reaches in)]}: metres to the left of the road line, only in this region's own cells."""
    r, back, cut = a; from ks.data import D; D.use(r); import ks.roads as R
    new = {q["id"]: q["record"] for q in cut}; BL = [new.get(b["id"], b) for b in D.buildings] + [q["record"] for q in back]; BL = [b for b in BL if b["kind"] not in ("roof", "carport", "canopy") and (b["min_height"] or 0) <= 3]; ids = {b["id"] for b in D.buildings}; BP, gate = [], set()      # gateways keep their own opening (ks.roads._passage) and are left alone
    for b in BL:
        p = R._passage(b["id"]) if b["id"] in ids and b["id"] not in new else None; BP.append(F.poly(b).difference(p["area"]) if p else F.poly(b))
        if p: gate.add(b["id"])
    T = shapely.STRtree(BP); own = set(D.cells); out, recs = {}, {}
    for q in R.drivable():
        if q["bridge"] or q["tunnel"] or q["layer"] < 0 or not q["kind"].startswith(MAIN): continue
        l, w = R.line(q), q["width"]; h = [k for k in T.query(l.buffer(w / 2 - .1, cap_style=2), predicate="intersects")]; recs[q["id"]] = q
        if not h: continue
        lane = U([LineString(v[:, :2]).buffer(R.CAR_W) for v, _ in R.lane_lines(q, 2, trim=False)]); deep = {BL[k]["id"] for k in h if BL[k]["id"] not in gate and BP[k].intersection(lane).area > .1 and BP[k].intersection(l.buffer(w / 2 - .4, cap_style=2)).area > 1.5}
        if not deep: continue
        S = stations(l); X, N = frame(l, S); M = w / 2 + SIDE + 1.5; L = []
        for s, c, n in zip(S, X, N):
            if F.cellof(*c) not in own: continue
            t = np.array([n[1], -n[0]]); z = Polygon([c - n * M - t * .55, c + n * M - t * .55, c + n * M + t * .55, c - n * M + t * .55]); occ = []
            for k in T.query(z, predicate="intersects"):
                for p in shapely.get_parts(BP[k].intersection(z)):
                    if p.geom_type == "Polygon" and p.area > .01: v = (shapely.get_coordinates(p) - c) @ n; occ.append((v.min(), v.max(), BL[k]["id"]))
            occ.sort(); e, fr = -M, []
            for a_, b_, _ in occ + [(M, M, 0)]:
                if a_ > e: fr.append((e, a_))
                e = max(e, b_)
            f = max(fr or [(0, 0)], key=lambda v: min(v[1], w / 2) - max(v[0], -w / 2)); lo = f[0] + GAP if f[0] > -M + .01 else -M; hi = f[1] - GAP if f[1] < M - .01 else M
            inn = lambda v: v[0] < w / 2 - .05 and v[1] > -w / 2 + .05; L.append((float(s), float(lo), float(hi), sorted({v[2] for v in occ if inn(v) and v[2] not in gate})))
        run = []                                                             # only stretches with a house in a lane; smaller touches right beside them go along
        for k in [k for k, v in enumerate(L) if v[3]]:
            if run and k - run[-1][-1] <= 12: run[-1].append(k)
            else: run.append([k])
        ok = {k for u in run if any(set(L[k][3]) & deep for k in u) for k in u}; L = [v if k in ok else (*v[:3], []) for k, v in enumerate(L)]
        if ok: out[q["id"]] = L
    return out, recs
def smooth(v, L):
    """Highest of the values around, fading out over L metres (stations are about 1 m apart)."""
    o = np.zeros(len(v))
    for i in np.flatnonzero(v > .01): d = np.abs(np.arange(len(v)) - i); l = max(L, 10 * v[i]); x = np.clip(1 - np.maximum(d - 1.5, 0) / l, 0, 1); o = np.maximum(o, v[i] * x * x * (3 - 2 * x))
    return o
def chains(W, recs):
    """Streets with houses in them, joined end to end with the ways that continue them: [[(way id, forward)]]."""
    end = collections.defaultdict(list)
    for i, q in recs.items():
        for e in (0, -1): end[tuple(round(v, 2) for v in q["pts"][e][:2])].append((i, e))
    def head(q, e): p = q["pts"] if e == 0 else q["pts"][::-1]; a, b = p[0], p[1]; l = math.dist(a[:2], b[:2]) or 1; return np.array([(b[0] - a[0]) / l, (b[1] - a[1]) / l])
    used, out = set(), []
    def grow(i, e):                                                          # ways that go on behind end e of way i, up to 60 m
        o, far = [], 0
        while far < 60:
            q = recs[i]; k = tuple(round(v, 2) for v in q["pts"][e][:2]); C = [(float(head(q, e) @ head(recs[j], f)), j, f) for j, f in end[k] if j != i and j not in used and recs[j]["width"] == q["width"] and oneway(recs[j]) == oneway(q)]
            if not C or min(C)[0] > -.75: break
            _, j, f = min(C); used.add(j); o.append((j, f == 0)); far = 0 if j in W else far + LineString(recs[j]["pts"]).length; i, e = j, -1 if f == 0 else 0
        return o
    for i in W:
        if i in used: continue
        used.add(i); b = grow(i, -1); a = grow(i, 0); out.append([(j, not f) for j, f in a[::-1]] + [(i, True)] + b)
    return out
def solve(ch, W, recs):
    q0 = recs[ch[0][0]]; w = q0["width"]; need = min(w, 3.0 if oneway(q0) or w < 5 else 5.0); P, A, B, H, way, M = [], [], [], [], [], w / 2 + SIDE
    for i, f in ch:
        l = LineString([p[:2] for p in recs[i]["pts"]]); S = stations(l); X, N = frame(l, S); v = {round(s, 3): (a, b, h) for s, a, b, h in W.get(i, [])}; k = range(len(S)) if f else range(len(S))[::-1]; sg = 1 if f else -1
        for j in k: a, b, h = v.get(round(float(S[j]), 3), (-M, M, [])); a, b = (a, b) if f else (-b, -a); P.append((*X[j], *(N[j] * sg))); A.append(max(a, -M)); B.append(min(b, M)); H.append(h); way.append((i, float(S[j])))
    A, B = np.array(A), np.array(B); on = np.array([bool(h) for h in H]); ia, ib = np.where(on, np.maximum(A + w / 2, 0), 0), np.where(on, np.maximum(w / 2 - B, 0), 0); ia[ia < .05] = 0; ib[ib < .05] = 0
    a, b = -w / 2 + smooth(ia, TAPER), w / 2 - smooth(ib, TAPER)
    for _ in range(3):                                                       # too narrow: over to the other side, as far as its houses allow
        m = need - (b - a); ra, rb = np.maximum(a - A, 0), np.maximum(B - b, 0); m = np.maximum(m, 0); pb = np.where(ia >= ib, np.minimum(m, rb), np.minimum(np.maximum(m - ra, 0), rb)); pa = np.minimum(m - pb, ra); a = a - np.minimum(smooth(pa, TAPER), ra); b = b + np.minimum(smooth(pb, TAPER), rb)
    for _ in range(4): a, b = (np.r_[v[0], (v[:-2] + 2 * v[1:-1] + v[2:]) / 4, v[-1]] for v in (a, b)); a = np.where(on, np.maximum(a, A), a); b = np.where(on, np.minimum(b, B), b)
    return dict(w=w, P=np.array(P), a=a, b=b, way=way, on=on, H=H, need=need, free=B - A, ch=ch)
def pieces(c, recs, taken):
    """Cuts the ways of a chain where the width changes. {way: [dict(id, pts, s0, s1, width, changed)]}, moved nodes."""
    P, w = c["P"], c["w"]; m, wd = (c["a"] + c["b"]) / 2, c["b"] - c["a"]; out, nodes, k = {}, [], 0; Q = P[:, :2] + P[:, 2:] * m[:, None]
    for i, f in c["ch"]:
        r = recs[i]; n = len(stations(LineString([p[:2] for p in r["pts"]]))); J = range(k, k + n); k += n; J = list(J) if f else list(J)[::-1]; S = np.array([c["way"][j][1] for j in J]); D = np.array([wd[j] for j in J]); mm = np.array([abs(m[j]) for j in J]); X = np.array([Q[j] for j in J]); ch = (np.abs(D - w) > .12) | (mm > .06)
        if not ch.any(): continue
        u = np.flatnonzero(ch)
        for x, y in zip(u, u[1:]):                                           # few, long pieces: every road record gets its own cracks, patches and manholes
            if S[y] - S[x] < 25: ch[x:y] = True
        if S[u[0]] < 12: ch[:u[0]] = True
        if S[-1] - S[u[-1]] < 12: ch[u[-1]:] = True
        ps = np.r_[0, np.cumsum(np.hypot(*np.diff(np.array([p[:2] for p in r["pts"]], float), axis=0).T))]; cuts = [0]
        for j in range(1, n - 1):
            g = D[cuts[-1]:j + 2]
            if (ch[j] != ch[j - 1] or ch[j] and g.max() - g.min() > 2.2) and S[j] - S[cuts[-1]] >= 12: cuts.append(j)
        if len(cuts) > 1 and S[-1] - S[cuts[-1]] < 12: cuts.pop()
        cuts.append(n - 1); L = []
        node = {}
        for p, s in zip(r["pts"], ps):                                       # vertices that other streets share move with the street
            j = int(np.argmin(np.abs(S - s))); off = np.interp(s, S, [m[j_] for j_ in J]); nn = P[J[j]][2:]; q = [round(float(p[0] + nn[0] * off), 2), round(float(p[1] + nn[1] * off), 2)] if abs(off) > .03 else [p[0], p[1]]; key = (round(p[0], 2), round(p[1], 2))
            if key in taken: q = list(taken[key])
            else: taken[key] = tuple(q)
            node[float(s)] = q
            if q != [p[0], p[1]]: nodes.append([p[0], p[1], *q])
        at = lambda j: node.get(float(min(ps, key=lambda v: abs(v - S[j]))), None) if min(abs(ps - S[j])) < .02 else [round(float(v), 2) for v in X[j]]
        for a, b in zip(cuts, cuts[1:]):
            cg = ch[a:b + 1].mean() > .5 or ch[a + 1:b].any(); inner = [(float(s), q) for s, q in node.items() if S[a] + .02 < s < S[b] - .02]
            if cg:
                g = LineString([at(a)] + [list(X[j]) for j in range(a + 1, b)] + [at(b)]); keep = {tuple(v) for v in g.simplify(.04).coords}; pts = [(S[j], [round(float(v), 2) for v in X[j]]) for j in range(a + 1, b) if tuple(X[j]) in keep and all(abs(S[j] - s) > .7 for s, _ in inner)] + inner
            else: pts = inner
            L.append(dict(pts=[at(a)] + [list(q) for _, q in sorted(pts)] + [at(b)], s0=float(S[a]), s1=float(S[b]), width=round(max(3.0, float(D[a:b + 1].min())), 1) if cg else w, changed=bool(cg)))
        big = max(range(len(L)), key=lambda j: (not L[j]["changed"], L[j]["s1"] - L[j]["s0"]))
        for j, q in enumerate(L): q["id"] = i if j == big else f"{i}.{j + 1}"
        out[i] = L
    return out, nodes
def ground(c, others, houses):
    """(becomes carriageway, becomes pavement) along a chain."""
    P = c["P"]; w = c["w"]; s = (np.abs(c["a"] + w / 2) > .03) | (np.abs(c["b"] - w / 2) > .03); L = lambda o, k: P[k:k + 2, :2] + P[k:k + 2, 2:] * np.broadcast_to(o, len(P))[k:k + 2, None]; old, new = [], []
    for k in range(len(P) - 1):
        if not (s[k] or s[k + 1]) or math.dist(P[k][:2], P[k + 1][:2]) < .01: continue
        for O, a, b in ((old, -w / 2, w / 2), (new, c["a"], c["b"])): O.append(shapely.make_valid(Polygon(np.vstack([L(a, k), L(b, k)[::-1]]))).buffer(.01))
    old, new = U(old), U(new); L = LineString(P[:, :2]); others = [(o, l) for o, l in others if o.intersects(old.envelope)]; near = U([o for o, _ in others]); h = U([g.buffer(GAP - .03, join_style=2) for g in houses if g.intersects(new.buffer(8))])
    mouth = U([Point(v).buffer(13) for _, l in others for v in l.coords if L.distance(Point(v)) < .1 and Point(v).distance(old) < 3]); both = U([new, near]); corner = U([both.buffer(3.5).buffer(-3.5).difference(both).intersection(mouth).difference(h).buffer(-.03).buffer(.05)])      # kerbs turn into side streets in a curve
    b0 = U([old, near]); was = b0.buffer(5.2).buffer(-5.2).difference(b0).intersection(mouth).buffer(.05)      # the curve the kerb made before
    return F.clean(U([new, corner]).difference(old).difference(h).buffer(-.02).buffer(.02)), F.clean(U([old.buffer(.05), was]).difference(new).difference(near).difference(corner).buffer(-.03).buffer(.03))
def main(out, add=None):
    p = F.J(add) if add else {}; back, cut = p.get("back", []), p.get("recut", []); R = F.regs(); W, recs = collections.defaultdict(list), {}
    for o, q in F.pmap(_walls, [(r, [b for b in back], cut) for r in R], 3):
        recs.update(q); [W[i].extend(v) for i, v in o.items()]
    W = {i: sorted({v[0]: v for v in L}.values()) for i, L in W.items()}; C = [solve(c, W, recs) for c in chains(W, recs)]; taken, ways, nodes, info, noroom = {}, {}, [], [], []
    for c in C: a, b = pieces(c, recs, taken); ways.update(a); nodes += b
    allr, B = {}, {}
    for r in R:
        for q in F.J(F.folder(r) + "roads.json"): allr.setdefault(q["id"], q)
        for b in F.J(F.folder(r) + "buildings.json"): B.setdefault(b["id"], b)
    B.update({q["id"]: q["record"] for q in back + cut}); bl = [F.poly(b) for b in B.values() if b["kind"] not in ("roof", "carport", "canopy") and (b["min_height"] or 0) <= 3]; BT = shapely.STRtree(bl); from ks import roads as RR; dr = [q for q in allr.values() if q["kind"] in RR.DRIVE and not q["bridge"] and q["layer"] >= 0 and len(q["pts"]) > 1]; ob = [LineString([v[:2] for v in q["pts"]]).buffer(q["width"] / 2, cap_style=2) for q in dr]; OT = shapely.STRtree(ob); shift, pave = [], []
    for c in C:
        l = LineString(c["P"][:, :2]); me = {i for i, _ in c["ch"]}; z = l.buffer(c["w"] / 2 + 4); g, v = ground(c, [(ob[k], LineString([v[:2] for v in dr[k]["pts"]])) for k in OT.query(z) if dr[k]["id"] not in me], [bl[k] for k in BT.query(z)]); n = c["b"] - c["a"]; k = np.flatnonzero(c["on"])
        if not g.is_empty: shift.append(dict(wkt=shapely.to_wkt(g, rounding_precision=2)))
        if not v.is_empty: pave.append(dict(wkt=shapely.to_wkt(v, rounding_precision=2)))
        run = []
        for j in k:
            if run and j - run[-1][-1] <= 12: run[-1].append(j)
            else: run.append([j])
        for u in run:
            q = recs[c["way"][u[len(u) // 2]][0]]; e = range(u[0], u[-1] + 1); i = min(e, key=lambda j: n[j]); info.append(dict(street=q["tags"].get("name") or "", kind=q["kind"], road=q["id"], x=round(float(c["P"][i][0]), 1), y=round(float(c["P"][i][1]), 1), len=len(e), old=c["w"], width=round(float(n[i]), 2), moved=round(float(np.abs((c["a"] + c["b"]) / 2)[list(e)].max()), 2), free=round(float(c["free"][list(e)].min()), 2), need=c["need"], houses=sorted({h for j in e for h in c["H"][j]})))
    noroom = [q for q in info if q["width"] < 2.95]; p.update(shift=p.get("shift", []) + shift, pave=p.get("pave", []) + pave, ways=ways, nodes=[list(v) for v in {tuple(v) for v in nodes}], narrowed=info, noroom=noroom); json.dump(p, open(out, "w"), ensure_ascii=False)
    print("places", len(info), "m", sum(q["len"] for q in info), "houses", len({h for q in info for h in q["houses"]}), "ways cut", len(ways), "pieces", sum(len(v) for v in ways.values()), "nodes moved", len(p["nodes"]), "to carriageway", round(sum(shapely.from_wkt(s["wkt"]).area for s in shift)), "to pavement", round(sum(shapely.from_wkt(s["wkt"]).area for s in pave)), "m2")
    for q in sorted(info, key=lambda q: q["width"]): print(" ", q["street"], q["kind"], q["road"], q["x"], q["y"], "len", q["len"], f"{q['old']} -> {q['width']}", "moved", q["moved"], "free", q["free"], "need", q["need"], len(q["houses"]), "NO ROOM" if q in noroom else "")
if __name__ == "__main__": main(*sys.argv[1:3])
