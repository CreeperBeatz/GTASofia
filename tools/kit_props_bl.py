"""Street furniture for the kit from Poly Haven models (CC0): every texture becomes a 256 px tile of one picture (kit_prop.webp), models are simplified.
  blender -b --factory-startup -t 2 -P kit_props_bl.py -- MODELDIR OUT        then: python kit_props_bl.py pack MODELDIR OUT"""
import sys, os, re, glob, json, math, numpy as np
# name: model, parts, degrees to face +x, wanted height (m), stretch along the width, triangles per level
P = {"bench": ("painted_wooden_bench", ".", 90, .84, 1.45, (630, 130, 14)), "seat": ("modular_street_seating", r"^(legs_double|seat|seat_back|back_support_.)$", 90, .86, 1., (1500, 220, 18)), "seat_flat": ("modular_street_seating", r"^(legs_double|seat_bench|legs_single_b)$", 90, .45, 1., (900, 130, 14)),
     "hydrant": ("fire_hydrant", r"^fire_hydrant(_cap_0.)?$", 90, .8, 1., (900, 130, 18)), "cabinet": ("utility_box_02", ".", 90, 1.25, 1., (900, 120, 14)), "cabinet_s": ("utility_box_01", ".", 90, 1.15, 1., (700, 110, 14)), "picnic": ("wooden_picnic_table", ".", 0, .75, .72, (1300, 200, 20)),
     "block": ("concrete_road_barrier_02", ".", 90, 1.0, 1., (500, 90, 14)), "planter": ("planter_box_01", ".", 90, .5, 1.1, (600, 100, 12)), "planter_b": ("planter_box_02", ".", 90, .5, 1.1, (700, 110, 12)), "chair": ("outdoor_table_chair_set_01", "chair_02", 0, .85, 1., (700, 120, 14)), "table": ("outdoor_table_chair_set_01", "table$", 0, .73, 1., (500, 100, 14)), "trashbag": ("trashbag", ".", 0, .5, 1., (320, 80, 12))}
TILES = ["painted_wooden_bench", "modular_street_seating_timber", "modular_street_seating_support", "modular_street_seating_armrest", "fire_hydrant", "utility_box_01", "utility_box_02", "wooden_picnic_table_bottom", "wooden_picnic_table_table", "concrete_road_barrier_02", "planter_box_01", "planter_box_02", "outdoor_table_chair_set_01_chair", "outdoor_table_chair_set_01_table", "trashbag", "water_manhole_cover"]
TONE = {"painted_wooden_bench": (1.15, .45, (1.02, 1, .9)), "modular_street_seating_timber": (2.5, .6, (1, 1, 1)), "modular_street_seating_support": (1.5, .6, (1, 1, 1)), "modular_street_seating_armrest": (1.4, .6, (1, 1, 1)), "fire_hydrant": (.9, .75, (1, 1, 1)), "utility_box_01": (1.1, .22, (1, 1, .97)), "utility_box_02": (1.02, .2, (1, 1, .97)), "concrete_road_barrier_02": (.95, .4, (1, 1, 1)), "planter_box_01": (1.5, .8, (1, 1, 1)), "planter_box_02": (1.5, .8, (1, 1, 1)), "outdoor_table_chair_set_01_chair": (.95, .6, (1, 1, 1)), "outdoor_table_chair_set_01_table": (.95, .6, (1, 1, 1)), "trashbag": (1.6, .6, (1, 1, 1))}      # gain, saturation, tint
SHIFT = {("seat_flat", "legs_double"): (.42, 1.7), ("seat", "legs_double"): (-1.85, -.48), ("seat", "back_support_r"): (.3,), ("seat", "back_support_l"): (-.28,)}      # the model shows its parts apart
IN = 6 / 256
def tile(m): i = max((i for i, t in enumerate(TILES) if m.startswith(t)), key=lambda i: len(TILES[i])); return i % 4, i // 4
if sys.argv[1:2] == ["pack"]:
    from PIL import Image, ImageFilter
    MD, OUT = sys.argv[2:4]; A = Image.new("RGB", (1024, 1024), (120, 118, 112))
    for i, t in enumerate(TILES):
        t0 = t; t = t.replace("picnic_table_table", "picnic_table_top"); g = lambda k: (glob.glob(f"{MD}/*/textures/{t}_{k}*") + glob.glob(f"{MD}/*/textures/{t}*_{k}*") + [None])[0]
        f, o = g("diff") or g("*diff") , g("arm") or g("ao")
        if not f: print("no texture for", t); continue
        im = np.asarray(Image.open(f).convert("RGB").resize((244, 244), Image.LANCZOS)).astype(float)
        if o: im *= (.45 + .55 * np.asarray(Image.open(o).convert("RGB").resize((244, 244), Image.LANCZOS)).astype(float)[..., :1] / 255)
        gn, sa, ti = TONE.get(t, (1, 1, (1, 1, 1))); l = im @ [.3, .59, .11]; im = (l[..., None] + (im - l[..., None]) * sa) * gn * ti
        A.paste(Image.fromarray(np.pad(np.clip(im, 0, 255).astype(np.uint8), ((6, 6), (6, 6), (0, 0)), mode="edge")), (i % 4 * 256, i // 4 * 256))
    A.save(OUT + "/kit_prop.webp", quality=88, method=6); json.dump({"kit_prop": dict(color="#ffffff", tex="kit_prop.webp", size=[16, 16], rough=.72)}, open(OUT + "/materials_prop.json", "w")); sys.exit()
import bpy, bmesh
MD, OUT = sys.argv[sys.argv.index("--") + 1:]; os.makedirs(OUT + "/prop", exist_ok=True); IDX = {}
for name, (model, rx, turn, height, wide, tr) in P.items():
    bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=sorted(glob.glob(f"{MD}/{model}/**/*.gltf", recursive=True))[0]); b = bmesh.new(); L = b.loops.layers.uv.new("uv")
    for o in bpy.data.objects:
        if o.type != "MESH" or not re.search(rx, re.sub(r"\.\d+$", "", o.name)): continue
        me = o.data; me.transform(o.matrix_world); uv = me.uv_layers[0].data; 
        for dx, p, V in [(dx, p, V) for dx in SHIFT.get((name, re.sub(r"\.\d+$", "", o.name)), (0,)) for V in [[b.verts.new((v.co[0] + dx, v.co[1], v.co[2])) for v in me.vertices]] for p in me.polygons]:
            try: f = b.faces.new([V[i] for i in p.vertices])
            except ValueError: continue
            f.smooth = True; a, c = tile(me.materials[p.material_index].name)
            for l, i in zip(f.loops, p.loop_indices): q = uv[i].uv; l[L].uv = (a / 4 + (IN + (q[0] % 1.0001) * (1 - 2 * IN)) / 4, c / 4 + (IN + ((1 - q[1]) % 1.0001) * (1 - 2 * IN)) / 4)
    X = np.array([v.co for v in b.verts]); lo, hi = X.min(0), X.max(0); k = height / (hi[2] - lo[2]); t = math.radians(turn); c, s = math.cos(t), math.sin(t)
    for v in b.verts: x, y, z = (v.co[0] - (lo[0] + hi[0]) / 2) * k, (v.co[1] - (lo[1] + hi[1]) / 2) * k, (v.co[2] - lo[2]) * k; v.co = (x * c - y * s, (x * s + y * c) * wide, z)
    me = bpy.data.meshes.new(name); b.to_mesh(me); b.free(); n = []
    for l, q in enumerate(tr):
        o = bpy.data.objects.new("o", me); bpy.context.scene.collection.objects.link(o); me.calc_loop_triangles(); d = o.modifiers.new("d", "DECIMATE"); d.ratio = min(1, q / len(me.loop_triangles)); d.use_collapse_triangulate = True; e = bpy.data.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get())); e.calc_loop_triangles(); T = np.array([t.loops for t in e.loop_triangles]).ravel(); VI = np.array([x.vertex_index for x in e.loops]); PP = np.array([x.co for x in e.vertices])[VI[T]]; fn = np.repeat(np.cross(PP[1::3] - PP[::3], PP[2::3] - PP[::3]), 3, 0); fn /= np.maximum(np.linalg.norm(fn, axis=1), 1e-12)[:, None]; N = np.array([x.vector for x in e.corner_normals])[T]; N = np.where((N * fn).sum(1)[:, None] < .7, fn, N); U = np.array([x.uv for x in e.uv_layers[0].data])[T]
        np.savez(f"{OUT}/prop/{name}_{l}.npz", mats=np.array(["kit_prop"]), P0=PP.astype(np.float32), N0=N.astype(np.float32), U0=(U * 16).astype(np.float32), C0=np.ones((len(PP), 3), np.float32)); n.append(len(PP) // 3); bpy.data.objects.remove(o)
    z = np.ptp(PP, 0) if 0 else np.ptp(np.array([v.co for v in me.vertices]), 0); IDX[name] = dict(size=[round(float(i), 2) for i in z], tris=n); print("PROP", name, IDX[name])
json.dump(IDX, open(OUT + "/prop/index.json", "w"))
