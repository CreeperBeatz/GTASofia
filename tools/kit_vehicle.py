"""Drivable vehicle types from free realistic car models (CC-BY, credited) -> OUTDIR/KEY.glb (own car), KEY.bin (others, 3 levels), KEY.json (measures).
  blender -b --factory-startup -t 4 -P kit_vehicle.py -- vehicle_specs.py KEY OUTDIR [preview]
Real proportions: one uniform scale to the real length. Frame of the result (glTF): x forward, y up, z right, origin on the ground below the centre of gravity.
Nodes: body (all materials), steering_wheel (turns about its own y axis, which looks to the driver; only when the model has one), wheel_fl, wheel_fr, wheel_rl, wheel_rr (pivot = wheel centre).
Materials: car_body* (paint: the colour of the car times a grey map), car_window, car_head*, car_tail*, car_reverse*, car_beacon_r/_b, the rest car_N with their textures.
KEY.bin: the format of ui/cars.bin (see tools/mp/bake_vehicles.py): body0/1/2, wheel0/1 with colour and kind per vertex; no interior.
Spec (vehicle_specs.py, a Python dict literal): src, L (real length m), turn (degrees about the vertical that bring the front to +x), keep (regex of objects to use), rules [[regex on
"object|mesh|material", class]], first match wins, default "rest". Classes: drop, paint (all paint), paintx (paint where the colour is the main body colour, else rest),
rest, interior, glass, lampglass, lamp (split by place and colour into head, tail, reverse, ind), head, tail, reverse, tire, rim, steer.
Optional: wf (front weight share), colour (fixed paint colour, sRGB hex), livery (taxi | police), band [z0, z1] (police), autolamp [classes], alphaglass [classes],
plates {front: z, rear: z} (metres), budget (triangles of the body), shift [x] (move the centre of gravity), roofx (x of the roof sign or bar)."""
import bpy, bmesh, sys, re, os, json, math, struct, numpy as np
from mathutils import Matrix, Vector
A = sys.argv[sys.argv.index("--") + 1:]; SPECS, KEY, OUT = A[:3]; os.makedirs(OUT, exist_ok=True)
import ast; S = ast.literal_eval(open(SPECS).read())[KEY]; print("==", KEY, S["src"])
bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=S["src"]); bpy.context.view_layer.update()
C = bpy.context.scene.collection
srgb = lambda c: np.clip(np.asarray(c, float), 0, 1) ** (1 / 2.2)
lin = lambda c: np.clip(np.asarray(c, float), 0, 1) ** 2.2
hexc = lambda h: np.array([int(h[i:i + 2], 16) / 255 for i in (1, 3, 5)])
lum = lambda c: .2126 * c[..., 0] + .7152 * c[..., 1] + .0722 * c[..., 2]

# ---------------------------------------------------------------- source materials and their pictures
def image(m):
    for n in (m.node_tree.nodes if m and m.node_tree else []):
        if n.type == "BSDF_PRINCIPLED":
            L = [l.from_node for l in n.inputs["Base Color"].links]
            while L:
                q = L.pop()
                if q.type == "TEX_IMAGE" and q.image: return q.image
                L += [l.from_node for i in q.inputs for l in i.links]
def bsdf(m): return next((n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED"), None) if m and m.node_tree else None
IMG = {}
def pix(img):
    if img.name not in IMG:
        w, h = img.size; a = np.empty(w * h * 4, np.float32); img.pixels.foreach_get(a); IMG[img.name] = a.reshape(h, w, 4)
    return IMG[img.name]
MATS = []; MI = {}
def mref(m):
    k = m.name if m else "-"
    if k not in MI:
        b = bsdf(m); img = image(m); flat = np.r_[srgb(b.inputs["Base Color"].default_value[:3]), b.inputs["Alpha"].default_value] if b else np.array([.5, .5, .5, 1])
        MI[k] = len(MATS); MATS.append(dict(name=k, m=m, img=img, flat=flat, rough=b.inputs["Roughness"].default_value if b else .5, metal=b.inputs["Metallic"].default_value if b else 0))
    return MI[k]
def colour(mi, uv):
    """sRGB colour and alpha of a face: picture at the middle and near the corners, or the flat colour."""
    M = MATS[mi]
    if M["img"] is None or uv is None or not M["img"].size[0]: return M["flat"]
    P = pix(M["img"]); h, w = P.shape[:2]; c = uv.mean(0); q = np.vstack([c, c + (uv - c) * .6]); x = (q[:, 0] % 1 * w).astype(int).clip(0, w - 1); y = (q[:, 1] % 1 * h).astype(int).clip(0, h - 1)
    return P[y, x].mean(0)

# ---------------------------------------------------------------- faces of the model
R0 = Matrix.Rotation(math.radians(S.get("turn", 0)), 4, "Z"); KEEP = re.compile(S["keep"], re.I) if S.get("keep") else None
RULES = [(re.compile(r, re.I), c) for r, c in S["rules"]]
FC, FM, FP, FU, FO = [], [], [], [], []                                  # class, material, points, uv, object
for o in [o for o in bpy.data.objects if o.type == "MESH"]:
    me = o.data
    if KEEP and not KEEP.search(o.name + "|" + me.name): continue
    M = np.array(R0 @ o.matrix_world); co = np.empty(len(me.vertices) * 3, np.float32); me.vertices.foreach_get("co", co); co = co.reshape(-1, 3) @ M[:3, :3].T + M[:3, 3]
    uvl = me.uv_layers.active; uv = None
    if uvl: uv = np.empty(len(me.loops) * 2, np.float32); uvl.data.foreach_get("uv", uv); uv = uv.reshape(-1, 2)
    cache = {}
    for p in me.polygons:
        mi = p.material_index
        if mi not in cache:
            m = me.materials[mi] if me.materials and mi < len(me.materials) else None; s = f"{o.name}|{me.name}|{m.name if m else ''}"
            cache[mi] = (next((c for r, c in RULES if r.search(s)), S.get("default", "rest")), mref(m))
        c, k = cache[mi]
        if c == "drop": continue
        FC.append(c); FM.append(k); FP.append(co[list(p.vertices)]); FU.append(uv[list(p.loop_indices)] if uv is not None else None); FO.append(o.name)
print("faces", len(FC), {c: FC.count(c) for c in sorted(set(FC))})
FC = np.array(FC, object); FM = np.array(FM)
cen = np.array([p.mean(0) for p in FP])
def normal(p):
    n = np.zeros(3)
    for i in range(len(p)): a, b = p[i], p[(i + 1) % len(p)]; n += [(a[1] - b[1]) * (a[2] + b[2]), (a[2] - b[2]) * (a[0] + b[0]), (a[0] - b[0]) * (a[1] + b[1])]
    l = np.linalg.norm(n); return n / l if l > 1e-12 else n, l / 2
NA = [normal(p) for p in FP]; FN = np.array([q[0] for q in NA]); AR = np.array([q[1] for q in NA])
COL = np.array([colour(m, u) for m, u in zip(FM, FU)])

# ---------------------------------------------------------------- wheels, scale, centre of gravity
wh = np.isin(FC, ["tire", "rim"]); assert wh.any(), "no wheels"
WP = np.concatenate([FP[i] for i in np.where(wh)[0]]); xm = (WP[:, 0].min() + WP[:, 0].max()) / 2; ym = (WP[:, 1].min() + WP[:, 1].max()) / 2
Q = {}
for i in np.where(wh)[0]: q = ("f" if cen[i][0] > xm else "r") + ("l" if cen[i][1] > ym else "r"); Q.setdefault(q, []).append(i)
assert len(Q) == 4, Q.keys()
WC, WR = {}, {}
for q, I in Q.items():
    t = [i for i in I if FC[i] == "tire"] or I; P = np.concatenate([FP[i] for i in t]); WC[q] = (P.min(0) + P.max(0)) / 2; WR[q] = min(np.ptp(P[:, 0]), np.ptp(P[:, 2])) / 2; WC[q][2] = P[:, 2].min() + WR[q]      # round size from the length (mud flaps hang below)
body = ~wh & ~np.isin(FC, ["steer"]); BP = np.concatenate([FP[i] for i in np.where(body)[0]])
xf, xr = (WC["fl"][0] + WC["fr"][0]) / 2, (WC["rl"][0] + WC["rr"][0]) / 2; z0 = min(WC[q][2] - WR[q] for q in WC)
SC = S["wb"] / (xf - xr) if S.get("wb") else S["L"] / np.ptp(BP[:, 0])                     # one scale: the real length, or the real wheelbase when the model is not true in length
ymid = np.mean([WC[q][1] for q in WC]); xcg = xr + (xf - xr) * S.get("wf", .56) + S.get("shift", 0) / SC
O = np.array([xcg, ymid, z0])
T = lambda p: (np.asarray(p) - O) * SC
x0, x1 = BP[:, 0].min(), BP[:, 0].max()
print("scale", SC, "raw length", np.ptp(BP[:, 0]), "wheelbase", (xf - xr) * SC, "R", {q: round(WR[q] * SC, 3) for q in WR})

# ---------------------------------------------------------------- badges: small separate pieces (spec "logo": which faces) at the front or the back are left out
if S.get("logo"):
    rx = re.compile(S["logo"], re.I); cand = [i for i in range(len(FC)) if FC[i] != "drop" and rx.search(f"{FO[i]}|{MATS[FM[i]]['name']}")]; par = {}
    def find(a):
        while par.setdefault(a, a) != a: par[a] = par[par[a]]; a = par[a]
        return a
    q = np.ptp(BP[:, 0]) * 2e-5
    for i in cand:
        ks = [tuple(np.round(p / q).astype(np.int64)) for p in FP[i]]; r = find(ks[0])
        for k in ks[1:]: par[find(k)] = r
    isl = {}
    for i in cand: isl.setdefault(find(tuple(np.round(FP[i][0] / q).astype(np.int64))), []).append(i)
    for I in isl.values():
        P = np.concatenate([FP[i] for i in I]); lo, hi = P.min(0), P.max(0); ext = (hi - lo) * SC
        if ext.max() < S.get("logo_size", .42) and (S.get("logo_any") or abs((lo[1] + hi[1]) / 2 - O[1]) * SC < .12) and (lo[0] > x1 - .5 / SC or hi[0] < x0 + .5 / SC) and (lo[2] - z0) * SC > .25:
            for i in I: FC[i] = "drop"
            print("  badge left out", np.round((lo - O) * SC, 2), np.round(ext, 2), len(I))
# ---------------------------------------------------------------- paint, lamps, glass by colour
def domcol(idx):
    q = np.round(COL[idx, :3] * 6); keys, inv = np.unique(q, axis=0, return_inverse=True); a = np.bincount(inv.ravel(), AR[idx], len(keys)); k = a.argmax(); s = inv.ravel() == k
    return (COL[idx][s, :3] * AR[idx][s, None]).sum(0) / AR[idx][s].sum()
if S.get("zmax"):                                                            # aerials and the like above the roof
    for i in np.where((cen[:, 2] - z0) * SC > S["zmax"])[0]: FC[i] = "drop"
pi = np.where(np.isin(FC, ["paint", "paintx"]))[0]; DOM = hexc(S["pcol"]) if S.get("pcol") else domcol(pi) if len(pi) else np.array([.8, .8, .8])
if len(pi):
    q = np.round(COL[pi, :3] * 5) / 5; keys, inv = np.unique(q, axis=0, return_inverse=True); a_ = np.bincount(inv.ravel(), AR[pi], len(keys)); print("paint candidates by colour", [(tuple(np.round(keys[j], 1)), round(float(a_[j] / a_.sum()), 3)) for j in np.argsort(-a_)[:6]])
for i in np.where(FC == "paintx")[0]: FC[i] = "paint" if np.abs(COL[i, :3] - DOM).max() < S.get("ptol", .16) else "rest"
print("paint colour", np.round(DOM, 3), "faces", (FC == "paint").sum())
if S.get("alphaglass"):
    for i in np.where(np.isin(FC, S["alphaglass"]) & (COL[:, 3] < .85))[0]: FC[i] = "glass"
x0r, x1r = BP[:, 0].min(), BP[:, 0].max()
if S.get("autolamp"):
    for i in np.where(np.isin(FC, S["autolamp"]))[0]:
        x = cen[i][0]; c = COL[i, :3]; n = FN[i]; h = (cen[i][2] - z0) * SC
        if not .3 < h < 1.35: continue
        if x > x1r - .12 * (x1r - x0r) and n[0] > .25 and lum(c) > .6 and c.max() - c.min() < .2: FC[i] = "head"
        elif x < x0r + .12 * (x1r - x0r) and n[0] < -.25:
            if c[0] > .3 and c[0] > 1.8 * c[1] and c[0] > 1.8 * c[2]: FC[i] = "tail"
            elif lum(c) > .75 and c.max() - c.min() < .15: FC[i] = "reverse"
for cls, xs, ys, zs, frm in S.get("boxes", []):                               # places given in metres (x from the centre of gravity, |y|, height): faces there become cls
    m = (cen[:, 0] - O[0]) * SC; ay = np.abs(cen[:, 1] - O[1]) * SC; h = (cen[:, 2] - O[2]) * SC
    for i in np.where(np.isin(FC, frm) & (m > xs[0]) & (m < xs[1]) & (ay > ys[0]) & (ay < ys[1]) & (h > zs[0]) & (h < zs[1]))[0]: FC[i] = cls
for i in np.where(FC == "lamp")[0]:
    c = COL[i, :3]; orange = c[0] > .4 and .2 < c[1] / max(c[0], 1e-3) < .75 and c[2] < .35 * c[0]; red = c[0] > .18 and c[0] > 1.4 * c[1] and c[0] > 1.4 * c[2] and not orange; pale = c.max() - c.min() < .18
    if S.get("lampfree"): FC[i] = ("ind" if orange else "head") if cen[i][0] > xm else ("tail" if red or S.get("reartail") else "ind" if orange else "reverse")
    elif cen[i][0] > xm: FC[i] = "head" if pale and lum(c) > .3 else "ind" if orange else "rest"            # lamps in a shared picture: only lamp-like colours
    else: FC[i] = "tail" if red else "reverse" if pale and lum(c) > .55 else "ind" if orange else "rest"
tl, rv = np.where(FC == "tail")[0], np.where(FC == "reverse")[0]
if len(rv) and AR[rv].sum() > .45 * (AR[rv].sum() + AR[tl].sum()):
    for i in rv:
        if lum(COL[i, :3]) < .6: FC[i] = "rest"
    rv = np.where(FC == "reverse")[0]
if not len(rv) and len(tl):                                                 # no reverse light in the model: the lowest part of the tail lights
    z = cen[tl][:, 2]; lo = z.min() + .25 * np.ptp(z)
    for i in tl[z <= lo]: FC[i] = "reverse"
for o_ in sorted(set(FO[i] for i in np.where(np.isin(FC, ["head", "tail", "reverse", "ind"]))[0])):
    I = [i for i in range(len(FC)) if FO[i] == o_ and FC[i] in ("head", "tail", "reverse", "ind")]; print("  lamp object", o_, {k: sum(FC[i] == k for i in I) for k in ("head", "tail", "reverse", "ind")}, np.round(COL[I, :3].mean(0), 2), "x", np.round((cen[I, 0].mean() - O[0]) * SC, 2))
print("lamps", {k: int((FC == k).sum()) for k in ("head", "tail", "reverse", "ind", "glass", "lampglass")})
FC[FC == "ind"] = "rest"

# ---------------------------------------------------------------- output materials
LIV = S.get("livery"); FIX = hexc(S["colour"]) if S.get("colour") else None
OM = {}
def new_mat(name, col=(.5, .5, .5), img=None, rough=.5, metal=0., alpha=1., emit=False, coat=False):
    m = bpy.data.materials.new(name); m.use_nodes = True; b = m.node_tree.nodes["Principled BSDF"]; b.inputs["Base Color"].default_value = (*lin(col), 1); b.inputs["Roughness"].default_value = rough; b.inputs["Metallic"].default_value = metal
    if img is not None:
        t = m.node_tree.nodes.new("ShaderNodeTexImage"); t.image = img; m.node_tree.links.new(t.outputs[0], b.inputs["Base Color"])
        if emit: m.node_tree.links.new(t.outputs[0], b.inputs["Emission Color"]); b.inputs["Emission Strength"].default_value = 1
    if alpha < 1: b.inputs["Alpha"].default_value = alpha; m.surface_render_method = "BLENDED"
    if coat: b.inputs["Coat Weight"].default_value = 1; b.inputs["Coat Roughness"].default_value = .06
    return m
SMALL = {}
def small(img, n=1024):
    """An 8-bit copy of a picture, at most n pixels wide (some source pictures cannot be written as they are)."""
    k = (img.name, n)
    if k not in SMALL:
        P = pix(img); s = max(1, int(math.ceil(max(P.shape[:2]) / n))); P = np.ascontiguousarray(P[::s, ::s]); h, w = P.shape[:2]
        q = bpy.data.images.new(f"{img.name}_{w}", w, h, alpha=True); q.pixels.foreach_set(P.ravel()); q.pack(); SMALL[k] = q
    return SMALL[k]
GREY = {}
def grey(img):
    """The paint picture as brightness relative to the main body colour: the colour of the car multiplies it (a fixed colour, the taxi, is put into the picture)."""
    if img.name not in GREY:
        P = pix(img); s = max(1, P.shape[0] // 1024); P = P[::s, ::s]; g = np.clip(lum(P[..., :3]) / max(lum(DOM), .05), 0, 1); h, w = g.shape
        q = bpy.data.images.new(img.name + "_grey", w, h, alpha=False); a = np.ones((h, w, 4), np.float32); a[..., :3] = g[..., None] * (FIX if FIX is not None else 1); q.pixels.foreach_set(a.ravel()); q.pack(); GREY[img.name] = q
    return GREY[img.name]
def omat(cls, mi):
    M = MATS[mi]; img = M["img"]; k = (cls, mi if cls not in ("glass", "lampglass") else 0)
    if k in OM: return OM[k]
    n = sum(1 for q in OM if q[0] == cls)
    if cls == "paint":
        col = FIX if FIX is not None and img is None else np.ones(3)
        m = new_mat("car_body" + (f"_{n}" if n else ""), col, grey(img) if img is not None else None, .32, .25, coat=True)
    elif cls in ("glass", "lampglass"): m = new_mat("car_window" if cls == "glass" else "car_lampglass", (.05, .06, .07) if cls == "glass" else (.8, .82, .85), None, .04, 0, .38 if cls == "glass" else .18)
    elif cls in ("head", "tail", "reverse"):
        d = dict(head=(.85, .86, .88), tail=(.45, .03, .03), reverse=(.85, .85, .85))[cls]
        m = new_mat(f"car_{cls}" + (f"_{n}" if n else ""), M["flat"][:3] if img is None else d, small(img, 512) if img is not None else None, .25, 0, emit=True)
    elif cls in ("tire", "rim"): m = new_mat(f"wheel_{cls}_{n}", M["flat"][:3] if cls == "rim" or img is not None else np.minimum(M["flat"][:3], .09), small(img, 512) if img is not None else None, .85 if cls == "tire" else .3, 0 if cls == "tire" else .6)
    else: m = new_mat(f"car_{cls}_{n}", M["flat"][:3], small(img, 1024 if cls == "rest" else 512) if img is not None else None, min(.9, max(.2, M["rough"])), M["metal"])
    OM[k] = m; return m

# ---------------------------------------------------------------- meshes
def mesh(idx, name, shift=np.zeros(3), mats=None):
    """Faces (indices) -> one mesh in the drive frame (blender axes: x forward, y left, z up), one material slot per (class, source material)."""
    me = bpy.data.meshes.new(name); b = bmesh.new(); L = b.loops.layers.uv.new("UVMap"); slots = {}
    for i in idx:
        k = (FC[i], FM[i])
        if k not in slots: slots[k] = len(slots); me.materials.append(mats(FC[i], FM[i]) if mats else omat(FC[i], FM[i]))
        V = [b.verts.new(tuple(T(p) - shift)) for p in FP[i]]
        try: f = b.faces.new(V)
        except ValueError: continue
        f.material_index = slots[k]; f.smooth = True
        if FU[i] is not None:
            for l, uv in zip(f.loops, FU[i]): l[L].uv = uv
    bmesh.ops.remove_doubles(b, verts=b.verts, dist=.0006 / SC * SC); b.to_mesh(me); b.free(); return me
def tris(me): return sum(len(p.vertices) - 2 for p in me.polygons)
def decimate(me, want, name=None):
    o = bpy.data.objects.new("tmp", me); C.objects.link(o); n = tris(me)
    if n > want: d = o.modifiers.new("d", "DECIMATE"); d.ratio = want / n; d.use_collapse_triangulate = True
    e = bpy.data.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get())); bpy.data.objects.remove(o)
    for p in e.polygons: p.use_smooth = True
    e.set_sharp_from_angle(angle=math.radians(38));
    if name: e.name = name
    return e
groups = {}
for i in np.where(~np.isin(FC, ["tire", "rim", "steer", "drop"]))[0]: groups.setdefault((FC[i], FM[i]), []).append(i)
tot = sum(sum(len(FP[i]) - 2 for i in I) for I in groups.values()); BUD = S.get("budget", 30000); k = min(1, BUD / tot); print("body triangles", tot, "-> ratio", round(k, 3))
parts = []
for (c, mi), I in groups.items():
    me = mesh(I, f"{c}_{mi}"); n = tris(me); want = max(min(n, 60), int(n * k * (.6 if c == "interior" else 1)))
    parts.append(decimate(me, want) if n > want else (me.polygons.foreach_set("use_smooth", [True] * len(me.polygons)) or me.set_sharp_from_angle(angle=math.radians(38)) or me))

def roof_at():
    P = np.concatenate([np.array([v.co for v in me.vertices]) for me in parts if any(m.name.startswith(("car_body", "car_window")) for m in me.materials)]); s = np.abs(P[:, 1]) < .35; top = P[s][P[s][:, 2] > P[s][:, 2].max() - .03]
    x = S.get("roofx", float(np.median(top[:, 0]))); near = P[s & (np.abs(P[:, 0] - x) < .25)]; return x, float(near[:, 2].max() if len(near) else top[:, 2].max())
def box(sx, sy, sz, c, m):
    me = bpy.data.meshes.new("box"); b = bmesh.new(); bmesh.ops.create_cube(b, size=1); bmesh.ops.scale(b, vec=(sx, sy, sz), verts=b.verts); bmesh.ops.translate(b, vec=c, verts=b.verts); b.to_mesh(me); b.free(); me.materials.append(m); return me
def text(s, size, at, facing):
    cu = bpy.data.curves.new("t", "FONT"); cu.body = s; cu.size = size; cu.align_x = "CENTER"; cu.align_y = "CENTER"; cu.extrude = .0015; cu.resolution_u = 2; o = bpy.data.objects.new("t", cu); C.objects.link(o)
    me = bpy.data.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get())); bpy.data.objects.remove(o)
    Rm = Matrix(((0, 0, 1), (1, 0, 0), (0, 1, 0))) if facing > 0 else Matrix(((0, 0, -1), (-1, 0, 0), (0, 1, 0))); me.transform(Rm.to_4x4()); me.transform(Matrix.Translation(Vector(at))); return me
if LIV == "taxi":
    x, z = roof_at(); dark = new_mat("car_black_sign", (.03, .03, .03), None, .6); lit = new_mat("car_head_sign", (1, .93, .62), None, .4); ink = new_mat("car_signtext", (.02, .02, .02), None, .5)
    parts += [box(.2, .5, .025, (x, 0, z + .0125), dark), box(.15, .62, .16, (x, 0, z + .025 + .08), lit)]
    for f in (1, -1): t = text("TAXI", .105, (x + f * .0765, 0, z + .105), f); t.materials.append(ink); parts.append(t)
    print("taxi sign at", round(x, 2), round(z, 2))
if LIV == "police":
    x, z = roof_at(); dark = new_mat("car_black_bar", (.05, .05, .055), None, .5); r = new_mat("car_beacon_r", (.75, .06, .05), None, .25); bl = new_mat("car_beacon_b", (.08, .16, .8), None, .25)
    parts += [box(.26, 1.08, .045, (x, 0, z + .0225), dark), box(.22, .46, .085, (x, .26, z + .045 + .0425), r), box(.22, .46, .085, (x, -.26, z + .045 + .0425), bl)]
    z0b, z1b = S.get("band", [.6, .76]); blue = None
    for me in parts:
        ps = [i for i, m in enumerate(me.materials) if m.name.startswith("car_body")]
        if not ps: continue
        b = bmesh.new(); b.from_mesh(me)
        for zc in (z0b, z1b): bmesh.ops.bisect_plane(b, geom=b.verts[:] + b.edges[:] + b.faces[:], plane_co=(0, 0, zc), plane_no=(0, 0, 1))
        if blue is None: blue = new_mat("car_livery", (.06, .16, .5), me.materials[ps[0]].node_tree.nodes.get("Image Texture").image if me.materials[ps[0]].node_tree.nodes.get("Image Texture") else None, .32, .25, coat=True)
        me.materials.append(blue); bi = len(me.materials) - 1
        for f in b.faces:
            c = f.calc_center_median()
            if f.material_index in ps and z0b < c.z < z1b and abs(f.normal.y) > .45: f.material_index = bi
        b.to_mesh(me); b.free()
    print("police bar at", round(x, 2), round(z, 2))
if S.get("plates"):
    pm = new_mat("car_plate", (.92, .92, .9), None, .45); pb = new_mat("car_plate_eu", (.1, .2, .6), None, .45); P = np.concatenate([np.array([v.co for v in me.vertices]) for me in parts])
    for side, zp in S["plates"].items():
        sg = 1 if side == "front" else -1; s = (np.abs(P[:, 1]) < .3) & (np.abs(P[:, 2] - zp) < .07); xe = (P[s][:, 0] * sg).max() * sg + sg * .006
        parts += [box(.004, .52, .11, (xe, 0, zp), pm), box(.005, .045, .11, (xe + sg * .0008, sg * .2375, zp), pb)]

# ---------------------------------------------------------------- body object, steering wheel, wheels
def obj(me, name):
    o = bpy.data.objects.new(name, me); C.objects.link(o); return o
for o in list(bpy.data.objects):
    if o.type in ("MESH", "EMPTY", "CAMERA", "LIGHT", "CURVE"): bpy.data.objects.remove(o)
pos = [obj(me, "p") for me in parts]; bpy.ops.object.select_all(action="DESELECT")
for o in pos: o.select_set(True)
bpy.context.view_layer.objects.active = pos[0]; bpy.ops.object.join(); BODY = pos[0]; BODY.name = BODY.data.name = "body"
st = np.where(FC == "steer")[0]; STEER = None
if len(st):
    P = T(np.concatenate([FP[i] for i in st])); c = (P.min(0) + P.max(0)) / 2; ax = np.linalg.svd(P - P.mean(0), full_matrices=False)[2][2]; ax = ax if ax[0] < 0 else -ax
    e1 = np.cross(ax, [0, 0, 1.]); e1 /= np.linalg.norm(e1); e2 = np.cross(ax, e1); Mr = Matrix((e1, e2, ax)).transposed()
    me = mesh(st, "steer", shift=c); me = decimate(me, 900); me.transform(Mr.inverted().to_4x4()); STEER = obj(me, "steering_wheel"); STEER.location = c; STEER.rotation_euler = Mr.to_euler(); print("steering wheel at", np.round(c, 2), "axis", np.round(ax, 2))
wc = {q: T(WC[q]) for q in WC}; R = float(np.mean([WR[q] for q in WR]) * SC)
wm = decimate(mesh(Q["fl"], "wheel", shift=wc["fl"]), S.get("wheel_budget", 1400), "wheel"); W0 = obj(wm, "wheel_fl"); W0.location = wc["fl"]; WO = [W0]
for s in ("fr", "rl", "rr"): q = obj(wm, "wheel_" + s); q.location = wc[s]; q.rotation_euler = (0, 0, math.pi if s[1] == "r" else 0); WO.append(q)
bpy.context.view_layer.update()

# ---------------------------------------------------------------- measures
BV = np.array([v.co for v in BODY.data.vertices]); lo, hi = BV.min(0), BV.max(0); a, b = float(wc["fl"][0]), float(-wc["rl"][0]); track = float(np.mean([abs(wc[q][1]) for q in wc]))
hood = BV[(BV[:, 0] > a - .1) & (BV[:, 0] < a + .6) & (np.abs(BV[:, 1]) < .3)]; hz = float(hood[:, 2].max()) if len(hood) else hi[2] * .7
roofs = BV[(np.abs(BV[:, 1]) < .3) & (np.abs(BV[:, 0] - (-.1 * b)) < .5)]; roof = float(roofs[:, 2].max()) if len(roofs) else float(hi[2])
if STEER: c = np.array(STEER.location); eye = [float(c[0] - .55), float(c[2] + .38), float(-c[1])]
else: eye = [round(-.15 * (a + b) / 2.7, 3), round(min(roof - .18, max(hz + .35, roof * .82)), 3), -round(track * .45, 3)]
me_ = BODY.data; sel = [i for i, m in enumerate(me_.materials) if m.name.startswith(("car_body", "car_window", "car_livery", "car_head", "car_tail"))]; vi = {v for p in me_.polygons if p.material_index in sel for v in p.vertices}
BW = BV[sorted(vi)] if len(vi) > 100 else BV                                          # the body without the mirrors: width and collision box
heads = [v for me in [BODY.data] for p in me.polygons if me.materials[p.material_index].name.startswith("car_head") for v in [p.center]]
D = dict(a=round(a, 4), b=round(b, 4), track=round(track, 4), R=round(R, 3), hl=round((hi[0] - lo[0]) / 2 - .02, 3), hw=round(float(np.percentile(np.abs(BW[:, 1]), 99.7)) - .02, 3), ox=round(float(hi[0] + lo[0]) / 2, 3), len=round(float(hi[0] - lo[0]), 3), width=round(float(2 * np.percentile(np.abs(BW[:, 1]), 99.7)), 3), mirrors=round(float(hi[1] - lo[1]), 3), height=round(float(hi[2]), 3),
         eye=[round(v, 3) for v in eye], bonnet=[round(a + .1, 3), round(hz + .3, 3), 0], roof=round(roof, 3), beam=round(float(max(h.x for h in heads)) if heads else a + .6, 3), steer=bool(STEER), cabin=S.get("cabin", bool((FC == "interior").any() or STEER)), scale=round(float(SC), 5))
print("dims", json.dumps(D, default=float))

# ---------------------------------------------------------------- glb
bpy.context.view_layer.update(); tb = tris(BODY.data); tw = tris(wm); ts = tris(STEER.data) if STEER else 0
bpy.ops.object.select_all(action="DESELECT")
for o in [BODY, STEER, *WO]:
    if o: o.select_set(True)
bpy.ops.export_scene.gltf(filepath=f"{OUT}/{KEY}.glb", export_format="GLB", use_selection=True, export_image_format="WEBP", export_image_quality=78, export_apply=True, export_yup=True)
D["tris"] = dict(body=tb, steer=ts, wheel=tw, all=tb + ts + 4 * tw); D["glb"] = os.path.getsize(f"{OUT}/{KEY}.glb"); print("TRIS", D["tris"], "bytes", D["glb"], "materials", [m.name for m in BODY.data.materials])

# ---------------------------------------------------------------- KEY.bin for the cars of others
KIND = dict(rest=0, paint=1, glass=2, head=3, tail=4, reverse=5, metal=6, red=7, blue=8)
def kind(m):
    n = m.name
    if n.startswith("car_body"): return 1 if FIX is None else 0
    for p, k in (("car_window", 2), ("car_lampglass", 2), ("car_head", 3), ("car_tail", 4), ("car_reverse", 5), ("car_beacon_r", 7), ("car_beacon_b", 8), ("wheel_rim", 6)):
        if n.startswith(p): return k
    return 0
def mcol(m, uv):
    b = m.node_tree.nodes["Principled BSDF"]; t = m.node_tree.nodes.get("Image Texture"); base = srgb(b.inputs["Base Color"].default_value[:3])
    if t is None or uv is None: return base
    P = pix(t.image); h, w = P.shape[:2]; x = int(uv[0] % 1 * w); y = int(uv[1] % 1 * h); c = P[min(y, h - 1), min(x, w - 1), :3]
    return c * (base if m.name.startswith(("car_body", "car_livery")) and FIX is not None or m.name.startswith("car_livery") else 1)
def flat(me, drop=("car_in", "car_steer")):
    """Triangles of a mesh with colour and kind; interior left out."""
    me.calc_loop_triangles(); uv = me.uv_layers.active.data if me.uv_layers else None; cn = np.empty(len(me.loops) * 3, np.float32); me.corner_normals.foreach_get("vector", cn); cn = cn.reshape(-1, 3); out = []
    V = np.array([v.co for v in me.vertices]); tr = lambda p: np.c_[p[:, 0], p[:, 2], -p[:, 1]]
    for t in me.loop_triangles:
        m = me.materials[t.material_index]
        if m.name.startswith(drop): continue
        L = list(t.loops); c = np.array([mcol(m, uv[l].uv if uv else None) for l in L]) * np.ones((3, 3))      # colour per corner: corners that share a place and a picture point become one vertex
        out.append((tr(V[list(t.vertices)]), tr(cn[L]), (np.clip(np.round(c * 63), 0, 63) * 4).astype(int), kind(m)))
    return out
def cyl(r, w, seg, at=None):
    T_ = []; dark = np.array([30, 30, 32]); hub = np.array([150, 152, 158]); ang = [2 * math.pi * i / seg for i in range(seg)]; ring = lambda z, rr: [np.array([rr * math.cos(a), rr * math.sin(a), z]) for a in ang]; o, i_ = ring(-w / 2, r), ring(w / 2, r)
    for k in range(seg):
        j = (k + 1) % seg; m = (ang[k] + ang[j]) / 2; nn = np.array([math.cos(m), math.sin(m), 0]); T_ += [(np.array([o[k], i_[k], o[j]]), np.array([nn] * 3), dark, 0), (np.array([o[j], i_[k], i_[j]]), np.array([nn] * 3), dark, 0), (np.array([np.array([0, 0, -w / 2]), o[j], o[k]]), np.array([[0, 0, -1.]] * 3), hub if at is None else dark, 6 if at is None else 0)]
    if at is None: return T_
    out = []
    for q, n, c, k in T_:
        q = q.copy(); n = n.copy()
        if at[2] > 0: q[:, 2] *= -1; n[:, 2] *= -1; q = q[::-1]; n = n[::-1]
        out.append((q + at, n, c, k))
    return out
def weld(tris_):
    P = np.array([v for t in tris_ for v in t[0]]); N = np.array([v for t in tris_ for v in t[1]]); Cc = np.array([[*(t[2][j] if np.ndim(t[2]) == 2 else t[2]), t[3]] for t in tris_ for j in range(3)])
    key = {}; out = []; J = []
    for i in range(len(P)):
        k = (tuple(np.round(P[i] * 4096).astype(int)), tuple(np.round(N[i] * 40).astype(int)), tuple(Cc[i]))
        j = key.get(k)
        if j is None: j = key[k] = len(out); out.append(i)
        J.append(j)
    o = np.array(out); return P[o], N[o], Cc[o], np.array(J)
def write(path, parts_, dims):
    scale = 1 / 4096; head = dict(scale=scale, kinds=KIND, parts={}, dims=dims); out = []; pad = lambda b: b + b"\0" * ((4 - len(b) % 4) % 4)
    for k, tt in parts_.items():
        P, N, Cc, I = weld(tt); V = len(P); assert V < 65535 and np.abs(P).max() / scale < 32767, k
        Pi = np.zeros((V, 4), np.int16); Pi[:, :3] = np.round(P / scale); n = N / (np.linalg.norm(N, axis=1, keepdims=True) + 1e-9); Ni = np.zeros((V, 4), np.int8); Ni[:, :3] = np.round(n * 127)
        head["parts"][k] = [V, len(I)]; out += [pad(Pi.tobytes()), pad(Ni.tobytes()), pad(Cc.astype(np.uint8).tobytes()), pad(I.astype(np.uint16).tobytes())]; print(f"  {k}: {len(I) // 3} triangles, {V} vertices")
    j = json.dumps(head, separators=(",", ":"), default=float).encode(); j += b" " * ((4 - len(j) % 4) % 4); b = struct.pack("<I", len(j)) + j + b"".join(out); open(path, "wb").write(b); return len(b)
def lod(me, want):
    e = me.copy(); keep = [i for i, m in enumerate(e.materials) if not m.name.startswith(("car_in", "car_steer"))]
    b = bmesh.new(); b.from_mesh(e); bmesh.ops.delete(b, geom=[f for f in b.faces if f.material_index not in keep], context="FACES"); b.to_mesh(e); b.free(); return decimate(e, want)
L0, L1, L2 = S.get("lods", [4500, 1600, 560])
B0, B1, B2 = (flat(lod(BODY.data, n)) for n in (L0, L1, L2)); WT = flat(decimate(wm.copy(), 260)); Rr = D["R"]
wpos = [np.array([D["a"], Rr, -D["track"]]), np.array([D["a"], Rr, D["track"]]), np.array([-D["b"], Rr, -D["track"]]), np.array([-D["b"], Rr, D["track"]])]
P2 = B2 + [t for p in wpos for t in cyl(Rr, .2, 6, p)]
ww = float(np.ptp(np.array([v.co for v in wm.vertices])[:, 1])); WT = [(np.c_[q[:, 0], q[:, 1], q[:, 2]], n, c, k) for q, n, c, k in WT]
D["bin"] = write(f"{OUT}/{KEY}.bin", dict(body0=B0, wheel0=WT, body1=B1, wheel1=cyl(Rr, min(.25, ww), 10), body2=P2), {k: D[k] for k in ("a", "b", "track", "R", "len", "width", "height")})
D["lod"] = [len(B0), len(B1), len(P2), len(WT)]; print("bin", D["bin"], "lods", D["lod"]); json.dump(D, open(f"{OUT}/{KEY}.json", "w"), default=float)

# ---------------------------------------------------------------- pictures
if "preview" in A:
    s = bpy.context.scene; s.render.engine = "BLENDER_WORKBENCH"; s.display.shading.light = "STUDIO"; s.display.shading.color_type = "TEXTURE"; s.display.shading.show_shadows = True; s.render.resolution_x = 720; s.render.resolution_y = 450; s.render.film_transparent = False
    g = bpy.data.meshes.new("g"); g.from_pydata([(-9, -9, 0), (9, -9, 0), (9, 9, 0), (-9, 9, 0)], [], [(0, 1, 2, 3)]); C.objects.link(bpy.data.objects.new("g", g))
    cam = bpy.data.objects.new("c", bpy.data.cameras.new("c")); C.objects.link(cam); s.camera = cam
    e = D["eye"]
    for i, (p, t, lens) in enumerate((((6.5, 4.2, 2.0), (0, 0, .7), 45), ((-6.5, 3.8, 2.1), (0, 0, .7), 45), ((0, 8.5, .9), (0, 0, .75), 40), ((e[0], -e[2], e[1]), (e[0] + 3, -e[2] * .6, e[1] - .25), 16))):
        cam.location = p; cam.data.lens = lens; cam.rotation_euler = (Vector(t) - Vector(p)).to_track_quat("-Z", "Y").to_euler(); s.render.filepath = f"{OUT}/{KEY}_pre{i}.png"; bpy.ops.render.render(write_still=True)
