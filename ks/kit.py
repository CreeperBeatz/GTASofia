"""Ready-made models of the kit (made by tools/kit_*.py from free models, see city/CREDITS.json).
    from ks import kit
    kit.add(m, "tree/lime", lod)                    # copies the model into Mesh m: foot at the origin, facing +x
    kit.add(m, "prop/bench", lod, pos=(x, y, z), rot=90, scale=1.1, color="#ffffff")
kit.names("car") lists models, kit.info("car/logan") gives size and notes. Files: gen/assets/kit/GROUP/NAME_LOD.npz (mats, P0 N0 U0 C0, P1 ...)."""
import os, json, math, functools, numpy as np
from .data import ROOT
GEN = os.environ.get("KS_GEN", "gen"); DIR = f"{ROOT}/{GEN}/assets/kit"
@functools.lru_cache(256)
def _load(name, lod):
    for l in (lod, lod - 1, lod - 2):                        # a missing level uses the next finer one
        f = f"{DIR}/{name}_{l}.npz"
        if l >= 0 and os.path.exists(f): D = np.load(f); return [(str(n), *(D[f"{k}{i}"].astype(float) for k in "PNUC")) for i, n in enumerate(D["mats"])]
    raise FileNotFoundError(f"kit model {name} (see kit.names())")
@functools.lru_cache(None)
def _index():
    f = DIR + "/index.json"; return json.load(open(f)) if os.path.exists(f) else {}
def names(group=""): return sorted(k for k in _index() if k.startswith(group + "/" if group else ""))
def info(name): return _index()[name]
def add(m, name, lod=0, pos=(0, 0, 0), rot=0.0, scale=1.0, color=None, swap=None):
    """color: tint for all painted parts (material *_paint_* / car_paint), or for everything if the model has none. swap: {material: other material}."""
    r = math.radians(rot); M = np.array([[math.cos(r), -math.sin(r), 0], [math.sin(r), math.cos(r), 0], [0, 0, 1]]); D = _load(name, lod); pm = any("paint" in d[0] for d in D)
    c0 = None if color is None else np.array([int(color.lstrip("#")[i:i + 2], 16) / 255 for i in (0, 2, 4)]) if isinstance(color, str) else np.asarray(color)
    for n, P, N, U, C in D: m.b.setdefault((swap or {}).get(n, n), []).append((P @ M.T * scale + np.asarray(pos, float), N @ M.T, U, C if c0 is None or (pm and "paint" not in n) else C * c0))
    return m

# ------------------------------------------------------------------ leaves on walls and hedges
_TWIG = {k: ("kit_leaf", x / 3, y / 3) for y, g in enumerate(("small", "isl", "jac")) for x, k in enumerate(g + str(i) for i in range(3))}
def twigs(m, pos, nrm, up, size, kinds, r, tint=(1, 1, 1), lean=.35):
    """Leaf cards: pos (N, 3), nrm = direction the surface looks to, up = growth direction (N, 3), size in metres. tint: colour factor."""
    pos, nrm, up = (np.asarray(q, float).reshape(-1, 3) for q in (pos, nrm, up)); nm = lambda q: q / (np.linalg.norm(q, axis=1, keepdims=True) + 1e-9)
    for i in range(len(pos)):
        _, u0, v0 = _TWIG[kinds[r.randrange(len(kinds))]]; s = size * r.uniform(.75, 1.25); a = r.uniform(-.9, .9); n = nrm[i] + np.array([r.uniform(-lean, lean) for _ in range(3)]); n /= np.linalg.norm(n); y = up[i] - n * (up[i] @ n); y /= np.linalg.norm(y) + 1e-9; x = np.cross(y, n); y, x = y * math.cos(a) + x * math.sin(a), x * math.cos(a) - y * math.sin(a); c = pos[i]; x, y = x * s / 2, y * s / 2
        q = np.array([c - x - y, c + x - y, c + x + y, c - x - y, c + x + y, c - x + y]); e = .006; w = 1 / 3; f = r.random() < .5; U0, U1 = (u0 + w - e, u0 + e) if f else (u0 + e, u0 + w - e); V0, V1 = v0 + w - e, v0 + e; k = r.uniform(.88, 1.04)
        m.tri("kit_leaf", q, np.array([(U0, V0), (U1, V0), (U1, V1), (U0, V0), (U1, V1), (U0, V1)]) * 16, tuple(min(1., t * k) for t in tint), np.tile(nrm[i] + [0, 0, .25], (6, 1)) / np.linalg.norm(nrm[i] + [0, 0, .25]))
def hedge(m, P, z, h, lod, r, half=.36):
    """Clipped hedge along the polyline P (N, 2) with ground heights z: a rounded body with a leaf picture, twigs on it at level 0. About 16 triangles per metre, 4 at level 1, 1 at level 2."""
    P = np.asarray(P, float)[:, :2]; z = np.asarray(z, float); d = np.hypot(*np.diff(P, axis=0).T); keep = np.r_[True, d > 1e-4]; P, z = P[keep], z[keep]
    if len(P) < 2: return
    s = np.r_[0, np.cumsum(np.hypot(*np.diff(P, axis=0).T))]; L = s[-1]; step = (1.5, 4., 12.)[min(lod, 2)]; I = sorted({0., L, *np.linspace(0, L, max(1, math.ceil(L / step)) + 1), *(s if lod < 2 else [])}); I = np.array([a for k, a in enumerate(I) if k == 0 or a - I[k - 1] > .05 or a == L])
    Q = np.stack([np.interp(I, s, P[:, 0]), np.interp(I, s, P[:, 1])], 1); zz = np.interp(I, s, z); t = np.gradient(Q, axis=0); t /= np.linalg.norm(t, axis=1, keepdims=True) + 1e-9; n = np.stack([-t[:, 1], t[:, 0]], 1); W = half * np.array([r.uniform(.9, 1.1) for _ in I]); H = h + np.array([r.uniform(-.05, .05) for _ in I])
    sec = ((1, 0., 1, .1), (1.04, .55, 1, .2), (.86, .9, .8, .7), (.4, 1., .25, 1)) if lod == 0 else ((1, 0., 1, .1), (.95, .84, .8, .6), (.45, 1., .2, 1)) if lod == 1 else ((1, 0., 1, .3), (.8, 1., .6, .8))
    sec = [(a, b, c, e) for a, b, c, e in sec] + [(-a, b, -c, e) for a, b, c, e in sec[::-1]]; R, N, g = [], [], [0.]
    for k, (a, b, c, e) in enumerate(sec):
        R.append(np.column_stack([Q + n * (a * W)[:, None], zz - .08 + b * (H + .08)])); v = np.column_stack([n * c, np.full(len(I), e)]); N.append(v / np.linalg.norm(v, axis=1, keepdims=True))
        if k: g.append(g[-1] + math.hypot((a - sec[k - 1][0]) * half, (b - sec[k - 1][1]) * h))
    R, N = np.array(R), np.array(N); X, M, U, C = [], [], [], []; shade = lambda k: .72 + .28 * sec[k][1]; off = r.random() * 3
    for k in range(len(sec) - 1):
        for i in range(len(I) - 1):
            for a, b in ((k, i), (k, i + 1), (k + 1, i + 1), (k, i), (k + 1, i + 1), (k + 1, i)): X.append(R[a, b]); M.append(N[a, b]); U.append((I[b] + off, g[a])); C.append(shade(a))
    X, M, U, C = np.array(X), np.array(M), np.array(U), np.array(C); t3 = X.reshape(-1, 3, 3)
    if len(t3) and np.einsum("ij,ij->i", np.cross(t3[:, 1] - t3[:, 0], t3[:, 2] - t3[:, 0]), M.reshape(-1, 3, 3).mean(1)).sum() < 0: o = np.arange(len(X)).reshape(-1, 3)[:, ::-1].ravel(); X, M, U, C = X[o], M[o], U[o], C[o]
    m.tri("kit_hedge", X, U, np.repeat(C[:, None], 3, 1), M)
    for i, sg in ((0, -1), (-1, 1)):                                          # ends
        e = R[:, i]; c = e.mean(0); v = np.array([*(t[i] * sg), .15]); o = []
        for k in range(len(e) - 1): q = (c, e[k], e[k + 1]); o += q if np.cross(q[1] - c, q[2] - c) @ v > 0 else (q[0], q[2], q[1])
        o = np.array(o); m.tri("kit_hedge", o, np.column_stack([(o[:, :2] - c[:2]) @ n[i], o[:, 2]]), (.85, .85, .85), np.tile(v / np.linalg.norm(v), (len(o), 1)))
    if lod == 0:
        k = int(min(L * 2.4, 260)); pos, nr, up = [], [], []
        for j in range(k):
            a = r.uniform(.1, max(.11, L - .1)); b = r.random(); w = half * r.uniform(.85, 1.05); c = np.array([np.interp(a, I, Q[:, 0]), np.interp(a, I, Q[:, 1]), np.interp(a, I, zz)]); q = min(len(I) - 1, int(np.searchsorted(I, a))); nn = np.array([*n[q], 0.]); sd = r.choice((-1, 1))
            if b < .45: pos.append(c + nn * sd * w * .7 + [0, 0, h * .97]); nr.append(nn * sd * .4 + [0, 0, 1]); up.append(nn * sd + [0, 0, .3])          # edge of the top
            else: pos.append(c + nn * sd * w * 1.04 + [0, 0, h * r.uniform(.15, .85)]); nr.append(nn * sd + [0, 0, .15]); up.append([0, 0, 1])
        twigs(m, pos, nr, up, .46, ("small0", "small1", "small2"), r, (.86, .9, .8))
def vine(m, w, u, v, width, height, n=.06, r=None, count=None):
    """Climbing plant on a wall frame w: many small leaf twigs, narrow at the foot, wide in the middle. u, v = lower middle (metres along / up), n = distance from the wall."""
    count = count or int(8 + width * height * 11); o = np.asarray(w.at(u, v, 0), float); ny = np.asarray(w.at(u, v, 1), float) - o; pos = []
    for _ in range(count): t = r.random() ** .8; a = r.gauss(0, .24) * (.45 + .9 * t - .7 * t * t) + .1 * math.sin(t * 5 + u); pos.append(w.at(u + max(-.5, min(.5, a)) * width, v + .12 + t * (height - .2), n + r.uniform(0, .07)))
    twigs(m, pos, np.tile(ny, (count, 1)), np.tile([0, 0, 1.], (count, 1)), .42, ("small0", "small1", "isl0", "isl1"), r, (.84, .9, .78), .22)
