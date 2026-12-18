"""Cars for the kit, step 2: pictures and shells of kit_car_bl.py -> texture layers kit_car_N.webp (alpha: 1 paint, .25 glass, 0 rest) and models car/NAME_LOD.npz.
  python kit_cars.py CARDIR OUT"""
import sys, os, json, math, numpy as np
from PIL import Image, ImageFilter, ImageDraw
from scipy import ndimage as nd
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from kit_carlist import CARS, LAYERS, PALETTES
S = 1024; PAD = 3
def enc(a): return np.clip(a, 0, 1) ** (1 / 2.2)
def lum(a): return a @ [.2126, .7152, .0722]

def views(D, c):
    """{view: (h, w, 4) array 0..1 sRGB + class alpha}, big scale"""
    V = {k: D["p_" + k].astype(float) for k in ("side", "side2", "top", "front", "rear", "wheel") if "p_" + k in D}; L, H = float(D["L"]), float(D["H"]); p = V["side"]; h, w = p.shape[:2]; key = None
    door = p[int(h * .42):int(h * .66), int(w * .38):int(w * .62)]; s = (np.round(door[..., 4] * 4) == 3) & (door[..., 5] > .9)
    if s.sum() > 50: key = np.median(door[..., :3][s], 0)
    if "key" in c: key = np.array(c["key"], float)
    R = {}
    for k, p in V.items():
        a = p[..., 5]; col = p[..., :3] / np.maximum(a, 1e-3)[..., None]; ao = np.clip(p[..., 3] / np.maximum(a, 1e-3), 0, 1); cv = p[..., 4] / np.maximum(a, 1e-3) * 4; cl = np.round(cv); pure = (np.abs(cv - cl) < .03) & (a > .95); pure &= nd.uniform_filter((np.abs(cv - nd.median_filter(cv, 3)) < .03).astype(float), 3) > .5; j = nd.distance_transform_edt(~pure, return_distances=False, return_indices=True); cl = cl[j[0], j[1]]; col = col[j[0], j[1]]; paint = (cl == 1).astype(float); glass = cl == 2
        if key is not None and (cl == 3).any():
            l = lum(col) + 1e-4; kl = lum(key) + 1e-4; sat = np.ptp(key) / key.max()
            if sat > .35 and not c.get("all"):                                                     # coloured car: everything of the same hue is paint
                ch = lambda q: (lambda d: d / np.maximum(np.linalg.norm(d, axis=-1, keepdims=True), 1e-6))(q - q.mean(-1, keepdims=True)); m = (cl == 3) & ((ch(col) * ch(key)).sum(-1) > c.get("hue", .86)) & (np.ptp(col, -1) / np.maximum(col.max(-1), 1e-4) > .3); m = nd.median_filter(m.astype(float), 5); l, kl = col.max(-1) + 1e-4, float(np.percentile(col.max(-1)[m > .5], 60)) if m.any() else 1.
            elif c.get("all"): m = (cl == 3).astype(float)
            else: dc = np.linalg.norm(col / l[..., None] - key / kl, axis=-1); m = nd.median_filter(((cl == 3) & (dc < .3) & (l > kl * .62) & (l < kl * 1.5)).astype(float), 5)
            paint = np.maximum(paint, m)
            if (cl == 3).any(): shade3 = np.clip(l / kl, .3, 1.15) ** .7
        else: shade3 = np.ones(a.shape)
        for (v, x0, y0, x1, y1, what) in c.get("fix", []):                                          # fractions of the view
            if v != k: continue
            q = (slice(int(y0 * a.shape[0]), int(y1 * a.shape[0])), slice(int(x0 * a.shape[1]), int(x1 * a.shape[1])))
            if what == "paint": paint[q] = 1; glass[q] = False; shade3[q] = 1; ao[q] = 1; col[q] = key if key is not None else 1
            elif what == "keep": paint[q] = 0
            elif what == "glass": glass[q] = True
            elif what == "red": b = (paint[q] < .5); glass[q] = glass[q] & ~b; c3 = col[q]; c3[b] = np.array([.4, .012, .012]) * (.45 + 1.1 * np.minimum(lum(c3[b]), 1))[:, None]; col[q] = c3
            elif what == "noglass": glass[q] = False; col[q] = .03
            else: paint[q] = 0; glass[q] = False; col[q] = what; ao[q] = 1
        o = ao ** .9; rgb = np.where((paint > .5)[..., None], (np.where(cl == 3, shade3, 1) * o)[..., None], col * o[..., None]); rgb = np.where(glass[..., None], np.array([.02, .026, .032]) * (1.25 - .5 * np.linspace(0, 1, a.shape[0])[:, None, None]), rgb); seal = (paint > .5) & nd.binary_dilation(glass, iterations=2); rgb[seal] = .012; al = np.where(glass, .25, np.where(seal, 0, paint)); ok = a > .6
        if k in ("front", "rear") and c.get("plate", True):                                        # blank number plate
            pw = .52 / float(D["W"]); ph = .112 / H; z = c.get("plate_" + k, .33 if k == "front" else .4); hh, ww = a.shape; px = c.get('plate_x', .5) if k == 'rear' else .5; y = int((1 - z) * hh); q = (slice(int(y - ph * hh / 2), int(y + ph * hh / 2)), slice(int((px - pw / 2) * ww), int((px + pw / 2) * ww))); n = q[1].stop - q[1].start; m = q[0].stop - q[0].start; im = Image.new("RGB", (n, m), (226, 226, 222)); d = ImageDraw.Draw(im); d.rectangle((0, 0, n * .075, m), fill=(24, 52, 132)); x = n * .13
            for j in range(8): d.rectangle((x, m * .2, x + n * .06, m * .8), outline=(30, 30, 32), width=max(1, m // 9)); x += n * (.105 if j not in (1, 5) else .135)
            rgb[q] = (np.asarray(im.filter(ImageFilter.GaussianBlur(m / 14))) / 255.) ** 2.2; al[q] = 0; ok[q] = True
        if k.startswith("side"):                                                                    # wheel arches
            wh = json.loads(str(D["wh"])); yy, xx = np.mgrid[H:0:a.shape[0] * 1j, (L / 2):(-L / 2):a.shape[1] * 1j]
            for xc in (wh["xf"], wh["xr"]): q = (np.hypot(xx - xc, yy - wh["r"]) < wh["r"] * 1.5) & ~nd.binary_dilation(ok, iterations=2) & (yy < wh["r"] * 2.5) if "none" not in wh else np.zeros(a.shape, bool); rgb[q] = .012; al[q] = 0; ok |= q
        i = nd.distance_transform_edt(~ok, return_distances=False, return_indices=True); R[k] = np.dstack([enc(rgb), al])[i[0], i[1]]
        if k == "wheel": yy, xx = np.mgrid[-1:1:a.shape[0] * 1j, -1:1:a.shape[1] * 1j]; r = np.hypot(xx, yy); R[k][(r > .995) | ((r > .66) & ~ok)] = [.1, .1, .105, 0]; R[k][..., 3] = 0; R[k][..., :3] = np.minimum(R[k][..., :3], .8)
    return R

def fit(a, w, h): return np.dstack([np.asarray(Image.fromarray((a[..., i] * 255).astype(np.uint8)).resize((w, h), Image.LANCZOS if i < 3 else Image.BOX)) for i in range(4)])

def pack(D, V, x0, y0, w, h):
    """Like pack1, but vehicles with different sides get a layer of their own."""
    if "side2" not in V: return pack1(D, V, x0, y0, w, h)
    L, W, H = float(D["L"]), float(D["W"]), float(D["H"]); s = (w - 2 * PAD) / L; a, b, t, f = round(L * s), round(H * s), round(W / 2 * s), round(W * s); P = {"side": (PAD, PAD, a, b), "side2": (PAD, b + 2 * PAD, a, b), "top": (PAD, 2 * b + 3 * PAD, a, t)}; y = 2 * b + t + 4 * PAD; P["front"] = (PAD, y, f, b); P["rear"] = (f + 2 * PAD, y, f, b); P["wheel"] = (2 * f + 3 * PAD, y, 128, 128); x = 2 * f + 4 * PAD + 128
    if y + b > h: raise ValueError("too high")
    out = [(fit(V[k], P[k][2], P[k][3]), P[k][0], P[k][1]) for k in V]; [patch(P, out, n, v, x + 17 * i, y) for i, (n, v) in enumerate(SPOT)]; return s, out, P
SPOT = (("dark", (14, 14, 15, 0)), ("trim", (44, 45, 47, 0)), ("paint", (245, 245, 245, 255)), ("lamp", (235, 232, 220, 0)))
def patch(P, out, n, v, x, y): P[n] = (x, y, 14, 14); out.append((np.tile(np.array(v, np.uint8), (14, 14, 1)), x, y))
def pack1(D, V, x0, y0, w, h):
    """Places the views in a region of the layer. Returns (pictures [(array, x, y)], places {view: (x, y, w, h) in pixels})."""
    L, W, H = float(D["L"]), float(D["W"]), float(D["H"]); s = min((w - 3 * PAD - 2) / (L + W), (h - 4 * PAD) / (2 * H) if 2 * H > H + W / 2 + .75 else 1e9, (h - 4 * PAD - 12) / (H + W / 2 + .72)); P = {}
    a, b, t, f = round(L * s), round(H * s), round(W / 2 * s), round(W * s); P["side"] = (x0 + PAD, y0 + PAD, a, b); P["front"] = (x0 + a + 2 * PAD, y0 + PAD, f, b); P["top"] = (x0 + PAD, y0 + b + 2 * PAD, a, t); P["rear"] = (x0 + a + 2 * PAD, y0 + b + 2 * PAD, f, b); q = min(round(.8 * s), y0 + h - (y0 + b + t + 3 * PAD) - PAD); P["wheel"] = (x0 + PAD, y0 + b + t + 3 * PAD, q, q); x = x0 + q + 3 * PAD; y = P["wheel"][1]; out = [(fit(V[k], P[k][2], P[k][3]), P[k][0], P[k][1]) for k in V]
    for n, v in SPOT: patch(P, out, n, v, x, y); x += 14 + PAD
    return s, out, P

def dress(T, N, D, P, wo=None):
    """UVs of a shell from the place it faces: list of triangles -> (P, N, U) flat"""
    L, W, H = float(D["L"]), float(D["W"]), float(D["H"]); n = np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]); n /= np.maximum(np.linalg.norm(n, axis=1), 1e-12)[:, None]; c = T.mean(1); sc = np.stack([np.abs(n[:, 1]), n[:, 2] * 1.05, n[:, 0], -n[:, 0], -n[:, 2] * .8], 1); ax = sc.argmax(1); U = np.zeros((len(T), 3, 2)); x, y, z = T[..., 0], T[..., 1], T[..., 2]
    def put(k, sel, u, v): a = P[k]; U[sel] = np.stack([a[0] + np.clip(u[sel], .004, .996) * a[2], a[1] + np.clip(v[sel], .006, .994) * a[3]], -1) / S
    two = "side2" in P; put("side", (ax == 0) & ((n[:, 1] > 0) | (not two)), .5 - x / L, 1 - z / H)
    if two: put("side2", (ax == 0) & (n[:, 1] <= 0), .5 + x / L, 1 - z / H)
    put("top", ax == 1, .5 + x / L, 1 - np.abs(y) / (W / 2)); put("front", ax == 2, .5 + y / W, 1 - z / H); put("rear", ax == 3, .5 - y / W, 1 - z / H); h = np.full(y.shape, .5); put("dark", ax == 4, h, h)
    m = (np.abs(c[:, 1]) > W / 2 + .012) & (c[:, 2] > H * .4); put("trim" if D["trim"] else "paint", m, h, h); return T.reshape(-1, 3), N.reshape(-1, 3), U.reshape(-1, 2)

def wheels(D, P, lod):
    w = json.loads(str(D["wh"])); r, yo = w["r"], min(w["yo"], float(D["W"]) / 2 + .01); a = P["wheel"]; dk = P["dark"]; n = (14, 8, 4)[lod]; t = np.arange(n) * 2 * math.pi / n + math.pi / n; cs = np.column_stack([np.cos(t), np.sin(t)]) * (1 if lod < 2 else 1.18); R = [(1., -.035), (.94, 0), (.72, -.004), (.64, -.035), (0, -.025)] if lod == 0 else [(1., 0), (0, 0)]; TT, NN, UU = [], [], []
    for xc in (w["xf"], w["xr"]):
        for sd in (1, -1):
            def ring(f, dy): return np.column_stack([xc + cs[:, 0] * r * f, np.full(n, sd * (yo + dy)), r + cs[:, 1] * r * f])
            def uv(f): return np.column_stack([a[0] + (.5 - cs[:, 0] * f / 2 * .985) * a[2], a[1] + (.5 - cs[:, 1] * f / 2 * .985) * a[3]]) / S
            def band(A, B, ua, ub, na, nb):
                for i in range(n):
                    j = (i + 1) % n; q = [(A[i], ua[i], na[i]), (B[i], ub[i], nb[i]), (B[j], ub[j], nb[j]), (A[j], ua[j], na[j])]
                    for k in ((0, 1, 2), (0, 2, 3)):
                        tr = [q[m] for m in (k if sd < 0 else k[::-1])]; p = np.array([m[0] for m in tr])
                        if np.linalg.norm(np.cross(p[1] - p[0], p[2] - p[0])) > 1e-7: TT.append(p); UU.append([m[1] for m in tr]); NN.append([m[2] for m in tr])
            fl = np.tile([0, sd, 0.], (n, 1)); rad = np.column_stack([cs[:, 0], np.zeros(n), cs[:, 1]]); d0 = np.tile([(dk[0] + 7) / S, (dk[1] + 7) / S], (n, 1)); mix = (rad * .7 + fl * .7)
            if lod < 2: A = ring(1., R[0][1]); band(ring(1., -.21), A, d0, d0, rad, rad if lod else mix)
            for (f0, y0), (f1, y1) in zip(R, R[1:]): band(ring(f0, y0), ring(f1, y1), uv(f0), uv(f1), mix if f0 == 1 and lod == 0 else fl, fl)
    T = np.array(TT); n_ = np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]); bad = (n_ * np.array(NN).mean(1)).sum(1) < 0; T[bad] = T[bad][:, ::-1]; U = np.array(UU); U[bad] = U[bad][:, ::-1]; N = np.array(NN); N[bad] = N[bad][:, ::-1]; return T.reshape(-1, 3), N.reshape(-1, 3), U.reshape(-1, 2)

if __name__ == "__main__":
    src, out = sys.argv[1:3]; os.makedirs(out + "/car", exist_ok=True); IDX = {}; MAT = {}
    for li, (lname, cars, pal) in enumerate(LAYERS):
        cars = [c for c in cars if os.path.exists(f"{src}/{c}.npz")]
        if not cars: continue
        A = np.zeros((S, S, 4), np.uint8); A[...] = (40, 40, 42, 0); mn = "kit_car_" + lname; h = S // max(len(cars), 2 if CARS[cars[0]]["L"] < 7 else 1)
        for i, c in enumerate(cars):
            D = dict(np.load(f"{src}/{c}.npz")); D["trim"] = CARS[c].get("trim", False)
            if CARS[c].get("flip"):                                                                 # the model looks backwards
                for l in range(3): D[f"l{l}"] = D[f"l{l}"] * [-1, -1, 1]; D[f"n{l}"] = D[f"n{l}"] * [-1, -1, 1]
                D["p_front"], D["p_rear"] = D["p_rear"], D["p_front"]; D["p_side"], D["p_top"], D["p_wheel"] = (D[k][:, ::-1] for k in ("p_side", "p_top", "p_wheel")); g = json.loads(str(D["wh"])); g["xf"], g["xr"] = -g["xr"], -g["xf"]; D["wh"] = json.dumps(g)
            if len(D["l2"]) > 36:                                                                   # far model did not get small enough: the one of a similar saloon, stretched
                Z = np.load(f"{src}/suzuki.npz"); D["l2"] = Z["l2"] * np.array([float(D[k]) / float(Z[k]) for k in "LWH"]); D["n2"] = Z["n2"]
            if "badge" in CARS[c]:                                                                  # badge made of geometry: cut out, plain plate instead
                for (sg, y0, y1, z0, z1), l in [(b, l) for b in CARS[c]["badge"] for l in (0, 1)]:
                    t = D[f"l{l}"]; q = (t[..., 0] * sg > float(D["L"]) / 2 - .6).all(1) & (t[..., 1] > y0).all(1) & (t[..., 1] < y1).all(1) & (t[..., 2] > z0).all(1) & (t[..., 2] < z1).all(1); print("  badge tris", l, q.sum())
                    if q.sum() < 2: continue
                    g = t[q].reshape(-1, 3); hx = [float(np.median(g[np.abs(g[:, 2] - z) < (z1 - z0) * .4][:, 0])) if (np.abs(g[:, 2] - z) < (z1 - z0) * .4).any() else float(np.median(g[:, 0])) for z in (z0, z1)]; f = np.array([[hx[0], y0, z0], [hx[0], y1, z0], [hx[1], y1, z1], [hx[0], y0, z0], [hx[1], y1, z1], [hx[1], y0, z1]]).reshape(2, 3, 3); f = f if sg > 0 else f[:, ::-1]; D[f"l{l}"] = np.concatenate([t[~q], f]); D[f"n{l}"] = np.concatenate([D[f"n{l}"][~q], np.tile([float(sg), 0, 0], (2, 3, 1))])
            V = views(D, CARS[c]); s, pics, P = pack(D, V, 0, i * h, S, h); n = []
            for a, x, y in pics: A[y:y + a.shape[0], x:x + a.shape[1]] = a[:max(0, S - y), :S - x]
            for l in range(3):
                q = [dress(D[f"l{l}"], D[f"n{l}"], D, P)] + ([] if "none" in json.loads(str(D["wh"])) else [wheels(D, P, l)])
                if l == 0: g = json.loads(str(D["wh"])); x0, x1, y0, z0 = -float(D["L"]) / 2 * .8, float(D["L"]) / 2 * .8, float(D["W"]) / 2 * .8, .24; f = np.array([[x0, -y0, z0], [x1, -y0, z0], [x1, y0, z0], [x0, -y0, z0], [x1, y0, z0], [x0, y0, z0]]); f = np.concatenate([f, f[::-1]]); q.append((f, np.tile([0, 0, 1.], (12, 1)), np.tile([(P["dark"][0] + 7) / S, (P["dark"][1] + 7) / S], (12, 1))))
                p, nn, u = (np.concatenate(z) for z in zip(*q)); np.savez(f"{out}/car/{c}_{l}.npz", mats=np.array([mn]), P0=p.astype(np.float32), N0=nn.astype(np.float32), U0=(u * 16).astype(np.float32), C0=np.ones((len(p), 3), np.float32)); n.append(len(p) // 3)
            IDX[c] = dict(size=[round(float(D[k]), 2) for k in "LWH"], tris=n, mat=mn); print(c, n, "px/m", round(s))
        Image.fromarray(A).save(f"{out}/{mn}.webp", quality=88, method=6, alpha_quality=90, exact=True); MAT[mn] = dict(color="#ffffff", tex=mn + ".webp", size=[16, 16], rough=.35, metal=.1, kit=dict(type="car"), palette=PALETTES[pal]); print(mn, os.path.getsize(f"{out}/{mn}.webp") // 1024, "KB")
    json.dump(IDX, open(out + "/car/index.json", "w")); json.dump(MAT, open(out + "/materials_car.json", "w"))
