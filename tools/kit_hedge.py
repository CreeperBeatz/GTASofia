"""Seamless picture of a dense clipped hedge, made of the twig pictures of the kit: kit_hedge.py OUTDIR (with kit_leaf.webp) -> OUTDIR/kit_hedge.webp + materials_hedge.json. One tile = 1.5 m."""
import sys, json, numpy as np; from PIL import Image
o = sys.argv[1]; A = np.asarray(Image.open(o + "/kit_leaf.webp").convert("RGBA")).astype(np.float32); S = 1024; r = np.random.default_rng(5); q = A.shape[0] // 3
T = [Image.fromarray(A[y * q:(y + 1) * q, x * q:(x + 1) * q].astype("u1"), "RGBA") for y, x in ((0, 0), (0, 1), (0, 2), (0, 1), (0, 2))]; B = np.zeros((S, S, 3), np.float32); B[:] = (16, 24, 12); n = 420
for i in range(n):
    t = i / n; k = r.integers(len(T)); z = int(q * r.uniform(.8, 1.05)); im = np.asarray(T[k].resize((z, z), Image.LANCZOS).rotate(r.uniform(0, 360), Image.BICUBIC, expand=True)).astype(np.float32); a = np.clip(im[..., 3:] / 255 * 1.2, 0, 1); c = im[..., :3] * (.3 + .75 * t ** .8) * r.uniform(.9, 1.1) * np.array([r.uniform(.94, 1.08), 1, r.uniform(.85, 1)]); y, x = r.integers(0, S, 2); Y = (y + np.arange(im.shape[0])) % S; X = (x + np.arange(im.shape[1])) % S; g = np.ix_(Y, X)
    s = np.clip(a * 1.5, 0, 1); B[np.ix_((Y + 5) % S, (X + 2) % S)] *= 1 - .28 * s; B[g] = B[g] * (1 - a) + c * a
B = np.clip(B, 0, 255); Image.fromarray(B.astype("u1")).save(o + "/kit_hedge.webp", quality=82, method=6); print("mean", B.mean((0, 1)).round(1)); json.dump({"kit_hedge": {"color": "#ffffff", "tex": "kit_hedge.webp", "size": [1.5, 1.5], "rough": .9}}, open(o + "/materials_hedge.json", "w"))
