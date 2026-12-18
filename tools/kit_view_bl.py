# blender -b -t 6 -P kit_view_bl.py -- look OUT.png TEXDIR file.npz...    lit picture of kit meshes side by side
# blender ... -- imp OUTDIR TEXDIR PXPERM file.npz...                     8 side views + 8 views from 45 deg: albedo + alpha + normal (card frame)
import bpy, sys, os, math, json, numpy as np, mathutils
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
a = sys.argv[sys.argv.index("--") + 1:]; mode, out, tex = a[:3]; files = a[3:]
MT = json.load(open("/srv/krasno/project/accepted/materials.json")); KT = json.load(open(tex + "/materials_kit.json")) if os.path.exists(tex + "/materials_kit.json") else {}
bpy.ops.wm.read_factory_settings(use_empty=True); s = bpy.context.scene; s.render.engine = "CYCLES"; s.cycles.device = "CPU"; s.cycles.use_denoising = False; s.cycles.transparent_max_bounces = 48; s.cycles.max_bounces = 3; s.world = bpy.data.worlds.new("w"); s.world.use_nodes = True; bg = s.world.node_tree.nodes["Background"]; CM = {}
def mat(n):
    if n in CM: return CM[n]
    d = KT.get(n) or MT.get(n) or dict(color="#ffffff", tex=n + ".webp", size=[16, 16], alphaTest=.35) if not (n.startswith("kit_") and n not in KT) else dict(color="#ffffff", tex=n + ".webp", size=[16, 16], alphaTest=.35)
    m = bpy.data.materials.new(n); m.use_nodes = True; t = m.node_tree; N = t.nodes; N.clear(); L = t.links; vc = N.new("ShaderNodeVertexColor"); vc.layer_name = "C"; g = N.new("ShaderNodeGamma"); g.inputs[1].default_value = 2.2; L.new(vc.outputs[0], g.inputs[0]); col = g.outputs[0]; ou = N.new("ShaderNodeOutputMaterial"); bs = N.new("ShaderNodeBsdfPrincipled" if mode == "look" else "ShaderNodeBsdfDiffuse")
    if mode == "look": bs.inputs["Roughness"].default_value = d.get("rough", .8); bs.inputs["Metallic"].default_value = min(.9, d.get("metal", 0)); bs.inputs["Specular IOR Level"].default_value = .25 if d.get("rough", .8) > .5 else .6
    sh = bs.outputs[0]; wt = None
    if d.get("tex"):
        f = next(p for p in (f"{tex}/{d['tex']}", f"/srv/krasno/project/accepted/assets/tex/{d['tex']}") if os.path.exists(p)); im = N.new("ShaderNodeTexImage"); im.image = bpy.data.images.load(f, check_existing=True); uv = N.new("ShaderNodeUVMap"); uv.uv_map = "U"; mp = N.new("ShaderNodeMapping"); sz = d.get("size", [1, 1]); mp.inputs["Scale"].default_value = (1 / sz[0], 1 / sz[1], 1); L.new(uv.outputs[0], mp.inputs[0]); L.new(mp.outputs[0], im.inputs[0]); mu = N.new("ShaderNodeMixRGB"); mu.blend_type = "MULTIPLY"; mu.inputs[0].default_value = 1; L.new(col, mu.inputs[1]); L.new(im.outputs[0], mu.inputs[2]); col = mu.outputs[0]
        if d.get("alphaTest"): gt = N.new("ShaderNodeMath"); gt.operation = "GREATER_THAN"; gt.inputs[1].default_value = d["alphaTest"]; L.new(im.outputs[1], gt.inputs[0]); tr = N.new("ShaderNodeBsdfTransparent"); mx = N.new("ShaderNodeMixShader"); L.new(gt.outputs[0], mx.inputs[0]); L.new(tr.outputs[0], mx.inputs[1]); L.new(sh, mx.inputs[2]); sh = mx.outputs[0]; wt = gt.outputs[0]
    if mode != "look": nv = N.new("ShaderNodeVertexColor"); nv.layer_name = "NV"; ao = N.new("ShaderNodeOutputAOV"); ao.aov_name = "nrm"; mu2 = N.new("ShaderNodeMixRGB"); mu2.blend_type = "MULTIPLY"; mu2.inputs[0].default_value = 1; mu2.inputs[1].default_value = mu2.inputs[2].default_value = (1, 1, 1, 1); L.new(nv.outputs[0], mu2.inputs[1]); a2 = N.new("ShaderNodeOutputAOV"); a2.aov_name = "nwt"; a2.inputs[0].default_value = (1, 1, 1, 1); [L.new(wt, q) for q in (mu2.inputs[2], a2.inputs[0]) if wt]; L.new(mu2.outputs[0], ao.inputs[0])
    L.new(col, bs.inputs[0]); L.new(sh, ou.inputs[0]); CM[n] = m; return m
def load(f, x=0):
    D = np.load(f); O = []
    for i, n in enumerate(D["mats"]):
        P, N, U, C = (D[f"{k}{i}"] for k in "PNUC"); me = bpy.data.meshes.new(str(n)); me.from_pydata(P.tolist(), [], np.arange(len(P)).reshape(-1, 3).tolist()); uv = me.uv_layers.new(name="U"); V = np.column_stack([U[:, 0], -U[:, 1]]); uv.data.foreach_set("uv", V.ravel().astype("f4")); ca = me.color_attributes.new("C", "FLOAT_COLOR", "CORNER"); ca.data.foreach_set("color", np.column_stack([C, np.ones(len(C))]).ravel().astype("f4")); cb = me.color_attributes.new("NV", "FLOAT_COLOR", "CORNER"); cb.data.foreach_set("color", np.column_stack([N * .5 + .5, np.ones(len(C))]).ravel().astype("f4")); me.materials.append(mat(str(n))); me.polygons.foreach_set("use_smooth", [True] * len(me.polygons)); me.normals_split_custom_set([tuple(q) for q in N.tolist()]); o = bpy.data.objects.new(str(n), me); o.location.x = x; s.collection.objects.link(o); O.append(o)
    return O
cm = bpy.data.cameras.new("c"); cm.type = "ORTHO"; cm.clip_end = 2000; co = bpy.data.objects.new("c", cm); s.collection.objects.link(co); s.camera = co
V3 = mathutils.Vector
if mode == "look":
    x = 0; top = 0
    for f in files:
        O = load(f); lo = min(v[0] for o in O for v in o.bound_box); hi = max(v[0] for o in O for v in o.bound_box); top = max(top, max(v[2] for o in O for v in o.bound_box)); [setattr(o.location, "x", x - lo) for o in O]; x += hi - lo + .04 * max(hi - lo, 1)
    l = bpy.data.lights.new("l", "SUN"); l.energy = 3.2; l.angle = .02; q = bpy.data.objects.new("l", l); q.rotation_euler = (.75, .25, .6); s.collection.objects.link(q); bg.inputs[0].default_value = (.5, .62, .8, 1); bg.inputs[1].default_value = 1.0; me = bpy.data.meshes.new("g"); me.from_pydata([(-99, -99, 0), (999, -99, 0), (999, 99, 0), (-99, 99, 0)], [], [(0, 1, 2, 3)]); g = bpy.data.objects.new("g", me); s.collection.objects.link(g)
    el = float(os.environ.get("EL", ".12")); az = float(os.environ.get("AZ", "0")); d = V3((math.sin(az), -math.cos(az), el)).normalized(); cm.ortho_scale = max(x, top) * 1.04; co.location = V3((x / 2, 0, top * .5)) + d * 300; co.rotation_euler = d.to_track_quat("Z", "Y").to_euler(); W = int(os.environ.get("W", "2000")); s.render.resolution_x = W; s.render.resolution_y = int(W * min(1, (top + x * el * .3) * 1.06 / x)); s.cycles.samples = 24; s.view_settings.view_transform = "AgX"; s.view_settings.look = "AgX - Medium High Contrast"; s.render.filepath = out; s.render.image_settings.file_format = "JPEG"; bpy.ops.render.render(write_still=True)
elif mode == "chunk":
    from kit_px import conv
    s.cycles.samples = 48; s.render.film_transparent = True; s.view_settings.view_transform = "Raw"; s.render.image_settings.media_type = "MULTI_LAYER_IMAGE"; vl = s.view_layers[0]; vl.use_pass_diffuse_color = True; vl.use_pass_normal = True; bg.inputs[0].default_value = (1, 1, 1, 1); s.render.resolution_x = s.render.resolution_y = 512; s.cycles.max_bounces = 2; co.location = (0, 0, 100); co.rotation_euler = (0, 0, 0)
    for f in files: O = load(f); cm.ortho_scale = 2 * float(np.load(f)["R"]); s.render.filepath = f[:-4] + ".exr"; bpy.ops.render.render(write_still=True); conv(s.render.filepath, None, .3); [bpy.data.objects.remove(o) for o in O]
else:
    from kit_px import conv
    cw, chh = [int(v) for v in files[0].split("x")]; files = files[1:]; s.cycles.samples = 32; s.render.film_transparent = True; s.view_settings.view_transform = "Raw"; s.render.image_settings.media_type = "MULTI_LAYER_IMAGE"; vl = s.view_layers[0]; vl.use_pass_diffuse_color = True; av = vl.aovs.add(); av.name = "nrm"; av.type = "COLOR"; av = vl.aovs.add(); av.name = "nwt"; av.type = "COLOR"; bg.inputs[1].default_value = 0; s.render.resolution_x = cw; s.render.resolution_y = chh; s.cycles.filter_width = 1.0; s.cycles.max_bounces = 0; os.makedirs(out, exist_ok=True)
    for f in files:
        O = load(f); P = np.concatenate([np.array([v.co[:] for v in o.data.vertices]) for o in O]); P = P[P[:, 2] > -.02]; rr = np.percentile(np.hypot(P[:, 0], P[:, 1]), 99.7); z0, z1 = 0.0, P[:, 2].max(); n = os.path.basename(f)[:-6]; J = dict(w=0, h=0, z=0); asp = cw / chh
        for tl, el in (("s", 0), ("t", math.pi / 4)):
            H = z1 * math.cos(el) + 2 * rr * math.sin(el); Wd = 2 * rr; H, Wd = max(H, Wd / asp), max(Wd, H * asp); up0 = -rr * math.sin(el)                        # picture's lower edge relative to the foot, along the card
            for k in range(8):
                az = k * math.pi / 4; d = V3((math.cos(az) * math.cos(el), math.sin(az) * math.cos(el), math.sin(el))); up = V3((-math.cos(az) * math.sin(el), -math.sin(az) * math.sin(el), math.cos(el))); cm.ortho_scale = max(Wd, H); co.rotation_euler = d.to_track_quat("Z", "Y").to_euler(); co.location = up * (up0 + H / 2) + d * 200; s.render.filepath = f"{out}/{n}_{tl}{k}.exr"; bpy.ops.render.render(write_still=True); conv(s.render.filepath, np.array(co.matrix_world.to_3x3()) if 0 else np.array([list(up.cross(d)), list(up), list(d)]))
            J["side" if tl == "s" else "top"] = dict(w=Wd, h=H, z=up0)
        json.dump(J, open(f"{out}/{n}.json", "w")); [bpy.data.objects.remove(o) for o in O]; print("DONE", n, J)
