"""Packed meshes: the cacheable form of a Mesh (one per building + lod, one per cell + ground module + lod) and the cache itself.
Pack = {material: (P int32 mm [n,3], T int32 1/8192 [n,2], N int8 [n,4], C uint8 [n,4], I uint32 [m])}, frame as everywhere (z up)."""
import os, json, struct, ctypes, pickle, hashlib, ast, functools, re, glob
import numpy as np
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); CACHE = os.environ.get("KS_PIECES", "/srv/krasno/work/.pieces"); LIB = os.environ.get("KS_LIB", "/srv/krasno/tools/lib/libks.so"); KVER = "1"
UV = 8192.0
@functools.lru_cache(None)
def lib():
    L = ctypes.CDLL(LIB); L.ks_dedupe.restype = ctypes.c_int64; return L
ptr = lambda a: a.ctypes.data_as(ctypes.c_void_p)
i64 = ctypes.c_int64
REC = np.dtype([("p", "<i4", 3), ("t", "<i4", 2), ("n", "i1", 4), ("c", "u1", 4)])
def dedupe(rec):
    """-> (unique records, index)"""
    n = len(rec); rec = np.ascontiguousarray(rec); out = np.empty(n, rec.dtype); idx = np.empty(n, "<u4"); ni = i64(0); u = lib().ks_dedupe(ptr(rec), i64(n), i64(rec.dtype.itemsize), ptr(out), ptr(idx), ctypes.byref(ni)); return out[:u].copy(), idx[:ni.value].copy()
def pack(m):
    o = {}
    for k, v in m.b.items():
        n = sum(len(x[0]) for x in v)
        if not n: continue
        r = np.zeros(n, REC); r["p"] = np.round(np.nan_to_num(np.concatenate([x[0] for x in v])) * 1000); r["t"] = np.round(np.clip(np.nan_to_num(np.concatenate([x[2] for x in v])), -2e5, 2e5) * UV)
        r["n"][:, :3] = np.round(np.clip(np.nan_to_num(np.concatenate([x[1] for x in v])), -1, 1) * 127); r["c"][:, :3] = np.round(np.clip(np.nan_to_num(np.concatenate([x[3] for x in v])), 0, 1) * 255); r["c"][:, 3] = 255
        q, i = dedupe(r)
        if len(i): o[k] = (q["p"].copy(), q["t"].copy(), q["n"].copy(), q["c"].copy(), i)
    return o
def merge(packs):
    o = {}
    for p in packs:
        for k, v in p.items(): o.setdefault(k, []).append(v)
    r = {}
    for k, v in o.items():
        if len(v) == 1: r[k] = v[0]; continue
        off = np.cumsum([0] + [len(x[0]) for x in v[:-1]]); r[k] = (*(np.concatenate([x[i] for x in v]) for i in range(4)), np.concatenate([x[4] + np.uint32(a) for x, a in zip(v, off)]))
    return r
def tris(p): return int(sum(len(v[4]) for v in p.values()) // 3)
def bounds(p):
    P = [v[0] for v in p.values() if len(v[0])]
    return (np.min([x.min(0) for x in P], 0) / 1000, np.max([x.max(0) for x in P], 0) / 1000) if P else (np.zeros(3), np.zeros(3))

# ---------------------------------------------------------------- cache
def path(key): return f"{CACHE}/{key[:2]}/{key[2:]}"
def has(key): return os.path.exists(path(key))
def _z():
    import zstandard
    return zstandard
def put(key, obj):
    f = path(key); os.makedirs(os.path.dirname(f), exist_ok=True); t = f"{f}.{os.getpid()}"
    with open(t, "wb") as h: h.write(_z().ZstdCompressor(level=3).compress(pickle.dumps(obj, 5)))
    os.replace(t, f)
def get(key):
    with open(path(key), "rb") as h: return pickle.loads(_z().ZstdDecompressor().decompress(h.read()))
def alias(key, old):
    """The module crashed: keep showing the last good piece under the new key."""
    f = path(key); os.makedirs(os.path.dirname(f), exist_ok=True)
    try: os.link(path(old), f)
    except FileExistsError: pass

# ---------------------------------------------------------------- what a module depends on
_h = {}
def filehash(f):
    try: s = os.stat(f)
    except OSError: return "-"
    k = (f, s.st_mtime_ns, s.st_size)
    if k not in _h: _h[k] = hashlib.md5(open(f, "rb").read()).hexdigest()[:12]
    return _h[k]
def _names(src):
    for n in ast.walk(ast.parse(src)):
        if isinstance(n, ast.Import):
            for a in n.names: yield a.name
        elif isinstance(n, ast.ImportFrom) and n.module and not n.level:
            yield n.module
            for a in n.names: yield n.module + "." + a.name
def closure(gen, rel):
    """Hash of gen/REL and everything it imports (from gen/ and ks/), plus the asset files it names."""
    seen, todo, out = set(), [f"{ROOT}/{gen}/{rel}"], []
    while todo:
        f = todo.pop()
        if f in seen or not os.path.exists(f): continue
        seen.add(f); out.append((f[len(ROOT):], filehash(f)))
        if not f.endswith(".py"): continue
        s = open(f, encoding="utf-8").read()
        try: N = list(_names(s))
        except SyntaxError: continue
        for n in N:
            q = n.replace(".", "/"); todo.append(f"{ROOT}/{gen}/{q}.py")
            if n.startswith("ks.") and n not in ("ks.data", "ks.mesh", "ks.build", "ks.pack", "ks.cli", "ks.live"): todo.append(f"{ROOT}/{q}.py")
        for a in set(re.findall(r"assets/[\w./-]+", s)):
            p = f"{ROOT}/{gen}/{a.rstrip('/.')}"
            if os.path.isdir(p) and "/tex" not in p: out += [(x[len(ROOT):], str(os.stat(x).st_size)) for x in sorted(glob.glob(p + "/*")) if os.path.isfile(x)]
            elif os.path.isfile(p): todo.append(p)
    return hashlib.md5(json.dumps(sorted(out)).encode()).hexdigest()[:16]
def key(*a): return hashlib.md5("|".join(map(str, (KVER, filehash(ROOT + "/ks/mesh.py"), *a))).encode()).hexdigest()

# ---------------------------------------------------------------- old site: binary glTF
def glb(p, path_):
    """Same file layout as Mesh.glb, from a (merged) pack."""
    J = dict(asset=dict(version="2.0", generator="ks"), scene=0, scenes=[dict(nodes=[0])], nodes=[dict(mesh=0)], meshes=[dict(primitives=[])], materials=[], accessors=[], bufferViews=[], buffers=[]); B = bytearray()
    def acc(a, ct, ty, tgt, norm=False, stride=0):
        while len(B) % 4: B.append(0)
        J["bufferViews"].append(dict(buffer=0, byteOffset=len(B), byteLength=a.nbytes, target=tgt, **({"byteStride": stride} if stride else {}))); B.extend(a.tobytes()); J["accessors"].append(dict(bufferView=len(J["bufferViews"]) - 1, componentType=ct, count=len(a), type=ty, **({"normalized": True} if norm else {}))); return len(J["accessors"]) - 1
    lo, hi = bounds(p); ext = np.maximum(hi - lo, 1e-3); sc = float(ext.max()) / 65535; J["extensionsUsed"] = J["extensionsRequired"] = ["KHR_mesh_quantization"]; mz = int(round(float(ext[1]) / sc))
    for k in sorted(p):
        P, T, N, C, I = p[k]; q = np.round((P / 1000 - lo) / sc).astype("i8"); V = np.column_stack([q[:, 0], q[:, 2], mz - q[:, 1], np.zeros(len(q), int)]).clip(0, 65535).astype("<u2"); M = np.column_stack([N[:, 0], N[:, 2], -N[:, 1], np.zeros(len(q), int)]).astype("i1")
        J["materials"].append(dict(name=k)); pa = acc(V, 5123, "VEC3", 34962, stride=8); J["accessors"][pa].update(min=V[:, :3].min(0).tolist(), max=V[:, :3].max(0).tolist()); na = acc(M, 5120, "VEC3", 34962, True, 4); big = len(q) > 65535
        J["meshes"][0]["primitives"].append(dict(material=len(J["materials"]) - 1, indices=acc(I.astype("<u4" if big else "<u2"), 5125 if big else 5123, "SCALAR", 34963), attributes=dict(POSITION=pa, NORMAL=na, TEXCOORD_0=acc((T / UV).astype("<f4"), 5126, "VEC2", 34962), COLOR_0=acc(C, 5121, "VEC4", 34962, True))))
    if not J["materials"]: J.update(scenes=[dict(nodes=[])]); [J.pop(k, None) for k in ("nodes", "meshes", "materials", "accessors", "bufferViews", "buffers", "extensionsUsed", "extensionsRequired")]
    else: J["nodes"][0].update(translation=[float(lo[0]), float(lo[2]), float(-hi[1])], scale=[sc] * 3); J["buffers"] = [dict(byteLength=len(B))]
    while len(B) % 4: B.append(0)
    s = json.dumps(J, separators=(",", ":")).encode(); s += b" " * (-len(s) % 4); body = struct.pack("<II", len(s), 0x4E4F534A) + s + (struct.pack("<II", len(B), 0x004E4942) + bytes(B) if B else b""); open(path_, "wb").write(struct.pack("<III", 0x46546C67, 2, 12 + len(body)) + body)
