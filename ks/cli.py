"""./ks COMMAND ...   info | list | shot | check | budget     (run ./ks --help)"""
import argparse, json, os, sys, math, base64, io, time, random, urllib.request, collections, re, inspect, hashlib, functools
import numpy as np
from .data import D, ROOT, ground, surfaces
from . import build as B
from .mesh import Mesh
OUT = ROOT + "/out"; PRE = ROOT.replace("/srv/krasno", ""); BUD = {0: 26000, 1: 1800, 2: 140}
def known(): return json.load(open(f"{ROOT}/{B.GEN}/materials.json"))
def glb(m, tag): os.makedirs(OUT + "/tmp", exist_ok=True); f = f"{OUT}/tmp/{tag}_{os.getpid()}.glb"; m.glb(f); return dict(url=PRE + f.replace(ROOT, ""))
def post(j):
    try: return json.load(urllib.request.urlopen(urllib.request.Request("http://127.0.0.1:8091/", json.dumps(j).encode()), timeout=200))
    except urllib.error.HTTPError as e: sys.exit("render failed: " + e.read().decode()[:1200])
def img(b): from PIL import Image; return Image.open(io.BytesIO(base64.b64decode(b)))
def save(pics, out, cols=2, labels=None):
    from PIL import Image, ImageDraw
    os.makedirs(os.path.dirname(os.path.abspath(out)), exist_ok=True); w, h = pics[0].size; n = math.ceil(len(pics) / cols); W = Image.new("RGB", (w * min(cols, len(pics)), h * n)); d = ImageDraw.Draw(W)
    for i, p in enumerate(pics):
        x, y = i % cols * w, i // cols * h; W.paste(p, (x, y))
        if labels: d.rectangle((x, y, x + 9 + 6.5 * len(labels[i]), y + 17), fill="#000"); d.text((x + 4, y + 3), labels[i], fill="#fff")
    W.save(out, quality=88)
def cams_for(lo, hi, e=None, b=None):
    c = [(lo[i] + hi[i]) / 2 for i in range(3)]; s = max(hi[0] - lo[0], hi[1] - lo[1], (hi[2] - lo[2]) * 1.2, 3); a = math.atan2(e["normal"][1], e["normal"][0]) if e else math.radians(-60); f = lambda t, k, z: [c[0] + math.cos(a + t) * s * k, c[1] + math.sin(a + t) * s * k, z]; out = dict(front=dict(**{"from": f(.12, 1.25, c[2] + s * .05)}, to=c, fov=45), corner=dict(**{"from": f(.75, 1.35, hi[2] + s * .28)}, to=c, fov=42), back=dict(**{"from": f(math.pi + .6, 1.35, hi[2] + s * .25)}, to=c, fov=42))
    if e and b: p, q = b["ring"][e["i"]], b["ring"][(e["i"] + 1) % len(b["ring"])]; mx, my = (p[0] + q[0]) / 2, (p[1] + q[1]) / 2; n, d = e["normal"], (-e["normal"][1], e["normal"][0]); x, y = mx + n[0] * 9 + d[0] * 5, my + n[1] * 9 + d[1] * 5; out["street"] = dict(**{"from": [x, y, ground(x, y) + 1.7]}, to=[mx - d[0] * 2, my - d[1] * 2, b.zg + 3.2], fov=68)
    else: out["close"] = dict(**{"from": f(.35, .7, c[2] + s * .1)}, to=c, fov=45)
    return out
CACHE = "/srv/krasno/work/.cache"
@functools.lru_cache(None)
def _sha(f): return hashlib.md5(open(f, "rb").read()).hexdigest() if os.path.exists(f) else "-"
@functools.lru_cache(None)
def _closure(rel):
    """Files of gen/ that a module needs, itself included."""
    seen, q = set(), [rel]
    while q:
        r = q.pop()
        if r in seen or not os.path.exists(f"{ROOT}/{B.GEN}/{r}"): continue
        seen.add(r)
        for a, b in re.findall(r"^\s*(?:from\s+([\w.]+)\s+import\s+([^\n#]+)|import\s+[^\n#]+)", src := open(f"{ROOT}/{B.GEN}/{r}", encoding="utf-8").read(), re.M):
            if a: q.append(a.replace(".", "/") + ".py"); q += [f"{a.replace('.', '/')}/{n.strip().split(' ')[0]}.py" for n in b.strip("() ").split(",")]
        for l in re.findall(r"^\s*import\s+([^\n#;]+)", src, re.M): q += [n.strip().split(" ")[0].replace(".", "/") + ".py" for n in l.split(",")]
    return tuple(sorted(seen))
@functools.lru_cache(None)
def _base(): return _sha(ROOT + "/ks/mesh.py") + "v2" + repr([(f, os.stat(D_DIR() + f).st_mtime_ns) for f in ("terrain.npy", "surfaces.pkl", "roadnet.pkl", "buildings.json", "roads.json") if os.path.exists(D_DIR() + f)]) + D_DIR()
def D_DIR(): from . import data; return data.DATA
def _key(*rels, extra=""): return hashlib.md5((_base() + extra + "".join(f + _sha(f"{ROOT}/{B.GEN}/{f}") for r in rels for f in _closure(r))).encode()).hexdigest()[:16]
def _part(a):
    """Builds one piece of a scene into the cache that all agents share."""
    k, c, lod, f, g = a; t0 = time.time(); lk = f + ".lock"
    while not os.path.exists(f):                                           # somebody else is building the same piece: wait for it
        try: os.close(os.open(lk, os.O_CREAT | os.O_EXCL)); break
        except FileExistsError:
            try: old = time.time() - os.path.getmtime(lk) > 90
            except OSError: continue
            if old:
                try: os.utime(lk); break
                except OSError: pass
            time.sleep(.15)
    if os.path.exists(f): return
    try: _make(k, c, lod, f, g)
    finally:
        try: os.remove(lk)
        except OSError: pass
def _make(k, c, lod, f, g):
    if k == "b": m = B.layer_buildings(c, lod)
    elif k == "g": [B.mod("ground." + x) for x in B.GROUND]; m = B.layer_ground(c, min(lod, 1), only=[g])
    elif k == "c": m = Mesh(); B.mod("cells." + c).build(c, m, min(lod, 1))
    else: m = B.prop(*c.split("/"), lod)
    tmp = f"{f}.{os.getpid()}"; m.glb(tmp); os.replace(tmp, f)
def scene(cells, lod=0, near=None):
    """Everything in the cells from the working copy. Pieces that any agent has already built with the same files come from the shared cache.
    near = cells shown in full detail; the others are background (lod 1)."""
    import multiprocessing as mp
    lod0 = lod; os.makedirs(CACHE, exist_ok=True); cells = [c for c in cells if c in D.cells]; F, J = [], []; U = lambda f: f.replace("/srv/krasno", "")
    G = [g for g in B.GROUND if B.mod("ground." + g)]; T = B.mod("ground.terrain"); done = ",".join(sorted(getattr(T, "DONE", [])))
    def put(k, c, g, key, **kw):
        lod = lod0 if near is None or k == "p" or c in near else max(lod0, 1); f = f"{CACHE}/{k}{g}_{c.replace('/', '-')}_{lod}_{key}.glb"; J.append((k, c, lod, f, g)); F.append(dict(url=U(f), **kw))
    for c in cells:
        A = sorted({f"landmarks/{b['id']}.py" if os.path.exists(f"{ROOT}/{B.GEN}/landmarks/{b['id']}.py") else f"arch/{B.arch_of(b)}.py" for b in D.in_cell("buildings", c)}); put("b", c, "", _key(*A, "arch/fallback.py", extra=_sha(f"{ROOT}/{B.GEN}/overrides/{c}.json") + _sha(ROOT + "/ks/classify.py")), ground=False)
        for g in G: put("g", c, g, _key(f"ground/{g}.py", extra=done if g == "terrain" else ""), ground=True)
        if os.path.exists(f"{ROOT}/{B.GEN}/cells/{c}.py"): put("c", c, "", _key(f"cells/{c}.py"), ground=False)
    pl = {}
    for c in cells:
        for k, L in props_of(c).items(): pl.setdefault(k, []).extend(L)
    for k, L in pl.items(): put("p", k, "", _key(f"props/{k.split('/')[0]}.py"), inst=L)
    J = [j for j in J if not os.path.exists(j[3])]
    if len(J) > 2:
        with mp.Pool(min(5, len(J))) as p: p.map(_part, J, 1)
    else: [_part(j) for j in J]
    for j in J:
        try: os.utime(j[3])
        except OSError: pass
    return F
def props_of(c):
    """Placements of one cell, cached too."""
    f = f"{CACHE}/i_{c}_{_key(*[f'props/{p}.py' for p in B.prop_modules()], f'cells/{c}.py')}.json"
    try: return json.load(open(f))
    except Exception: o = B.layer_props(c); t = f"{f}.{os.getpid()}"; json.dump(o, open(t, "w")); os.replace(t, f); return o
def around(x, y, r=170):
    X0, Y0, C = -1800, -1600, 200; return sorted({f"c{int((x + i - X0) // C):02d}_{int((y + j - Y0) // C):02d}" for i in (-r, 0, r) for j in (-r, 0, r)})
def cmd_shot(a):
    t = time.time(); w, h = map(int, a.size.split("x")); out = a.out or f"{OUT}/{(a.building or a.prop or a.part or a.cell or a.photo or 'view').replace('/', '-').replace('.jpg', '').split(',')[0]}.jpg"; J = dict(w=w, h=h, hour=a.hour, files=[], base=PRE + "/gen/"); lab, pics, tail = None, [], ""
    if a.building:
        ids = a.building.split(",")
        for i in ids:
            b = D.by_id[i]; m = B.building(b, a.lod, strict=True); lo, hi = m.bounds(); C = cams_for([*lo[:2], b.zg], hi, b.main_edge(), b); C = {a.view: C[a.view]} if a.view in C else C
            r = post(dict(J, files=[glb(m, i)], plane=b.zg - .02, cams=list(C.values()))); pics += map(img, r["out"]); lab = (lab or []) + [f"{i} {k} {B.arch_of(b)} {b['levels']}fl" for k in C]; tail += f"{i}: arch={B.arch_of(b)} tris={m.tris} size={[round(float(q), 1) for q in hi - lo]} photos={[p['file'] for p in b['photos'][:2]]}\n"
    elif a.part:
        m = Mesh(); B.mod("parts." + a.part).demo(m); lo, hi = m.bounds(); C = cams_for(lo, hi, dict(normal=[0, -1])); r = post(dict(J, files=[glb(m, "part")], plane=float(min(0, lo[2])) - .005, cams=list(C.values()))); pics = list(map(img, r["out"])); lab = [f"{k} {m.tris} tris" for k in C]
    elif a.prop:
        p, _, n = a.prop.partition("/"); N = [n] if n else list(B.mod("props." + p).PROPS)
        for n in N[:12]: m = B.prop(p, n, a.lod); lo, hi = m.bounds(); C = cams_for(lo, hi); C = C if len(N) == 1 else {"corner": C["corner"]}; f = glb(m, "prop"); r = post(dict(J, files=[f], plane=float(min(0, lo[2])) - .005, cams=list(C.values()))); pics += map(img, r["out"]); lab = (lab or []) + [f"{n} {k} {m.tris} tris" for k in C]
    elif a.photo:
        q = next(p for p in D.photos if p["file"].endswith(a.photo)); x, y = q["x"], q["y"]; z = ground(x, y) + 2.4; hd, pt = math.radians(q["heading"]), math.radians(q.get("pitch") or 0); to = [x + math.sin(hd) * 50, y + math.cos(hd) * 50, z + 50 * math.tan(pt)]; w, h = 960, 540; vf = math.degrees(2 * math.atan(math.tan(math.radians(q["fov"]) / 2) * 9 / 16)) if q["fov"] > 60 else q["fov"] * 9 / 16
        r = post(dict(J, w=w, h=h, files=scene(around(x, y, 190), 0, around(x, y, 45)), cams=[dict(**{"from": [x, y, z]}, to=to, fov=vf)])); from PIL import Image; pics = [Image.open(f"{ROOT}/{q['file']}").convert("RGB").resize((w, h)), img(r["out"][0])]; lab = ["real photo (reference only)", "our model, same camera"]; tail = "buildings in view: " + json.dumps(q["buildings"]) + "\n"
    else:
        if a.cell:
            x0, y0, x1, y1 = D.cells[a.cell]["bounds"]; x, y = (x0 + x1) / 2, (y0 + y1) / 2; z = ground(x, y); F = scene([a.cell] if a.view == "top" else around(x, y, 150) if a.context else [a.cell], 0, [a.cell]); C = {"aerial S": dict(**{"from": [x - 60, y - 210, z + 130]}, to=[x, y - 10, z], fov=50), "aerial N": dict(**{"from": [x + 70, y + 210, z + 130]}, to=[x, y + 10, z], fov=50), "top": dict(**{"from": [x, y - .5, z + 290]}, to=[x, y, z], fov=40)}
            import shapely; bx = shapely.box(x0 + 3, y0 + 3, x1 - 3, y1 - 3); S = []           # the two longest streets, seen from inside the cell
            for q in D.roads:
                if q["kind"] in ("primary", "secondary", "tertiary", "residential", "service", "unclassified", "living_street", "pedestrian") and len(q["pts"]) > 1 and not q["tunnel"]:
                    l = shapely.LineString(q["pts"])
                    if l.intersects(bx): S += [g for g in shapely.get_parts(l.intersection(bx)) if g.geom_type == "LineString" and g.length > 15]
            for k, g in enumerate(sorted(S, key=lambda g: -g.length)[:2]): p, q = g.coords[0], g.interpolate(min(g.length, 60)).coords[0]; C[f"street {k + 1}"] = dict(**{"from": [*p, ground(*p) + 1.75]}, to=[*q, ground(*q) + 3.2], fov=70)
            C = {k: v for k, v in C.items() if k.startswith(a.view)} if a.view and a.view != "all" else C
        else: x, y, *z = map(float, a.at.split(",")); u, v, *q = map(float, a.to.split(",")); F = scene(sorted(set(around(x, y, 120) + around(u, v, 150))), 0, around(x, y, 45) + (around(u, v, 30) if math.dist((x, y), (u, v)) < 130 else [])); C = {f"at {a.at}": dict(**{"from": [x, y, z[0] if z else ground(x, y) + 1.7]}, to=[u, v, q[0] if q else ground(u, v) + 4], fov=a.fov)}
        r = post(dict(J, files=F, cams=list(C.values()))); pics = list(map(img, r["out"])); lab = list(C); tail = f"tris in scene: {int(r['tris'])}\n"
    save(pics, out, 1 if a.photo else 2, lab); print(tail + f"saved {os.path.relpath(out, ROOT)} ({time.time() - t:.1f} s). Open it with the read tool and look at it."); [print("WARNING material not in gen/materials.json (shown magenta):", x) for x in r["missing"]]; [print("browser:", l[:200]) for l in r["log"]]
    for f in os.listdir(OUT + "/tmp") if os.path.isdir(OUT + "/tmp") else []:
        if f.endswith(f"_{os.getpid()}.glb"): os.remove(f"{OUT}/tmp/{f}")
def check_mesh(m, what, K, errs):
    import numpy as np
    for k, v in m.b.items():
        if k not in K: errs.append(f"{what}: material '{k}' is not in gen/materials.json")
        if not all(np.isfinite(p).all() and np.isfinite(u).all() for p, n, u, c in v): errs.append(f"{what}: NaN or infinite coordinates in '{k}'")
def check_building(a):
    bid, K = a; b = D.by_id[bid]; E, T = [], {}; t = time.time()
    for lod in (0, 1, 2):
        try: m = B.building(b, lod, strict=True)
        except Exception as e:
            import traceback; fr = [f for f in traceback.extract_tb(e.__traceback__) if "/" + B.GEN + "/" in f.filename][-1:]; E.append(f"lod{lod}: {type(e).__name__}: {e}" + (f" at {fr[0].filename.replace(ROOT + '/', '')}:{fr[0].lineno}: {fr[0].line}" if fr else "")); continue
        T[lod] = m.tris; check_mesh(m, f"lod{lod}", K, E)
        if not m.b: E.append(f"lod{lod}: empty mesh"); continue
        lo, hi = m.bounds(); x = [p[0] for p in b["ring"]]; y = [p[1] for p in b["ring"]]; over = max(min(x) - lo[0], hi[0] - max(x), min(y) - lo[1], hi[1] - max(y)); under = max(lo[0] - min(x), max(x) - hi[0], lo[1] - min(y), max(y) - hi[1]); lm = os.path.exists(f"{ROOT}/{B.GEN}/landmarks/{bid}.py"); top = max([b.z1] + [b.zg + p["height"] for p in b["parts"]])
        if over > (6 if lm else 2.6): E.append(f"lod{lod}: sticks out {over:.1f} m beyond the footprint (max 2.6)")
        if under > 1: E.append(f"lod{lod}: {under:.1f} m smaller than the footprint")
        if lo[2] > b["ground_min"] + .05 and not b["min_height"]: E.append(f"lod{lod}: floats {lo[2] - b['ground_min']:.2f} m above the lowest ground (start walls at b.z0)")
        ex = params_height(b)
        if ex is None and not lm and not (top - 1.5 <= hi[2] <= top + max(6.5, .35 * (top - b.zg) + 3.5)): E.append(f"lod{lod}: top is {hi[2] - b.zg:.1f} m above ground, data says {top - b.zg:.1f} m to the eaves")
        if m.tris > BUD[lod] * (4 if lm else 1) * max(1, b["area"] / 1500): E.append(f"lod{lod}: {m.tris} triangles, limit {int(BUD[lod] * (4 if lm else 1) * max(1, b['area'] / 1500))}")
        if lod == 2 and set(m.b) - {"flat"}: E.append("lod2 may only use material 'flat'")
    return bid, b["cell"], B.arch_of(b), T, E, time.time() - t
def check_details(c, K):
    """gen/cells/CELL.py: size, place, and nothing in the way of cars or inside buildings."""
    import numpy as np, shapely
    from . import roads as RO
    E, M = [], None
    try:
        M = B.mod("cells." + c); bx = D.cells[c]["bounds"]; near = shapely.box(*bx).buffer(30); lane = shapely.union_all([RO.line(r).buffer(r["width"] / 2 - .1, cap_style=2) for r in RO.drivable() if not r["tunnel"] and not r["bridge"] and RO.line(r).intersects(near)] or [shapely.Point(1e7, 1e7)]); hs = shapely.union_all([b.poly().buffer(-.3) for b in D.buildings if b.poly().intersects(near)] or [shapely.Point(1e7, 1e7)]); shapely.prepare(lane); shapely.prepare(hs)
        for lod, lim in ((0, 30000), (1, 2500)):
            if not hasattr(M, "build"): break
            m = Mesh(); M.build(c, m, lod); check_mesh(m, f"lod{lod}", K, E)
            if not m.b: continue
            if m.tris > lim: E.append(f"lod{lod}: {m.tris} triangles, limit {lim}")
            lo, hi = m.bounds()
            if lo[0] < bx[0] - 2 or lo[1] < bx[1] - 2 or hi[0] > bx[2] + 2 or hi[1] > bx[3] + 2: E.append(f"lod{lod}: geometry outside the cell")
            p = np.vstack([np.asarray(q[0]).reshape(-1, 3) for v in m.b.values() for q in v]); dz = p[:, 2] - ground(p[:, 0], p[:, 1]); low = p[(dz > .2) & (dz < 3.2)]; pt = shapely.points(low[:, 0], low[:, 1]); k = shapely.contains(lane, pt)
            if k.any(): q = low[k][0]; E.append(f"lod{lod}: {int(k.sum())} points stand in a traffic lane, e.g. at {q[0]:.1f},{q[1]:.1f}")
            k = shapely.contains(hs, pt)
            if k.sum() > 8: q = low[k][0]; E.append(f"lod{lod}: {int(k.sum())} points are inside a building, e.g. at {q[0]:.1f},{q[1]:.1f}")
            if (dz < -3).any(): E.append(f"lod{lod}: geometry more than 3 m under the ground")
        if hasattr(M, "place"):
            N = {f"{p}/{n}" for p in B.prop_modules() for n in B.mod("props." + p).PROPS}; L = list(M.place(c))
            if len(L) > 400: E.append(f"place: {len(L)} objects, limit 400")
            for n, x, y, *_ in L:
                if n not in N: E.append(f"place: unknown object '{n}' (use 'module/name', e.g. {sorted(N)[:3]})"); break
            for n, x, y, *_ in L:
                if n in N and not n.startswith("vehicles/") and lane.contains(shapely.Point(x, y)): E.append(f"place: {n} stands in a traffic lane at {x:.1f},{y:.1f}")
                if n in N and hs.contains(shapely.Point(x, y)): E.append(f"place: {n} is inside a building at {x:.1f},{y:.1f}")
    except Exception as e:
        import traceback; f = traceback.extract_tb(e.__traceback__)[-1]; E.append(f"{type(e).__name__}: {e} ({os.path.basename(f.filename)}:{f.lineno})")
    return [f"cells/{c}.py {x}" for x in E]
def pick_region(a):
    """Every place has its own region of the city data. Without a place (ks list, ks check --arch ...) the sample district in data/ is used."""
    if os.environ.get("KS_REGION"): return
    x = next((v.split(",")[0] for v in (getattr(a, "cell", None), getattr(a, "building", None), (getattr(a, "ids", None) or [None])[0]) if v), None)
    if getattr(a, "at", None): u, v = map(float, a.at.split(",")[:2]); x = f"c{int((u + 1800) // 200):02d}_{int((v + 1600) // 200):02d}"
    if getattr(a, "photo", None) and isinstance(a.photo, str): q = next((p for p in D.photos if p["file"].endswith(a.photo)), None); x = q and f"c{int((q['x'] + 1800) // 200):02d}_{int((q['y'] + 1600) // 200):02d}"; D.__dict__.clear()
    if not x: return
    from . import data
    try: reg, cell = data.locate(x, sample=False)
    except Exception: return
    if reg and os.path.exists(f"/srv/krasno/city/regions/{reg}/roads_done.json"): D.use(reg)
def params_height(b): return B.params(b).get("height")
def cmd_check(a):
    import multiprocessing as mp
    K = set(known()); bad = 0; t = time.time()
    if a.ground or a.all:
        for g in (a.ground or ",".join(B.GROUND)).split(","):
            if not B.mod("ground." + g): continue
            cs = [c for c in a.only.split(",") if c in D.cells] if getattr(a, "only", None) else list(D.cells) if a.all or a.full else random.Random(1).sample([c for c in D.cells if D.cells[c]["in_district"] > 12], 16)
            with mp.Pool(6) as p: R = p.map(_cg, [(c, g, K) for c in cs], 1)
            e = [x for r in R for x in r[1]]; bad += len(e); print(f"ground.{g}: {len(cs)} cells, {sum(r[2] for r in R) // len(cs)} tris/cell lod0, slowest {max(r[3] for r in R):.1f} s, {len(e)} errors"); [print("  ", x) for x in e[:12]]
            if not os.environ.get("KS_REGION") and not a.all:                        # the same module on hills, in Mladost and at the edge of the city
                import subprocess
                for rg, cl in (("r4_1", "c42_12,c45_14"), ("r-1_-2", "c-2_-11,c-4_-13"), ("r5_0", "c52_04,c55_06")):
                    q = subprocess.run([sys.executable, "-W", "ignore", "-m", "ks.cli", "check", "--ground", g, "--only", cl], env=dict(os.environ, KS_REGION=rg), capture_output=True, text=True); x = [l for l in q.stdout.splitlines() if l.startswith("   ")]
                    if q.returncode: bad += max(1, len(x)); print(f"  elsewhere in Sofia ({rg}; look with ks shot --cell=NAME --context --view aerial):"); [print("  ", l) for l in x[:8] or q.stderr.splitlines()[-2:]]
    if a.props or a.all:
        for p in (a.props.split(",") if a.props else B.prop_modules()):
            M = B.mod("props." + p); E = []
            for n in M.PROPS:
                T = []
                for l in (0, 1, 2):
                    try: m = B.prop(p, n, l); check_mesh(m, f"{n} lod{l}", K, E); T.append(m.tris)
                    except Exception as e: E.append(f"{n} lod{l}: {type(e).__name__}: {e}")
                lim = getattr(M, "BUDGET", {}).get(n, (2500, 400, 24))
                if len(T) == 3 and any(x > y for x, y in zip(T, lim)): E.append(f"{n}: triangles {T}, limit {lim}")
            with mp.Pool(6) as q: R = q.map(_cp, [(c, p) for c in D.cells], 4)
            N = collections.Counter(); [N.update(r[1]) for r in R]; E += [r[2] for r in R if r[2]]; bad += len(E); print(f"props.{p}: placed {dict(N)}, {len(E)} errors"); [print("  ", x) for x in E[:12]]
    if a.part:
        m = Mesh(); E = []
        try: B.mod("parts." + a.part).demo(m); check_mesh(m, "demo", K, E); m.b or E.append("demo(m) draws nothing")
        except Exception as e: E.append(f"demo: {type(e).__name__}: {e}")
        bad += len(E); print(f"part {a.part}: demo {m.tris} triangles"); [print("  ", x) for x in E]; a.sample = a.sample or 90
    if a.cell:
        cs = [c for c in a.cell.split(",") if os.path.exists(f"{ROOT}/{B.GEN}/cells/{c}.py")]
        for c in cs: e = check_details(c, K); bad += len(e); print(f"details of {c}: {len(e)} errors"); [print("  ", x) for x in e[:8]]
    if a.building or a.cell or a.arch or a.all or a.sample:
        L = [D.by_id[i] for i in a.building.split(",")] if a.building else [b for c in a.cell.split(",") for b in D.in_cell("buildings", c)] if a.cell else [b for b in D.buildings if not a.arch or B.arch_of(b) == a.arch and not os.path.exists(f"{ROOT}/{B.GEN}/landmarks/{b['id']}.py")]
        if a.sample: random.Random(3).shuffle(L); L = L[:a.sample]
        if a.arch and not L: bad += 1; print("no building uses this archetype")
        with mp.Pool(8) as p: R = p.map(check_building, [(b["id"], K) for b in L], 4)
        E = [(r, e) for r in R for e in r[4]]
        if a.part or a.cell:                                          # judge only what the owner can fix: own part file, or crashes caused by overrides
            own = [(r, e) for r, e in E if (f"parts/{a.part}.py" in e if a.part else "Error" in e or "NaN" in e)]; n_o = len(E) - len(own); E = own
            if n_o: print(f"(ignored {n_o} size/limit problems that belong to other modules)")
        bad += len(E); n = max(1, len(R)); print(f"buildings: {len(R)} checked, {len({r[0] for r, _ in E})} with errors, mean tris lod0/1/2 = {[sum(r[3].get(l, 0) for r in R) // n for l in (0, 1, 2)]}, slowest {max((r[5], r[0]) for r in R) if R else 0}"); print("archetypes:", dict(collections.Counter(r[2] for r in R)))
        g = collections.defaultdict(list); [g[re.sub(r"-?\d+(\.\d+)?", "#", e)].append((r[0], e)) for r, e in E]; [print(f"   {len(v)}x  {v[0][1]}   e.g. {', '.join(x[0] for x in v[:5])}") for v in sorted(g.values(), key=len, reverse=True)[:15]]
    print(f"{'FAILED: ' + str(bad) + ' errors' if bad else 'CHECK OK'} ({time.time() - t:.0f} s)"); sys.exit(bool(bad))
def _cg(a):
    c, g, K = a; E, t, n = [], time.time(), 0
    for lod in (0, 1):
        try:
            m = Mesh(); B.mod("ground." + g).build(c, m, lod); check_mesh(m, f"{c} lod{lod}", K, E); n = n or m.tris; lo, hi = m.bounds(); b = D.cells[c]["bounds"]
            if m.b and g not in ("tram", "structures", "barriers") and (lo[0] < b[0] - 1.5 or lo[1] < b[1] - 1.5 or hi[0] > b[2] + 1.5 or hi[1] > b[3] + 1.5): E.append(f"{c} lod{lod}: geometry outside the cell")
            for k, v in (m.b.items() if g != "structures" else ()):                 # heights are absolute in this frame; offsets mixed with heights make walls or holes where the ground is not near 0
                Q = np.concatenate([np.asarray(x[0]).reshape(-1, 3) for x in v]); Q = Q[np.linspace(0, len(Q) - 1, min(len(Q), 1500)).astype(int)]; d = Q[:, 2] - np.array([ground(*q[:2]) for q in Q])
                if d.max() > 11 or d.min() < -11: q = Q[d.argmax() if d.max() > 11 else d.argmin()]; E.append(f"{c} lod{lod}: {k if isinstance(k, str) else k[0]} stands {d.max():.0f} m above / {-d.min():.0f} m below the terrain near x {q[0]:.0f}, y {q[1]:.0f}: use ground(x, y) + offset")
        except Exception as e:
            import traceback; f = traceback.extract_tb(e.__traceback__)[-1]; E.append(f"{c} lod{lod}: {type(e).__name__}: {e} ({os.path.basename(f.filename)}:{f.lineno})")
    return c, E, n, time.time() - t
def _cp(a):
    try: r = B.layer_props(a[0], only=[a[1]], strict=True); return a[0], {k.split("/")[1]: len(v) for k, v in r.items()}, None
    except Exception as e: return a[0], {}, f"{a[0]}: {type(e).__name__}: {e}"
def cmd_info(a):
    for i in a.ids:
        if i in D.by_id: b = D.by_id[i]; print(json.dumps({**{k: v for k, v in b.items() if v not in (None, [], {}, "") and k not in ("tags",)}, "arch_now": B.arch_of(b), "params": B.params(b), "tags": b["tags"]}, ensure_ascii=False))
        elif i in D.cells: print(i, D.cells[i]); [print(f"  {b['id']:>13} {B.arch_of(b):9} {b['kind']:12} {b['levels']:>2}fl {b['height']:>5} m {b['area']:>7} m2 {'photo' if b['photos'] else '':5} {b['name'] or ''} {b['addr'] or ''}") for b in D.in_cell("buildings", i)]
def cmd_list(a):
    L = [b for b in D.buildings if (not a.arch or B.arch_of(b) == a.arch) and (not a.kind or b["kind"] == a.kind) and b["levels"] >= a.min_levels and b["area"] >= a.min_area and (not a.photo or b["photos"])]; print(len(L), "match"); random.Random(a.seed).shuffle(L); [print(f"{b['id']:>13} {b['cell']} {B.arch_of(b):9} {b['kind']:12} {b['levels']:>2}fl {b['area']:>7} m2 box {b['box']} year {b['year_est']} {'PHOTO ' + b['photos'][0]['file'] if b['photos'] else ''} {b['name'] or ''} {b['addr'] or ''}") for b in L[:a.n]]
def cmd_web(a):
    from playwright.sync_api import sync_playwright
    os.makedirs(OUT, exist_ok=True); out = a.out or OUT + "/web.jpg"
    with sync_playwright() as p:
        b = p.chromium.launch(args=["--use-angle=vulkan", "--enable-features=Vulkan", "--disable-vulkan-surface", "--ignore-gpu-blocklist", "--enable-gpu"]); g = b.new_page(viewport=dict(width=a.width, height=int(a.width * .6))); L = []; g.on("console", lambda m: L.append(m.text) if m.type == "error" else None); g.on("pageerror", lambda e: L.append("UNCAUGHT " + str(e)))
        g.goto(f"http://127.0.0.1:8091{PRE}/web/index.html?" + "&".join(filter(None, [a.cam and "cam=" + a.cam, a.walk and "walk=1", a.hour and f"hour={a.hour}"]))); t = time.time()
        try: g.wait_for_function("window.ks && window.ksFrames > 20", timeout=40000); time.sleep(1.5); g.wait_for_function("!window.ks.world.busy", timeout=40000)
        except Exception: L.append("page did not start or tiles never finished loading")
        if a.eval: print("eval:", json.dumps(g.evaluate(a.eval))[:1500]); time.sleep(a.wait)
        n = g.evaluate("window.ksFrames || 0"); time.sleep(2); fps = (g.evaluate("window.ksFrames || 0") - n) / 2; i = g.evaluate("window.ks ? ({calls: ks.renderer.info.render.calls, tris: ks.renderer.info.render.triangles, textures: ks.renderer.info.memory.textures}) : null"); g.screenshot(path=out, type="jpeg", quality=88); b.close()
    L = [l for l in dict.fromkeys(L) if "progress.json" not in l and "favicon" not in l and "404" not in l]; print(f"{fps:.0f} fps, {i}, saved {out}"); [print("ERROR", l[:400]) for l in L[:10]]; ok = fps > 12 and not L; print("CHECK OK" if ok else "FAILED: errors above or too slow (needs more than 12 fps on this busy server)"); sys.exit(not ok)
def main():
    p = argparse.ArgumentParser(prog="./ks"); s = p.add_subparsers(dest="c", required=True); q = s.add_parser("shot", help="render and save a picture"); [q.add_argument("--" + k) for k in ("building", "prop", "part", "cell", "photo", "at", "to", "out", "view")]; q.add_argument("--lod", type=int, default=0); q.add_argument("--hour", type=float, default=14.5); q.add_argument("--fov", type=float, default=65); q.add_argument("--size", default="800x560"); q.add_argument("--context", action="store_true")
    q = s.add_parser("check", help="automatic checks"); [q.add_argument("--" + k) for k in ("building", "cell", "arch", "ground", "props", "part")]; q.add_argument("--sample", type=int, default=0); q.add_argument("--all", action="store_true"); q.add_argument("--full", action="store_true"); q.add_argument("--only"); q = s.add_parser("info", help="data of buildings or cells"); q.add_argument("ids", nargs="+"); q = s.add_parser("list", help="find buildings"); q.add_argument("--arch"); q.add_argument("--kind"); q.add_argument("-n", type=int, default=15); q.add_argument("--min-levels", type=int, default=0); q.add_argument("--min-area", type=float, default=0); q.add_argument("--photo", action="store_true"); q.add_argument("--seed", type=int, default=0); q = s.add_parser("web", help="open the website from your working copy, take a picture, report errors and speed"); [q.add_argument("--" + k) for k in ("cam", "out", "eval")]; q.add_argument("--walk", action="store_true"); q.add_argument("--hour", type=float); q.add_argument("--wait", type=float, default=1); q.add_argument("--width", type=int, default=1280); a = p.parse_args(); pick_region(a); globals()["cmd_" + a.c](a)
if __name__ == "__main__": main()
