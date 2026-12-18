"""Packs the rendered branch ends into the leaf atlases: kit_leafatlas.py TWIGDIR OUTDIR"""
import sys, numpy as np; from PIL import Image, ImageFilter; from scipy import ndimage as nd
sys.path.insert(0, __file__.rsplit("/", 1)[0]); from kit_tree import CELL, G
PICK = dict(small0="small_1", small1="small_2", small2="small_3", isl0="isl1_0", isl1="isl1_1", isl2="isl1_2", jac0="jac_0", jac1="jac_2", jac2="jac_3", fir0="fir_0", fir1="fir_2", fir2="fir_3", pine0="pine_0", pine1="pine_2", pine2="pine_3", sea0="sea_1", sea1="sea_2", thu0="fir_1")
TONE = dict(small=(1.0, .52, (.93, 1, .96)), isl=(.95, .62, (.84, 1, 1.05)), jac=(.92, .6, (.9, 1, 1.05)), fir=(.85, .6, (.95, 1, 1.02)), pine=(1.2, .7, (.9, 1, 1)), sea=(.86, .6, (.86, 1, 1)), thu=(.85, .6, (.92, 1, .95)))   # brightness, saturation, red/green/blue
W = 1024; out = {}
BIG = len(sys.argv) > 3                                                  # third argument: folder with the big pieces -> kit_leaf3
for n, (a, u, v) in CELL.items():
    if n.startswith("B") != BIG: continue
    D = np.load(f"{sys.argv[3]}/{n}.px.npz" if BIG else f"{sys.argv[1]}/{PICK[n]}.px.npz"); c = D["c"].astype(float); al = c[..., 3] / 255; k = (1, 1, (1, 1, 1)) if BIG else TONE[n.rstrip("0123456789")]; rgb = c[..., :3]
    g = rgb @ [.3, .59, .11]; rgb = (g[..., None] + (rgb - g[..., None]) * k[1]) * k[0]; rgb = rgb * k[2]
    if BIG:                                                                # same mean colour as the small cards of the same kind
        ref = []
        for q, (a2, u2, v2) in CELL.items():
            if q.rstrip("0123456789") == n[1:].rstrip("0123456789"): z = np.asarray(Image.open(f"{sys.argv[2]}/{a2}.webp").convert("RGBA")).astype(float)[round(W * v2):round(W * (v2 + 1 / G)), round(W * u2):round(W * (u2 + 1 / G))]; ref.append(z[..., :3][z[..., 3] > 150].mean(0))
        rgb = rgb * (np.mean(ref, 0) / rgb[al > .6].mean(0)) * 1.0
    i = nd.distance_transform_edt(al < .5, return_distances=False, return_indices=True); rgb = rgb[i[0], i[1]]; far = rgb[al > .5].mean(0); d = nd.distance_transform_edt(al < .5); t = np.clip(d / 24, 0, 1)[..., None]; rgb = rgb * (1 - t) + far * t     # colours continue into the transparent part
    q = round(W * (u + 1 / G)) - round(W * u), round(W * (v + 1 / G)) - round(W * v); im = Image.merge("RGBA", [*Image.fromarray(rgb.clip(0, 255).astype("u1")).resize(q, Image.LANCZOS).split(), Image.fromarray((np.clip(al * 1.25, 0, 1) * 255).astype("u1")).resize(q, Image.LANCZOS)])
    out.setdefault(a, Image.new("RGBA", (W, W))).paste(im, (round(W * u), round(W * v)))
for a, im in out.items(): im.save(f"{sys.argv[2]}/{a}.webp", quality=86, alpha_quality=90, exact=True, method=6); print(a, im.size)
