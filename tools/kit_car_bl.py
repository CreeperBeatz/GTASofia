"""Cars for the kit, step 1 (Blender): free car models -> clean shells in 3 levels + pictures from the side, top, front, rear and of a wheel.
  blender -b --factory-startup -t 6 -P kit_car_bl.py -- MODELDIR OUT name [name ...]      writes OUT/NAME.npz; step 2 = kit_cars.py
Frame of the result: x forward, y left, z up, metres, wheels on z = 0."""
import bpy, sys, os, re, math, json, numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from kit_carlist import CARS
MD, OUT, *NAMES = sys.argv[sys.argv.index("--") + 1:]; os.makedirs(OUT, exist_ok=True); PPM = 320        # pixels per metre before shrinking

def gather(c):
    """Triangles of the model, normalised: dict of arrays tri (n,3,3), nor, uv, mat (index), list of (mat name, image, factor)."""
    bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=f"{MD}/{c['id']}/model.glb"); bpy.context.view_layer.update(); T, N, U, M, K = [], [], [], [], []; mats = []
    ang = math.radians(c.get("turn", 0)); R = np.array([[math.cos(ang), -math.sin(ang), 0], [math.sin(ang), math.cos(ang), 0], [0, 0, 1]])
    for o in bpy.data.objects:
        if o.type != "MESH": continue
        nm = o.name + " " + o.data.name
        if "keep" in c and not re.search(c["keep"], nm): continue
        me = o.data; me.calc_loop_triangles(); n = len(me.loop_triangles)
        if not n: continue
        A = np.array(o.matrix_world); P = np.empty(len(me.vertices) * 3); me.vertices.foreach_get("co", P); P = (P.reshape(-1, 3) @ A[:3, :3].T + A[:3, 3]) @ R.T; v = np.empty(n * 3, int); me.loop_triangles.foreach_get("vertices", v); l = np.empty(n * 3, int); me.loop_triangles.foreach_get("loops", l); mi = np.empty(n, int); me.loop_triangles.foreach_get("material_index", mi)
        cn = np.empty(len(me.loops) * 3); me.corner_normals.foreach_get("vector", cn); cn = cn.reshape(-1, 3) @ np.linalg.inv(A[:3, :3]) @ R.T; cn /= np.maximum(np.linalg.norm(cn, axis=1), 1e-9)[:, None]
        uv = np.zeros((len(me.loops), 2)); 
        if me.uv_layers: q = np.empty(len(me.loops) * 2); me.uv_layers[0].data.foreach_get("uv", q); uv = q.reshape(-1, 2)
        for k in np.unique(mi):
            m = o.material_slots[k].material if k < len(o.material_slots) else None; mn = m.name if m else ""; tag = nm + "|" + mn
            if c.get("drop") and re.search(c["drop"], tag): continue
            s = mi == k; T.append(P[v].reshape(-1, 3, 3)[s]); N.append(cn[l].reshape(-1, 3, 3)[s]); U.append(uv[l].reshape(-1, 3, 2)[s]); mats.append((tag, m)); M.append(np.full(s.sum(), len(mats) - 1))
    return np.concatenate(T), np.concatenate(N), np.concatenate(U), np.concatenate(M), mats

def islands(T, M):
    """Number of the connected piece of every triangle (by position within 1 mm of the normalised model)."""
    q = np.round(T.reshape(-1, 3) * 500).astype(int); _, i = np.unique(q, axis=0, return_inverse=True); i = i.reshape(-1, 3); L = np.arange(i.max() + 1)
    while True:                                                            # smallest neighbour number, with shortcuts
        a = L[i].min(1); K = L.copy(); [np.minimum.at(K, i[:, j], a) for j in range(3)]; K = K[K]
        if (K == L).all(): return np.unique(L[i[:, 0]], return_inverse=True)[1]
        L = K

def base(m):
    """(image or None, factor) of a material's colour"""
    if m is None or not m.node_tree: return None, (.6, .6, .6)
    b = next((n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED"), None)
    if b is None: return None, (.6, .6, .6)
    s = b.inputs["Base Color"]; img = None; f = tuple(s.default_value)[:3]; todo = [l.from_node for l in s.links]; seen = 0
    if todo: f = (1, 1, 1)
    while todo and seen < 20:
        n = todo.pop(0); seen += 1
        if n.type == "TEX_IMAGE" and n.image: img = n.image; break
        for i in n.inputs:
            if i.type == "RGBA" and not i.is_linked and n.type in ("MIX", "MIX_RGB"): f = tuple(i.default_value)[:3]
            todo += [l.from_node for l in i.links]
    return img, f

def scene():
    s = bpy.context.scene or bpy.data.scenes.new("s"); s.render.engine = "CYCLES"; s.cycles.samples = 16; s.cycles.use_denoising = False; s.render.film_transparent = True; s.view_settings.view_transform = "Raw"; s.render.image_settings.file_format = "OPEN_EXR"; s.render.image_settings.color_mode = "RGBA"; s.render.image_settings.color_depth = "32"; s.cycles.max_bounces = 1; s.cycles.filter_width = .01; s.cycles.pixel_filter_type = "BOX" if hasattr(s.cycles, "pixel_filter_type") else None
    cam = bpy.data.cameras.new("c"); cam.type = "ORTHO"; cam.sensor_fit = "HORIZONTAL"; co = bpy.data.objects.new("c", cam); s.collection.objects.link(co); s.camera = co; return s, cam, co

def emat(tag, m, cls, sw):
    """Emits the plain colour (switch 0) or (occlusion, class, 0) (switch 1)."""
    e = bpy.data.materials.new("e"); e.use_nodes = True; t = e.node_tree; t.nodes.clear(); L = t.links; o = t.nodes.new("ShaderNodeOutputMaterial"); em = t.nodes.new("ShaderNodeEmission"); mx = t.nodes.new("ShaderNodeMix"); mx.data_type = "RGBA"; img, f = base(m)
    if cls == 2: img, f = None, (.018, .024, .03)
    if img: ti = t.nodes.new("ShaderNodeTexImage"); ti.image = img; mu = t.nodes.new("ShaderNodeVectorMath"); mu.operation = "MULTIPLY"; L.new(ti.outputs[0], mu.inputs[0]); mu.inputs[1].default_value = f; c0 = mu.outputs[0]
    else: r = t.nodes.new("ShaderNodeRGB"); r.outputs[0].default_value = (*f, 1); c0 = r.outputs[0]
    ao = t.nodes.new("ShaderNodeAmbientOcclusion"); ao.inputs["Distance"].default_value = .35; ao.samples = 4; cb = t.nodes.new("ShaderNodeCombineColor"); L.new(ao.outputs["AO"], cb.inputs[0]); cb.inputs[1].default_value = cls / 4; at = t.nodes.new("ShaderNodeAttribute"); at.attribute_type = "VIEW_LAYER"; at.attribute_name = "sw"
    L.new(at.outputs["Fac"], mx.inputs[0]); L.new(c0, mx.inputs[6]); L.new(cb.outputs[0], mx.inputs[7]); L.new(mx.outputs[2], em.inputs[0]); L.new(em.outputs[0], o.inputs[0]); return e

def shoot(s, cam, co, at, rot, w, h, near):
    """Two pictures (colour, occlusion/class) of w x h metres centred at point at; rot = camera rotation; near = distance of the clipping plane from at."""
    co.location = at; co.rotation_euler = rot; cam.ortho_scale = w; cam.clip_start = near; cam.clip_end = 60; s.render.resolution_x = round(w * PPM); s.render.resolution_y = round(h * PPM); R = []
    for k in (0., 1.):
        bpy.context.view_layer["sw"] = k; f = f"{OUT}/_tmp{os.getpid()}.exr"; s.render.filepath = f; bpy.ops.render.render(write_still=True); i = bpy.data.images.load(f); i.colorspace_settings.name = "Non-Color"; a = np.empty(len(i.pixels), np.float32); i.pixels.foreach_get(a); R.append(a.reshape(i.size[1], i.size[0], 4)[::-1]); bpy.data.images.remove(i)
    return np.dstack([R[0][..., :3], R[1][..., :2], R[0][..., 3]]).astype(np.float16)               # r g b occlusion class alpha

def mesh(T, name="m"):
    me = bpy.data.meshes.new(name); me.from_pydata(T.reshape(-1, 3).tolist(), [], np.arange(len(T) * 3).reshape(-1, 3).tolist()); return me
def tris(me): me.calc_loop_triangles(); v = np.empty(len(me.loop_triangles) * 3, int); me.loop_triangles.foreach_get("vertices", v); P = np.empty(len(me.vertices) * 3); me.vertices.foreach_get("co", P); return P.reshape(-1, 3)[v].reshape(-1, 3, 3)
def decimate(me, n, weld=None, sym=False):
    import bmesh
    b = bmesh.new(); b.from_mesh(me)
    if weld: bmesh.ops.remove_doubles(b, verts=b.verts, dist=weld); bmesh.ops.dissolve_degenerate(b, edges=b.edges, dist=.0005)
    b.to_mesh(me); b.free(); o = bpy.data.objects.new("d", me); bpy.context.scene.collection.objects.link(o); k = len(me.polygons)
    if k > n: d = o.modifiers.new("d", "DECIMATE"); d.ratio = n / k; d.use_collapse_triangulate = True; d.use_symmetry = sym; d.symmetry_axis = "Y"
    r = bpy.data.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get())); bpy.data.objects.remove(o); return tris(r)

def hull(bv, L, W, H, wh, zb, vox=.03, box=0.):
    """Closed shell from the depths seen along the three axes (wheel openings filled)."""
    import openvdb
    x = np.arange(-L / 2 - .12, L / 2 + .12, vox); y = np.arange(-W / 2 - .12, W / 2 + .121, vox); z = np.arange(zb - .12, H + .12, vox); BIG = -.2
    def field(a, b, o, d, f): return np.array([[(lambda h: f(h[0]) if h[0] else BIG)(bv.ray_cast(Vector(o(p, q)), Vector(d))) for q in b] for p in a])
    Yl = field(x, z, lambda p, q: (p, W / 2 + .004, q), (0, -1, 0), lambda h: h.y); Yr = field(x, z, lambda p, q: (p, -W / 2 - .004, q), (0, 1, 0), lambda h: -h.y); Y = np.maximum(Yl, Yr)
    for (xc, r) in ((wh["xf"], wh["r"]), (wh["xr"], wh["r"])) if "none" not in wh else (): s = np.hypot(x[:, None] - xc, z[None] - wh["r"]) < r * 1.32; Y[s] = np.maximum(Y[s], W / 2 - .06)
    Z = field(x, y, lambda p, q: (p, q, H + 1), (0, 0, -1), lambda h: h.z); F = field(y, z, lambda p, q: (L / 2 + 1, p, q), (-1, 0, 0), lambda h: h.x); B = field(y, z, lambda p, q: (-L / 2 - 1, p, q), (1, 0, 0), lambda h: -h.x)
    sh = lambda q, a, b: np.pad(q, 1, mode="edge")[1 + a:1 + a + q.shape[0], 1 + b:1 + b + q.shape[1]]; N9 = [(a, b) for a in (-1, 0, 1) for b in (-1, 0, 1)]
    mf = lambda q, k: np.median([sh(q, a, b) for a, b in N9], axis=0); gf = lambda q, k: sum(sh(q, a, b) * (.5 if a == b == 0 else .075 if a * b == 0 else .05) for a, b in N9)
    Y, Z, F, B = (gf(mf(q, 3), .6) for q in (Y, Z, F, B)); S = np.minimum.reduce([Y[:, None, :] - np.abs(y)[None, :, None], Z[:, :, None] - z[None, None], F[None] - x[:, None, None], B[None] + x[:, None, None], np.broadcast_to((z - zb)[None, None], (len(x), len(y), len(z)))])
    g = openvdb.FloatGrid(1.); g.copyFromArray(np.clip(-S, -.5, .5).astype(np.float32)); P, Q = g.convertToQuads(0.); P = P * vox + [x[0], y[0], z[0]]; T = np.concatenate([P[Q[:, [0, 1, 2]]], P[Q[:, [0, 2, 3]]]]); n = np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]); c = T.mean(1) - [0, 0, H * .4]
    return T if (n * c).sum() > 0 else T[:, ::-1]

def car(name):
    c = CARS[name]; T, N, U, M, mats = gather(c); s, cam, co = scene(); [bpy.data.objects.remove(o) for o in list(bpy.data.objects) if o is not co]; tag = [t for t, _ in mats]; has = lambda k, d=None: np.array([bool(re.search(c.get(k, d), t)) if c.get(k, d) else False for t in tag])
    pw = has("wheels", r"(?i)wheel(?!.?cover)|tire|tyre|rim\b|rezina|disk|brake|caliper|kolo")[M]; lo, hi = T[~pw].min((0, 1)), T[~pw].max((0, 1))
    if "ylim" in c: pass
    k = c["L"] / (hi[0] - lo[0]); zb0 = T.min((0, 1))[2]; T = (T - [(lo[0] + hi[0]) / 2, (lo[1] + hi[1]) / 2, zb0]) * k; I = islands(T, M); H = float(T[~pw][..., 2].max())
    # wheels: pieces standing on the ground, as high as long
    ni = I.max() + 1; a = np.full((ni, 3), 1e9); b = np.full((ni, 3), -1e9); np.minimum.at(a, np.repeat(I, 3), T.reshape(-1, 3)); np.maximum.at(b, np.repeat(I, 3), T.reshape(-1, 3)); e = b - a; w = np.flatnonzero((a[:, 2] < .05) & (e[:, 0] > .42) & (e[:, 0] < 1.15) & (np.abs(e[:, 0] - e[:, 2]) < .09) & (e[:, 1] < .5)); print(name, "pieces", ni, "wheel pieces", len(w), "size", np.round((hi - lo) * k, 2))
    cw = (a[w] + b[w]) / 2; pre = cw[:, 0] > 0; NW = c.get("nowheels"); left = cw[:, 1] > 0; r = float(np.median(e[w][:, 2]) / 2) if not NW else .35; W0 = {"xf": 3.5, "xr": -3.5, "r": .35, "yo": 1., "yi": .8, "none": 1} if NW else {"xf": float(np.median(cw[pre][:, 0])), "xr": float(np.median(cw[~pre][:, 0])), "r": r, "yo": float(np.median(np.abs(np.where(left, b[w][:, 1], -a[w][:, 1])))), "yi": float(np.median(np.abs(np.where(left, a[w][:, 1], -b[w][:, 1]))))}
    ctr = T.mean(1); sz = e[I]; tiny = (np.linalg.norm(sz, axis=1) < .07) | ((np.sort(sz, axis=1)[:, 1] < .035) & (np.linalg.norm(sz, axis=1) < .9)); wheel = pw.copy()
    if NW: wheel[:] = False
    for xc in (W0["xf"], W0["xr"]) if not NW else (): wheel |= (np.hypot(T[..., 0] - xc, T[..., 2] - r).max(1) < r * 1.04) & (np.abs(ctr[:, 1]) > W0["yi"] - .1)
    body = ~wheel; bv = BVHTree.FromPolygons(T[body & ~tiny].reshape(-1, 3).tolist(), np.arange((body & ~tiny).sum() * 3).reshape(-1, 3).tolist()); H = c.get('H') or float(np.percentile([q[0].z for q in (bv.ray_cast(Vector((x, y, 9)), Vector((0, 0, -1))) for x in np.arange(-c['L'] / 2, c['L'] / 2, .05) for y in np.arange(-.4, .41, .1)) if q[0]], 97)) + .012; V = T[body].reshape(-1, 3); z = V[:, 2] / H; sl = (z > .3) & (z < .52); W = c.get("W") or float(np.percentile(np.abs(V[sl][:, 1]), 99.7) * 2 + .01); L = c["L"]; print("   L %.2f W %.2f H %.2f wheels" % (L, W, H), {i: round(j, 2) for i, j in W0.items()})
    cls = np.where(has("clear"), 5, np.where(has("glass", r"(?i)glass|windo|windsh|steklo"), 2, np.where(has("paint"), np.array([3 if base(m)[0] else 1 for _, m in mats]), 0)))[M]
    if c.get('clearx'): cls = np.where((cls == 2) & (ctr[:, 0] > c['clearx']), 5, cls)
    # pictures
    sw = None; em = {}
    def obj(sel, nm):
        me = mesh(T[sel], nm); uv = me.uv_layers.new(); uv.data.foreach_set("uv", U[sel].reshape(-1)); key = [(int(m), int(c_)) for m, c_ in zip(M[sel], cls[sel])]; slots = {}
        for q in dict.fromkeys(key):
            if q not in em: em[q] = emat(*mats[q[0]], q[1], sw)
            slots[q] = len(slots); me.materials.append(em[q])
        me.polygons.foreach_set("material_index", [slots[q] for q in key]); o = bpy.data.objects.new(nm, me); s.collection.objects.link(o); return o
    ob = obj(body & (cls != 5), "body"); ow = obj(wheel & (cls != 5), "wheels") if not NW else ob; ow.hide_render = ow is not ob; D = 20.; ry = math.pi / 2; pic = {}
    pic["side"] = shoot(s, cam, co, (0, D, H / 2), (ry, 0, math.pi), L, H, D - W / 2 - .006)
    if c.get("two"): pic["side2"] = shoot(s, cam, co, (0, -D, H / 2), (ry, 0, 0), L, H, D - W / 2 - .006)
    pic["top"] = shoot(s, cam, co, (0, W / 4, D), (0, 0, 0), L, W / 2, .1); pic["front"] = shoot(s, cam, co, (D, 0, H / 2), (ry, 0, ry), W, H, .1); pic["rear"] = shoot(s, cam, co, (-D, 0, H / 2), (ry, 0, -ry), W, H, .1)
    ob.hide_render = True; ow.hide_render = False; pic["wheel"] = shoot(s, cam, co, (W0["xf"], D, r), (ry, 0, math.pi), 2 * r, 2 * r, .1)
    # visible part of the shell
    sel = np.flatnonzero(body & ~tiny & (T[..., 2].max(1) > .14)); rs = np.random.default_rng(1); d = rs.normal(0, 1, (36, 3)); d[:, 2] = np.where(d[:, 2] < -.25, -d[:, 2], d[:, 2]); d /= np.linalg.norm(d, axis=1)[:, None]; gn = np.cross(T[sel][:, 1] - T[sel][:, 0], T[sel][:, 2] - T[sel][:, 0]); ar = np.linalg.norm(gn, axis=1); gn /= np.maximum(ar, 1e-12)[:, None]; flip = np.zeros(len(sel), bool); vis = np.zeros(len(sel), bool); DV = [Vector(q) for q in d]
    for i, t in enumerate(sel):
        if ar[i] < 1e-9: continue
        p = ctr[t]; dots = d @ gn[i]; fr = bk = 0
        for j in range(36):
            o = p + gn[i] * (.0015 if dots[j] > 0 else -.0015)
            if bv.ray_cast(Vector(o), DV[j])[0] is None:
                if dots[j] > 0: fr += 1
                else: bk += 1
                if fr >= 5: break
        vis[i] = fr + bk >= 2; flip[i] = bk > fr
    S = T[sel].copy(); S[flip] = S[flip][:, ::-1]; S = S[vis]; NS = N[sel][vis]; SC = S; print("   visible", len(S), "of", body.sum(), "flipped", int(flip.sum()))
    l0 = decimate(mesh(S), c.get("tris", 4700), .0015); h = hull(bv, L, W, H, W0, .2 if H < 2.6 else .32); l0 = np.concatenate([decimate(mesh(hull(bv, L, W, H, W0, .2, .02)), 4400, .001), decimate(mesh(S[(np.abs(S.mean(1)[:, 1]) > W / 2 - .01) & (S.mean(1)[:, 2] > H * .45)]), 260, .0015)]) if c.get('hull0') else l0; l1 = decimate(mesh(h), c.get("tris1", 470), .001); l2 = decimate(mesh(h), 26, .001, True); l2 = l2 if len(l2) < 34 else decimate(mesh(h), 26, .001); print("   tris", len(l0), len(h), len(l1), len(l2))
    bo = BVHTree.FromPolygons(S.reshape(-1, 3).tolist(), np.arange(len(S) * 3).reshape(-1, 3).tolist()); nn = np.cross(S[:, 1] - S[:, 0], S[:, 2] - S[:, 0]); NS = np.where((np.einsum("ijk,ik->ij", NS, nn) < 0)[..., None], -NS, NS)
    def normals(T_, lim):
        fn = np.cross(T_[:, 1] - T_[:, 0], T_[:, 2] - T_[:, 0]); fn /= np.maximum(np.linalg.norm(fn, axis=1), 1e-12)[:, None]; R = np.repeat(fn[:, None], 3, 1); cc = T_.mean(1)
        for i in range(len(T_)):
            for j in range(3):
                h_, _, t, dist = bo.find_nearest(Vector(T_[i, j] * .94 + cc[i] * .06))
                if h_ is None or dist > .12: continue
                A, B, C = S[t]; v0, v1, v2 = B - A, C - A, np.array(h_) - A; d00, d01, d11, d20, d21 = v0 @ v0, v0 @ v1, v1 @ v1, v2 @ v0, v2 @ v1; de = d00 * d11 - d01 * d01
                if abs(de) < 1e-14: continue
                a1 = (d11 * d20 - d01 * d21) / de; a2 = (d00 * d21 - d01 * d20) / de; n = NS[t].T @ np.clip([1 - a1 - a2, a1, a2], 0, 1); n /= max(np.linalg.norm(n), 1e-9)
                if n @ fn[i] > lim: R[i, j] = n
        return R
    np.savez(f"{OUT}/{name}.npz", L=L, W=W, H=H, wh=json.dumps(W0), l0=l0, n0=normals(l0, .5), l1=l1, n1=normals(l1, .35), l2=l2, n2=normals(l2, .9), **{"p_" + k_: v for k_, v in pic.items()})
for n in NAMES:
    try: car(n)
    except Exception as e: import traceback; print("FAILED", n); traceback.print_exc()
