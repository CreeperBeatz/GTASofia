"""Tile container for the streaming engine (read by web/engine/tileworker.js).
File = gzip( 'KST1' | u32 length of the JSON | JSON | padding to 4 | sections ). Frame: three.js axes (x, z, -y), metres = o + s * uint16.
JSON: o, s, lo, hi (bounds), m: [{k: bucket, n: vertices, i: indices, v: {p, n, t, c: [offset, length]}, x: [offset, length], g: [[child, start, count], ...]}], img: {name: [offset, length, w, h]}, ...free fields
Near tiles: position u16x4, normal i8x4, uv i16x2 (material scale), colour u8x4 (alpha = material number).  Far tiles: uv u16x2 (0..1 of the atlas), colour alpha = child number."""
import json, struct, gzip, ctypes, os
import numpy as np
from . import pack as PK
from .pack import lib, ptr, i64
class Tile:
    def __init__(t, **head): t.h = dict(m=[], img={}, **head); t.b = bytearray(); t.raw = 0; t.tris = 0; t.V = []
    def sec(t, data):
        while len(t.b) % 4: t.b.append(0)
        o = len(t.b); t.b += data; return [o, len(data)]
    def image(t, name, data, w, h): t.h["img"][name] = [*t.sec(data), w, h]; t.raw += w * h * 4 // 3
    def add(t, bucket, P, N, U, C, I=None, groups=None):
        """P int32 mm (z up), N int8 [n,3], U 2 x 16 bit, C u8 [n,4], I index (None = plain triangles), groups: True = sort by child number (colour alpha), 'mod4' = alpha % 4, None = one range"""
        if len(P): t.V.append((bucket, P, N, U, C, I, groups))
    def done(t, path=None):
        if t.V:
            lo = np.min([v[1].min(0) for v in t.V], 0).astype("i8"); hi = np.max([v[1].max(0) for v in t.V], 0).astype("i8"); s = max(1, int((hi - lo).max())) / 65535.; t.h.update(o=[lo[0] / 1000, lo[2] / 1000, -hi[1] / 1000], s=s / 1000, lo=[lo[0] / 1000, lo[2] / 1000, -hi[1] / 1000], hi=[hi[0] / 1000, hi[2] / 1000, -lo[1] / 1000])
            for bucket, P, N, U, C, I, G in t.V:
                R = np.zeros(len(P), np.dtype([("p", "<u2", 4), ("n", "i1", 4), ("t", U.dtype.newbyteorder("<"), 2), ("c", "u1", 4)])); q = np.round((P - lo) / s).astype("i8"); my = int(round((hi[1] - lo[1]) / s)); R["p"][:, 0] = q[:, 0]; R["p"][:, 1] = q[:, 2]; R["p"][:, 2] = np.clip(my - q[:, 1], 0, 65535); R["n"][:, 0] = N[:, 0]; R["n"][:, 1] = N[:, 2]; R["n"][:, 2] = np.clip(-N[:, 1].astype("i2"), -127, 127); R["t"] = U; R["c"] = C
                if I is None: R, I = PK.dedupe(R)
                I = np.ascontiguousarray(I, "<u4")
                if not len(I): continue
                if G is not None:
                    a = R["c"][I[::3], 3]; g = a % 4 if isinstance(G, str) else a; o = np.argsort(g, kind="stable"); I = np.ascontiguousarray(I.reshape(-1, 3)[o].reshape(-1)); u, st, n = np.unique(g[o], return_index=True, return_counts=True); gr = [[int(a), int(b) * 3, int(c) * 3] for a, b, c in zip(u, st, n)]
                else: gr = [[int(R["c"][I[0], 3]), 0, len(I)]]
                R = np.ascontiguousarray(R.copy()); rg = np.array([g[1:] for g in gr], "<i8"); n = int(lib().ks_optimize(ptr(R), i64(len(R)), i64(R.dtype.itemsize), ptr(I), ptr(rg), len(rg))) if len(R) else 0; R = R[:n]; v = {k: [*t.sec(encv(np.ascontiguousarray(R[k]))), R[k].nbytes // max(1, n)] for k in "pntc"}
                t.h["m"].append(dict(k=bucket, n=n, i=len(I), v=v, x=t.sec(enci(I, n)), g=gr)); t.tris += len(I) // 3; t.raw += n * 20 + len(I) * (2 if n < 65536 else 4)
        j = json.dumps(t.h, separators=(",", ":")).encode(); j += b" " * (-len(j) % 4); data = gzip.compress(b"KST1" + struct.pack("<I", len(j)) + j + bytes(t.b), 6, mtime=0)
        if path: open(path + ".new", "wb").write(data); os.replace(path + ".new", path)
        t.size = len(data); return data
lib_ready = False
def _fn():
    global lib_ready
    if not lib_ready:
        for f in ("ks_optimize", "ks_encv", "ks_enci"): getattr(lib(), f).restype = ctypes.c_int64
        lib_ready = True
    return lib()
def encv(a): L = _fn(); n, s = len(a), a.itemsize * (a.shape[1] if a.ndim > 1 else 1); cap = L.ks_encv(None, i64(n), i64(s), None, i64(0)); o = np.empty(cap, "u1"); k = L.ks_encv(ptr(a), i64(n), i64(s), ptr(o), i64(cap)); return o[:k].tobytes()
def enci(I, nv): L = _fn(); cap = L.ks_enci(None, i64(len(I)), i64(nv), None, i64(0)); o = np.empty(cap, "u1"); k = L.ks_enci(ptr(I), i64(len(I)), i64(nv), ptr(o), i64(cap)); return o[:k].tobytes()
