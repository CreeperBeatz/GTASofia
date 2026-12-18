"""Tiny GLB reader for the Kenney car kit: nodes with world transforms, primitives with positions, normals, uvs, indices; colours from the colormap."""
import json, struct, numpy as np
from PIL import Image
T = {5121: np.uint8, 5123: np.uint16, 5125: np.uint32, 5126: np.float32}; C = {'SCALAR': 1, 'VEC2': 2, 'VEC3': 3, 'VEC4': 4}
def load(f):
    b = open(f, 'rb').read(); n = struct.unpack('<I', b[12:16])[0]; g = json.loads(b[20:20 + n]); bin_ = b[28 + n:]
    def acc(i):
        a = g['accessors'][i]; v = g['bufferViews'][a['bufferView']]; o = v.get('byteOffset', 0) + a.get('byteOffset', 0); c = C[a['type']]; t = T[a['componentType']]
        st = v.get('byteStride'); sz = np.dtype(t).itemsize * c
        if st and st != sz:
            raw = np.frombuffer(bin_, np.uint8, count=st * a['count'], offset=o).reshape(-1, st)[:, :sz].copy(); return raw.view(t).reshape(-1, c)
        return np.frombuffer(bin_, t, count=a['count'] * c, offset=o).reshape(-1, c).copy()
    def mat(nd):
        M = np.eye(4)
        if 'matrix' in nd: return np.array(nd['matrix']).reshape(4, 4).T
        t = nd.get('translation', [0, 0, 0]); r = nd.get('rotation', [0, 0, 0, 1]); s = nd.get('scale', [1, 1, 1]); x, y, z, w = r
        R = np.array([[1 - 2 * (y * y + z * z), 2 * (x * y - w * z), 2 * (x * z + w * y)], [2 * (x * y + w * z), 1 - 2 * (x * x + z * z), 2 * (y * z - w * x)], [2 * (x * z - w * y), 2 * (y * z + w * x), 1 - 2 * (x * x + y * y)]])
        M[:3, :3] = R * np.array(s)[None, :]; M[:3, 3] = t; return M
    out = []
    def walk(i, P):
        nd = g['nodes'][i]; M = P @ mat(nd)
        if 'mesh' in nd:
            for p in g['meshes'][nd['mesh']]['primitives']:
                A = p['attributes']; out.append(dict(node=nd.get('name'), M=M, P=acc(A['POSITION']).astype(np.float64), N=acc(A['NORMAL']).astype(np.float64), UV=acc(A['TEXCOORD_0']).astype(np.float64) if 'TEXCOORD_0' in A else None, I=acc(p['indices']).reshape(-1).astype(np.int64)))
        for c in nd.get('children', []): walk(c, M)
    for r in g['scenes'][g.get('scene', 0)]['nodes']: walk(r, np.eye(4))
    for p in out:
        p['W'] = (p['M'] @ np.c_[p['P'], np.ones(len(p['P']))].T).T[:, :3]; p['WN'] = (p['M'][:3, :3] @ p['N'].T).T
    return out
def colours(prims, tex):
    im = np.asarray(Image.open(tex).convert('RGB')); H, W = im.shape[:2]
    for p in prims:
        uv = p['UV']; x = np.clip((uv[:, 0] % 1) * W, 0, W - 1).astype(int); y = np.clip((uv[:, 1] % 1) * H, 0, H - 1).astype(int); p['RGB'] = im[y, x]
    return prims
