"""Far levels made automatically from lod 0: facades, roofs and ground become small pictures on simple shapes, so that colours, windows and outlines
match the near model. Geometry of the simple shapes comes from each module's lod 1. Native part: ks/native/ks.cpp."""
import ctypes, functools, io, os, json
import numpy as np
from . import pack as PK
from .pack import lib, ptr, i64
VER = "4"; PX1, PX1R, PX2, PX2R = .2, .28, .5, .7                      # metres per pixel: level 1 walls / roofs, far level walls / roofs
GROUND_PX = 768                                                          # level 1 ground picture per 200 m cell
GLASS = {"glass", "glass_shop", "glass_curtain"}
class CMat(ctypes.Structure): _fields_ = [(n, ctypes.c_float) for n in ("r", "g", "b", "gloss")] + [("tex", ctypes.c_int), ("cut", ctypes.c_int)]
@functools.lru_cache(None)
def materials():
    from . import build as B
    return json.load(open(f"{PK.ROOT}/{B.GEN}/materials.json"))
def lin(hexa): return np.array([int(hexa[i:i + 2], 16) / 255 for i in (1, 3, 5)]) ** 2.2
@functools.lru_cache(None)
def table():
    """(names, C table, texture arrays): mean colours of all materials, small pictures of those with atlas UVs"""
    from PIL import Image
    from . import build as B
    K = materials(); names = list(K); T, tex = (CMat * 256)(), []
    for i, n in enumerate(names):
        d = K[n]; c = lin(d.get("color") or "#ffffff"); t = -1; atlas = d.get("tex") and (not d.get("size") or list(d["size"]) == [1, 1])
        if d.get("tex"):
            f = f"{PK.ROOT}/{B.GEN}/assets/tex/{d['tex']}"
            if not os.path.exists(f): f = f"{PK.ROOT}/{B.GEN}/assets/kit/{d['tex']}"
            if os.path.exists(f):
                im = Image.open(f).convert("RGBA")
                if atlas and not d.get("alphaTest"): a = np.asarray(im.resize((1024, 1024) if im.size[0] > 1024 else im.size, Image.BOX)).copy(); t = len(tex); tex.append(a)
                else: q = np.asarray(im.resize((128, 128), Image.BOX)).reshape(-1, 4) / 255.; c = c * (q[:, :3] ** 2.2 * q[:, 3:]).sum(0) / max(q[:, 3].sum(), 1e-6)
        T[i] = CMat(*c, 1. if n in GLASS or d.get("lit") else 0., t, int(bool(d.get("alphaTest")) or n.startswith("light_")))
    return names, T, tex
@functools.lru_cache(None)
def _tex():
    X = table()[2]; wh = np.array([[a.shape[1], a.shape[0]] for a in X] or [[0, 0]], "<i4"); P = (ctypes.c_void_p * max(1, len(X)))(*[a.ctypes.data for a in X]); return wh, P, len(X)
def soup(p, skip=()):
    """pack -> flat arrays: positions (m, relative to o), normals, uv, colours, indices, material number per triangle"""
    names = table()[0]; num = {n: i for i, n in enumerate(names)}; L = [(k, v) for k, v in p.items() if k not in skip and len(v[4])]
    if not L: return None
    off = np.cumsum([0] + [len(v[0]) for _, v in L]); return dict(P=np.concatenate([v[0] for _, v in L]), T=(np.concatenate([v[1] for _, v in L]) / PK.UV).astype("<f4"), N=np.concatenate([v[2][:, :3] for _, v in L]).astype("<f4") / 127, C=np.concatenate([v[3] for _, v in L]), I=np.concatenate([v[4].astype("<u4") + a for (_, v), a in zip(L, off)]).astype("<u4"), M=np.concatenate([np.full(len(v[4]) // 3, num.get(k, num.get("flat", 0)), "u1") for k, v in L]))
def far(p0, p1, mode):
    """p0: what it looks like, p1: simple shape. -> dict(P int32 mm, N int8, U float px in its picture, K chart number, C colour, rect [w, h, offset], mean, img RGBA8, miss) or None"""
    a, b = soup(p0), soup(p1)
    if b is None: return None
    if a is None: a = b
    o = b["P"].min(0); wh, TP, nt = _tex(); f = lambda s: ((s["P"] - o) / 1000).astype("<f4"); A, B_ = f(a), f(b); L = lib(); L.ks_far.restype = ctypes.c_void_p
    cf = ctypes.c_float; h = ctypes.c_void_p(L.ks_far(ptr(A), ptr(a["T"]), ptr(a["C"]), ptr(a["I"]), ptr(a["M"]), i64(len(a["M"])), ptr(B_), ptr(b["N"]), ptr(b["T"]), ptr(b["C"]), ptr(b["I"]), ptr(b["M"]), i64(len(b["M"])), table()[1], ptr(wh), TP, nt, mode, cf(PX1 if mode == 1 else PX2), cf(PX1R if mode == 1 else PX2R), 2 if mode == 1 else 3))
    s = np.zeros(4, "<i8"); L.ks_far_size(h, ptr(s)); n, c, g = int(s[0]), int(s[1]), int(s[2]); P, N, U, K, C, R, E, G = np.empty((n, 3), "<f4"), np.empty((n, 3), "<f4"), np.empty((n, 2), "<f4"), np.empty(n, "<i4"), np.empty((n, 4), "u1"), np.empty((c, 3), "<i4"), np.empty((c, 4), "<f4"), np.empty(g, "u1")
    L.ks_far_get(h, *map(ptr, (P, N, U, K, C, R, E, G)))
    return dict(P=np.round(P * 1000).astype("<i4") + o, N=np.round(N * 127).astype("i1"), U=U, K=K, C=C, rect=R, mean=E, img=G, miss=int(s[3]) / 1000) if n else None
def building(p0, p1):
    """Both far versions of one building: {1: ..., 2: ..., "sil": overlap of the outlines}. Open sheds etc. keep their level 1 shape far away."""
    f1 = far(p0, p1, 1); f2 = far(p0, p1, 2); s1 = silhouette(p0, f1) if f1 else [0, 0, 0]; s2 = silhouette(p0, f2) if f2 else [0, 0, 0]
    if min(s2) < .85 and min(s2) < min(s1) - .04: f2 = far(p0, p1, 3)
    return {1: f1, 2: f2, "sil": [round(x, 3) for x in s1], "miss": f1["miss"] if f1 else 1}
def silhouette(p0, q):
    """Overlap (0..1) of the outlines seen along x, y and z. q: pack or result of far()"""
    a = soup(p0); b = soup(q) if "img" not in q else dict(P=q["P"], I=np.arange(len(q["P"]), dtype="<u4"))
    if a is None or b is None: return [1., 1., 1.]
    o = a["P"].min(0); r = np.zeros(3, "<f4"); f = lambda s: ((s["P"] - o) / 1000).astype("<f4"); A, B_ = f(a), f(b); lib().ks_sil(ptr(A), ptr(a["I"]), i64(len(a["I"]) // 3), ptr(B_), ptr(b["I"]), i64(len(b["I"]) // 3), ctypes.c_float(.4), ptr(r)); return r.tolist()
def join(parts):
    """Several far() results -> one"""
    parts = [p for p in parts if p]
    if not parts: return None
    k = np.cumsum([0] + [len(p["rect"]) for p in parts]); g = np.cumsum([0] + [len(p["img"]) // 4 for p in parts]); R = [p["rect"] + [0, 0, a] for p, a in zip(parts, g)]
    return dict(P=np.concatenate([p["P"] for p in parts]), N=np.concatenate([p["N"] for p in parts]), U=np.concatenate([p["U"] for p in parts]), K=np.concatenate([p["K"] + a for p, a in zip(parts, k)]).astype("<i4"), C=np.concatenate([p["C"] for p in parts]), rect=np.concatenate(R).astype("<i4"), mean=np.concatenate([p["mean"] for p in parts]), img=np.concatenate([p["img"] for p in parts]), X=np.concatenate([np.full(len(p["P"]), p.get("x", 0), "u1") if "X" not in p else p["X"] for p in parts]))
def atlas(q, W=1024):
    """Packs the pictures of a joined far result. -> RGBA image [H, W, 4], uv uint16 [n, 2]"""
    wh = q["rect"][:, :2].astype("<i4"); area = int((wh[:, 0] * wh[:, 1]).sum())
    while W > 256 and area < W * W // 5 and wh[:, 0].max(initial=0) <= W // 2: W //= 2
    wh2 = np.vstack([[[8, 8]], wh]).astype("<i4"); xy = np.zeros((len(wh2), 2), "<i4"); H = max(8, lib().ks_shelf(ptr(wh2), len(wh2), W, ptr(xy))); A = np.zeros((H, W, 4), "u1"); r = np.ascontiguousarray(q["rect"].astype("<i4")); z = np.ascontiguousarray(xy[1:]); lib().ks_blit(ptr(A), W, ptr(q["img"]), ptr(r), ptr(z), len(r)); A[xy[0, 1]:xy[0, 1] + 8, xy[0, 0]:xy[0, 0] + 8] = (255, 255, 255, 0)
    solid = wh[q["K"], 0] == 0; uv = np.where(solid[:, None], xy[0] + 4., z[q["K"]] + q["U"]); return A, np.clip(np.round(uv / (W, H) * 65535), 0, 65535).astype("<u2")
def top(p, x0, y0, size, px, ss=2, zout=False):
    """Picture of a ground pack from above: RGBA [size, size, 4], row 0 = south"""
    a = soup(p); n = size; out = np.zeros((n, n, 4), "u1"); z = np.zeros((n, n), "<f4")
    if a is None: return out, z
    o = np.array([round(x0 * 1000), round(y0 * 1000), 0]); P = ((a["P"] - o) / 1000).astype("<f4"); wh, TP, nt = _tex(); cf = ctypes.c_float; lib().ks_top(ptr(P), ptr(a["T"]), ptr(a["C"]), ptr(a["I"]), ptr(a["M"]), i64(len(a["M"])), table()[1], ptr(wh), TP, nt, cf(0), cf(0), cf(px), n, n, ss, ptr(out), ptr(z)); return out, z
def webp(a, q=80):
    from PIL import Image
    b = io.BytesIO(); al = a.shape[2] == 4 and a[..., 3].any()               # stored alpha: 255 = no glass ... 55 = all glass (a browser canvas would lose colours under alpha 0)
    if al: a = a.copy(); a[..., 3] = 255 - np.round(a[..., 3] * (200 / 255.)).astype("u1")
    Image.fromarray(a if al else a[..., :3]).save(b, "WEBP", quality=q, method=3, **(dict(alpha_quality=70, exact=True) if al else {})); return b.getvalue()
