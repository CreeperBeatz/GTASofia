"""Cuts leafy branch ends out of the big tree models: kit_twigs.py OUT.npz SRC.gltf LEAFMAT BRANCHMAT[,..] R N [seed] -> N clusters (card frame: x right, y up = growth, z to the viewer)."""
import sys, os, numpy as np
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
sys.path.insert(0, __file__.rsplit("/", 1)[0])
from kit_gltf import Gltf
out, src, lm, bm, R, N, *q = sys.argv[1:]; R = float(R); N = int(N); r = np.random.default_rng(int(q[0]) if q else 1); first = int(q[1]) if len(q) > 1 else None
G = Gltf(src); pa = G.parts(); lm = lm.split(","); bm = bm.split(",")
if first is not None: names = sorted({p["node"] for p in pa}); pa = [p for p in pa if p["node"] == names[first]]
def join(ms):
    P, U, No, F, k = [], [], [], [], 0
    for p in pa:
        if p["mat"] in ms: P.append(p["P"]); U.append(p["UV"]); No.append(p["N"]); F.append(p["F"] + k); k += len(p["P"])
    return np.concatenate(P), np.concatenate(U), np.concatenate(No), np.concatenate(F)
P, U, No, F = join(lm); print("leaf tris", len(F), "size", np.ptp(P, 0))
key = np.unique(np.round(P, 4), axis=0, return_inverse=True)[1].reshape(-1); e = key[F]; g = coo_matrix((np.ones(len(F) * 2), (np.r_[e[:, 0], e[:, 1]], np.r_[e[:, 1], e[:, 2]])), shape=(key.max() + 1,) * 2); n, lab = connected_components(g, directed=False); lf = lab[e[:, 0]]; cnt = np.bincount(lf, minlength=n); cc = P[F].mean(1); cen = np.stack([np.bincount(lf, cc[:, i], n) for i in range(3)], 1) / np.maximum(cnt, 1)[:, None]; print("leaves", n, "tris each", np.median(cnt))
use = cnt > 0; C0 = np.median(cen[use], 0); half = np.percentile(np.abs(cen[use] - C0), 97, axis=0); rel = np.linalg.norm((cen - C0) / half, axis=1)
Pb, Ub, Nb, Fb = join(bm); cb = Pb[Fb].mean(1); D = dict(n=N, R=R)
w = use & (rel > .55) & (rel < 1.05); I = np.flatnonzero(w); sc = []
from scipy.spatial import cKDTree
T = cKDTree(cen[I]); cand = r.choice(I, min(400, len(I)), replace=False); m = np.array([len(x) for x in T.query_ball_point(cen[cand], R * .8)]); o = cand[np.argsort(-m)]; pick = []
for c in o[len(o) // 12:]:                                   # dense, but not the very densest, and not next to each other
    if all(np.linalg.norm(cen[c] - cen[p]) > R * 1.2 for p in pick): pick.append(c)
    if len(pick) == N: break
for k, c in enumerate(pick):
    p = cen[c]; gdir = p - np.array([C0[0], C0[1], C0[2] - half[2] * .7]); gdir /= np.linalg.norm(gdir); L = np.flatnonzero(np.linalg.norm(cen - p, axis=1) < R)
    X = cen[L] - p; X = X - np.outer(X @ gdir, gdir); ev, V = np.linalg.eigh(X.T @ X); zax = V[:, 1] - gdir * (V[:, 1] @ gdir); zax /= np.linalg.norm(zax); xax = np.cross(gdir, zax); M = np.stack([xax, gdir, zax], 1)
    Y = (cen[L] - p) @ M; th = np.arctan2(Y[:, 1], Y[:, 0]); ph = r.uniform(0, 6.28, 4); rag = .8 + .2 * sum(np.cos(q * th + a) / (1 + j * .3) for j, (q, a) in enumerate(zip((2, 3, 5, 9), ph))) / 1.6; L = L[np.hypot(Y[:, 0], Y[:, 1]) < R * np.minimum(rag, 1) * r.uniform(.93, 1, len(L))]
    s = np.isin(lf, L); nb = np.flatnonzero(np.linalg.norm(cb - p, axis=1) < R); s2 = np.zeros(len(cb), bool); s2[nb[cKDTree(cen[L]).query(cb[nb])[0] < R * .1]] = True
    for t, (PP, UU, NN, FF) in dict(l=(P, U, No, F[s]), b=(Pb, Ub, Nb, Fb[s2])).items():
        v, inv = np.unique(FF, return_inverse=True); D[f"{t}P{k}"] = (PP[v] - p) @ M; D[f"{t}U{k}"] = UU[v]; D[f"{t}N{k}"] = NN[v] @ M; D[f"{t}F{k}"] = inv.reshape(-1, 3)
    print(k, "leaf tris", int(s.sum()), "branch tris", int(s2.sum()))
def tex(ms):
    for m in G.J["materials"]:
        if m["name"] in ms: return G.image(m["pbrMetallicRoughness"]["baseColorTexture"]["index"]), m.get("alphaMode", "OPAQUE")
for t, ms in (("l", lm), ("b", bm)):
    im, am = tex(ms); print(t, im.size, im.mode, am); im = im.convert("RGB"); al = os.environ.get("ALPHA")
    if al and t == "l": from PIL import Image; im.putalpha(Image.open(al).convert("L").resize(im.size))
    im.convert("RGBA").save(out[:-4] + f"_{t}.png")
np.savez(out, **D)
