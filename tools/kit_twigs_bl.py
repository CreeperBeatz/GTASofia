# blender -b -t 6 -P kit_twigs_bl.py -- RES file.npz...   renders the clusters: albedo+alpha and normals (PNG beside the npz)
import bpy, sys, numpy as np, math
a = sys.argv[sys.argv.index("--") + 1:]; RES = int(a[0])
def conv(f):
    import OpenImageIO as oi, os
    n0 = oi.ImageBuf(f).nsubimages; B = [oi.ImageBuf(f, i, 0) for i in range(n0)]; c = [n for b in B for n in b.spec().channelnames]; A = np.concatenate([b.get_pixels(oi.FLOAT) for b in B], -1); g = lambda *q: np.stack([A[..., next(i for i, n in enumerate(c) if n.endswith(x))] for x in q], -1); al = g("Combined.A"); col = g("Diffuse Color.R", "Diffuse Color.G", "Diffuse Color.B") / np.maximum(al, 1e-4); lit = g("Combined.R", "Combined.G", "Combined.B") / np.maximum(al, 1e-4); col = col * .4 + lit * .6; n = g("Normal.X", "Normal.Y", "Normal.Z") / np.maximum(al, 1e-4); srgb = np.where(col < .0031308, col * 12.92, 1.055 * np.maximum(col, 1e-6) ** (1 / 2.4) - .055)
    np.savez_compressed(f[:-4] + ".px.npz", c=(np.concatenate([srgb, al], -1).clip(0, 1) * 255 + .5).astype("u1"), n=(n.clip(-1, 1) * 127).astype("i1")); os.remove(f)
def mesh(n, P, U, N, F, mat):
    me = bpy.data.meshes.new(n); me.from_pydata(P.tolist(), [], F.tolist()); uv = me.uv_layers.new(name="UVMap"); uv.data.foreach_set("uv", np.column_stack([U[F.ravel()][:, 0], 1 - U[F.ravel()][:, 1]]).ravel()); me.materials.append(mat); me.polygons.foreach_set("use_smooth", [True] * len(F)); me.normals_split_custom_set_from_vertices(N.tolist()); o = bpy.data.objects.new(n, me); bpy.context.scene.collection.objects.link(o); return o
for f in a[1:]:
    bpy.ops.wm.read_factory_settings(use_empty=True); s = bpy.context.scene; D = np.load(f); R = float(D["R"]); s.render.engine = "CYCLES"; s.cycles.device = "CPU"; s.cycles.samples = 48; s.cycles.use_denoising = False; s.cycles.max_bounces = 2; s.cycles.transparent_max_bounces = 32; s.render.film_transparent = True; s.render.resolution_x = s.render.resolution_y = RES; s.view_settings.view_transform = "Raw"; s.render.image_settings.media_type = "MULTI_LAYER_IMAGE"; s.cycles.filter_width = .9
    vl = s.view_layers[0]; vl.use_pass_diffuse_color = True; vl.use_pass_normal = True; s.world = bpy.data.worlds.new("w"); s.world.use_nodes = True; s.world.node_tree.nodes["Background"].inputs[0].default_value = (1, 1, 1, 1); M = {}
    for t in "lb":
        m = bpy.data.materials.new(t); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear(); im = nt.nodes.new("ShaderNodeTexImage"); im.image = bpy.data.images.load(f[:-4] + f"_{t}.png"); df = nt.nodes.new("ShaderNodeBsdfDiffuse"); tr = nt.nodes.new("ShaderNodeBsdfTransparent"); mx = nt.nodes.new("ShaderNodeMixShader"); ou = nt.nodes.new("ShaderNodeOutputMaterial"); gt = nt.nodes.new("ShaderNodeMath"); gt.operation = "GREATER_THAN"; gt.inputs[1].default_value = .35
        nt.links.new(im.outputs[0], df.inputs[0]); nt.links.new(im.outputs[1], gt.inputs[0]); nt.links.new(gt.outputs[0], mx.inputs[0]); nt.links.new(tr.outputs[0], mx.inputs[1]); nt.links.new(df.outputs[0], mx.inputs[2]); nt.links.new(mx.outputs[0], ou.inputs[0]); M[t] = m
    cm = bpy.data.cameras.new("c"); cm.type = "ORTHO"; cm.ortho_scale = 2.16 * R; cm.clip_end = 100; co = bpy.data.objects.new("c", cm); co.location = (0, 0, 20); s.collection.objects.link(co); s.camera = co
    for k in range(int(D["n"])):
        if f"lP{k}" not in D: continue
        O = [mesh(t, D[f"{t}P{k}"], D[f"{t}U{k}"], D[f"{t}N{k}"], D[f"{t}F{k}"], M[t]) for t in "lb" if len(D[f"{t}F{k}"])]
        s.render.filepath = f"{f[:-4]}_{k}.exr"; bpy.ops.render.render(write_still=True); conv(s.render.filepath); [bpy.data.objects.remove(o) for o in O]
