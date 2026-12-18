"""Reads glTF/GLB into numpy (no Blender): list of parts {mat, name, node, P, N, UV, F}, z up, node transforms applied; textures by material."""
import json, os, base64, struct, numpy as np
CT = {5120: "i1", 5121: "u1", 5122: "<i2", 5123: "<u2", 5125: "<u4", 5126: "<f4"}; NC = dict(SCALAR=1, VEC2=2, VEC3=3, VEC4=4, MAT4=16)
def mat_of(n):
    if "matrix" in n: return np.array(n["matrix"], float).reshape(4, 4).T
    M = np.eye(4); x, y, z, w = n.get("rotation", (0, 0, 0, 1)); R = np.array([[1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)], [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)], [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)]]); M[:3, :3] = R * np.array(n.get("scale", (1, 1, 1)))[None]; M[:3, 3] = n.get("translation", (0, 0, 0)); return M
class Gltf:
    def __init__(s, path):
        s.dir = os.path.dirname(path); b = open(path, "rb").read()
        if b[:4] == b"glTF": n = struct.unpack("<I", b[12:16])[0]; s.J = json.loads(b[20:20 + n]); s.B = [b[28 + n:]]
        else: s.J = json.loads(b); s.B = [np.memmap(os.path.join(s.dir, q["uri"]), mode="r") if not q["uri"].startswith("data:") else base64.b64decode(q["uri"].split(",", 1)[1]) for q in s.J["buffers"]]
    def acc(s, i):
        a = s.J["accessors"][i]; v = s.J["bufferViews"][a["bufferView"]]; d = np.dtype(CT[a["componentType"]]); k = NC[a["type"]]; o = v.get("byteOffset", 0) + a.get("byteOffset", 0); st = v.get("byteStride", 0); B = s.B[v["buffer"]]; n = a["count"]
        if st and st != d.itemsize * k: r = np.frombuffer(B, "u1", (n - 1) * st + d.itemsize * k, o); r = np.lib.stride_tricks.as_strided(r, (n, d.itemsize * k), (st, 1)).copy().view(d)
        else: r = np.frombuffer(B, d, n * k, o)
        r = r.reshape(n, k); return r / {"i1": 127, "u1": 255, "<i2": 32767, "<u2": 65535}[CT[a["componentType"]]] if a.get("normalized") else r
    def parts(s, skip=()):
        out = []; J = s.J
        def go(i, M, names):
            n = J["nodes"][i]; M = M @ mat_of(n); names = names + [n.get("name", "")]
            if "mesh" in n:
                for p in J["meshes"][n["mesh"]]["primitives"]:
                    mt = J["materials"][p["material"]]["name"] if "material" in p else ""
                    if p.get("mode", 4) != 4 or mt in skip: continue
                    A = p["attributes"]; P = s.acc(A["POSITION"]).astype(float) @ M[:3, :3].T + M[:3, 3]; P = np.column_stack([P[:, 0], -P[:, 2], P[:, 1]]); F = s.acc(p["indices"]).reshape(-1, 3).astype(int) if "indices" in p else np.arange(len(P)).reshape(-1, 3)
                    if np.linalg.det(M[:3, :3]) < 0: F = F[:, ::-1]
                    N = None
                    if "NORMAL" in A: N = s.acc(A["NORMAL"]).astype(float) @ np.linalg.inv(M[:3, :3]); N /= np.maximum(np.linalg.norm(N, axis=1), 1e-9)[:, None]; N = np.column_stack([N[:, 0], -N[:, 2], N[:, 1]])
                    out.append(dict(mat=mt, name=J["meshes"][n["mesh"]].get("name", ""), node="/".join(names), P=P, N=N, UV=s.acc(A["TEXCOORD_0"]).astype(float) if "TEXCOORD_0" in A else np.zeros((len(P), 2)), F=F))
            for c in n.get("children", []): go(c, M, names)
        sc = J["scenes"][J.get("scene", 0)]; [go(i, np.eye(4), []) for i in sc["nodes"]]; return out
    def image(s, i):
        """PIL image of texture i"""
        from PIL import Image; import io
        q = s.J["images"][s.J["textures"][i]["source"]]
        if "uri" in q and not q["uri"].startswith("data:"): return Image.open(os.path.join(s.dir, q["uri"]))
        b = base64.b64decode(q["uri"].split(",", 1)[1]) if "uri" in q else (lambda v: bytes(s.B[v["buffer"]][v.get("byteOffset", 0):v.get("byteOffset", 0) + v["byteLength"]]))(s.J["bufferViews"][q["bufferView"]]); return Image.open(io.BytesIO(b))
