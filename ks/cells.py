"""Turns the cached pieces of a cell into website tiles (near tiles, level 1) and into the raw material of the far levels; assembles 1 km and 2 km tiles.
Runs inside the region workers of ks/live2.py."""
import os, json, hashlib, pickle, math, functools, time
import numpy as np
from . import build as B, pack as PK, bake as BK
from . import fartile as FT
from .tile import Tile
from .data import D, ground, surfaces
SITE = os.environ.get("KS_SITE", "/srv/krasno/site"); WORK = os.environ.get("KS_CITYWORK", "/srv/krasno/work/city"); VER = "5"; REGION = os.environ.get("KS_REGION") or "sample"
SKIP_TOP = {"barriers"}                                                # ground modules whose walls and fences keep a shape at level 1
TREEMOD = ("trees",)
md = lambda *a: hashlib.md5("|".join(map(str, a)).encode()).hexdigest()[:16]
def save_tile(kind, t):
    """Content-addressed file: t/KIND_HASH.bin -> [file, triangles, bytes, bytes in graphics memory]"""
    data = t.done(); n = f"t/{kind}_{hashlib.md5(data).hexdigest()[:14]}.bin"; f = f"{SITE}/{n}"
    if os.path.exists(f): os.utime(f)
    else: open(f"{f}.{os.getpid()}", "wb").write(data); os.replace(f"{f}.{os.getpid()}", f)
    return [n, t.tris, len(data), int(t.raw)]
@functools.lru_cache(None)
def matids(): return {n: i for i, n in enumerate(json.load(open(SITE + "/mats.json"))["mats"])}
SIGN = {"color": "#ffffff", "rough": 0.6, "glow": 0.6}                                  # its first entry; the present one counts only for full cells (signver)
def signver(): k = BK.materials().get("sign"); return [] if k == SIGN else ["sign" + json.dumps(k)]
@functools.lru_cache(None)
def _mt():
    v = B._cellver(); return [(v or {}).get("mt", {}).get(f) or os.stat(f"/srv/krasno/city/regions/{REGION}/{f}").st_mtime_ns for f in ("surfaces.pkl", "terrain.npy")], (v or {}).get("cells", {})
def quickver(cell): m, c = _mt(); return [*m, *([c[cell]] if cell in c else [])]
@functools.lru_cache(None)
def matver():
    """Only the basic materials count: new ones are used only by modules that change themselves."""
    K = {**BK.materials(), "sign": SIGN}; return md(json.dumps([[n, K.get(n)] for n in list(matids())[:50]]))
def bucket(n, d):
    """o opaque, c cut-out or two-sided, t see-through, m:NAME = keeps its own material (special shaders)"""
    return f"m:{n}" if d.get("kit") or d.get("sway") or d.get("orm") else "t" if d.get("opacity", 1) < 1 else "c" if d.get("alphaTest") or d.get("double") else "o"
UVV = "2"                                                              # version of the texture coordinates in near tiles: full cells with another one get new near tiles from the cached packs, the far levels stay
def wrap(T, I, w, q):
    """Texture coordinates (int, 1/8192) -> int16 in units of q/8192. Whole periods w, counted from the WORLD origin, are taken off, so the pattern stays in place across meshes and cells.
    One offset for all where that fits, else one per connected piece, else one per triangle (its points are doubled). -> U, source vertex of every point (None = unchanged), I, number of clipped points"""
    T = T.astype("i8"); w = np.asarray(w, float); lim = 32767 * q; fin = lambda D: np.clip(np.round(D / q), -32768, 32767).astype("<i2")
    D = T - np.round(np.floor(T.min(0) / w) * w).astype("i8")
    if D.max() <= lim: return fin(D), None, I, 0
    from scipy.sparse import coo_matrix
    from scipy.sparse.csgraph import connected_components
    n = len(T); J = I.reshape(-1, 3).astype("i8"); a = np.concatenate([J[:, 0], J[:, 1]]); b = np.concatenate([J[:, 1], J[:, 2]]); m, lab = connected_components(coo_matrix((np.ones(len(a), "i1"), (a, b)), (n, n)), directed=False)
    o = np.argsort(lab, kind="stable"); st = np.searchsorted(lab[o], np.arange(m)); lo, hi = np.minimum.reduceat(T[o], st), np.maximum.reduceat(T[o], st); k = np.round((lo + hi) / 2 / w)[lab]; D = T - np.round(k * w).astype("i8"); bad = (np.abs(D) > lim).any(1)[J].any(1)
    if not bad.any(): return fin(D), None, I, 0
    B_ = J[bad]; X = T[B_]; kt = np.repeat(np.round((X.min(1) + X.max(1)) / 2 / w), 3, 0).astype("i8"); u, inv = np.unique(np.column_stack([B_.reshape(-1), kt]), axis=0, return_inverse=True); J = J.copy(); J[bad] = n + inv.reshape(-1, 3); E = T[u[:, 0]] - np.round(u[:, 1:] * w).astype("i8")
    return fin(np.vstack([D, E])), np.concatenate([np.arange(n), u[:, 0]]), J.reshape(-1).astype("<u4"), int((np.abs(E) > lim).any(1).sum())
def axisfix(P, T, N, I):
    """mesh.py chooses the plane of a standard texture (yz, xz or xy) per POINT from its normal, so walls at 45 degrees and round shapes can mix planes in one triangle. Such triangles get one plane and points of their own. -> None or (source vertex, T, I)"""
    J = I.reshape(-1, 3).astype("i8"); p = P * (PK.UV / 1000.); near_ = lambda a, b: np.abs(a - b) < PK.UV * .002; ux, uy, vy, vz = near_(T[:, 0], p[:, 0]), near_(T[:, 0], p[:, 1]), near_(T[:, 1], p[:, 1]), near_(T[:, 1], p[:, 2])
    A = (uy & vz, ux & vz, ux & vy); b = (A[0] | A[1] | A[2])[J].all(1) & ~(A[0][J].all(1) | A[1][J].all(1) | A[2][J].all(1))
    if not b.any(): return None
    v = J[b].reshape(-1); a = np.repeat(np.abs(N[J[b]][..., :3].astype("i4").sum(1)).argmax(1), 3); u = np.where(a == 0, p[v, 1], p[v, 0]); w = np.where(a == 2, p[v, 1], p[v, 2]); J = J.copy(); J[b] = len(P) + np.arange(len(v)).reshape(-1, 3)
    return np.concatenate([np.arange(len(P)), v]), np.vstack([T, np.round(np.column_stack([u, w])).astype(T.dtype)]), J.reshape(-1).astype("<u4")
def near(t, p):
    """Adds a pack to a near tile. UV unit: 1/128 m for materials with a size in metres, else 1/8192. -> [points with clipped texture coordinates, points with a texture]"""
    K, ids, G = BK.materials(), matids(), {}; bad = [0, 0]
    for n, (P, T, N, C, I) in p.items():
        if n not in K: n = "flat"
        d = K[n]; s = d.get("size"); c = C.copy(); c[:, 3] = ids.get(n, 0)
        if not d.get("tex"): U = np.zeros((len(P), 2), "<i2")
        else:
            if s and (a := axisfix(P, T, N, I)): P, N, c, T, I = P[a[0]], N[a[0]], c[a[0]], a[1], a[2]
            if s and list(s) != [1, 1]: U, src, I, x = wrap(T, I, np.array(s) * PK.UV, 64)
            elif np.abs(T).max(initial=0) <= 32767: U, src, x = T.astype("<i2"), None, 0
            else:
                I0 = I; U, src, I, x = wrap(T, I, (PK.UV, PK.UV), 1)
                if x and n + "#m" in ids: U, src, I, x = wrap(T, I0, (PK.UV, PK.UV), 64); c[:, 3] = ids[n + "#m"]          # a pattern of 1 x 1 m on large triangles: the same material with the unit 1/128 m (uber.js)
            if src is not None: P, N, c = P[src], N[src], c[src]
            bad[0] += x; bad[1] += len(U)
        G.setdefault(bucket(n, d), []).append((P, N[:, :3], U, c, I))
    for b, L in G.items():
        off = np.cumsum([0] + [len(x[0]) for x in L[:-1]]); t.add(b, *(np.concatenate([x[k] for x in L]) for k in range(4)), np.concatenate([x[4] + np.uint32(a) for x, a in zip(L, off)]))
    return bad
def flatten(p):
    """pack -> plain coloured triangles (P, N, C sRGB + gloss)"""
    a = BK.soup(p)
    if a is None: return None
    names, T, _ = BK.table(); L = np.array([[T[i].r, T[i].g, T[i].b, T[i].gloss] for i in range(len(names))]); m = np.repeat(a["M"], 3); I = a["I"]; c = np.zeros((len(I), 4), "u1"); c[:, :3] = np.clip((L[m, :3] * (a["C"][I, :3] / 255.) ** 2.2) ** (1 / 2.2) * 255, 0, 255); c[:, 3] = L[m, 3] * 255; return a["P"][I], np.round(a["N"][I] * 127).astype("i1"), c
@functools.lru_cache(None)
def gridindex(n):
    """Triangles of an n x n grid (two per square, counter-clockwise from above) with a skirt along its rim; the skirt's points follow the grid's"""
    i = np.arange(n * n).reshape(n, n); a, b, c, d = i[:-1, :-1].ravel(), i[:-1, 1:].ravel(), i[1:, 1:].ravel(), i[1:, :-1].ravel(); rim = np.concatenate([i[0, :], i[:, -1], i[-1, ::-1], i[::-1, 0]]); k = n * n; j = np.arange(len(rim) - 1); return np.stack([np.stack([a, b, c], 1), np.stack([a, c, d], 1)], 1).reshape(-1, 3), np.stack([k + j, k + j + 1, rim[j + 1], k + j, rim[j + 1], rim[j]], 1).reshape(-1, 3), rim
def grid(x0, y0, size, step, dz, skirt):
    """Ground patch as a regular grid with a skirt -> P int32 mm, N int8"""
    n = int(round(size / step)) + 1; X, Y = np.meshgrid(x0 + np.arange(n) * step, y0 + np.arange(n) * step); Z = ground(X, Y) + dz; e = 1.; N = np.stack([ground(X - e, Y) - ground(X + e, Y), ground(X, Y - e) - ground(X, Y + e), np.full(X.shape, 2 * e)], -1); N /= np.linalg.norm(N, axis=-1)[..., None]; P = np.stack([X, Y, Z], -1).reshape(-1, 3); N = N.reshape(-1, 3); rim = gridindex(n)[2]
    return np.round(np.vstack([P, P[rim] - [0, 0, skirt]]) * 1000).astype("<i4"), np.round(np.vstack([N, N[rim]]) * 127).astype("i1")
def picuv(P, x0, y0, size): return np.clip(np.round((P[:, :2] / 1000. - (x0, y0)) / size * 65535), 0, 65535).astype("<u2")
# mean colours of the finished ground pictures per surface class (measured on 121 complete cells) and their spread: the quick ground before the real one exists
QUICK = dict(bare=(124, 112, 90, 14), building=(120, 117, 112, 0), carriageway=(76, 75, 71, 7), cut=(94, 94, 90, 5), cycleway=(80, 45, 36, 8), flowerbed=(114, 112, 70, 14), grass=(114, 122, 71, 13), industrial=(136, 133, 127, 10), parking=(113, 113, 104, 10), path_paved=(95, 90, 81, 8), path_unpaved=(108, 102, 81, 8), pavement=(126, 119, 109, 8), pitch=(95, 107, 68, 7), playground=(133, 96, 55, 3), steps=(126, 119, 109, 8), tram_bed=(129, 126, 115, 3), water=(84, 104, 112, 6), wood=(100, 108, 60, 12), yard=(135, 126, 96, 14))
def quick_ground(cell, x0, y0, px=512):
    """Ground picture straight from the surface classes, row 0 = south"""
    import rasterio.features as rf
    from rasterio.transform import Affine
    from PIL import Image
    s = 200 / px; S = [(g, QUICK[k]) for k, g in surfaces(cell).items() if k in QUICK and g is not None and not g.is_empty]; m = rf.rasterize([(g, i + 1) for i, (g, _) in enumerate(S)], (px, px), transform=Affine(s, 0, x0, 0, s, y0), dtype="uint8") if S else np.zeros((px, px), "u1")
    L = np.array([QUICK["yard"]] + [c for _, c in S], "f4")[m]; r = np.random.default_rng(int(abs(x0 * 7 + y0 * 13))); n = np.zeros((px, px), "f4")
    for k, w in ((8, .45), (32, .5), (128, .45)): n += w * np.asarray(Image.fromarray(r.normal(size=(k, k)).astype("f4")).resize((px, px), Image.BICUBIC))
    return np.clip(L[..., :3] + (n * L[..., 3])[..., None] * (1, .95, .8), 0, 255).astype("u1")
def cell_job(cell, q, old, oldkeys):
    """Brings one cell up to date. q 0 = quick version without lod 0 (far levels only), 1 = complete. old = tags of the published tiles.
    q 2 = only new texture coordinates: near tiles from the cached packs of the published version, however old it is (fast); the cell stays due for a normal refresh.
    -> dict(tags, rec = changed records, keys, errs)"""
    if q == 2:
        q, t0 = 1, time.time(); bs = D.in_cell("buildings", cell); kb = {k[2:-2]: v for k, v in oldkeys.items() if k[:2] == "b|" and k[-2:] == "|0"}; kg = [v for k, v in oldkeys.items() if k[:2] == "g|" and k[-2:] == "|0"]
        if old.get("q") == 1 and kg and {b["id"] for b in bs} == set(kb) and all(map(PK.has, [*kb.values(), *kg])):
            x0, y0 = D.cells[cell]["bounds"][:2]; Q = [[], [], [], []]; clip, errs = {"B": [0, 0], "G": [0, 0]}, []
            for b in bs: Q[int(b["centre"][0] >= x0 + 100) + 2 * int(b["centre"][1] >= y0 + 100)].append(PK.get(kb[b["id"]]))
            def one(kind, k, packs): t = Tile(); a = near(t, PK.merge(packs)) if packs else [0, 0]; clip[k] = [clip[k][0] + a[0], clip[k][1] + a[1]]; return save_tile(kind, t) if t.V else None
            rec = {"B": [one("b", "B", p) for p in Q], "G": one("g", "G", [PK.get(v) for v in kg])}; a, n = (clip["B"][i] + clip["G"][i] for i in (0, 1)); a > .001 * n and errs.append(f"uv.clip {cell}: {a} of {n} points have clipped texture coordinates")
            return dict(tags={**old, "uv": UVV, "clip": clip}, rec=rec, errs=errs, keys=None, fast=True, t=round(time.time() - t0, 2))
    plan = B.plan(cell); errs, rec, tags = [], {}, dict(old); t0 = time.time()
    def need(sel):
        for k, v in plan.items():
            if sel(k): e = B.make(cell, k, v, oldkeys.get("|".join(map(str, k)))); e and errs.append(f"{k[0]}.{k[1]} lod{k[2]} {cell}: {e}")
    mats, L0 = matver(), 0 if q else 1
    tag = {"B": md(VER, BK.VER, q, mats, *(signver() if q else []), *[v for k, v in plan.items() if k[0] == "b" and k[2] < 2 and (q or k[2] == 1)]), "G": md(VER, BK.VER, q, mats, *[v for k, v in plan.items() if k[0] == "g"], *(["rim2"] if surfaces(cell).get("cut") is not None and not surfaces(cell)["cut"].is_empty else [])) if q else md("quick3", *quickver(cell), *(["whole"] if surfaces(cell).get("cut") is not None and not surfaces(cell)["cut"].is_empty else [])), "I": md(VER, q or "trees", *[v for k, v in plan.items() if k[0] == "i" and (q or k[1] in TREEMOD)])}
    chg = {k for k in tag if old.get(k) != tag[k]}; ff = f"{WORK}/{REGION}/{cell}"; os.makedirs(f"{WORK}/{REGION}", exist_ok=True); F = load(ff) or {}
    if not F: chg = set(tag)
    uvs = q and old.get("uv") != UVV; clip = dict(old.get("clip") or {}) if not uvs else {}
    def neartile(kind, k, packs):
        t = Tile(); a = near(t, PK.merge(packs)) if packs else [0, 0]; c = clip.setdefault(k, [0, 0]); c[0] += a[0]; c[1] += a[1]; return save_tile(kind, t) if t.V else None
    if not chg and not uvs: return dict(tags=tags, rec={}, errs=[], keys=None, t=0)
    x0, y0, x1, y1 = D.cells[cell]["bounds"]
    if "B" in chg:
        need(lambda k: k[0] == "b" and (k[2] == 1 or k[2] == 0 and q)); Q = [[], [], [], []]; J1, J2, low = [], [], []
        for b in D.in_cell("buildings", cell):
            k0, k1 = plan["b", b["id"], L0], plan["b", b["id"], 1]; kf = PK.key("far", BK.VER, mats, k0, k1); qi = int(b["centre"][0] >= x0 + 100) + 2 * int(b["centre"][1] >= y0 + 100)
            if PK.has(kf): f = PK.get(kf)
            else: f = BK.building(PK.get(k0), PK.get(k1)); PK.put(kf, f)
            if q: Q[qi].append(PK.get(k0))
            for l, J in ((1, J1), (2, J2)):
                if f[l]: J.append(dict(f[l], x=qi))
            if q and (min(f["sil"]) < .8 or f["miss"] > .25): low.append([b["id"], f["sil"], f["miss"]])
        if q:
            clip.pop("B", None); rec["B"] = [neartile("b", "B", p) for p in Q]
        F["b1"] = None; j1 = BK.join(J1); F["b2"] = BK.join(J2); F["low"] = low
        if j1 is not None: A, uv = BK.atlas(j1); F["b1"] = dict(P=j1["P"], N=j1["N"], U=uv, C=np.column_stack([j1["C"][:, :3], j1["X"]]), a=(BK.webp(A, 80), A.shape[1], A.shape[0]))
    if "G" in chg:
        from PIL import Image
        q and need(lambda k: k[0] == "g"); g0 = {k[1]: PK.get(v) for k, v in plan.items() if k[0] == "g" and k[2] == 0} if q else {}; g1 = {k[1]: PK.get(v) for k, v in plan.items() if k[0] == "g" and k[2] == 1} if q else {}
        if q: clip.pop("G", None); rec["G"] = neartile("g", "G", list(g0.values()))
        def low_part(p, lim=.6):
            o = {}
            for n, (P, T, N, C, I) in p.items():
                h = P[:, 2] / 1000. - ground(P[:, 0] / 1000., P[:, 1] / 1000.) > lim; J = I.reshape(-1, 3); J = J[~h[J].any(1)].reshape(-1)
                if len(J): o[n] = (P, T, N, C, J)
            return o
        pic = quick_ground(cell, x0, y0) if not q else BK.top(PK.merge([low_part(p) for n, p in g0.items() if n not in SKIP_TOP]), x0, y0, BK.GROUND_PX, 200 / BK.GROUND_PX)[0]; cut = surfaces(cell).get("cut"); P, N = grid(x0, y0, 200, 10, .05, 1.5); T, S, _ = gridindex(21)
        if q and cut is not None and not cut.is_empty:
            import shapely
            a = P[T[::2, 0]][:, :2] / 1000.; hit = shapely.intersects(cut, shapely.box(a[:, 0], a[:, 1], a[:, 0] + 10, a[:, 1] + 10)); T = T[~np.repeat(hit, 2)]; V = []                       # squares at the rim of a cutting: only the part outside it
            for sq in shapely.box(a[hit, 0], a[hit, 1], a[hit, 0] + 10, a[hit, 1] + 10):
                for t3 in shapely.get_parts(shapely.constrained_delaunay_triangles(sq.difference(cut))): c3 = np.asarray(shapely.orient_polygons(t3).exterior.coords)[:3, :2]; len(c3) == 3 and V.append(c3)
            if V: V = np.concatenate(V); T = np.vstack([T, np.arange(len(V)).reshape(-1, 3) + len(P)]); e = .5; Nv = np.stack([ground(V[:, 0] - e, V[:, 1]) - ground(V[:, 0] + e, V[:, 1]), ground(V[:, 0], V[:, 1] - e) - ground(V[:, 0], V[:, 1] + e), np.full(len(V), 2 * e)], -1); Nv /= np.linalg.norm(Nv, axis=1)[:, None]; P = np.vstack([P, np.round(np.column_stack([V, ground(V[:, 0], V[:, 1]) + .05]) * 1000).astype(P.dtype)]); N = np.vstack([N, np.round(Nv * 127).astype(N.dtype)])
        F["g1"] = (P, N, picuv(P, x0, y0, 200), np.vstack([T, S]).reshape(-1).astype("<u4"), (BK.webp(pic, 74), pic.shape[1], pic.shape[0]))
        ex = PK.merge([p for n, p in g1.items() if n in ("barriers", "structures", "cells")]); F["x1"] = flatten(ex); F["x2"] = flatten(g1.get("structures") or {})
        F["pic"] = np.asarray(Image.fromarray(pic[..., :3]).resize((200, 200), Image.BOX)); F["g2"] = grid(x0, y0, 200, 25, .05, 4); F["g3"] = grid(x0, y0, 200, 50, .05, 12)
    if uvs and "B" not in chg:                                         # only the texture coordinates are new
        need(lambda k: k[0] == "b" and k[2] == 0); Q = [[], [], [], []]
        for b in D.in_cell("buildings", cell): Q[int(b["centre"][0] >= x0 + 100) + 2 * int(b["centre"][1] >= y0 + 100)].append(PK.get(plan["b", b["id"], 0]))
        rec["B"] = [neartile("b", "B", p) for p in Q]
    if uvs and "G" not in chg: need(lambda k: k[0] == "g" and k[2] == 0); rec["G"] = neartile("g", "G", [PK.get(v) for k, v in plan.items() if k[0] == "g" and k[2] == 0])
    if q:
        tags["uv"], tags["clip"] = UVV, clip; a, b = (sum(v[i] for v in clip.values()) for i in (0, 1))
        if a > .001 * b: errs.append(f"uv.clip {cell}: {a} of {b} points have clipped texture coordinates")
    if "I" in chg:
        need(lambda k: k[0] == "i" and (q or k[1] in TREEMOD)); o = {}
        for k, v in plan.items():
            if k[0] == "i" and (q or k[1] in TREEMOD):
                for n, L in PK.get(v).items(): o.setdefault(n, []).extend(L)
        t = Tile(inst={n: [round(v, 3) for p in L for v in (p[0] - x0, p[1] - y0, p[2], p[3], p[4])] for n, L in o.items()}, at=[x0, y0], lo=[0, 0, 0], hi=[0, 0, 0]); rec["I"] = save_tile("i", t) if o else None; rec["names"] = sorted(o); F["trees"] = {n: L for n, L in o.items() if n.split("/")[0] in TREEMOD}
    if chg & {"B", "G"}: rec["L1"] = level1(F)
    for k in chg: tags[k] = tag[k]
    tags["q"] = q; F["bounds"] = [x0, y0, x1, y1]; Z = [F[k][0][:, 2] for k in ("g2",) if F.get(k)] + ([F["b2"]["P"][:, 2]] if F.get("b2") else []); rec["z"] = [round(float(min(z.min() for z in Z)) / 1000, 1), round(float(max(z.max() for z in Z)) / 1000, 1)] if Z else [0, 0]; save(ff, F)
    return dict(tags=tags, rec=rec, errs=errs, keys={"|".join(map(str, k)): v for k, v in plan.items()}, t=round(time.time() - t0, 2))
def save(f, o):
    import zstandard
    os.makedirs(os.path.dirname(f), exist_ok=True)
    with open(f + ".new", "wb") as h: h.write(zstandard.ZstdCompressor(level=2).compress(pickle.dumps(o, 5)))
    os.replace(f + ".new", f)
def load(f):
    import zstandard
    try:
        with open(f, "rb") as h: return pickle.loads(zstandard.ZstdDecompressor().decompress(h.read()))
    except Exception: return None
def level1(F):
    """Level 1 of a cell. Child numbers: 0-3 = quarter of the buildings, 4 = ground"""
    t = Tile(); b, g, x = F.get("b1"), F.get("g1"), F.get("x1")
    if b: t.add("fa", b["P"], b["N"], b["U"], b["C"], groups=True); t.image("a", *b["a"])
    if g: t.add("fg", g[0], g[1], g[2], np.full((len(g[0]), 4), (255, 255, 255, 4), "u1"), g[3]); t.image("g", *g[4])
    if x: c = x[2].copy(); c[:, 3] = 4; t.add("fv", x[0], x[1], np.zeros((len(c), 2), "<u2"), c)
    return save_tile("l", t)
def put_trees(t, L, keep, grow, x0, y0, z0, size):
    """All trees in random order, so that any first part of the list is an even thinning. Two sections: u16 x, y, z, scale * 1000 and u8 kind, turn / 256, two random numbers"""
    names, R = [], []
    for T in L:
        for n, q in (T or {}).items():
            if n not in names: names.append(n)
            R += [(p[0], p[1], p[2], p[4], p[3], names.index(n)) for p in q]
    if not R: return
    # the order depends on the place only: so both levels thin out the same trees
    A = np.array(R, "f8"); h = np.sin(np.round(A[:, 0] * 10) * 12.9898 + np.round(A[:, 1] * 10) * 78.233) * 43758.5453; h -= np.floor(h); o = np.argsort(h, kind="stable"); A = A[o][:max(1, int((h < keep).sum()))]; P = np.zeros((len(A), 4), "<u2"); s = size / 65535.; P[:, 0] = np.clip((A[:, 0] - x0) / s, 0, 65535); P[:, 1] = np.clip((A[:, 2] - z0) / .02, 0, 65535); P[:, 2] = np.clip((y0 + size - A[:, 1]) / s, 0, 65535); P[:, 3] = np.clip(A[:, 3] * 1000 * grow, 1, 65535)
    Q = np.zeros((len(A), 4), "u1"); Q[:, 0] = A[:, 5]; Q[:, 1] = np.round((A[:, 4] % 360) / 360 * 256).astype(int) % 256; Q[:, 2:] = np.random.default_rng(3).integers(0, 255, (len(A), 2)); t.h["trees"] = dict(n=len(A), p=t.sec(P.tobytes()), q=t.sec(Q.tobytes()), names=names, o=[x0, z0, -(y0 + size)], s=[s, .02, s])
def ground_part(t, G, n, x0, y0, size, pic, px, qual):
    from PIL import Image
    P = np.concatenate([g[1] for g in G]); N = np.concatenate([g[2] for g in G]); K = np.concatenate([np.full(len(g[1]), g[0], "u1") for g in G]); F = np.vstack(gridindex(n + 1)[:2]).reshape(-1); I = np.concatenate([F + i * len(G[0][1]) for i in range(len(G))]).astype("<u4")
    t.add("fg", P, N, picuv(P, x0, y0, size), np.column_stack([np.full((len(P), 3), 255, "u1"), K]), I, groups=True); im = Image.fromarray(pic).resize((px, px), Image.BICUBIC if px > pic.shape[0] else Image.BOX); t.image("g", BK.webp(np.asarray(im), qual), px, px)
def extra(t, X):
    X = [x for x in X if len(x[0])]
    if X: C = np.concatenate([x[2] for x in X]); t.add("fv", np.concatenate([x[0] for x in X]), np.concatenate([x[1] for x in X]), np.zeros((len(C), 2), "<u2"), C, groups=True)
def area_job(cells, x0, y0, rdir):
    """1 km tile from its cells. Child number = column + 5 * row of the cell."""
    Fs = [F for F in (load(f"{rdir}/{c}") for c in cells) if F and F.get("g2")]
    if not Fs: return None
    t = Tile(); J, G, X = [], [], []; pic = np.zeros((1000, 1000, 3), "u1")
    for F in Fs:
        bx, by = F["bounds"][:2]; i, j = int(round((bx - x0) / 200)), int(round((by - y0) / 200)); k = i + 5 * j; pic[j * 200:j * 200 + 200, i * 200:i * 200 + 200] = F["pic"]; G.append((k, *F["g2"]))
        if F.get("b2"): q = dict(F["b2"]); q["X"] = np.full(len(q["P"]), k, "u1"); J.append(q)
        if F.get("x2") is not None: c2 = F["x2"][2].copy(); c2[:, 3] = k; X.append((F["x2"][0], F["x2"][1], c2))
    q = BK.join(J)
    if q is not None: A, uv = BK.atlas(q, 2048); t.add("fa", q["P"], q["N"], uv, np.column_stack([q["C"][:, :3], q["X"]]), groups=True); t.image("a", BK.webp(A, 78), A.shape[1], A.shape[0])
    ground_part(t, G, 8, x0, y0, 1000, pic, 1024, 76); extra(t, X); put_trees(t, [F.get("trees") for F in Fs], 1, 1, x0, y0, min(float(g[1][:, 2].min()) for g in G) / 1000 - 5, 1000); return save_tile("a", t)
def region_job(cells, x0, y0, rdir):
    """2 km tile: coloured shapes without facade pictures, 4 m ground picture. Child number = 1 km tile (column + 2 * row)"""
    t = Tile(); pic = np.zeros((500, 500, 3), "u1"); V, G, T = [], [], []
    for c in cells:
        F = load(f"{rdir}/{c}")
        if not F or not F.get("g3"): continue
        bx, by = F["bounds"][:2]; i, j = int(round((bx - x0) / 200)), int(round((by - y0) / 200)); k = i // 5 + 2 * (j // 5); pic[j * 50:j * 50 + 50, i * 50:i * 50 + 50] = F["pic"].reshape(50, 4, 50, 4, 3).mean((1, 3)); G.append((k, *F["g3"])); T.append(F.get("trees")); b = F.get("b2")
        if b:
            E = b["P"].reshape(-1, 3, 3) / 1000.; ar = np.linalg.norm(np.cross(E[:, 1] - E[:, 0], E[:, 2] - E[:, 0]), axis=1) / 2; K = b["K"][::3]; w = np.repeat(np.bincount(K, ar, len(b["mean"]))[K] > 14., 3); m = b["mean"][b["K"]]; C = np.zeros((len(m), 4), "u1"); C[:, :3] = np.clip(m[:, :3], 0, 1) ** (1 / 2.2) * 255; C[:, 3] = k + 4 * np.round(np.clip(m[:, 3], 0, 1) * 63).astype("u1")
            if w.any(): V.append((b["P"][w], b["N"][w], C[w]))
    if not G: return None
    if V: C = np.concatenate([v[2] for v in V]); t.add("fr", np.concatenate([v[0] for v in V]), np.concatenate([v[1] for v in V]), np.zeros((len(C), 2), "<u2"), C, groups="mod4")
    ground_part(t, G, 4, x0, y0, 2000, pic, 512, 78); put_trees(t, T, .25, 1.75, x0, y0, min(float(g[1][:, 2].min()) for g in G) / 1000 - 5, 2000); q = Tile(); im = FT.build(q, x0, y0, pic, V, T); ground_part(q, [(0, *grid(x0 + 200 * a, y0 + 200 * b, 200, 100, .05, 14)) for a, b in sorted({(int(round((g[1][0, 0] / 1000. - x0) / 200)), int(round((g[1][0, 1] / 1000. - y0) / 200))) for g in G})], 2, x0, y0, 2000, im, 640, 80); put_trees(q, T, .08, 2.7, x0, y0, min(float(g[1][:, 2].min()) for g in G) / 1000 - 5, 2000)
    return [save_tile("r", t), save_tile("q", q)]
def props_job(names):
    """Near models of props: {name: [[file, ...] per lod, switch distances]}; content-addressed, so equal props of different regions are one file"""
    out, errs = {}, []
    for n in names:
        p, _, k = n.partition("/"); r = []
        try: ok = k in B.mod("props." + p).PROPS
        except Exception: ok = True
        if not ok:
            errs.append(f"prop {n} is unknown, " + ("hatch5 is shown" if p == "vehicles" else "left out"))
            if p != "vehicles": out[n] = [[None] * 3, [60, 160, 420]]; continue
            k = "hatch5"
        for l in (0, 1, 2):
            key = PK.key("p", B._clo(f"props/{p}.py"), B.data_version() if p == "lights" else "", f"{p}/{k}", l)
            try:
                if not PK.has(key): PK.put(key, PK.pack(B.prop(p, k, l)))
                t = Tile(); near(t, PK.get(key)); r.append(save_tile("p", t) if t.V else None)
            except Exception as e: errs.append(f"prop {n} lod{l}: {type(e).__name__}: {e}"); r.append(None)
        out[n] = [r, list(getattr(B.mod("props." + p), "LOD", {}).get(k, (60, 160, 420)))]
    return out, errs
