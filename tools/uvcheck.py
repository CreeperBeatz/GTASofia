"""Test of the texture coordinates in the near tiles. KS_GEN=accepted python tools/uvcheck.py [cells of every region that are checked again, default 1]
1. a made-up mesh far from the origin that mixes world and local coordinates  2. cells from the cache: every triangle must differ from its original by whole texture periods
3. the counters of all published cells. Exit code 1 if more than 0.1 % of the points are clipped anywhere or a triangle does not match."""
import os, sys, json, glob, subprocess, random
import numpy as np
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, ROOT); WORK = os.environ.get("KS_CITYWORK", "/srv/krasno/work/city"); LIMIT = .001
def compare(T, I, w, q, f):
    """-> [points, clipped points, triangles that are not shifted by whole periods]"""
    U, src, J, bad = f(T, I, np.asarray(w, float), q); S = np.arange(len(T)) if src is None else src; assert (S[J] == I).all(), "triangles have changed"
    k = (T[S][J].reshape(-1, 3, 2) - U[J].reshape(-1, 3, 2).astype("i8") * q) / np.asarray(w, float); r = np.round(k[:, :1]); e = np.abs((k - r) * w).max((1, 2)) / q
    return [len(U), bad, int((e > 1.01).sum()), len(U) - len(T)]
if __name__ == "__main__":
    if len(sys.argv) > 2 and sys.argv[1] == "--cell":
        from ks.data import D
        D.use(os.environ["KS_REGION"]); from ks import cells as C, build as B, pack as PK, bake as BK
        for c in sys.argv[2:]:
            t = [0] * 4; old = axis = 0
            for k, v in B.plan(c).items():
                if k[0] not in "bg" or k[2] != 0 or not PK.has(v): continue
            L = [[PK.get(v) for k, v in B.plan(c).items() if k[0] == g and k[2] == 0 and PK.has(v)] for g in "bg"]
            for p in L:
                for n, (P, T, N, _, I) in (PK.merge(p) if p else {}).items():
                    d = BK.materials().get(n) or {}; s = d.get("size")
                    if not d.get("tex"): continue
                    if s and (a := C.axisfix(P, T, N, I)): axis += len(a[1]) - len(T); T, I = a[1], a[2]
                    w, q = (np.array(s) * PK.UV, 64) if s and list(s) != [1, 1] else ((PK.UV, PK.UV), 1)
                    if q == 1 and np.abs(T).max(initial=0) <= 32767: t[0] += len(T); continue
                    D0 = T - np.round(np.floor(T.min(0) / w) * np.asarray(w)).astype("i8") if q == 64 else T.astype("i8"); old += int((np.abs(D0) > 32767 * q).any(1).sum()); r = compare(T.astype("i8"), I, w, q, C.wrap)
                    if q == 1 and r[1]: r = compare(T.astype("i8"), I, w, 64, C.wrap)
                    t = [a + b for a, b in zip(t, r)]
            print("CELL", c, *t, old, axis)
        sys.exit()
    n = int(sys.argv[1]) if len(sys.argv) > 1 else 1; fail = 0; random.seed(5); from ks.cells import wrap
    for at in ((3000, 5200), (-4100, -2600), (0, 0)):
        g = np.array([(x, y) for y in range(41) for x in range(41)], float) * 5 + at; i = np.arange(1681).reshape(41, 41); a, b, c, d = (v.ravel() for v in (i[:-1, :-1], i[:-1, 1:], i[1:, 1:], i[1:, :-1])); ribbon = np.array([(x * 3., y) for x in range(400) for y in (0, 3.)]); r = np.arange(0, 798, 2)
        T = np.round(np.vstack([g, ribbon]) * 8192).astype("i8"); I = np.concatenate([np.stack([a, b, c], 1), np.stack([a, c, d], 1), np.stack([r, r + 2, r + 3], 1) + 1681, np.stack([r, r + 3, r + 1], 1) + 1681]).reshape(-1).astype("<u4")
        for w in ((2.2, 2.2), (3, 1.7)): x = compare(T, I, np.array(w) * 8192, 64, wrap); print("made-up mesh at", at, "size", w, "points, clipped, wrong triangles, doubled points:", *x); fail += x[1] + x[2] > 0
    from ks.cells import axisfix
    P = np.round(np.array([(4599.1, 1934.2, 1), (4600.1, 1935.2, 1), (4600.1, 1935.2, 4)]) * 1000).astype("i4"); T = np.round(np.array([(4599.1, 1), (1935.2, 1), (1935.2, 4)]) * 8192).astype("i4"); r = axisfix(P, T, np.array([[90, -90, 0]] * 3, "i1"), np.arange(3, dtype="u4")); x = r is None or np.ptp(r[1][r[2]], 0).max() > 4 * 8192; print("wall at 45 degrees with mixed axes:", "WRONG" if x else "put right"); fail += x
    R = {os.path.basename(f)[:-5]: json.load(open(f))["cells"] for f in glob.glob(WORK + "/r*_*.json")}; tot = np.zeros(6, "i8"); V = None
    from ks.cells import UVV
    for r, C in sorted(R.items()):
        full = [c for c, s in C.items() if s.get("tags", {}).get("q", 0) >= 1]; pick = random.sample(full, min(n, len(full)))
        if pick:
            o = subprocess.run([sys.executable, __file__, "--cell", *pick], env=dict(os.environ, KS_REGION=r, PYTHONPATH=ROOT), capture_output=True, text=True); L = [l.split() for l in o.stdout.splitlines() if l.startswith("CELL")]
            if len(L) < len(pick): print(r, o.stderr[-400:]); fail += 1
            for l in L:
                v = np.array(l[2:], "i8"); tot += v
                if v[1] > LIMIT * v[0] or v[2]: print("BAD", r, *l); fail += 1
    print(f"checked again from the cache: {tot[0]} points, clipped {tot[1]}, wrong triangles {tot[2]}, doubled points {tot[3]}, clipped with the old rule {tot[4]}, points with mixed texture planes put right {tot[5]}")
    S = [(c, s["tags"]) for C in R.values() for c, s in C.items() if s.get("tags", {}).get("q", 0) >= 1]; done = [(c, [sum(v[i] for v in t.get("clip", {}).values()) for i in (0, 1)]) for c, t in S if t.get("uv") == UVV]; bad = [(c, *v) for c, v in done if v[0] > LIMIT * v[1]]
    print(f"published: {len(done)} of {len(S)} full cells have the new coordinates; clipped points {sum(v[0] for _, v in done)} of {sum(v[1] for _, v in done)}; cells above 0.1 %: {len(bad)} {bad[:5]}"); sys.exit(1 if fail or bad else 0)
