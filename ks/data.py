"""Read-only access to the model's data. `from ks import D, ground, rng`. Frame: x east, y north, z up, metres.
One process works in one dataset: data/ (Krasno Selo sample, default) or one 2 km region of the city: env KS_REGION=r3_2, or D.use("r3_2") before anything is loaded. See docs/DATA.md."""
import json, os, re, zlib, functools, random, math, gc, pickle
import numpy as np
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); GRID0 = (-1800, -1600)
CITY = os.environ.get("KS_CITY") or os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.realpath(__file__)))), "city")
class _Dir(str):                                                       # DATA + "file": always the folder of the dataset in use, also where DATA was imported before D.use()
    path = ""
    def __add__(s, o): return _Dir.path + o
    def __str__(s): return _Dir.path
    def __format__(s, f): return format(_Dir.path, f)
    def __fspath__(s): return _Dir.path
def _folder(region): return f"{CITY}/regions/{region}/" if region else ROOT + "/data/"
_Dir.path = _folder(os.environ.get("KS_REGION")); DATA = _Dir(_Dir.path)
def _load(n, folder=None):
    """A data file, through a pickle in .pkl/ beside it (3-4 x faster). A missing, old or unwritable pickle is no problem: the JSON counts."""
    p = (folder or _Dir.path) + n; st = os.stat(p); key = (st.st_mtime_ns, st.st_size); q = f"{os.path.dirname(p)}/.pkl/{n}.pkl"; on = gc.isenabled(); gc.disable()
    try:
        try:
            with open(q, "rb") as f:
                if pickle.load(f) == key: return pickle.load(f)
        except Exception: pass
        with open(p, encoding="utf-8") as f: v = json.load(f)
        if st.st_size > 20000:
            t = f"{q}.{os.getpid()}"
            try:
                os.makedirs(os.path.dirname(q), exist_ok=True)
                with open(t, "wb") as f: pickle.dump(key, f); pickle.dump(v, f, protocol=5)
                os.replace(t, q)
            except OSError: pass
        return v
    finally:
        if on: gc.enable()
def cell_xy(cell):
    """Column and row of a cell name (both may be negative)."""
    m = re.fullmatch(r"c(-?\d+)_(-?\d+)", cell); return int(m[1]), int(m[2])
def cell_at(x, y): return f"c{math.floor((x - GRID0[0]) / 200):02d}_{math.floor((y - GRID0[1]) / 200):02d}"
def region_of(cell):
    c, r = cell_xy(cell); return f"r{c // 10}_{r // 10}"
@functools.lru_cache(None)
def _sample():                                                         # building id -> cell and cells of project/data, without touching D
    try: return {b["id"]: b["cell"] for b in _load("buildings.json", ROOT + "/data/")}, set(_load("cells.json", ROOT + "/data/"))
    except OSError: return {}, set()
def locate(x, sample=True):
    """Building id or cell name -> (region, cell). region None = the Krasno Selo sample project/data, which comes first; sample=False always names the city region. (None, None) if unknown."""
    if re.fullmatch(r"c-?\d+_-?\d+", x): return (None if sample and x in _sample()[1] else region_of(x)), x
    if sample and x in _sample()[0]: return None, _sample()[0][x]
    import sqlite3
    try:
        c = sqlite3.connect(f"file:{CITY}/ids.sqlite?mode=ro", uri=True); r = c.execute("select region, cell from ids where id=?", (x,)).fetchone(); c.close()
    except sqlite3.Error: r = None
    return r or (None, None)

class Building(dict):
    """A building record (see docs/DATA.md). Attribute access: b.id, b.ring, b.holes, b.height, b.levels, b.edges ..."""
    __getattr__ = dict.get
    @property
    def z0(b): return b["ground_min"] - .3 + (b["min_height"] or 0)      # bottom of the walls (below ground on purpose)
    @property
    def zg(b): return b["ground_max"] + (b["min_height"] or 0)            # ground-floor level
    @property
    def z1(b): return b.zg + b["height"] - (b["min_height"] or 0)         # eaves / top of the flat roof slab
    @property
    def storey(b): return max(2.5, min(4.5, (b.z1 - b.zg) / max(1, b["levels"])))
    def poly(b):
        from shapely.geometry import Polygon
        return Polygon(b["ring"], b["holes"])
    def main_edge(b):
        """Edge record that most likely faces the street (long, free, close to a road)."""
        e = [e for e in b["edges"] if e["party"] < .5] or b["edges"]
        return max(e, key=lambda e: e["len"] * (2.2 if e.get("road_dist", 99) < 20 else 1.4 if "road_dist" in e else 1))

class _D:
    region = os.environ.get("KS_REGION") or None
    def use(s, region):
        """Choose the dataset: a region name, or None for project/data. Call it before anything is loaded."""
        region = region or None
        if region != s.region and s.__dict__: raise RuntimeError(f"D.use({region!r}): data of {s.region or 'project/data'} is already loaded in this process")
        if not os.path.isdir(_folder(region)): raise FileNotFoundError(f"no data for region {region}: {_folder(region)}")
        _D.region = region; _Dir.path = _folder(region); return s
    @functools.cached_property
    def buildings(s): return [Building(b) for b in _load("buildings.json")]
    @functools.cached_property
    def by_id(s): return {b["id"]: b for b in s.buildings}
    def __getattr__(s, n):
        if n in ("roads", "areas", "lines", "points", "tram", "photos", "cells", "meta", "district"):
            v = _load(n + ".json"); setattr(s, n, v); return v
        raise AttributeError(n)
    @functools.cached_property
    def terrain(s): return np.load(DATA + "terrain.npy")
    def in_cell(s, name, cell):
        """Records of buildings/roads/areas/lines whose centre lies in the cell."""
        c = s.__dict__.setdefault("_idx", {}).get(name)
        if c is None:
            c = {}
            for r in getattr(s, name): c.setdefault(r["cell"], []).append(r)
            s._idx[name] = c
        return c.get(cell, [])
D = _D()
def surfaces(cell):
    """{class: shapely geometry}: the cell's ground split into areas that do not overlap and leave no gaps.
    building, cut, carriageway, tram_bed, water, steps, cycleway, pavement, path_paved, path_unpaved, parking, pitch, playground, flowerbed, wood, grass, bare, industrial, yard"""
    import pickle
    if "_sf" not in D.__dict__: D._sf = pickle.load(open(DATA + "surfaces.pkl", "rb"))
    return D._sf.get(cell, {})

def ground(x, y):
    """Terrain height z at x, y (scalars or arrays). Bilinear, same surface the terrain mesh uses."""
    t = D.meta["terrain"]; Z = D.terrain; sc = np.isscalar(x)
    u = np.clip((np.asarray(x, float) - t["x0"]) / t["step"], 0, t["cols"] - 1.001); v = np.clip((np.asarray(y, float) - t["y0"]) / t["step"], 0, t["rows"] - 1.001)
    i, j = u.astype(int), v.astype(int); a, b = u - i, v - j
    r = (Z[j, i] * (1 - a) + Z[j, i + 1] * a) * (1 - b) + (Z[j + 1, i] * (1 - a) + Z[j + 1, i + 1] * a) * b
    return float(r) if sc else r
def rng(*key):
    """Deterministic random generator: rng(b.id), rng(b.id, 'balcony'). Never use the global random module."""
    return random.Random(zlib.crc32("|".join(map(str, key)).encode()))
def cell_box(cell):
    from shapely.geometry import box
    if cell in D.cells: return box(*D.cells[cell]["bounds"])
    c, r = cell_xy(cell); x, y = GRID0[0] + 200 * c, GRID0[1] + 200 * r; return box(x, y, x + 200, y + 200)
