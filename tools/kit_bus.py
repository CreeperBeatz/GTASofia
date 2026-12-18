"""Bus and tram of the kit: rounded bodies with a painted texture (no free model was good enough). python kit_bus.py OUT -> OUT/car/{bus,tram}_{0,1,2}.npz, kit_car_bus/tram.webp, materials_bus.json; run after kit_cars.py (adds to OUT/car/index.json)."""
import json, sys, os, numpy as np
from PIL import Image, ImageDraw, ImageFilter
S, SS, PAD = 1024, 3, 4
PAINT, GLASS, OFF = 255, 64, 0
V = dict(
    bus=dict(L=12.0, W=2.55, H=3.05, z0=.3, rows=1, wheels=(3.45, -2.6), r=.48, doors=(4.75, .15, -4.3), dw=1.25, sill=1.12, head=2.62, band=(150, 34, 30), palette=["#e9e7df", "#e3b53a", "#e9e7df", "#d9a92f"], rake=.16, joints=()),
    tram=dict(L=26.0, W=2.3, H=3.35, z0=.28, rows=2, wheels=(9.9, 8.1, .9, -.9, -8.1, -9.9), r=.31, doors=(10.9, 6.3, 2.9, -2.9, -6.3, -10.9), dw=1.3, sill=1.15, head=2.6, band=(150, 30, 28), palette=["#e0ab2b", "#e6b63c", "#d9a020"], rake=.55, joints=(4.55, -4.55)))

class Pic:
    def __init__(s, w, h, a0=PAINT): s.w, s.h = w, h; s.c = Image.new("RGB", (w * SS, h * SS), (240, 240, 238)); s.a = Image.new("L", s.c.size, a0); s.dc, s.da = ImageDraw.Draw(s.c), ImageDraw.Draw(s.a)
    def rect(s, x0, y0, x1, y1, col, a=OFF, r=0): q = [min(x0, x1) * SS, min(y0, y1) * SS, max(x0, x1) * SS, max(y0, y1) * SS]; s.dc.rounded_rectangle(q, r * SS, fill=col); s.da.rounded_rectangle(q, r * SS, fill=a)
    def disc(s, x, y, r, col, a=OFF): q = [(x - r) * SS, (y - r) * SS, (x + r) * SS, (y + r) * SS]; s.dc.ellipse(q, fill=col); s.da.ellipse(q, fill=a)
    def out(s): return np.dstack([np.asarray(s.c.resize((s.w, s.h), Image.LANCZOS)), np.asarray(s.a.resize((s.w, s.h), Image.BOX))])
DARK, GL = (20, 21, 23), (38, 44, 50)

def wheel(p, x, y, r, k):
    p.disc(x, y, r, (24, 24, 25)); p.disc(x, y, r * .66, (120, 122, 124)); p.disc(x, y, r * .55, (92, 94, 96)); p.disc(x, y, r * .3, (138, 140, 142)); [p.disc(x + np.cos(t) * r * .43, y + np.sin(t) * r * .43, r * .05, (40, 40, 42)) for t in np.arange(10) * .6283]

def side(v, k, doors):
    """One side, front at the left; k pixels per metre."""
    L, H = v["L"], v["H"]; p = Pic(round(L * k), round(H * k)); X = lambda x: (L / 2 - x) * k; Y = lambda z: (H - z) * k; R = np.random.default_rng(7)
    p.rect(0, Y(.78), p.w, Y(.3), v["band"]); p.rect(0, Y(.81), p.w, Y(.78), (225, 225, 220)); p.rect(0, Y(.34), p.w, p.h, (30, 31, 33))
    p.rect(X(L / 2 - .25), Y(v["head"] + .05), X(-L / 2 + .3), Y(v["sill"] - .03), DARK)                  # dark window band
    n = round((L - .9) / 1.42); xs = np.linspace(L / 2 - .35, -L / 2 + .4, n + 1)
    for a, b in zip(xs[:-1], xs[1:]): p.rect(X(a) + .03 * k, Y(v["head"]), X(b) - .03 * k, Y(v["sill"] + .02), tuple(int(c * R.uniform(.85, 1.2)) for c in GL), GLASS, .05 * k); p.rect(X(a) + .06 * k, Y(v["head"] - .34), X(b) - .06 * k, Y(v["head"] - .36), DARK)
    for x in np.arange(-L / 2 + 1.1, L / 2 - .6, 1.42): p.rect(X(x), Y(v["sill"] - .06), X(x) + 1, Y(.34), (150, 150, 148), 150)   # panel joints
    for x in v["wheels"]: p.disc(X(x), Y(v["r"]), v["r"] * 1.17 * k, (12, 12, 13)); wheel(p, X(x), Y(v["r"]), v["r"] * k, k)
    for x in doors:
        w = v["dw"] / 2; p.rect(X(x + w), Y(v["head"] + .03), X(x - w), Y(.36), DARK, OFF, .03 * k)
        for a, b in ((x + w - .05, x + .03), (x - .03, x - w + .05)): p.rect(X(a), Y(v["head"] - .04), X(b), Y(.47), (44, 51, 57), GLASS, .05 * k)
        p.rect(X(x) - .5, Y(v["head"]), X(x) + .5, Y(.4), (8, 8, 8))
    for x in v["joints"]:                                                                                # bellows
        p.rect(X(x + .4), 0, X(x - .4), Y(.34), (46, 47, 49)); [p.rect(X(x + d), 0, X(x + d) + .03 * k, Y(.34), (24, 24, 26)) for d in np.arange(-.36, .4, .1)]
    p.rect(X(L / 2 - .12), Y(2.5), X(L / 2 - .25), Y(.95), DARK)
    for x in (L / 2 - .9, 0, -L / 2 + .9): p.rect(X(x) - .05 * k, Y(.74), X(x) + .05 * k, Y(.69), (214, 110, 20))
    return p.out()

def front(v, k, rear):
    W, H = v["W"], v["H"]; p = Pic(round(W * k), round(H * k)); X = lambda y: (W / 2 + y) * k; Y = lambda z: (H - z) * k; w = W / 2; tram = v["rows"] > 1
    p.rect(0, Y(.78), p.w, Y(.34), v["band"]); p.rect(0, Y(.36), p.w, p.h, (30, 31, 33))
    if not rear or tram:
        p.rect(X(-w + .07), Y(H - .16), X(w - .07), Y(1.0 if tram else .98), DARK, OFF, .14 * k); p.rect(X(-w + .13), Y(H - .52), X(w - .13), Y(1.06), (40, 46, 52), GLASS, .1 * k)
        p.rect(X(-.72), Y(H - .24), X(.72), Y(H - .45), (10, 10, 10)); [p.rect(X(a), Y(H - .28), X(a + .07), Y(H - .41), (235, 150, 30)) for a in (-.62, -.52, -.28, -.18, -.08, .02, .12, .3, .4, .5)]
        for s in (-1, 1): p.rect(X(s * .06), Y(1.12), X(s * .75), Y(1.145), (12, 12, 12))                    # wipers
    else:
        p.rect(X(-w + .2), Y(H - .3), X(w - .2), Y(1.75), DARK, OFF, .1 * k); p.rect(X(-w + .26), Y(H - .36), X(w - .26), Y(1.81), (38, 44, 50), GLASS, .08 * k); p.rect(X(-w + .3), Y(1.5), X(w - .3), Y(.9), (196, 196, 192), 170); [p.rect(X(-.75), Y(z), X(.75), Y(z - .025), (50, 50, 52)) for z in np.arange(.98, 1.46, .07)]
    for s in (-1, 1):
        if rear: p.rect(X(s * (w - .06)), Y(1.35 if not tram else .98), X(s * (w - .2)), Y(.84), (150, 14, 14), OFF, .03 * k); p.rect(X(s * (w - .06)), Y(1.0 if not tram else .9), X(s * (w - .2)), Y(.93 if not tram else .85), (225, 130, 20))
        else: p.rect(X(s * (w - .08)), Y(.8), X(s * (w - .58)), Y(.58), (26, 27, 29), OFF, .05 * k); p.disc(X(s * (w - .2)), Y(.69), .085 * k, (232, 234, 236)); p.disc(X(s * (w - .4)), Y(.69), .085 * k, (214, 217, 220)); p.rect(X(s * (w - .09)), Y(.79), X(s * (w - .12)), Y(.59), (230, 135, 25))
    if not tram: p.rect(X(-.26), Y(.56), X(.26), Y(.45), (228, 228, 224))
    return p.out()

def top(v, k):
    L, W = v["L"], v["W"]; p = Pic(round(L * k), round(W * k)); X = lambda x: (L / 2 - x) * k; [p.rect(X(x), 0, X(x) + 1, p.h, (190, 190, 187), 170) for x in np.arange(-L / 2 + 1, L / 2, 1.9)]
    for x in v["joints"]: p.rect(X(x + .4), 0, X(x - .4), p.h, (46, 47, 49))
    return p.out()

def pack(v):
    L, W, H, n = v["L"], v["W"], v["H"], v["rows"]; k = min((S - 2 * PAD) / (L / n), (S - 6 * PAD - (2 * n - 1) * PAD) / (2 * H * (1 if n > 1 else 1) + W * (n if n > 1 else 1) / 1 + H)); A = np.zeros((S, S, 4), np.uint8); A[...] = (40, 40, 42, 0); y = PAD; P = {}
    pics = [("side", side(v, k, v["doors"] if n > 1 else ())), ("side2", None if n > 1 else side(v, k, v["doors"])), ("top", top(v, k))]
    def put(key, a):
        nonlocal y
        w = a.shape[1] // n; P[key] = []
        for i in range(n): q = a[:, i * w:(i + 1) * w][:S - y]; A[y:y + q.shape[0], PAD:PAD + w] = q; P[key].append((PAD, y, w, a.shape[0])); y += a.shape[0] + PAD
    for key, a in pics:
        if a is not None: put(key, a)
    if n > 1: P["side2"] = P["side"]
    x = PAD
    for key in ("front", "rear"): a = front(v, k, key == "rear"); A[y:y + a.shape[0], x:x + a.shape[1]] = a[:S - y]; P[key] = [(x, y, a.shape[1], a.shape[0])]; x += a.shape[1] + PAD
    q = round(2 * v["r"] * k * 1.0); w = Pic(q, q, OFF); w.rect(0, 0, q, q, (24, 24, 25)); wheel(w, q / 2, q / 2, q / 2, k); A[y:y + q, x:x + q] = w.out(); P["wheel"] = (x, y, q, q); y2 = y + q + PAD
    for key, c, i in (("dark", (22, 23, 24, 0), 0), ("trim", (150, 152, 154, 0), 1), ("paint", (240, 240, 238, 255), 2)): A[y2:y2 + 14, x + 18 * i:x + 18 * i + 14] = c; P[key] = ((x + 18 * i + 7) / S, (y2 + 7) / S)
    print("px/m", round(k), "height used", y + P["front"][0][3]); return A, P

def model(v, P, lod):
    L, W, H, z0, n = v["L"], v["W"], v["H"], v["z0"], v["rows"]; T, N, U = [], [], []
    def tri(t, nn, u): T.append(t); N.append(nn); U.append(u)
    def flat(t, uv): t = np.asarray(t, float); m = np.cross(t[1] - t[0], t[2] - t[0]); m /= np.linalg.norm(m) + 1e-9; tri(t, np.tile(m, (3, 1)), np.asarray(uv, float))
    def proj(p, key, xc):
        if key in ("front", "rear"): (x, y, w, h), = P[key]; s = 1 if key == "front" else -1; return np.c_[x + w * (.5 + s * p[:, 1] / W), y + h * (H - p[:, 2]) / H] / S
        i = 0 if n == 1 or xc > 0 else 1; x, y, w, h = P[key][i]; u = (L / 2 - p[:, 0]) / L * n - i
        return np.c_[x + w * np.clip(u, .002, .998), y + h * ((H - p[:, 2]) / H if key != "top" else .5 - p[:, 1] / W)] / S
    def box(c, s, key):
        c, s = np.array(c, float), np.array(s, float) / 2; q = [c + s * np.array(a) for a in ((-1, -1, -1), (1, -1, -1), (1, 1, -1), (-1, 1, -1), (-1, -1, 1), (1, -1, 1), (1, 1, 1), (-1, 1, 1))]
        for f in ((4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)): [flat([q[f[a]] for a in g], np.tile(P[key], (3, 1))) for g in ((0, 1, 2), (0, 2, 3))]
    # cross-section, right half mirrored: (y share, z)
    pr = {0: [(1, z0), (1, 1.1), (.995, 1.9), (.965, H - .42), (.93, H - .22), (.85, H - .09), (.7, H - .02), (0, H)], 1: [(1, z0), (1, 1.1), (.965, H - .4), (.85, H - .08), (0, H)], 2: [(1, z0), (.95, H)]}[lod]
    ring = [(-a, z) for a, z in pr] + [(a, z) for a, z in pr[::-1] if a > 0 or lod == 2]; ring = np.array(ring) * [W / 2, 1]
    e = {0: [(0, .8), (.05, .9), (.16, .965), (.36, 1.)], 1: [(0, .84), (.2, 1.)], 2: [(0, 1.)]}[lod]          # rounded ends in plan (distance from the end, width share)
    st = [(L / 2 - d, w, 1 - d / .7) for d, w in e]; mid = []
    if lod < 2:
        for j in v["joints"]: mid += [(j + .4, 1., 0), (j + .39, .93, 0), (j - .39, .93, 0), (j - .4, 1., 0)]
    if n > 1: mid.append((0., 1., 0))
    if lod == 0: mid += [(x, 1., 0) for x in np.linspace(-L / 2 + 2, L / 2 - 2, 5)]
    st += sorted(mid, key=lambda q: -q[0]) + [(-L / 2 + d, w, -(1 - d / .7)) for d, w in e[::-1]]; G = []
    for x, w, b in st:
        rk = v["rake"] * max(0, abs(b)) ** 1 * np.clip((ring[:, 1] - 1.05) / (H - 1.05), 0, 1) ** 1.3 * np.sign(b) * (1 if b > 0 or n > 1 else .35); G.append(np.c_[x - rk, ring[:, 0] * w, ring[:, 1]])
    G = np.array(G); vn = np.zeros_like(G); F = []
    for i in range(len(G) - 1):
        for j in range(ring.shape[0] - 1): F += [((i, j), (i, j + 1), (i + 1, j + 1)), ((i, j), (i + 1, j + 1), (i + 1, j))]
    s0 = np.cross(G[0, 1] - G[0, 0], G[1, 1] - G[0, 0]); flip = s0[1] > 0                                      # side at -y must look to -y
    if flip: F = [(a, c, b) for a, b, c in F]
    for f in F:
        t = np.array([G[q] for q in f]); m = np.cross(t[1] - t[0], t[2] - t[0])
        for q in f: vn[q] += m
    vn /= np.linalg.norm(vn, axis=2, keepdims=True) + 1e-9
    for f in F:
        t = np.array([G[q] for q in f]); m = np.cross(t[1] - t[0], t[2] - t[0]); l = np.linalg.norm(m)
        if l < 1e-7: continue
        m /= l; key = "front" if m[0] > .72 else "rear" if m[0] < -.72 else "top" if m[2] > .6 else "side" if m[1] > 0 else "side2"; nn = np.array([vn[q] if vn[q] @ m > .6 else m for q in f]); tri(t, nn, proj(t, key, t[:, 0].mean()))
    for i, key in ((0, "front"), (-1, "rear")):                                                             # ends: strips between left and right
        g = G[i]; m = len(g)
        for j in range(m // 2):
            a, b, c, d = g[j], g[m - 1 - j], g[m - 2 - j], g[j + 1]
            for t in ((a, b, c), (a, c, d)) if i == 0 else ((b, a, d), (b, d, c)):
                t = np.array(t)
                if np.linalg.norm(np.cross(t[1] - t[0], t[2] - t[0])) > 1e-6: flat(t, proj(t, key, t[0, 0]))
    if lod < 2:
        q = np.array([[-L / 2 + .3, -W / 2, z0], [L / 2 - .3, -W / 2, z0], [L / 2 - .3, W / 2, z0], [-L / 2 + .3, W / 2, z0]]); [flat(q[list(g)], np.tile(P["dark"], (3, 1))) for g in ((0, 2, 1), (0, 3, 2))]
        for x in v["wheels"]:
            m = 18 if lod == 0 else 8; wx, wy, ww, wh = P["wheel"]; r = v["r"]
            for s in (1, -1):
                y = s * (W / 2 + .012); a = np.arange(m) * 2 * np.pi / m; c = np.c_[x + np.cos(a) * r, np.full(m, y), r + np.sin(a) * r]; u = np.c_[wx + ww * (.5 + np.cos(a) * .49), wy + wh * (.5 - np.sin(a) * .49)] / S
                for j in range(1, m - 1): g = (0, j, j + 1) if s < 0 else (0, j + 1, j); flat(c[list(g)], u[list(g)])
                if lod == 0:
                    b = c - [0, s * .3, 0]
                    for j in range(m): h = (j + 1) % m; A = (c[j], b[j], b[h], c[h]) if s > 0 else (c[j], c[h], b[h], b[j]); [flat([A[z] for z in g], np.tile(P["dark"], (3, 1))) for g in ((0, 1, 2), (0, 2, 3))]
        if n == 1: box((-1.6, 0, H + .07), (2.4, 1.6, .2), "trim"); box((3.2, 0, H + .05), (1.2, 1.3, .14), "trim")
        else: [box((x, 0, H + .1), (w, 1.5, .26), "trim") for x, w in ((8.3, 3.4), (-8.3, 3.4), (-1.6, 1.8))]
        if lod == 0:
            for s in (1, -1): box((L / 2 - (.02 if n == 1 else .75), s * (W / 2 + .12), 2.12), (.1, .2, .42), "dark"); box((L / 2 - (.1 if n == 1 else .8), s * (W / 2 + .03), 2.38), (.06, .28, .05), "dark")
    return np.array(T, np.float32), np.array(N, np.float32), np.array(U, np.float32)
if __name__ == "__main__":
    out = sys.argv[1]; I = json.load(open(out + "/car/index.json")); M = {}
    for name, v in V.items():
        A, P = pack(v); mn = "kit_car_" + name; Image.fromarray(A).save(f"{out}/{mn}.webp", quality=90, method=6, alpha_quality=95, exact=True); t = []
        for l in range(3): p, nn, u = (q.reshape(-1, q.shape[-1]) for q in model(v, P, l)); np.savez(f"{out}/car/{name}_{l}.npz", mats=np.array([mn]), P0=p, N0=nn, U0=u * 16, C0=np.ones((len(p), 3), np.float32)); t.append(len(p) // 3)
        I[name] = dict(size=[v["L"], v["W"], v["H"]], tris=t, mat=mn); M[mn] = dict(color="#ffffff", tex=mn + ".webp", size=[16, 16], rough=.35, metal=.1, kit=dict(type="car"), palette=[[c, 1] for c in v["palette"]]); print(name, t, os.path.getsize(f"{out}/{mn}.webp") // 1024, "KB")
    json.dump(I, open(out + "/car/index.json", "w")); json.dump(M, open(out + "/materials_bus.json", "w"))
