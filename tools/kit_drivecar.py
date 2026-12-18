"""The car to drive: one good free model -> site/assets/car.glb (about 35k triangles, separate wheels) and car.json.
  blender -b --factory-startup -t 2 -P kit_drivecar.py -- model.glb OUTDIR [preview]
+x forward, y up (glTF), origin on the ground below the middle; nodes body, steering_wheel (turn about its y axis), wheel_fl, wheel_fr, wheel_rl, wheel_rr (pivot = wheel centre, axle = z)."""
import bpy, bmesh, sys, re, os, json, math, numpy as np
from mathutils import Matrix, Vector
A = sys.argv[sys.argv.index("--") + 1:]; SRC, OUT = A[:2]; os.makedirs(OUT, exist_ok=True); bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=SRC); bpy.context.view_layer.update()
# material of the model -> (name here, triangles wanted); colours below
G = {"mat_body": ("car_body", 10000), "mat_glass": ("car_window", 700), "mat_plastic": ("car_black", 2700), "mat_chrome": ("car_chrome", 1200), "mat_rubber": ("car_rubber", 350), "mat_leather": ("car_leather", 800), "mat_inside_panel": ("car_panel", 900), "mat_salon": ("car_cabin", 1000), "mat_inside_gauges": ("car_gauges", 400), "mat_lights": ("car_lamp", 800), "mat_lights_glass": ("car_lampglass", 350), "mat_lights_glass2": ("car_tailglass", 300)}
M = {"car_body": ((.045, .06, .09), .25, .6), "car_window": ((.02, .025, .03), .04, .3), "car_black": ((.012, .012, .013), .5, 0), "car_chrome": ((.55, .56, .58), .16, 1), "car_rubber": ((.01, .01, .01), .8, 0), "car_leather": ((.13, .105, .085), .6, 0), "car_panel": ((.06, .06, .064), .5, 0), "car_cabin": ((.17, .163, .15), .85, 0), "car_gauges": None, "car_lamp": None, "car_head": None, "car_lampglass": ((.8, .82, .85), .04, 0), "car_tail": None, "car_reverse": None, "car_tailglass": ((.35, .01, .01), .12, 0), "car_plate": ((.75, .75, .73), .4, 0), "car_floor": ((.01, .01, .011), .9, 0), "car_rim": None, "car_tire": None}
def image(m):
    for n in (m.node_tree.nodes if m and m.node_tree else []):
        if n.type == "BSDF_PRINCIPLED":
            L = [l.from_node for l in n.inputs["Base Color"].links]
            while L:
                q = L.pop()
                if q.type == "TEX_IMAGE": return q.image
                L += [l.from_node for i in q.inputs for l in i.links]
SM = {m.name: m for m in bpy.data.materials}
def material(n, src=None):
    if n in bpy.data.materials: return bpy.data.materials[n]
    m = bpy.data.materials.new(n); m.use_nodes = True; b = m.node_tree.nodes["Principled BSDF"]; v = M[n]; img = image(SM.get(src)) if v is None else None
    if v: b.inputs["Base Color"].default_value = (*v[0], 1); b.inputs["Roughness"].default_value = v[1]; b.inputs["Metallic"].default_value = v[2]
    else: b.inputs["Roughness"].default_value = .35 if n != "car_tire" else .85; b.inputs["Metallic"].default_value = .7 if n == "car_rim" else 0
    if img:
        if img.size[0] > 512: img.scale(512, 512)
        t = m.node_tree.nodes.new("ShaderNodeTexImage"); t.image = img; m.node_tree.links.new(t.outputs[0], b.inputs["Base Color"])
    if img and n in ("car_head", "car_tail", "car_reverse"): m.node_tree.links.new(t.outputs[0], b.inputs["Emission Color"]); b.inputs["Emission Strength"].default_value = 1
    if n == "car_window": b.inputs["Alpha"].default_value = .42; m.surface_render_method = "BLENDED"
    if n in ("car_lampglass", "car_tailglass"): b.inputs["Alpha"].default_value = .16 if n == "car_lampglass" else .55; m.surface_render_method = "BLENDED"
    return m
DROP = r"Hood_mat_chrome|Trunk_mat_chrome|mat_bottom|Brake(FL|FR|RL|RR)"; T = {}
R = Matrix.Rotation(math.radians(-90), 4, "Z"); P = {}
def join(objs, name):
    bpy.ops.object.select_all(action="DESELECT"); [o.select_set(True) for o in objs]; bpy.context.view_layer.objects.active = objs[0]; bpy.ops.object.join(); objs[0].name = name; objs[0].data.name = name; return objs[0]
STEER = []
for o in list(bpy.data.objects):
    if o.type != "MESH": continue
    n = o.name; me = o.data; me.transform(R @ o.matrix_world); mn = re.sub(r"\.\d+$", "", me.materials[0].name if me.materials else "")
    if re.search(DROP, n + me.name): continue
    w = re.search(r"Wheel(FL|FR|RL|RR)_|BrakeDisk(FL|FR|RL|RR)_", n + me.name); V = np.array([v.co for v in me.vertices]); k = None
    if w:
        s = ("f" if V[:, 0].mean() > 0 else "r") + ("l" if V[:, 1].mean() > 0 else "r"); P.setdefault(s, []).append((mn, V)); k = ("wheel", "car_tire" if "tire" in mn else "car_rim") if s == "fl" else None
        if "BrakeDisk" in n + me.name: k = ("wheel", "car_chrome") if s == "fl" else None
    elif mn in G: k = ("body", G[mn][0])
    else: print("unused", n, mn); continue
    if "SteeringWheel" in n + me.name and mn == "mat_inside_gauges":
        b = bmesh.new(); b.from_mesh(me); yc = (V[:, 1].min() + V[:, 1].max()) / 2; bmesh.ops.delete(b, geom=[f for f in b.faces if abs(f.calc_center_median()[1] - yc) < .045], context="FACES"); b.to_mesh(me); b.free()
    if "SteeringWheel" in n + me.name and mn in G: STEER.append((mn, V, [tuple(p.vertices) for p in me.polygons]))
    if k and "SteeringWheel" in n + me.name: k = ("steer", k[1])
    if k: T.setdefault(k, []).append((me, mn))
allv = np.concatenate([np.array([v.co for v in me.vertices]) for L in T.values() for me, _ in L]); B = [np.array([v.co for v in me.vertices]) for (g, n), L in T.items() if n == "car_body" for me, _ in L]; B = np.concatenate(B); cx = (B[:, 0].min() + B[:, 0].max()) / 2; gz = min(v[:, 2].min() for L in P.values() for _, v in L); SC = 4.87 / np.ptp(B[:, 0]); print("length", np.ptp(B[:, 0]), "scale", SC)
OCC = []
def skin(key):
    """Faces of a part that can be seen from outside (windows do not hide anything) or from the seats: everything else is dropped before decimating. [[face flags] per mesh]"""
    from mathutils.bvhtree import BVHTree
    if not OCC:
        AV, AF, o = [], [], 0
        for k, L in T.items():
            if k[0] != "body" or k[1] in ("car_window", "car_lampglass", "car_tailglass"): continue
            for q, _ in L: AV += [(v.co - Vector((cx, 0, gz))) * SC for v in q.vertices]; AF += [tuple(i + o for i in p.vertices) for p in q.polygons]; o += len(q.vertices)
        i = np.arange(64) + .5; ph = np.arccos(1 - 2 * i / 64); th = np.pi * (1 + 5 ** .5) * i; OCC.append((BVHTree.FromPolygons(AV, AF), [Vector(q) for q in np.c_[np.cos(th) * np.sin(ph), np.sin(th) * np.sin(ph), np.cos(ph)] if q[2] > -.35]))
    t, R = OCC[0]; E = [Vector(q) for q in ((-.15, .38, 1.15), (-.15, -.38, 1.15), (.1, 0, 1.1), (-1.0, 0, 1.15), (-.1, .38, .95))]; inside = key[1] in ("car_leather", "car_panel", "car_cabin", "car_gauges", "car_black", "car_chrome", "car_rubber"); F = []; n = 0
    for me, _ in T[key]:
        f = []
        for p in me.polygons:
            c = (Vector(p.center) - Vector((cx, 0, gz))) * SC; m = Vector(p.normal); see = any(d.dot(m) > .12 and t.ray_cast(c + m * .0015 + d * .0015, d, 8)[0] is None for d in R)
            if not see and inside:
                for e in E:
                    d = e - c; l = d.length; d /= l
                    if d.dot(m) > .05 and t.ray_cast(c + m * .0015 + d * .0015, d, l)[0] is None: see = True; break
            f.append(see)
        F.append(f); n += sum(f)
    print("  seen", key[1], n, "of", sum(map(len, F))); return F
def shade(me, sv, sf, sn):
    """Normals of the full model on the reduced one, taken only from faces that look the same way (not from the walls of the gaps between panels)."""
    from mathutils.bvhtree import BVHTree
    tri, tn = [], []; k = 0
    for f in sf:
        for a in range(1, len(f) - 1): tri.append((f[0], f[a], f[a + 1])); tn.append((k, k + a, k + a + 1))
        k += len(f)
    P_ = np.array([tuple(v) for v in sv]); tri, tn, N_ = np.array(tri), np.array(tn), np.array(sn); g = np.cross(P_[tri[:, 1]] - P_[tri[:, 0]], P_[tri[:, 2]] - P_[tri[:, 0]]); l = np.linalg.norm(g, axis=1); ok = l > 1e-9; tri, tn, g = tri[ok], tn[ok], g[ok] / l[ok][:, None]; B_ = BVHTree.FromPolygons([tuple(q) for q in P_], [tuple(int(i) for i in q) for q in tri]); out = []
    for p in me.polygons:
        p.use_smooth = True; n = np.array(p.normal); c = p.center
        for i in p.vertices:
            v = me.vertices[i].co.lerp(c, .06); best = None
            for co, _, f, d in sorted(B_.find_nearest_range(v, .03), key=lambda q: q[3])[:40]:
                if f is not None and g[f] @ n > .75:
                    a, b, q = P_[tri[f]]; w = np.linalg.lstsq(np.stack([a, b, q], 1), np.array(co), rcond=None)[0].clip(0, 1); m = (w[:, None] * N_[tn[f]]).sum(0); m /= np.linalg.norm(m) + 1e-9
                    if m @ n > .5: best = m; break
            out.append(tuple(best) if best is not None else tuple(n))
    me.normals_split_custom_set(out)
def build(key, want, shift):
    vis = skin(key) if key[0] == "body" and key[1] == "car_body" else None; sv, sf, sn = [], [], []
    b = bmesh.new(); L = b.loops.layers.uv.new("UVMap")
    for mi, (me, mn) in enumerate(T[key]):
        cn = np.empty(len(me.loops) * 3, np.float32); me.corner_normals.foreach_get("vector", cn); cn = cn.reshape(-1, 3); so_ = len(sv); sv += [(v.co - Vector((cx, 0, gz))) * SC - Vector(shift) for v in me.vertices]
        uv = me.uv_layers[0].data if me.uv_layers else None; V = [b.verts.new((v.co - Vector((cx, 0, gz))) * SC) for v in me.vertices]
        for p in me.polygons:
            if vis and not vis[mi][p.index]: continue
            sf.append([so_ + i for i in p.vertices]); sn += [cn[i] for i in p.loop_indices]
            try: f = b.faces.new([V[i] for i in p.vertices])
            except ValueError: continue
            f.smooth = True
            for l, i in zip(f.loops, p.loop_indices): l[L].uv = uv[i].uv if uv else (0, 0)
    bmesh.ops.remove_doubles(b, verts=b.verts, dist=.0004)
    if key == ("body", "car_chrome"):                                         # the star in the grille
        seen = set(); kill = []
        for v in b.verts:
            if v in seen: continue
            st = [v]; isl = []; seen.add(v)
            while st:
                q = st.pop(); isl.append(q)
                for e in q.link_edges:
                    z = e.other_vert(q)
                    if z not in seen: seen.add(z); st.append(z)
            c = np.array([q.co for q in isl]); lo, hi = c.min(0), c.max(0)
            if lo[0] > 2.1 and abs(lo[1] + hi[1]) < .03 and np.ptp(c[:, 1]) < .32 and np.ptp(c[:, 2]) < .32 and np.ptp(c[:, 2]) > .03: kill += isl; print("  logo piece", np.round(lo, 2), np.round(hi, 2))
        bmesh.ops.delete(b, geom=kill, context="VERTS")
    for v in b.verts: v.co -= Vector(shift)
    me = bpy.data.meshes.new("_".join(key)); b.to_mesh(me); b.free(); o = bpy.data.objects.new("x", me); bpy.context.scene.collection.objects.link(o); n = sum(len(p.vertices) - 2 for p in me.polygons)
    for p in me.polygons: p.use_smooth = True
    me.set_sharp_from_angle(angle=math.radians(40)); sm = bpy.data.meshes.new("src"); sm.from_pydata(sv, [], sf); [setattr(p, "use_smooth", True) for p in sm.polygons]; sm.normals_split_custom_set(sn); src = bpy.data.objects.new("src", sm); bpy.context.scene.collection.objects.link(src)
    if n > want:
        d = o.modifiers.new("d", "DECIMATE"); d.ratio = want / n
    e = bpy.data.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get())); e.materials.clear(); e.materials.append(material(key[1], T[key][0][1])); bpy.data.objects.remove(o); bpy.data.objects.remove(src); me2 = e
    if key[1] in ("car_body", "car_window", "car_tire", "car_chrome", "car_tailglass", "car_lampglass"): shade(me2, sv, sf, sn)
    if key[1] not in ("car_body", "car_window", "car_tire", "car_chrome", "car_tailglass", "car_lampglass"):
        for p in me2.polygons: p.use_smooth = True
        me2.set_sharp_from_angle(angle=math.radians(38))
    print("  ", key, n, "->", sum(len(p.vertices) - 2 for p in me2.polygons)); return me2
old = list(bpy.data.objects); C = bpy.context.scene.collection; parts = []
want = {v[0]: v[1] for v in G.values()}
for key in list(T):
    if key[0] == "body": o = bpy.data.objects.new(key[1], build(key, want[key[1]], (0, 0, 0))); C.objects.link(o); parts.append(o)
W = {}
for s, L in P.items(): v = (np.concatenate([q for m, q in L if "tire" in m] or [q for _, q in L]) - [cx, 0, gz]) * SC; W[s] = (v.min(0) + v.max(0)) / 2
wm = [build(k, dict(car_tire=300, car_rim=620, car_chrome=60)[k[1]], W["fl"]) for k in T if k[0] == "wheel"]
for o in old: bpy.data.objects.remove(o)
# lamps: rear part of the lamp insets -> tail, front -> head lights
for o in [p for p in parts if p.name == "car_lamp"]:
    me = o.data; me.materials.clear(); [me.materials.append(material(m, "mat_lights")) for m in ("car_head", "car_tail", "car_reverse")]; R_ = [p for p in me.polygons if p.center[0] < -1.5 and p.center[2] < 1.2]; zs = sorted(p.center[2] for p in R_); print("tail lamps z", zs[0], zs[-1])
    for p in R_: p.material_index = 2 if p.center[2] < zs[0] + .2 * (zs[-1] - zs[0]) else 1
# plain cover on the hub of the steering wheel
rim = np.concatenate([v for m, v, _ in STEER if "leather" in m]); al = np.concatenate([v for _, v, _ in STEER]); c = (rim.min(0) + rim.max(0)) / 2; ax = np.linalg.svd(rim - rim.mean(0), full_matrices=False)[2][2]; ax = ax if ax[0] < 0 else -ax; e1 = np.cross(ax, [0, 0, 1.]); e1 /= np.linalg.norm(e1); e2 = np.cross(e1, ax)
d = al - c; near = np.hypot(d @ e1, d @ e2) < .06; h = float((d[near] @ ax).max()) + .002; print("wheel hub", c.round(2), "axis", ax.round(2), "height", round(h, 3)); hub = (c - [cx, 0, gz]) * SC
an = np.arange(24) * np.pi / 12; vv = [tuple(hub + (ax * (h + dz) + (e1 * np.cos(q) + e2 * np.sin(q)) * rr) * SC) for rr, dz in ((.058, -.012), (.05, .0)) for q in an]; ff = [(i, (i + 1) % 24, 24 + (i + 1) % 24, 24 + i) for i in range(24)] + [tuple(range(24, 48))]
hm = bpy.data.meshes.new("hub"); hm.from_pydata(vv, [], ff); hm.materials.append(material("car_cabin")); bb = bmesh.new(); bb.from_mesh(hm); bmesh.ops.recalc_face_normals(bb, faces=bb.faces); bb.to_mesh(hm); bb.free(); 
M_ = Matrix((e1, np.cross(ax, e1), ax)).transposed(); sw = []
for k in [k for k in T if k[0] == "steer"]: sw.append(build(k, dict(car_leather=520, car_cabin=260, car_panel=160, car_gauges=160).get(k[1], 100), hub))
hm.transform(Matrix.Translation(Vector(-hub))); so = []
for q in sw + [hm]: q.transform(M_.inverted().to_4x4()); o = bpy.data.objects.new("s", q); C.objects.link(o); so.append(o)
steer = join(so, "steering_wheel"); steer.location = hub; steer.rotation_euler = M_.to_euler()
# number plates on their holders
for o in [p for p in parts if p.name == "car_black"]:
    b = bmesh.new(); b.from_mesh(o.data); b.verts.ensure_lookup_table(); seen = set(); Q = []
    for v in b.verts:
        if v in seen: continue
        st = [v]; isl = []; seen.add(v)
        while st:
            q = st.pop(); isl.append(q)
            for e in q.link_edges:
                z = e.other_vert(q)
                if z not in seen: seen.add(z); st.append(z)
        c = np.array([q.co for q in isl]); lo, hi = c.min(0), c.max(0)
        if abs(lo[0] + hi[0]) / 2 > 1.9 and abs(lo[1] + hi[1]) < .05 and .4 < hi[1] - lo[1] < .66 and .07 < hi[2] - lo[2] < .22: Q.append((lo, hi)); print("plate", np.round(lo, 2), np.round(hi, 2))
    b.free(); vv, ff = [], []
    for lo, hi in Q:
        sg = 1 if lo[0] > 0 else -1; zc = (lo[2] + hi[2]) / 2; x = hi[0] + .006 if sg > 0 else lo[0] - .006; k = len(vv); vv += [(x, -.26 * sg, zc - .055), (x, .26 * sg, zc - .055), (x, .26 * sg, zc + .055), (x, -.26 * sg, zc + .055)]; ff.append((k, k + 1, k + 2, k + 3))
    if vv: pl = bpy.data.meshes.new("plates"); pl.from_pydata(vv, [], ff); pl.materials.append(material("car_plate")); q = bpy.data.objects.new("car_plate", pl); C.objects.link(q); parts.append(q)
fl = bpy.data.meshes.new("floor"); fl.from_pydata([(-1.95, -.7, .2), (1.95, -.7, .2), (1.95, .7, .2), (-1.95, .7, .2)], [], [(0, 3, 2, 1), (0, 1, 2, 3)]); fl.materials.append(material("car_floor")); o = bpy.data.objects.new("car_floor", fl); C.objects.link(o); parts.append(o)
# dark liners in the wheel arches: without them one looks into the hollow body
vv, ff = [], []
for k_, c in W.items():
    sg = 1 if c[1] > 0 else -1; yi, yo = sg * (.5 if k_[0] == "f" else .56), sg * .8; a = np.linspace(-.25, math.pi + .25, 17); k = len(vv)
    for y in (yo, yi): vv += [(c[0] + .392 * math.cos(q), y, c[2] + .392 * math.sin(q)) for q in a]
    vv.append((c[0], yi, c[2])); n_ = len(a)
    for i in range(n_ - 1):
        f = [(k + i, k + i + 1, k + n_ + i + 1, k + n_ + i), (k + 2 * n_, k + n_ + i, k + n_ + i + 1)]
        for q in f:
            P3 = np.array([vv[j] for j in q]); nn = np.cross(P3[1] - P3[0], P3[2] - P3[0]); ff.append(q if nn @ (np.array([c[0], yo, c[2]]) - P3.mean(0)) > 0 else q[::-1])
wl = bpy.data.meshes.new("wells"); wl.from_pydata(vv, [], ff); wl.materials.append(material("car_floor")); o = bpy.data.objects.new("car_wells", wl); C.objects.link(o); parts.append(o)
body = join(parts, "body"); ws = []
for i, me in enumerate(wm): q = bpy.data.objects.new(f"w{i}", me); C.objects.link(q); ws.append(q)
w0 = join(ws, "wheel_fl"); w0.location = W["fl"]
for s in ("fr", "rl", "rr"): q = bpy.data.objects.new("wheel_" + s, w0.data); C.objects.link(q); q.location = W[s]; q.rotation_euler = (0, 0, math.pi if s in ("fr", "rr") else 0)
if "info" in A:
    pass
bpy.context.view_layer.update(); tr = lambda o: sum(len(p.vertices) - 2 for p in o.data.polygons); print("TRIS body", tr(body), "steering", tr(steer), "ALL", tr(body) + tr(steer) + 4 * tr(w0), "wheel", tr(w0), {k: np.round(v, 3).tolist() for k, v in W.items()}, [m.name for m in body.data.materials])
bpy.ops.export_scene.gltf(filepath=OUT + "/car.glb", export_format="GLB", export_image_format="WEBP", export_image_quality=80, export_apply=True, export_yup=True); print("bytes", os.path.getsize(OUT + "/car.glb"))
json.dump(dict(file="car.glb", head="car_head", tail="car_tail", reverse="car_reverse", paint="car_body", glass=["car_window", "car_lampglass", "car_tailglass"], steering=dict(node="steering_wheel", axis="y", note="turn about the own y axis, which looks to the driver"), wheels=["wheel_fl", "wheel_fr", "wheel_rl", "wheel_rr"], radius=round(float(W["fl"][2]), 3), base=round(float(W["fl"][0] - W["rl"][0]), 3)), open(OUT + "/car.json", "w"))
if "preview" in A:
    s = bpy.context.scene; s.render.engine = "CYCLES"; s.cycles.samples = 24; s.render.resolution_x = 900; s.render.resolution_y = 560; w = bpy.data.worlds.new("w"); s.world = w; w.use_nodes = True; w.node_tree.nodes["Background"].inputs[0].default_value = (.7, .78, .9, 1); sun = bpy.data.objects.new("s", bpy.data.lights.new("s", "SUN")); sun.data.energy = 3; sun.rotation_euler = (.8, .2, .6); C.objects.link(sun); cam = bpy.data.objects.new("c", bpy.data.cameras.new("c")); C.objects.link(cam); s.camera = cam; cam.data.lens = 45; g = bpy.data.meshes.new("g"); g.from_pydata([(-9, -9, 0), (9, -9, 0), (9, 9, 0), (-9, 9, 0)], [], [(0, 1, 2, 3)]); C.objects.link(bpy.data.objects.new("g", g)); s.view_settings.view_transform = "AgX"
    for i, (p, t) in enumerate((((5.2, 3.6, 1.7), (0, 0, .65)), ((-5.2, 3.2, 1.8), (0, 0, .65)), ((4.6, 0, .9), (1, 0, .6)), ((-.35, .38, 1.15), (2, .1, .75)))):
        cam.location = p; cam.data.lens = 45 if i < 3 else 20; cam.rotation_euler = (Vector(t) - Vector(p)).to_track_quat("-Z", "Y").to_euler(); s.render.filepath = f"{OUT}/pre{i}.png"; bpy.ops.render.render(write_still=True)
