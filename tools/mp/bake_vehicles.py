"""Bakes the Kenney Car Kit (CC0) vehicles into the compact format of ui/cars.bin, one file per type, for the drivable car and for the cars of others.
python -I tools/mp/bake_vehicles.py "KENNEY/Models/GLB format" web/assets/vehicles   (Kenney Car Kit 3.1: https://kenney.nl/assets/car-kit, CC0)
Per type: real sizes (the toy proportions are stretched between and beyond the wheel arches, the arches and wheels stay round), drive frame
(x forward, y up, z right, origin on the ground below the centre of gravity), colours from the colormap, kinds per triangle
(0 rest, 1 paint, 2 glass, 3 head, 4 tail, 5 reverse, 6 metal, 7 beacon red, 8 beacon blue), three levels of detail.
File: u32 length of the JSON, JSON {scale, kinds, parts: {name: [vertices, indices]}, dims}, then per part positions i16 x 4, normals i8 x 4,
colour and kind u8 x 4, indices u16 (each filled up to 4 bytes)."""
import sys, json, struct, math, numpy as np
import os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import vehicle_glb as glb
from PIL import Image
SRC, OUT = sys.argv[1], sys.argv[2]
KIND = dict(rest=0, paint=1, glass=2, head=3, tail=4, reverse=5, metal=6, red=7, blue=8)
# key: kenney file, length, width, wheelbase, wheel radius, front weight share, recolour with the player colour, extra
TYPES = {
    'city':   dict(f='hatchback-sports', H=1.42, L=3.95, W=1.74, wb=2.50, R=.30, wf=.60, paint=True),
    'sedan':  dict(f='sedan',            H=1.46, L=4.62, W=1.80, wb=2.68, R=.32, wf=.57, paint=True),
    'taxi':   dict(f='taxi',             H=1.66, L=4.62, W=1.80, wb=2.68, R=.32, wf=.57, paint=False),
    'sports': dict(f='sedan-sports',     H=1.30, L=4.42, W=1.86, wb=2.56, R=.33, wf=.52, paint=True),
    'suv':    dict(f='suv-luxury',       H=1.72, L=4.78, W=1.94, wb=2.86, R=.37, wf=.53, paint=True),
    'van':    dict(f='van',              H=1.95, L=4.95, W=1.92, wb=3.00, R=.34, wf=.55, paint=True),
    'police': dict(f='police',           H=1.55, L=4.70, W=1.84, wb=2.70, R=.33, wf=.56, paint=False, beacons=True),
    'jeep':   dict(f='suv',              H=1.75, L=4.05, W=1.80, wb=2.40, R=.36, wf=.55, paint=True),
    'truck':  dict(f='delivery',         H=2.65, L=6.10, W=2.10, wb=3.45, R=.40, wf=.50, paint=True),
}
WHEELS = ['wheel-front-left', 'wheel-front-right', 'wheel-back-left', 'wheel-back-right']
im = np.asarray(Image.open(f'{SRC}/Textures/colormap.png').convert('RGB')).astype(np.float64); TH, TW = im.shape[:2]
lum = lambda c: .2126 * c[..., 0] + .7152 * c[..., 1] + .0722 * c[..., 2]

def piece(zr, zf, zmin, zmax, sy, wb, L, m=.35):
    """Length mapping: arches (axle +- m) scaled like the height, the part between them stretched to the wheelbase, the overhangs to the length."""
    gap = zf - zr - 2 * m; km = (wb - 2 * m * sy) / gap; rest = max(1e-3, (zmax - zf - m) + (zr - m - zmin)); ko = max(sy * .9, (L - wb - 2 * m * sy) / rest)
    K = [(zmin - 1, None), (zr - m, ko), (zr + m, sy), (zf - m, km), (zf + m, sy), (zmax + 1, ko)]
    xs = [zr - m]; ys = [0.]
    def f(z):
        z = np.asarray(z, float); out = np.empty_like(z); d = np.empty_like(z)
        a, b, c, e = zr - m, zr + m, zf - m, zf + m; A = 0.; B = A + 2 * m * sy; C = B + gap * km; E = C + 2 * m * sy
        for lo, hi, base, k in ((-1e9, a, A, ko), (a, b, A, sy), (b, c, B, km), (c, e, C, sy), (e, 1e9, E, ko)):
            s = (z >= lo) & (z < hi); x0 = a if lo == -1e9 else lo; out[s] = base + (z[s] - x0) * k; d[s] = k
        return out, d
    return f, km, ko

def bake(key, T):
    pr = glb.colours(glb.load(f"{SRC}/{T['f']}.glb"), f'{SRC}/Textures/colormap.png')
    wheels = {p['node']: p for p in pr if p['node'] in WHEELS}; body = [p for p in pr if p['node'] not in WHEELS]
    cen = {n: (p['W'].min(0) + p['W'].max(0)) / 2 for n, p in wheels.items()}; kr = (wheels[WHEELS[0]]['W'].max(0) - wheels[WHEELS[0]]['W'].min(0))[1] / 2
    zf = (cen['wheel-front-left'][2] + cen['wheel-front-right'][2]) / 2; zr = (cen['wheel-back-left'][2] + cen['wheel-back-right'][2]) / 2
    allW = np.vstack([p['W'] for p in pr]); lo, hi = allW.min(0), allW.max(0); kW = hi[0] - lo[0]
    sy = T['R'] / kr; sx = T['W'] / kW; sh = min(sy * 1.3, max(sy, (T['H'] - T['R']) / (hi[1] - kr))); f, km, ko = piece(zr, zf, lo[2], hi[2], sy, T['wb'], T['L'])
    Xf = f(np.array([zf]))[0][0]; Xr = f(np.array([zr]))[0][0]; wb = Xf - Xr; Xcg = Xr + wb * T['wf']
    def tr(P, N):
        X, d = f(P[:, 2]); Q = np.c_[X - Xcg, T['R'] + (P[:, 1] - kr) * sh, -P[:, 0] * sx]; n = np.c_[N[:, 2] / d, N[:, 1] / sh, -N[:, 0] / sx]; n /= np.linalg.norm(n, axis=1, keepdims=True) + 1e-12; return Q, n
    # ---- body triangles with colour and kind
    tris = []
    paintSw = None
    if T['paint']:
        area = {}
        for p in body:
            I = p['I'].reshape(-1, 3); uv = p['UV'][I].mean(1); sw = list(zip((uv[:, 0] % 1 * 8).astype(int), (uv[:, 1] % 1 * 4).astype(int))); W = p['W']; a = np.linalg.norm(np.cross(W[I[:, 1]] - W[I[:, 0]], W[I[:, 2]] - W[I[:, 0]]), axis=1) / 2
            for s, ar in zip(sw, a):
                if s[1] == 2 or s in ((0, 0), (0, 3), (1, 3), (2, 3)): continue
                area[s] = area.get(s, 0) + ar
        paintSw = max(area, key=area.get)
    for p in body:
        Q, n = tr(p['W'], p['WN']); I = p['I'].reshape(-1, 3); uv = p['UV'][I].mean(1); col = (uv[:, 0] % 1 * 8).astype(int); row = (uv[:, 1] % 1 * 4).astype(int)
        px = np.clip((uv[:, 0] % 1 * TW).astype(int), 0, TW - 1); py = np.clip((uv[:, 1] % 1 * TH).astype(int), 0, TH - 1); C = im[py, px]
        for t in range(len(I)):
            c, r = col[t], row[t]; rgb = C[t]; k = 'rest'; cz = Q[I[t]].mean(0)
            if (c, r) in ((0, 0), (0, 3)): k = 'glass'; rgb = np.array([34, 44, 54]) if (c, r) == (0, 0) else np.array([62, 76, 90])
            elif (c, r) == (1, 3) and cz[0] > Xf - Xcg - .2 and cz[1] < 1.25: k = 'head'; rgb = np.array([236, 232, 214])
            elif T.get('beacons') and (c, r) in ((2, 3), (4, 3)) and (cz[1] > 1.2 or p['node'] == 'grill'): k = 'red' if c == 2 else 'blue'; rgb = np.array([200, 40, 36]) if c == 2 else np.array([40, 70, 210])
            elif (c, r) == (2, 3) and cz[0] < Xr - Xcg: k = 'tail'; rgb = np.array([120, 14, 16])
            elif paintSw and (c, r) == paintSw: k = 'paint'; base = im[r * TH // 4 + TH // 8, c * TW // 8 + TW // 32]; g = min(1., lum(rgb) / max(1., lum(base))); rgb = np.array([255 * g] * 3)
            elif r == 2 and c == 5: k = 'metal'
            if k in ('rest', 'metal') and r == 2 and 1 <= c <= 6: rgb = np.array([lum(rgb) * (.92 if lum(rgb) < 200 else 1.)] * 3)      # the bluish greys of the kit: neutral, a little darker
            tris.append((Q[I[t]], n[I[t]], np.clip(rgb, 0, 255).astype(int), KIND[k]))
    # ---- one wheel (left side, outer face towards -z), centred
    w = wheels['wheel-front-left']; Wc = cen['wheel-front-left']; WQ, WN = (w['W'] - Wc) * [sx, sy, sy], w['WN']
    WQ = np.c_[WQ[:, 2], WQ[:, 1], -WQ[:, 0]]; WN = np.c_[WN[:, 2] / sy, WN[:, 1] / sy, -WN[:, 0] / sx]; WN /= np.linalg.norm(WN, axis=1, keepdims=True)
    I = w['I'].reshape(-1, 3); uv = w['UV'][I].mean(1); px = np.clip((uv[:, 0] % 1 * TW).astype(int), 0, TW - 1); py = np.clip((uv[:, 1] % 1 * TH).astype(int), 0, TH - 1); WC = im[py, px]
    wtris = [(WQ[I[t]], WN[I[t]], np.array([lum(WC[t]) * (.8 if lum(WC[t]) < 150 else 1.)] * 3).astype(int), KIND['metal'] if lum(WC[t]) > 150 else 0) for t in range(len(I))]
    axles = {n: tr(np.array([cen[n]]), np.array([[0., 1, 0]]))[0][0] for n in WHEELS}
    a, b = Xf - Xcg, Xcg - Xr; track = float(np.mean([abs(axles[n][2]) for n in WHEELS])); R = T['R']
    bodyQ = np.vstack([t[0] for t in tris]); blo, bhi = bodyQ.min(0), bodyQ.max(0)
    dims = dict(file=T['f'], a=round(a, 4), b=round(b, 4), track=round(track, 4), R=R, hl=round((bhi[0] - blo[0]) / 2 - .02, 3), hw=round((bhi[2] - blo[2]) / 2 - .02, 3), ox=round((bhi[0] + blo[0]) / 2, 3), len=round(bhi[0] - blo[0], 3), width=round(bhi[2] - blo[2], 3), height=round(bhi[1], 3), lo=round(float(blo[1]), 3), km=round(km, 3), ko=round(ko, 3), sy=round(sy, 3), sh=round(sh, 3), sx=round(sx, 3))
    # hood and eye: highest point of the bonnet near the front, driver on the left
    hood = [t[0].mean(0) for t in tris if t[0].mean(0)[0] > a - .1 and t[0].mean(0)[0] < a + .6 and abs(t[0].mean(0)[2]) < .3]
    hy = max([h[1] for h in hood]) if hood else bhi[1] * .7; roofs = [t[0].mean(0)[1] for t in tris if abs(t[0].mean(0)[0] - (b * -.1)) < .5 and abs(t[0].mean(0)[2]) < .3]
    roof = max(roofs) if roofs else bhi[1]; dims['eye'] = [round(-.15 * (a + b) / 2.7, 3), round(min(roof - .18, max(hy + .35, roof * .82)), 3), -round(track * .45, 3)]; dims['bonnet'] = [round(a + .1, 3), round(hy + .3, 3), 0]
    dims['roof'] = round(roof, 3)
    return tris, wtris, dims

def pack(tris):
    """Flat triangles: three own vertices each (Kenney models are flat shaded)."""
    P = np.array([v for t in tris for v in t[0]]); N = np.array([v for t in tris for v in t[1]]); C = np.array([[*t[2], t[3]] for t in tris for _ in range(3)]); return P, N, C, np.arange(len(P))

def weld(P, N, C, I):
    key = {}; out = []; J = []
    for i in I:
        k = (tuple(np.round(P[i] * 4096).astype(int)), tuple(np.round(N[i] * 60).astype(int)), tuple(C[i]))
        j = key.get(k)
        if j is None: j = key[k] = len(out); out.append(i)
        J.append(j)
    o = np.array(out); return P[o], N[o], C[o], np.array(J)

def cluster(tris, g):
    """Far copy: vertices snapped to a grid of g metres, triangles that fall together dropped, flat normals made again."""
    out = []; seen = set()
    for q, n, c, k in tris:
        s = np.round(q / g) * g; key = tuple(np.round(s.reshape(-1) * 100).astype(int))
        if len({tuple(v) for v in np.round(s * 1000).astype(int)}) < 3 or key in seen: continue
        nn = np.cross(s[1] - s[0], s[2] - s[0]); l = np.linalg.norm(nn)
        if l < 1e-6: continue
        nn /= l
        if np.dot(nn, n.mean(0)) < 0: continue
        seen.add(key); out.append((s, np.array([nn] * 3), c, k))
    return out

def cyl(r, w, seg, at=None, steer=0):
    """Low wheel: tyre ring and a lighter hub, outer face towards -z; at: placed and turned (for the far copy)."""
    T = []; dark = np.array([46, 46, 52]); hub = np.array([150, 152, 165])
    ang = [2 * math.pi * i / seg for i in range(seg)]; ring = lambda z, rr: [np.array([rr * math.cos(a), rr * math.sin(a), z]) for a in ang]
    o, i_ = ring(-w / 2, r), ring(w / 2, r)
    for k in range(seg):
        j = (k + 1) % seg; m = (ang[k] + ang[j]) / 2; nn = np.array([math.cos(m), math.sin(m), 0])
        T += [(np.array([o[k], i_[k], o[j]]), np.array([nn] * 3), dark, 0), (np.array([o[j], i_[k], i_[j]]), np.array([nn] * 3), dark, 0)]
        T.append((np.array([np.array([0, 0, -w / 2]), o[j], o[k]]), np.array([[0, 0, -1.]] * 3), hub if at is None else dark, 6 if at is None else 0))
    if at is not None:
        T2 = []
        for q, n, c, k in T:
            q = q.copy(); n = n.copy()
            if at[2] > 0: q[:, 2] *= -1; n[:, 2] *= -1; q = q[::-1]; n = n[::-1]
            T2.append((q + at, n, c, k))
        T = T2
    return T

def write(path, parts, dims):
    scale = 1 / 4096; head = dict(scale=scale, kinds=KIND, parts={}, dims=json.loads(json.dumps(dims, default=float))); out = []
    pad = lambda b: b + b'\0' * ((4 - len(b) % 4) % 4)
    for k, tris in parts.items():
        P, N, C, I = weld(*pack(tris)); V = len(P); assert V < 65535 and np.abs(P).max() / scale < 32767, k
        Pi = np.zeros((V, 4), np.int16); Pi[:, :3] = np.round(P / scale); Ni = np.zeros((V, 4), np.int8); Ni[:, :3] = np.round(N * 127)
        head['parts'][k] = [V, len(I)]; out += [pad(Pi.tobytes()), pad(Ni.tobytes()), pad(C.astype(np.uint8).tobytes()), pad(I.astype(np.uint16).tobytes())]
        print(f'  {k}: {len(I) // 3} triangles, {V} vertices')
    j = json.dumps(head, separators=(',', ':')).encode(); j += b' ' * ((4 - len(j) % 4) % 4); b = struct.pack('<I', len(j)) + j + b''.join(out); open(path, 'wb').write(b); return len(b)

ALL = {}
for key, T in TYPES.items():
    print(key, T['f']); tris, wt, d = bake(key, T); R, tw = d['R'], d['width']
    wpos = [(d['a'], R, -d['track']), (d['a'], R, d['track']), (-d['b'], R, -d['track']), (-d['b'], R, d['track'])]
    far = cluster(tris, .16) + [t for p in wpos for t in cyl(R, .2, 6, np.array(p))]
    parts = dict(body0=tris, wheel0=wt, body1=cluster(tris, .09), wheel1=cyl(R, .22, 10), body2=far)
    n = write(f'{OUT}/{key}.bin', parts, d); d['bytes'] = n; ALL[key] = d; print('  dims', json.dumps(d, default=float))
ALL = json.loads(json.dumps(ALL, default=float)); json.dump(ALL, open(f'{OUT}/dims.json', 'w'), indent=1)
