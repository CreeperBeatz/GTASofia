"""Builds meshes from gen/ (or the accepted copy of it, KS_GEN=accepted). Used by ./ks, the checker and the live site.
layer_* return plain Mesh objects (always fresh); the piece_* functions return packed meshes from the shared cache (ks/pack.py)."""
import os, sys, json, hashlib, importlib, importlib.util, traceback, glob, functools
from .data import D, DATA, ROOT, ground, rng, cell_box, surfaces
from .mesh import Mesh
from . import pack as PK
GEN = os.environ.get("KS_GEN", "gen")
if ROOT + "/" + GEN not in sys.path: sys.path.insert(0, ROOT + "/" + GEN)          # so "from parts.windows import window" works inside gen/
ARCH = ["panel", "tower", "brick", "modern", "office", "house", "retail", "public", "utility", "fallback"]
GROUND = ["terrain", "areas", "carriageway", "markings", "paths", "tram", "structures", "barriers"]
def mod(name):
    p = f"{ROOT}/{GEN}/{name.replace('.', '/')}.py"
    return importlib.import_module(name) if os.path.exists(p) else None
@functools.lru_cache(None)
def _ov(cell):
    p = f"{ROOT}/{GEN}/overrides/{cell}.json"; return json.load(open(p, encoding="utf-8")) if os.path.exists(p) else {}
ALLOWED = {"window": ("white", "brown", "dark"), "balcony": ("open", "glazed", "none", "mixed"), "roof": ("flat", "gabled", "hipped", "pyramidal", "skillion", "mansard")}   # values the styles know (docs/CONTRACT.md)
MEASURED = ("wall_color", "wall_color2", "roof", "roof_color", "balcony", "window", "shops", "insulated")
@functools.lru_cache(None)
def _facts(cell):
    """Facts read from street photos (work/facade-facts): wall colour, roof, balconies ... Only used where nobody has set a value by hand."""
    p = f"{ROOT}/{GEN}/facts/{cell}.json"; return json.load(open(p, encoding="utf-8")) if os.path.exists(p) else {}
def params(b):
    o = dict(_ov(b["cell"]).get(b["id"], {}))
    if os.path.exists(f"{ROOT}/{GEN}/landmarks/{b['id']}.py"): return o                     # a finished landmark keeps exactly what it has
    f = {k: v for k, v in (_facts(b["cell"]).get(b["id"]) or {}).items() if k not in ALLOWED or v in ALLOWED[k]}
    if not f: return o
    if b.get("photos"): return {**f, **o}                    # the agent of this place compared it with a real photo: its values win
    return {**o, **{k: v for k, v in f.items() if k in MEASURED}}   # otherwise measured beats guessed; type and height stay the agent's
@functools.lru_cache(None)
def _arch_of(bid):
    b = D.by_id[bid]; o = params(b).get("arch")
    if o in ARCH and mod("arch." + o): return o
    from .classify import arch
    return arch(b)
def arch_of(b): return _arch_of(b["id"])
def carve(m, b, lod, strict=False):
    """Opens the passages of roads that run through the building (ks/roads.py)."""
    if lod > 1: return m
    from . import roads
    if strict or not hasattr(roads, "carve"): return roads.carve(m, b, lod) if hasattr(roads, "carve") else m
    try: q = Mesh(); q.add(m); return roads.carve(q, b, lod)
    except Exception: traceback.print_exc(limit=-2); return m
def building(b, lod=0, strict=False):
    """One building. A broken module falls back to the plain block unless strict (the checker is strict)."""
    lm = mod("landmarks." + b["id"]); M = lm or mod("arch." + arch_of(b)) or mod("arch.fallback")
    for k, T in enumerate((M, mod("arch.fallback"))):
        m = Mesh()
        try: T.build(b, m, lod, rng(b["id"]), params(b)); m.cover(b["id"]); return carve(m, b, lod, strict)
        except Exception:
            if strict or k: raise
            traceback.print_exc(limit=-2)
def layer_buildings(cell, lod):
    m = Mesh()
    for b in D.in_cell("buildings", cell): m.add(building(b, lod))
    return m
@functools.lru_cache(None)
def ground_modules():
    """All ground modules, imported together: each one adds its classes to terrain.DONE when it is imported, so nothing may be built before."""
    out = {}
    for g in GROUND:
        try: M = mod("ground." + g)
        except Exception: traceback.print_exc(limit=-2); continue
        if M: out[g] = M
    return out
def layer_ground(cell, lod, only=None, strict=False):
    m = Mesh(); L = dict(ground_modules())
    if not only or "cells" in only: L["cells." + cell] = None                          # hand-made details of this one cell
    for g, M in L.items():
        if only and g not in only and not g.startswith("cells."): continue
        t = Mesh()
        try:
            if g.startswith("cells."):
                M = mod(g)
                if not hasattr(M, "build"): continue
            M.build(cell, t, lod); m.add(t)
        except Exception:
            if strict: raise
            print("ground", g, cell); traceback.print_exc(limit=-2)
    return m
def prop_modules(): return [os.path.basename(p)[:-3] for p in sorted(glob.glob(f"{ROOT}/{GEN}/props/*.py")) if not os.path.basename(p).startswith("_")]
def _placed(it, known):
    out = {}
    for k, x, y, z, rot, sc in it:
        if known(k): out.setdefault(k, []).append([round(float(x), 2), round(float(y), 2), round(float(z), 2), round(float(rot), 1), round(float(sc), 3)])
    return out
def place(p, cell):
    """One source of props in one cell: a props module, or 'cells' = gen/cells/CELL.py"""
    if p == "cells": M = mod("cells." + cell); return _placed(M.place(cell), lambda k: k.split("/")[0] in prop_modules() and k.split("/")[-1] in mod("props." + k.split("/")[0]).PROPS) if hasattr(M, "place") else {}
    M = mod("props." + p); return _placed(((f"{p}/{q[0]}", *q[1:]) for q in M.place(cell)), lambda k: k.split("/", 1)[1] in M.PROPS) if hasattr(M, "place") else {}
def layer_props(cell, only=None, strict=False):
    """{'module/name': [[x, y, z, rot_deg, scale], ...]}"""
    out = {}
    for p in [*prop_modules(), "cells"]:
        if only and p not in only: continue
        try:
            for k, v in place(p, cell).items(): out.setdefault(k, []).extend(v)
        except Exception:
            if strict: raise
            traceback.print_exc(limit=-2)
    return out
def prop(p, name, lod=0): m = Mesh(); mod("props." + p).PROPS[name](m, lod); return m

# ---------------------------------------------------------------- pieces: what the live builder caches
_clo = functools.lru_cache(None)(lambda rel: PK.closure(GEN, rel))
@functools.lru_cache(None)
def _cellver():
    """regions/rI_J/cellver.json {now, base, cells: {cell: version}, mt: {file: old mtime_ns}}: a change of the region's data that touches only the listed cells. Only valid while "now" is the hash of the present files"""
    try: v = json.load(open(DATA + "cellver.json"))
    except (OSError, ValueError): return None
    return v if v.get("now") == _data_hash() and v.get("base") else None
def data_version(cell=None):
    """Changes when this dataset's ground data was made anew (for this cell)."""
    v = _cellver(); return _data_hash() if not v else v["base"] + str(v.get("cells", {}).get(cell, ""))
@functools.lru_cache(None)
def _data_hash():
    return hashlib.md5("".join(PK.filehash(DATA + n) for n in ("roads.json", "areas.json", "lines.json", "points.json", "tram.json", "surfaces.pkl", "terrain.npy", "roadnet.pkl")).encode()).hexdigest()[:12]
@functools.lru_cache(None)
def _passage_key(bid):
    from . import roads
    try: return PK.filehash(roads.__file__) + PK.filehash(DATA + "roadnet.pkl") if roads._passage(bid) else ""
    except Exception: return ""
def key_building(b, lod):
    lm = "landmarks/" + b["id"] + ".py"; f = lm if os.path.exists(f"{ROOT}/{GEN}/{lm}") else f"arch/{arch_of(b)}.py"
    if not os.path.exists(f"{ROOT}/{GEN}/{f}"): f = "arch/fallback.py"
    return PK.key("b", lod, _clo(f), _passage_key(b["id"]) if lod < 2 else "", hashlib.md5(json.dumps([b, params(b)], sort_keys=True, default=str).encode()).hexdigest())
def key_ground(cell, g, lod):
    if g == "cells": return PK.key("c", cell, lod, _clo(f"cells/{cell}.py"), data_version(cell))
    x = ",".join(sorted(getattr(ground_modules().get("terrain"), "DONE", ()))) if g == "terrain" else ""
    return PK.key("g", cell, g, lod, _clo(f"ground/{g}.py"), data_version(cell), x)
def key_place(cell, p): return PK.key("i", cell, p, _clo(f"cells/{cell}.py") if p == "cells" else _clo(f"props/{p}.py"), data_version(cell))
def plan(cell):
    """Everything the cell consists of: {(kind, id, lod): cache key}"""
    o = {}
    for b in D.in_cell("buildings", cell):
        for l in (0, 1, 2): o["b", b["id"], l] = key_building(b, l)
    has = lambda d: os.path.exists(f"{ROOT}/{GEN}/{d}/{cell}.py")
    for g in [*ground_modules(), *(["cells"] if has("cells") else [])]:
        for l in (0, 1): o["g", g, l] = key_ground(cell, g, l)
    for p in [*prop_modules(), *(["cells"] if has("cells") else [])]: o["i", p, 0] = key_place(cell, p)
    return o
def make(cell, k, key, old=None):
    """Build one piece into the cache if it is not there. Returns an error text or None. A crash keeps the last good piece."""
    if PK.has(key): return None
    kind, i, lod = k; err = None
    try:
        if kind == "b": o = PK.pack(building(D.by_id[i], lod, strict=True))
        elif kind == "g":
            m = Mesh(); M = mod("cells." + cell) if i == "cells" else ground_modules()[i]
            if hasattr(M, "build"): M.build(cell, m, lod)
            o = PK.pack(m)
        else: o = place(i, cell)
    except Exception as e:
        f = traceback.extract_tb(e.__traceback__)[-1]; err = f"{type(e).__name__}: {e} ({os.path.basename(f.filename)}:{f.lineno})"
        if old and old != key and PK.has(old): PK.alias(key, old); return err
        try: o = PK.pack(building_fallback(D.by_id[i], lod)) if kind == "b" else {}
        except Exception: o = {}
    PK.put(key, o); return err
def building_fallback(b, lod): m = Mesh(); mod("arch.fallback").build(b, m, lod, rng(b["id"]), {}); return m
