"""The whole city: raw open data -> /srv/krasno/city (see docs/DATA.md, docs/CITY.md). Run as krasno, steps in this order:
  prep_city.py osm        OpenStreetMap extract -> city/work/osm.pkl (once per new extract)
  prep_city.py extent     which 200 m cells belong to the city -> city/index.json (bounds, cells), city/work/extent.pkl
  prep_city.py terrain    2 m terrain of the whole city -> city/work/terrain.npy. Best source wins by itself: raw/ds656.zip (1 m DTM) when it is there, else heights at 1.4 million tree trunks + GEDTM30
  prep_city.py build      every record once for the whole city, then regions/rI_J/*.json + terrain.npy, ids.sqlite, areas.json
  prep_city.py surfaces   regions/rI_J/surfaces.pkl
  prep_city.py far        far_terrain.npy + json (60 x 60 km)
  prep_city.py all        terrain, build, surfaces (the swap to a better terrain is this one command)
then tools/prep_roads.py --city /srv/krasno/city (roads builder) and tools/prep_city_landmarks.py.
Records are made once for the city and then copied into every region they touch, so both sides of a border always agree."""
import sys, os, json, math, re, time, pickle, gc, collections, sqlite3, multiprocessing as mp
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
os.environ.setdefault("OPENBLAS_NUM_THREADS", "1"); os.environ.setdefault("OMP_NUM_THREADS", "1")
import numpy as np, pyproj, shapely
from shapely.geometry import Polygon, LineString, Point, shape, box
from shapely.ops import unary_union, polygonize
from shapely.strtree import STRtree
CITY, RAW, SAMPLE = os.environ.get("KS_CITY", "/srv/krasno/city"), "/srv/krasno/raw", "/srv/krasno/project/data"
WK, SP = CITY + "/work", RAW + "/city"; JOBS = int(os.environ.get("JOBS", 4))
LAT0, LON0, Z0, CELL, RS, HALO, STEP = 42.6775, 23.2885, 580.0, 200, 2000, 300, 2; GX0, GY0 = -1800, -1600
CRS = f"+proj=tmerc +lat_0={LAT0} +lon_0={LON0} +k=1 +x_0=0 +y_0=0 +ellps=WGS84 +units=m +no_defs"
fwd = pyproj.Transformer.from_crs(4326, CRS, always_xy=True).transform; f7801 = pyproj.Transformer.from_crs(7801, CRS, always_xy=True).transform
R = lambda v, n=2: round(float(v), n); T0 = time.time()
def log(*a): print(f"[{time.time() - T0:5.0f}s]", *a, flush=True)
def loc(g): return shapely.transform(g, lambda a: np.column_stack(fwd(a[:, 0], a[:, 1])))
def num(s):
    m = re.search(r"-?\d+(?:[.,]\d+)?", str(s or "")); return float(m.group().replace(",", ".")) if m else None
def cell(x, y): return f"c{math.floor((x - GX0) / CELL):02d}_{math.floor((y - GY0) / CELL):02d}"
def cbox(c): i, j = map(int, re.fullmatch(r"c(-?\d+)_(-?\d+)", c).groups()); x, y = GX0 + i * CELL, GY0 + j * CELL; return [x, y, x + CELL, y + CELL]
def reg(c): i, j = map(int, re.fullmatch(r"c(-?\d+)_(-?\d+)", c).groups()); return f"r{i // 10}_{j // 10}"
def rbox(r): i, j = map(int, re.fullmatch(r"r(-?\d+)_(-?\d+)", r).groups()); x, y = GX0 + i * RS, GY0 + j * RS; return [x, y, x + RS, y + RS]
def save(p, o):
    os.makedirs(os.path.dirname(p), exist_ok=True); t = f"{p}.{os.getpid()}"
    with open(t, "wb") as f: pickle.dump(o, f, protocol=5)
    os.replace(t, p)
def load(p):
    gc.disable(); o = pickle.load(open(p, "rb")); gc.enable(); return o
def dumpj(p, o):
    t = f"{p}.{os.getpid()}"
    with open(t, "w", encoding="utf-8") as f: json.dump(o, f, ensure_ascii=False, separators=(",", ":"))
    os.replace(t, p)
def feats(p): return json.load(open(p, encoding="utf-8"))["features"]
def pool(f, L, chunk=1):
    """Forked workers: they see all module globals without copying."""
    gc.collect(); gc.freeze()
    with mp.get_context("fork").Pool(JOBS) as P: yield from P.imap(f, L, chunk)

# ================================================================ OpenStreetMap
def step_osm():
    import xml.etree.ElementTree as ET, subprocess
    x = SP + "/sofia.osm"; subprocess.run(["osmium", "cat", "-O", SP + "/sofia.osm.pbf", "-o", x], check=True); nodes, ways, rels, NT = [], {}, {}, {}
    for _, e in ET.iterparse(x):
        if e.tag in ("node", "way", "relation"):
            tg = {t.get("k"): t.get("v") for t in e.findall("tag")}; i = int(e.get("id"))
            if e.tag == "node":
                nodes.append((i, float(e.get("lon")), float(e.get("lat"))))
                if tg: NT[i] = tg
            elif e.tag == "way": ways[i] = ([int(n.get("ref")) for n in e.findall("nd")], tg)
            else: rels[i] = ([(m.get("type"), int(m.get("ref")), m.get("role")) for m in e.findall("member")], tg)
            e.clear()
    a = np.array([n[1:] for n in nodes]); px, py = fwd(a[:, 0], a[:, 1]); save(WK + "/osm.pkl", dict(ids=np.array([n[0] for n in nodes]), x=px, y=py, NT=NT, ways=ways, rels=rels)); os.remove(x); log("nodes", len(nodes), "ways", len(ways), "relations", len(rels))
class Osm:
    def __init__(s):
        o = load(WK + "/osm.pkl"); s.P = dict(zip(o["ids"].tolist(), zip(o["x"].tolist(), o["y"].tolist()))); s.NT, s.ways, s.rels = o["NT"], o["ways"], o["rels"]
    def pts(s, w): return [s.P[n] for n in s.ways[w][0] if n in s.P]
    def way(s, w):
        p = s.pts(w)
        if len(p) < 4 or s.ways[w][0][0] != s.ways[w][0][-1]: return None
        g = Polygon(p); g = g if g.is_valid else g.buffer(0); return g if g.area > .5 else None
    def rel(s, r):
        lines = {"outer": [], "inner": []}
        for t, ref, role in s.rels[r][0]:
            if t == "way" and ref in s.ways and role in ("outer", "inner", "outline", ""): lines["inner" if role == "inner" else "outer"].append(s.pts(ref))
        f = lambda L: unary_union([p for p in polygonize(unary_union([LineString(l) for l in L if len(l) > 1]))]) if L else Polygon()
        o = f(lines["outer"]); g = o.difference(f(lines["inner"])) if not o.is_empty else o; return g if g.area > .5 else None
    def geom(s, k, i): return s.way(i) if k == "w" else s.rel(i)
def polys(g): return [] if g is None or g.is_empty else [g] if g.geom_type == "Polygon" else [p for p in getattr(g, "geoms", []) if p.geom_type == "Polygon"]
ring = lambda c: [[R(x), R(y)] for x, y in list(c)[:-1]]
def pj(p): p = shapely.geometry.polygon.orient(p, 1); return dict(ring=ring(p.exterior.coords), holes=[q for q in (ring(h.coords) for h in p.interiors) if len(set(map(tuple, q))) > 2])

# ================================================================ extent
def step_extent():
    """Official building boundary of the city of Sofia (Sofiaplan) + everything inside the Ring Road + 250 m beyond it. Whole 200 m cells; no holes."""
    O = Osm(); b = loc(shape(feats(SP + "/sp/boundary_city.geojson")[0]["geometry"])).buffer(0)
    u = unary_union([LineString(O.pts(i)).buffer(60) for i, (_, t) in O.ways.items() if t.get("highway") in ("motorway", "trunk", "primary", "secondary") and (t.get("name") == "Околовръстен път" or "18" in t.get("ref", "").split(";")) and len(O.pts(i)) > 1])
    big = max(getattr(u, "geoms", [u]), key=lambda g: g.area); inner = max((Polygon(h) for h in big.interiors), key=lambda p: p.area); ext = unary_union([b, inner.buffer(310)]); ext = Polygon(max(polys(ext), key=lambda p: p.area).exterior)
    x0, y0, x1, y1 = [math.floor(v / CELL) for v in ext.bounds]; on = {(i, j) for i in range(x0 - 1, x1 + 2) for j in range(y0 - 1, y1 + 2) if box(i * CELL, j * CELL, (i + 1) * CELL, (j + 1) * CELL).intersection(ext).area > 8000}
    ks = json.load(open(SAMPLE + "/cells.json")); on |= {(int(v["bounds"][0] // CELL), int(v["bounds"][1] // CELL)) for v in ks.values()}; cells = sorted(cell(i * CELL + 1, j * CELL + 1) for i, j in on); regs = collections.defaultdict(list)
    for c in cells: regs[reg(c)].append(c)
    P = unary_union([box(*cbox(c)) for c in cells]); log("boundary km2", R(b.area / 1e6, 1), "inside the ring", R(inner.area / 1e6, 1), "cells", len(cells), "=", R(len(cells) * .04, 1), "km2, regions", len(regs), "bounds", P.bounds)
    save(WK + "/extent.pkl", dict(cells=cells, regions=dict(regs), poly=P, boundary=b, ring=inner)); dumpj(WK + "/extent.geojson", dict(type="FeatureCollection", features=[dict(type="Feature", properties=dict(name=n), geometry=shapely.geometry.mapping(g)) for n, g in (("cells", P), ("building boundary", b), ("ring road", inner))]))

# ================================================================ terrain
def lattice(E):
    B = np.array([rbox(r) for r in E["regions"]]); x0, y0 = B[:, 0].min() - HALO, B[:, 1].min() - HALO; return int(x0), int(y0), int((B[:, 2].max() + HALO - x0) // STEP) + 1, int((B[:, 3].max() + HALO - y0) // STEP) + 1
def warp(path, x0, y0, w, h, step, crs=None, resampling="bilinear", scale=1):
    import rasterio; from rasterio.warp import reproject, Resampling; from rasterio.transform import from_origin
    with rasterio.open(path) as s:
        o = np.full((h, w), np.nan, "float32"); reproject(rasterio.band(s, 1), o, src_crs=crs or s.crs, dst_crs=CRS, dst_transform=from_origin(x0 - step / 2, y0 + (h - 1) * step + step / 2, step, step), dst_nodata=np.nan, resampling=Resampling[resampling], num_threads=4); return o[::-1] * scale
def _tin(a):
    from scipy.interpolate import LinearNDInterpolator
    i, j = a; x0, y0, W, H = G["lat"]; n = 500; i1, j1 = min(W, i + n), min(H, j + n); X, Y = x0 + STEP * np.arange(i, i1), y0 + STEP * np.arange(j, j1); m = 260; t = G["pt"]; k = t.query(box(X[0] - m, Y[0] - m, X[-1] + m, Y[-1] + m)); p = G["p"][k]
    c = p[:, :2].mean(0); xx, yy = np.meshgrid(X, Y); return i, j, LinearNDInterpolator(p[:, :2] - c, p[:, 2])(xx - c[0], yy - c[1]).astype("float32")
G = {}
def step_terrain():
    from scipy.ndimage import gaussian_filter, map_coordinates, distance_transform_edt, median_filter, zoom
    E = load(WK + "/extent.pkl"); x0, y0, W, H = lattice(E); G["lat"] = (x0, y0, W, H); log("lattice", W, H); Z = np.full((H, W), np.nan, "float32"); src = []
    d656, vz = f"{RAW}/ds656.zip", None
    if os.path.exists(d656) and os.path.getsize(d656) > 4e9:
        import zipfile; vz = [f"/vsizip/{d656}/{n}" for n in zipfile.ZipFile(d656).namelist() if n.lower().endswith((".tif", ".tiff"))]
    if vz:
        for p in vz:
            q = warp(p, x0, y0, W, H, STEP, resampling="average"); Z = np.where(np.isfinite(q) & (q > 300) & (q < 2400), q, Z)
        src.append("Digital terrain model of Sofia Municipality 1 m (2024), Sofiaplan"); log("1 m DTM covers", R(100 * np.isfinite(Z).mean(), 1), "%")
    miss = ~np.isfinite(Z)
    if miss.mean() > 1e-4:
        s = 20; w2, h2 = int((W - 1) * STEP / s) + 2, int((H - 1) * STEP / s) + 2; g = gaussian_filter(warp(SP + "/gedtm.tif", x0, y0, w2, h2, s, scale=.1), 2.0); t = np.load(SP + "/trees_detected.npy"); tx, ty = f7801(t[:, 0], t[:, 1]); tz = t[:, 2]
        ok = np.isfinite(tz) & (tx > x0 - 400) & (tx < x0 + W * STEP + 400) & (ty > y0 - 400) & (ty < y0 + H * STEP + 400) & (tz > 400) & (tz < 2400); tx, ty, tz = tx[ok], ty[ok], tz[ok]; bil = lambda A, x, y: map_coordinates(A, [(y - y0) / s, (x - x0) / s], order=1, mode="nearest")
        e = tz - bil(g, tx, ty); log("trunk heights", len(tz), "GEDTM30 differs p5/50/95", np.percentile(e, [5, 50, 95]).round(2)); bad = np.abs(e - np.median(e)) > 40; tx, ty, tz, e = tx[~bad], ty[~bad], tz[~bad], e[~bad]
        ci, cj = np.clip(((tx - x0) / s).round().astype(int), 0, w2 - 1), np.clip(((ty - y0) / s).round().astype(int), 0, h2 - 1); ns = np.zeros((h2, w2)); nn = np.zeros((h2, w2)); np.add.at(ns, (cj, ci), e); np.add.at(nn, (cj, ci), 1); off = np.full((h2, w2), float(np.median(e)))
        for sg in (60, 20, 7, 3): a, b = gaussian_filter(ns, sg), gaussian_filter(nn, sg); k = np.clip(b * (2 * math.pi * sg * sg) / 3, 0, 1); off = off * (1 - k) + k * a / np.maximum(b, 1e-9)      # nearer trunks count more
        far = distance_transform_edt(nn == 0) * s > 45; sub = np.zeros_like(far); sub[::2, ::2] = True; jj, ii = np.nonzero(far & sub); helper = np.column_stack([x0 + ii * s, y0 + jj * s, (g + off)[jj, ii]]); log("helper points where there are no trees", len(helper))
        ed = [(x0 - 60 + i * 100, y, None) for i in range(int(W * STEP / 100) + 3) for y in (y0 - 60, y0 + H * STEP + 60)] + [(x, y0 - 60 + i * 100, None) for i in range(int(H * STEP / 100) + 3) for x in (x0 - 60, x0 + W * STEP + 60)]; ed = np.array([(a, b) for a, b, _ in ed], float); helper = np.vstack([helper, np.column_stack([ed, bil(g + off, ed[:, 0], ed[:, 1])])])
        k = np.round(np.column_stack([tx, ty]) / 1.5); _, u = np.unique(k, axis=0, return_index=True); G["p"] = np.vstack([np.column_stack([tx, ty, tz])[u], helper]); G["pt"] = STRtree(shapely.points(G["p"][:, :2])); F = np.empty((H, W), "float32")
        for i, j, q in pool(_tin, [(i, j) for i in range(0, W, 500) for j in range(0, H, 500)]): F[j:j + q.shape[0], i:i + q.shape[1]] = q
        F = gaussian_filter(F, 2.0); log("triangulated, gaps", int(np.isnan(F).sum())); d = warp(f"{RAW}/roadsafe/sofia_krasno_selo_dtm_1m.tif", x0, y0, W, H, STEP, "EPSG:7801"); d[(d < 400) | (d > 900)] = np.nan; okd = np.isfinite(d); q = (F - d)[okd]; log("check against the real 1 m DTM in Krasno Selo: error p1/5/50/95/99", np.percentile(q, [1, 5, 50, 95, 99]).round(2), "rms", R(np.sqrt((q ** 2).mean())))
        j0, j1 = np.flatnonzero(okd.any(1))[[0, -1]]; i0, i1 = np.flatnonzero(okd.any(0))[[0, -1]]; v = np.s_[max(0, j0 - 150):j1 + 150, max(0, i0 - 150):i1 + 150]; o = okd[v]; w = np.clip(distance_transform_edt(o) * STEP / 60, 0, 1); F[v] = np.where(o, np.where(o, d[v], 0) * w + F[v] * (1 - w), F[v])
        if not vz: Z = F; src += ["Terrain heights at 1.4 million tree positions (from the 1 m city terrain model), Sofiaplan", "GEDTM30 (CC BY 4.0)", "1 m DTM Krasno Selo, Sofiaplan"]
        else: dd, (iy, ix) = distance_transform_edt(miss, return_indices=True); Z = np.where(miss, F + (Z - F)[iy, ix] * np.exp(-dd * STEP / 150), Z)
    Z -= Z0; log("z range", Z.min(), Z.max()); np.save(WK + "/terrain.tmp.npy", Z.astype("float32")); os.replace(WK + "/terrain.tmp.npy", WK + "/terrain.npy"); dumpj(WK + "/terrain.json", dict(x0=x0, y0=y0, cols=W, rows=H, step=STEP, sources=src, full_dtm=bool(vz)))
def ground(x, y):
    from scipy.ndimage import map_coordinates
    t = G["ter"]; return map_coordinates(G["Z"], [(np.atleast_1d(y) - t["y0"]) / STEP, (np.atleast_1d(x) - t["x0"]) / STEP], order=1, mode="nearest")

# ================================================================ records
LOW = {"garage": 2.8, "garages": 2.8, "shed": 2.6, "kiosk": 3, "roof": 4, "carport": 2.6, "service": 3.2, "hut": 2.6, "greenhouse": 3, "transformer_tower": 5, "guardhouse": 2.8, "toilets": 3}
WID = dict(motorway=11, trunk=14, primary=14, secondary=11, tertiary=8.5, unclassified=6.5, residential=6, living_street=5.5, service=4, motorway_link=5.5, trunk_link=5.5, primary_link=5.5, secondary_link=5, tertiary_link=5, busway=4, pedestrian=5, footway=1.8, path=1.4, cycleway=2, steps=2, track=3, bridleway=2, corridor=2.5, construction=7, raceway=5)
CAR = set("motorway trunk primary secondary tertiary unclassified residential living_street service motorway_link trunk_link primary_link secondary_link tertiary_link busway".split())
PV = {"primary": 2.6, "secondary": 2.6, "tertiary": 2.2, "residential": 1.7, "unclassified": 1.5, "living_street": 1.3}        # standard pavement width, see tools/prep_surfaces.py
ARE = dict(natural=("wood", "grassland", "scrub", "water", "shrubbery", "wetland", "sand", "bare_rock", "heath"), landuse=("grass", "flowerbed", "forest", "construction", "brownfield", "greenfield", "industrial", "commercial", "retail", "residential", "cemetery", "allotments", "meadow", "village_green", "recreation_ground", "garages", "railway", "orchard", "farmland", "farmyard", "religious", "landfill", "quarry", "basin", "reservoir", "plant_nursery", "vineyard", "military"), leisure=("park", "pitch", "playground", "garden", "swimming_pool", "sports_centre", "stadium", "track", "dog_park", "fitness_station", "outdoor_seating", "nature_reserve", "golf_course"), amenity=("parking", "school", "kindergarten", "hospital", "marketplace", "fountain", "fuel", "car_wash", "clinic", "university"), aeroway=("runway", "taxiway", "apron", "helipad", "aerodrome"), tourism=("zoo",))
KEEP = {"highway": ("crossing", "traffic_signals", "stop", "give_way", "bus_stop", "street_lamp", "traffic_mirror", "speed_camera", "elevator"), "barrier": ("bollard", "gate", "lift_gate", "swing_gate", "wicket_gate", "entrance", "block", "kerb"), "amenity": ("bench", "waste_basket", "waste_disposal", "recycling", "bicycle_parking", "vending_machine", "shelter", "fountain", "drinking_water", "post_box", "parking_entrance", "atm", "telephone", "clock"), "railway": ("tram_stop", "subway_entrance", "switch", "level_crossing", "tram_level_crossing", "signal"), "man_made": ("street_cabinet", "manhole", "mast", "surveillance", "chimney", "flagpole", "utility_pole", "tower"), "power": ("pole", "tower", "transformer"), "historic": ("memorial", "monument"), "tourism": ("artwork", "information"), "advertising": ("billboard", "column", "poster_box", "board"), "emergency": ("fire_hydrant",), "leisure": ("picnic_table", "playground"), "natural": ("tree",), "traffic_sign": None}
SKIP_POI = ("bench", "waste_basket", "waste_disposal", "recycling", "parking_entrance", "bicycle_parking", "vending_machine", "shelter", "fountain", "drinking_water", "parking", "post_box")
# use code of the building register -> OSM building value, only for buildings that OSM calls just "yes"
USE = {100: "house", 130: "house", 110: "apartments", 120: "apartments", 140: "apartments", 150: "dormitory", 160: "hotel", 170: "hotel", 180: "shed", 200: "retail", 210: "restaurant", 220: "retail", 230: "kindergarten", 240: "school", 250: "hospital", 260: "public", 270: "office", 280: "civic", 290: "sports_hall", 300: "office", 320: "transportation", 330: "service", 340: "religious", 360: "office", 400: "industrial", 410: "service", 420: "shed", 460: "warehouse", 470: "garage", 480: "industrial"}
def use_kind(c, A):
    k = USE.get(c["use"]); return None if not k else "shed" if k in ("industrial", "warehouse") and A < 60 else "warehouse" if k == "shed" and A > 220 else "garages" if k == "garage" and A > 60 else "service" if k == "hospital" and A < 90 else k
def cadastre():
    """Official building register (cadastre via Sofiaplan, 2019): centre, footprint, floors, flats, use code, year; + prefabricated block series."""
    K = lambda r, a: (r.get(a + "_") if r.get(a) is None else r[a], r["cadimmovab"], r["cadbuildin"]); pan = {(int(r["cadregion"]), int(r["cadimmovab"]), int(r["cadbuildin"])): r["pan_nomen"] for r in json.load(open(SP + "/sp/456"))}
    J = json.load(open(SP + "/sp/384")); x, y = f7801([r["xc_1"] for r in J], [r["yc_1"] for r in J]); C = []
    for r, a, b in zip(J, x, y):
        fl = int(r["floorcount"] or 0); yr = int(r["nbuild_y1"] or 0); C.append((a, b, float(r["shape_are"] or r["buildingar"] or 1), fl if 0 < fl < 36 else 0, int(r["appcount_1"] or 0), int(r["rn_funtype"] or 0), yr if 1850 < yr < 2027 else 0, pan.get((int(r["cadregion_"]), int(r["cadimmovab"]), int(r["cadbuildin"])))))
    return C
def buildings(O, cover):
    import duckdb; from shapely import prepare
    prepare(cover); B, parts = [], []; tagged = G["tagged"]
    for k, i, t in tagged:
        isb, isp = t.get("building") not in (None, "no"), t.get("building:part") not in (None, "no")
        if not (isb or isp): continue
        for n, g in enumerate(polys(O.geom(k, i))):
            if not cover.intersects(g): continue
            g = g.simplify(.05); (B if isb else parts).append(dict(id=f"{k}{i}" + (f"_{n}" if n else ""), g=g, t=t))
    gs = [b["g"] for b in B]; tree = STRtree(gs); a, b = tree.query(gs, predicate="intersects"); q = a < b; a, b = a[q], b[q]; ga = np.array(gs, object); ov = shapely.area(shapely.intersection(ga[a], ga[b])) > .9 * np.maximum(shapely.area(ga[a]), shapely.area(ga[b])); drop = set(b[ov].tolist())
    B = [b for i, b in enumerate(B) if i not in drop]; tree = STRtree([b["g"] for b in B]); log("OSM buildings", len(B), "drawn twice", len(drop), "parts", len(parts))
    old = [(b["id"], Polygon(b["ring"])) for b in json.load(open(SAMPLE + "/buildings.json")) if b["id"][0] == "m"]; ot = STRtree([o[1] for o in old]); used = set(); nm = 0
    t35 = pyproj.Transformer.from_crs(3035, CRS, always_xy=True).transform; E = duckdb.connect().execute(f"select g,height,floors,c,geometry_source from '{SP}/eubucco.parquet'").fetchall(); cen = shapely.from_wkb([bytes(e[3]) for e in E]); ex, ey = t35(shapely.get_x(cen), shapely.get_y(cen)); cand = np.flatnonzero(shapely.contains_xy(cover, ex, ey))
    for k in cand:                                                       # buildings only seen on satellite images (Microsoft), not yet in OSM
        if E[k][4] != "msft": continue
        g = shapely.transform(shapely.from_wkb(bytes(E[k][0])), lambda a: np.column_stack(t35(a[:, 0], a[:, 1])))
        for g in polys(g)[:1]:
            if 25 < g.area < 5000 and not len(tree.query(g.buffer(.5), predicate="intersects")):
                c = g.centroid; i = next((old[o][0] for o in ot.query(c, predicate="intersects") if old[o][1].intersection(g).area > .7 * g.area and old[o][0] not in used), None) or f"m{round(c.x) + 20000:05d}{round(c.y) + 20000:05d}"
                if i in used: continue
                used.add(i); nm += 1; B.append(dict(id=i, g=g.simplify(.3), t={"building": "yes", "source": "satellite"}))
    tree = STRtree([b["g"] for b in B]); log("added from satellite", nm, "with the ids of the sample", sum(not len(u) == 11 for u in used), "total", len(B))
    ep = STRtree(shapely.points(ex, ey)); C = cadastre(); ct = STRtree(shapely.points([c[0] for c in C], [c[1] for c in C])); gs = [b["g"] for b in B]; inside = collections.defaultdict(list); cin = collections.defaultdict(list)
    for a, b in zip(*ep.query(gs, predicate="intersects")): inside[a].append(b)
    for a, b in zip(*ct.query(gs, predicate="intersects")): cin[a].append(b)
    taken = {k for v in cin.values() for k in v}; nc = 0
    for n, b in enumerate(B):
        t, g = b["t"], b["g"]; lv, h = num(t.get("building:levels")), num(t.get("height")); A = g.area; c0 = g.centroid; L = cin.get(n, []); b["cad"] = None
        if not L:                                                        # centre of an L or U shape, or a block that OSM draws in sections
            w = [k for k in ct.query(g.buffer(3), predicate="intersects")] or [k for k in ct.query(c0.buffer(min(40, 1.2 * math.sqrt(A)))) if k not in taken and C[k][2] > .6 * A and math.dist(C[k][:2], (c0.x, c0.y)) < .62 * math.sqrt(C[k][2])]; L = [k for k in w if C[k][2] > .6 * A][:1]
        L = [k for k in L if C[k][3]]
        if L and sum(C[k][2] for k in L) > .3 * A:
            by = collections.Counter(); [by.update({C[k][3]: C[k][2]}) for k in L]; fl = by.most_common(1)[0][0]; m = max((k for k in L if C[k][3] == fl), key=lambda k: C[k][2]); b["cad"] = dict(floors=fl, flats=sum(C[k][4] for k in L), use=C[m][5], **({"year": max(C[k][6] for k in L)} if any(C[k][6] for k in L) else {}), **({"series": s} if (s := next((C[k][7] for k in L if C[k][7]), None)) else {})); nc += 1
        cand = inside.get(n); e = E[min(cand, key=lambda j: math.dist((ex[j], ey[j]), (c0.x, c0.y)))] if cand else None; eh = b["eh"] = float(e[1]) if e and e[1] else None; ty = (t["building"] == "yes" and b["cad"] and use_kind(b["cad"], A)) or t["building"]; b["ty"] = ty; cf = b["cad"] and b["cad"]["floors"]; church = ty in ("church", "chapel", "cathedral", "temple", "mosque", "synagogue", "monastery") or t.get("amenity") == "place_of_worship"
        fl = 3.5 if ty in ("retail", "commercial", "supermarket", "office", "industrial", "school", "hospital", "church", "university", "public", "hotel", "government", "college", "warehouse", "restaurant", "kindergarten", "civic", "sports_hall", "transportation") else 2.85
        if h and h > 1.5: b["h"], b["hs"] = h, "osm_height"
        elif lv and lv > 0: b["h"], b["hs"] = lv * fl + (.9 if lv > 2 else .5), "osm_levels"
        elif church: b["h"], b["hs"] = min(16, max(4.5, .45 * math.sqrt(A))), "type_default"
        elif (ty in LOW or A < 35) and not (cf and cf > 1): b["h"], b["hs"] = LOW.get(ty, 2.8), "type_default"
        elif cf == 1 and A > 350: b["h"], b["hs"] = min(9.0, max(4.0, 3.2 + .055 * math.sqrt(A) * 2)), "cadastre_floors"      # halls, shops, depots: one high floor
        elif cf and ty not in ("garage", "shed") or cf and cf > 1: b["h"], b["hs"] = cf * fl + (.9 if cf > 2 else .5), "cadastre_floors"
        elif eh: b["h"], b["hs"] = eh, "eubucco_estimate"
        else: b["h"], b["hs"] = None, "missing"
        b["lv"] = lv or (cf if b["hs"] == "cadastre_floors" else None) or (max(1, round(b["h"] / (fl + .1))) if b["h"] else None)
    log("buildings with a cadastre record", nc); cmpr = [(num(b["t"].get("building:levels")), b["cad"]["floors"]) for b in B if b["cad"] and num(b["t"].get("building:levels"))]; d = np.array([a - b for a, b in cmpr]); log("OSM levels minus cadastre floors: n", len(d), "equal", R((d == 0).mean()), "within 1", R((abs(d) <= 1).mean()))
    he, ae = np.array([0, 4, 5, 6, 7, 8, 10, 12, 15, 20, 30, 999]), np.array([0, 60, 120, 250, 600, 1500, 1e9]); tab = collections.defaultdict(list); key = lambda b: (int(np.searchsorted(he, b["eh"], "right")), int(np.searchsorted(ae, b["g"].area, "right")))      # the estimates are 3 m too high for low buildings: corrected with the buildings whose floors are known
    for b in B:
        if b["eh"] and b["hs"] in ("osm_levels", "cadastre_floors"): tab[key(b)].append(b["h"])
    for b in B:
        if b["hs"] == "eubucco_estimate" and len(tab[key(b)]) > 20: b["h"] = float(np.median(tab[key(b)])); b["lv"] = max(1, round((b["h"] - .5) / 2.9))
    known = [b for b in B if b["hs"].startswith("osm") or b["hs"] == "cadastre_floors"]; kt = STRtree([b["g"] for b in known]); fix = []
    for b in B:                                                          # similar mapped neighbours beat a continental estimate
        if b["hs"] in ("missing", "eubucco_estimate"):
            ty = b["t"]["building"]; n = [known[j] for j in kt.query(b["g"].buffer(90)) if known[j]["ty"] not in ("garage", "garages", "shed") and known[j]["t"]["building"] in (ty, "apartments" if ty == "residential" else "") and .6 < known[j]["g"].area / b["g"].area < 1.7]
            if len(n) >= 2: fix.append((b, float(np.median([q["h"] for q in n])), int(np.median([q["lv"] or 1 for q in n])), "similar_neighbours"))
            elif b["h"] is None: fix.append((b, 6.5, 2, "default"))
    for b, h, l, s in fix: b["h"], b["lv"], b["hs"] = h, l, s
    log("height sources", dict(collections.Counter(b["hs"] for b in B))); return B, parts, tree
def roads(O, cover):
    out, lines = [], []
    for i, (_, t) in O.ways.items():
        k = t.get("highway") or (f"rail_{t['railway']}" if t.get("railway") in ("tram", "rail", "subway", "light_rail", "narrow_gauge") else None)
        if not k or k in ("proposed", "planned", "razed", "abandoned", "no", "platform", "bus_stop", "elevator", "rest_area", "services", "emergency_bay", "traffic_island") or t.get("area") == "yes": continue
        p = O.pts(i)
        if len(p) < 2: continue
        l = LineString(p)
        if l.length < .3 or not cover.intersects(l): continue
        lanes = num(t.get("lanes")); wd, ws = num(t.get("width") or t.get("est_width")), "osm_width"
        if not wd or wd > 60: wd, ws = (lanes * (3.1 if k not in ("motorway", "trunk") else 3.6) + (.6 if k != "motorway" else 2.5), "osm_lanes") if lanes and k in CAR else (WID.get(k, 3), "class_default")
        if ws == "class_default" and t.get("service") == "parking_aisle": wd = 5
        if ws == "class_default" and t.get("oneway") == "yes" and k in ("primary", "secondary", "tertiary", "trunk"): wd *= .6
        co = np.array(p); m = l.interpolate(.5, normalized=True)
        r = dict(id=f"w{i}", kind=k, pts=[[R(x), R(y)] for x, y in co], z=[R(v) for v in ground(co[:, 0], co[:, 1])], width=R(wd, 1), width_src=ws, cell=cell(m.x, m.y), in_district=bool(l.intersects(G["dist"])), bridge=t.get("bridge") not in (None, "no"), tunnel=t.get("tunnel") not in (None, "no") or t.get("covered") == "yes", layer=int(num(t.get("layer")) or 0),
            tags={a: v for a, v in t.items() if a in ("name", "surface", "lanes", "oneway", "sidewalk", "sidewalk:left", "sidewalk:right", "sidewalk:both", "cycleway", "parking:both", "parking:left", "parking:right", "maxspeed", "service", "footway", "crossing", "crossing:markings", "incline", "step_count", "handrail", "smoothness", "turn:lanes", "lit", "gauge", "tracks", "electrified", "junction", "indoor", "tunnel", "bridge", "ref", "usage")}); out.append(r); lines.append(l)
    up = lambda r: not r["tunnel"] and not r["bridge"] and r["layer"] >= 0 and r["tags"].get("indoor") != "yes"; side = [l for l, r in zip(lines, out) if up(r) and r["tags"].get("footway") == "sidewalk" and r["kind"] in ("footway", "path", "pedestrian", "bridleway", "track")]; st = STRtree(side); n = 0
    for l, r in zip(lines, out):                                         # a street with pavements of its own in OSM gets no standard pavement: decided once, for the whole street
        if r["kind"] in PV and up(r):
            z = l.buffer(r["width"] / 2 + 6, cap_style=2)
            if sum(side[k].intersection(z).length for k in st.query(z, predicate="intersects")) > .6 * l.length: r["own_sidewalk"] = True; n += 1
    log("roads", len(out), R(sum(l.length for l in lines) / 1000, 0), "km; streets with mapped pavements", n); return out, lines
def _brec(span):
    return [brec(i) for i in range(*span)]
def brec(bi):
    B, tree, car, rt, poi, pT, ent, eT, parts, pt = (G[k] for k in ("B", "btree", "carlines", "rt", "poi", "pT", "ent", "eT", "parts", "pt"))
    b = B[bi]; g, t = b["g"], b["t"]; j = pj(g); r = j["ring"]; cx, cy = g.representative_point().coords[0]; co = np.array(r); gz = ground(co[:, 0], co[:, 1])
    near = [B[k]["g"] for k in tree.query(g.buffer(.4)) if k != bi]; nu = unary_union([n.buffer(.35) for n in near]) if near else None; edges = []
    for a in range(len(r)):
        p, q = r[a], r[(a + 1) % len(r)]; s = LineString([p, q]); L = s.length
        if L < .05: continue
        party = R(s.intersection(nu).length / L) if nu is not None else 0.0
        nx, ny = (q[1] - p[1]) / L, -(q[0] - p[0]) / L; m = s.interpolate(.5, normalized=True); ray = LineString([(m.x + nx * .3, m.y + ny * .3), (m.x + nx * 45, m.y + ny * 45)])
        hits = [(ray.intersection(car[k][0]).distance(Point(m)), k) for k in rt.query(ray, predicate="intersects")]; hits.sort()
        edges.append(dict(i=a, len=R(L), normal=[R(nx, 3), R(ny, 3)], party=party, **({"road_dist": R(hits[0][0], 1), "road": car[hits[0][1]][1] or car[hits[0][1]][2]} if hits else {})))
    def onedge(p):
        best = min(range(len(r)), key=lambda a: LineString([r[a], r[(a + 1) % len(r)]]).distance(p)); s = LineString([r[best], r[(best + 1) % len(r)]]); return dict(edge=best, at=R(s.project(p)))
    P_ = [dict(poi[k][1], **onedge(poi[k][0])) for k in sorted(pT.query(g.buffer(3), predicate="intersects"))]; E_ = [dict(kind=ent[k][1], **onedge(ent[k][0])) for k in sorted(eT.query(g.buffer(.6), predicate="intersects"))]; ps = []
    for k in sorted(pt.query(g, predicate="intersects")):
        q = parts[k]
        if q["g"].intersection(g).area > .6 * q["g"].area:
            l2, h2, ml, mh = num(q["t"].get("building:levels")), num(q["t"].get("height")), num(q["t"].get("building:min_level")), num(q["t"].get("min_height"))
            for pp in polys(q["g"]): ps.append(dict(id=q["id"], **pj(pp), levels=l2, height=R(h2 or (l2 * 2.9 + .5 if l2 else b["h"])), min_height=R(mh if mh is not None else (ml or 0) * 2.9), roof=q["t"].get("roof:shape")))
    mr = g.minimum_rotated_rectangle; mc = list(mr.exterior.coords) if mr.geom_type == "Polygon" else [(0, 0)] * 4; s1, s2 = math.dist(mc[0], mc[1]), math.dist(mc[1], mc[2]); c = b["cad"]; o = G["old"].get(b["id"])
    return dict(id=b["id"], cell=cell(cx, cy), in_district=bool(g.representative_point().intersects(G["dist"])), centre=[R(cx), R(cy)], **j, area=R(g.area, 1), box=[R(max(s1, s2), 1), R(min(s1, s2), 1)], height=R(b["h"], 1), levels=max(1, int(b["lv"] or 1)), height_src=b["hs"], min_height=num(t.get("min_height")) or (num(t.get("building:min_level")) or 0) * 2.9,
        ground_min=R(gz.min()), ground_max=R(gz.max()), kind=b["ty"], **({"kind_src": "register"} if b["ty"] != t["building"] else {}), year_est=(c or {}).get("year") or (int(y) if (y := num(t.get("start_date"))) and 1700 < y < 2030 else None), name=t.get("name"), addr=" ".join(x for x in (t.get("addr:street") or t.get("addr:place"), t.get("addr:housenumber")) if x) or None,
        roof=dict(shape=t.get("roof:shape"), material=t.get("roof:material"), levels=num(t.get("roof:levels")), colour=t.get("roof:colour")), edges=edges, pois=P_, entrances=E_, parts=ps,
        tags={k: v for k, v in t.items() if k in ("building:material", "building:design", "building:use", "building:colour", "amenity", "shop", "office", "power", "substation", "religion", "denomination", "layer", "construction", "abandoned", "note", "description", "leisure", "healthcare", "tourism", "operator", "location", "historic", "heritage", "wikidata", "architect", "start_date", "name:en")}, **({"cad": c} if c else {}), photos=o or [])
def areas(O, cover, bb):
    A = []
    for k, i, t in G["tagged"]:
        a = None
        for key, vals in ARE.items():
            if t.get(key) in vals and "building" not in t: a = f"{key}={t[key]}"; break
        if not a and t.get("highway") and t.get("area") == "yes": a = f"highway={t['highway']}"
        if not a and t.get("area:highway"): a = f"area:highway={t['area:highway']}"
        if not a and t.get("area:aeroway"): a = f"aeroway={t['area:aeroway']}"
        if not a and (t.get("railway") == "platform" or t.get("public_transport") == "platform"): a = "platform"
        if not a and t.get("place") == "square": a = "place=square"
        if not a and t.get("man_made") == "bridge": a = "man_made=bridge"
        if not a: continue
        g = O.geom(k, i)
        if g is None and k == "w" and t.get("aeroway") in ("runway", "taxiway") and len(O.pts(i)) > 1: g = LineString(O.pts(i)).buffer((num(t.get("width")) or (45 if t["aeroway"] == "runway" else 18)) / 2, cap_style=2)
        for q in polys(g):
            if not cover.intersects(q): continue
            for q in polys(q.intersection(bb) if q.area > 2e6 else q):
                m = q.representative_point()
                if not cover.contains(m) and q.area > 2e6: m = polys(q.intersection(cover))[0].representative_point() if polys(q.intersection(cover)) else m
                q = q.simplify(.1)
                if len({tuple(c) for c in ring(q.exterior.coords)}) < 3: continue
                A.append(dict(id=f"{k}{i}", kind=a, cell=cell(m.x, m.y), area=R(q.area, 1), **pj(q), tags={x: v for x, v in t.items() if x in ("name", "surface", "sport", "parking", "access", "leaf_type", "capacity", "fence_type", "layer", "tunnel", "water")}))
                A[-1]["z"] = R(ground(*np.mean(A[-1]["ring"], axis=0))[0])
    log("areas", len(A)); return A
def lines(O, cover):
    L = []
    for i, (_, t) in O.ways.items():
        k = next((f"{a}={t[a]}" for a in ("barrier", "waterway", "man_made", "power", "natural", "aerialway") if t.get(a) and (a != "natural" or t[a] == "tree_row") and (a != "man_made" or t[a] in ("embankment", "pipeline", "cutline"))), None); p = O.pts(i) if k else []
        if k and len(p) > 1 and cover.intersects(LineString(p)): co = np.array(p); m = LineString(p).interpolate(.5, normalized=True); L.append(dict(id=f"w{i}", kind=k, cell=cell(m.x, m.y), pts=[[R(x), R(y)] for x, y in p], z=[R(v) for v in ground(co[:, 0], co[:, 1])], tags={a: v for a, v in t.items() if a in ("height", "fence_type", "material", "wall", "tunnel", "width", "layer", "voltage", "name")}))
    log("lines", len(L)); return L
def points(O, cover, RD, RL, btree):
    Pt = collections.defaultdict(list); ci = [i for i, r in enumerate(RD) if r["kind"] in CAR]; cl = [RL[i] for i in ci]; ct = STRtree(cl)
    def road_dir(xy):
        n = ct.nearest(shapely.points(xy)); out = []
        for (x, y), i in zip(xy, n): q = cl[i]; p = Point(x, y); s = q.project(p); a, b = q.interpolate(max(0, s - 1)), q.interpolate(min(q.length, s + 1)); out.append((R(math.degrees(math.atan2(b.y - a.y, b.x - a.x)), 1), R(q.distance(p), 1)))
        return out
    def add(kind, rec):                                                   # rec: [(x, y, dict)]
        if not rec: return
        xy = np.array([r[:2] for r in rec]); z = ground(xy[:, 0], xy[:, 1]); Pt[kind] += [dict(x=R(x), y=R(y), z=R(h), cell=cell(x, y), **kw) for (x, y, kw), h in zip(rec, z)]
    ids = list(O.NT); xy = np.array([O.P[i] for i in ids]); ok = shapely.contains_xy(cover, xy[:, 0], xy[:, 1]); rec = collections.defaultdict(list); need = []
    for i in (i for i, o in zip(ids, ok) if o):
        t = O.NT[i]
        for k, vals in KEEP.items():
            if k in t and (vals is None or t[k] in vals):
                if k != "natural":
                    q = (*O.P[i], dict(src="osm", tags={a: v for a, v in t.items() if a in ("name", "traffic_sign", "direction", "crossing", "crossing:markings", "crossing:island", "tactile_paving", "backrest", "material", "colour", "shelter", "bin", "support", "covered", "capacity", "recycling_type", "ref", "height", "kerb", "display_surface", "artwork_type", "information", "vending", "lamp_type", "wikidata")})); rec["traffic_sign" if k == "traffic_sign" else t[k]].append(q)
                    if k in ("highway", "traffic_sign", "railway"): need.append(q)
                break
    for q, (a, d) in zip(need, road_dir(np.array([q[:2] for q in need]))): q[2]["road_dir"] = a; q[2]["road_dist"] = d
    for k, v in rec.items(): add(k, v)
    # trees: register, OSM, then every tree the city detected on its aerial pictures
    T = []
    for f in feats(f"{RAW}/ds568.json"):
        c = f["geometry"]["coordinates"]
        while isinstance(c[0], list): c = c[0]
        q = f["properties"]; T.append((*fwd(*c[:2]), dict(h=num(q.get("biometry_height")), crown=num(q.get("biometry_crown_diameter")), leaf="conifer" if "игло" in str(q.get("taxonomy_tree_type")) else "broad", species=q.get("taxonomy_specie_latin_name"), src="register")))
    OT = [(*O.P[i], dict(h=num(t.get("height")), crown=num(t.get("diameter_crown")), leaf="conifer" if t.get("leaf_type") == "needleleaved" else "broad", species=t.get("species") or t.get("genus"), src="osm")) for i, t in O.NT.items() if t.get("natural") == "tree"]
    d = np.load(SP + "/trees_detected.npy"); tx, ty = f7801(d[:, 0], d[:, 1]); ok = shapely.contains_xy(cover, tx, ty); d, tx, ty = d[ok], tx[ok], ty[ok]
    far = lambda X, Y, L, tol: np.ones(len(X), bool) if not L else ~np.isin(np.arange(len(X)), STRtree(shapely.points([q[0] for q in L], [q[1] for q in L])).query(shapely.points(X, Y), predicate="dwithin", distance=tol)[0])
    keep = far([q[0] for q in OT], [q[1] for q in OT], T, 1.5); T += [q for q, k in zip(OT, keep) if k]; keep = far(tx, ty, T, 2.5); n0 = int(keep.sum()); p = shapely.points(tx, ty); bad = np.zeros(len(tx), bool); bad[btree.query(p, predicate="dwithin", distance=.3)[0]] = True
    bufs = [l.buffer(max(1.5, r["width"] / 2 - .4)) for l, r in zip(cl, (RD[i] for i in ci)) if not r["tunnel"]]; bad[STRtree(bufs).query(p, predicate="intersects")[0]] = True; keep &= ~bad; log("detected trees", n0, "inside buildings or roads dropped", int(n0 - keep.sum()))
    T = [(x, y, {k: v for k, v in kw.items() if v is not None}) for x, y, kw in T if cover.contains(Point(x, y))] + [(x, y, dict(crown=int(c), leaf="conifer" if l == 2 else "broad", src="detected") if c == c else dict(leaf="conifer" if l == 2 else "broad", src="detected")) for x, y, c, l in zip(tx[keep], ty[keep], d[keep, 3], d[keep, 4])]; add("tree", T)
    LP = []
    for f in feats(f"{RAW}/ds155.json"):
        if not f.get("geometry"): continue
        c = f["geometry"]["coordinates"]
        while isinstance(c[0], list): c = c[0]
        LP.append((*fwd(*c[:2]), f["properties"]))
    xy = np.array([q[:2] for q in LP]); ok = shapely.contains_xy(cover, xy[:, 0], xy[:, 1]); LP = [q for q, o in zip(LP, ok) if o]; n = ct.nearest(shapely.points(xy[ok])); rec = []
    for (x, y, q), i in zip(LP, n): s = cl[i].interpolate(cl[i].project(Point(x, y))); h = num(q.get("height")); rec.append((x, y, dict(h=R(h / 100 if h and h > 50 else h or 8, 1), material=q.get("material"), arms=int(num(q.get("poleconsol")) or 1), arm_dir=R(math.degrees(math.atan2(s.y - y, s.x - x)), 1), road_dist=R(s.distance(Point(x, y)), 1))))
    add("light_pole", rec); log("points", {k: len(v) for k, v in sorted(Pt.items(), key=lambda a: -len(a[1]))}); return Pt
def _write(r):
    """One region folder: every record that touches the region + 300 m."""
    bx = rbox(r); hb = box(bx[0] - HALO, bx[1] - HALO, bx[2] + HALO, bx[3] + HALO); d = f"{CITY}/regions/{r}"; os.makedirs(d, exist_ok=True); own = set(G["E"]["regions"][r]); sel = {}
    for n in ("buildings", "roads", "areas", "lines", "tram"): sel[n] = [G["rec"][n][k] for k in sorted(G["tr"][n].query(hb, predicate="intersects").tolist())]
    P = {}
    for k, (xy, L) in G["pts"].items():
        i = np.flatnonzero((xy[:, 0] >= hb.bounds[0]) & (xy[:, 0] <= hb.bounds[2]) & (xy[:, 1] >= hb.bounds[1]) & (xy[:, 1] <= hb.bounds[3])); P[k] = [L[j] for j in i]
    ph = [p for p in G["photos"] if hb.contains(Point(p["x"], p["y"]))]; ce = collections.defaultdict(lambda: [0, 0])
    for b in sel["buildings"]: ce[b["cell"]][0] += 1; ce[b["cell"]][1] += b["in_district"]
    cells = {c: dict(bounds=cbox(c), buildings=ce[c][0], in_district=ce[c][1]) for c in sorted(own)}; t = G["ter"]; i0, j0 = int((hb.bounds[0] - t["x0"]) // STEP), int((hb.bounds[1] - t["y0"]) // STEP); n = int((RS + 2 * HALO) // STEP) + 1
    q = f"{d}/terrain.npy.tmp.npy"; np.save(q, np.array(G["Z"][j0:j0 + n, i0:i0 + n], "float32")); os.replace(q, f"{d}/terrain.npy"); nb = sum(c[0] for k, c in ce.items() if k in own)
    for k, v in (*sel.items(), ("points", P), ("photos", ph), ("cells", cells), ("district", dict(district=[pj(p) for p in polys(G["dist"])], extent_polygon=[pj(p) for p in polys(G["E"]["poly"].intersection(hb))])),
        ("meta", dict(origin_lat=LAT0, origin_lon=LON0, z0=Z0, proj=CRS, region=r, grid=[GX0, GY0], extent=bx, cell=CELL, halo=HALO, terrain=dict(file="terrain.npy", step=STEP, cols=n, rows=n, x0=int(hb.bounds[0]), y0=int(hb.bounds[1]), note="float32, row 0 = south, value = z in the local frame", sources=t["sources"]), counts=dict(buildings=nb, roads=len(sel["roads"]), trees=len(P.get("tree", []))), attribution=ATTR))): dumpj(f"{d}/{k}.json", v)
    from ks.data import _load
    for k in (*sel, "points", "photos"): _load(k + ".json", d + "/")       # writes the pickles
    return r, nb, len(P.get("tree", [])), len(sel["roads"])
ATTR = ["© OpenStreetMap contributors (ODbL)", "Terrain, trees, street-light poles, tram lines, building floors, city boundary: Sofiaplan / Municipal Enterprise Sofproect OGP, sofiaplan.bg", "Contains modified Copernicus data (DEM GLO-30)", "GEDTM30 (CC BY 4.0)", "Building footprints and height estimates: EUBUCCO v0.2 (CC BY 4.0), Microsoft (ODbL)"]
def step_build():
    O = Osm(); E = load(WK + "/extent.pkl"); G["E"] = E; G["ter"] = json.load(open(WK + "/terrain.json")); G["Z"] = np.load(WK + "/terrain.npy"); cover = E["poly"].buffer(HALO, join_style=2); shapely.prepare(cover); G["dist"] = loc(shape(json.load(open(f"{RAW}/district.geojson")))); shapely.prepare(G["dist"]); log("loaded")
    G["tagged"] = [("w", i, t) for i, (_, t) in O.ways.items() if t] + [("r", i, t) for i, (_, t) in O.rels.items() if t.get("type") == "multipolygon" or "building" in t]; bb = box(*cover.bounds)
    SB = json.load(open(SAMPLE + "/buildings.json")); G["old"] = {b["id"]: b["photos"] for b in SB if b.get("photos")}; G["photos"] = json.load(open(SAMPLE + "/photos.json"))
    B, parts, tree = buildings(O, cover); RD, RL = roads(O, cover); G.update(B=B, btree=tree, parts=parts, pt=STRtree([p["g"] for p in parts])); G["carlines"] = [(l, r["tags"].get("name"), r["kind"]) for l, r in zip(RL, RD) if r["kind"] in CAR and not r["tags"].get("tunnel")]; G["rt"] = STRtree([c[0] for c in G["carlines"]])
    poi, ent = [], []
    for i, t in O.NT.items():
        k = next((k for k in ("shop", "amenity", "office", "craft", "tourism", "leisure", "healthcare") if k in t and t[k] not in SKIP_POI), None)
        if k: poi.append((Point(O.P[i]), dict(kind=f"{k}={t[k]}", name=t.get("name"), level=t.get("level"))))
        if t.get("entrance") not in (None, "no"): ent.append((Point(O.P[i]), t.get("entrance")))
    G.update(poi=poi, pT=STRtree([p[0] for p in poi]), ent=ent, eT=STRtree([e[0] for e in ent])); rec = {}
    o = sorted(range(len(B)), key=lambda i: (B[i]["g"].centroid.x // 400, B[i]["g"].centroid.y)); G["B"] = B = [B[i] for i in o]; G["btree"] = tree = STRtree([b["g"] for b in B]); rec["buildings"] = [x for q in pool(_brec, [(i, min(len(B), i + 250)) for i in range(0, len(B), 250)]) for x in q]; log("building records", len(rec["buildings"]))
    rec["roads"] = RD; rec["areas"] = areas(O, cover, bb); rec["lines"] = lines(O, cover); tram = []
    for f in feats(f"{RAW}/ds611.json"):
        g = loc(shape(f["geometry"]))
        for q in ([g] if g.geom_type == "LineString" else getattr(g, "geoms", [])):
            if q.geom_type == "LineString" and q.length > 1 and cover.intersects(q): co = np.array(q.coords)[:, :2]; tram.append(dict(gauge=1.009, pts=[[R(x), R(y)] for x, y in co], z=[R(v) for v in ground(co[:, 0], co[:, 1])]))
    rec["tram"] = tram; Pt = points(O, cover, RD, RL, tree); G["pts"] = {k: (np.array([[p["x"], p["y"]] for p in v]), v) for k, v in Pt.items() if v}; G["rec"] = rec
    G["tr"] = dict(buildings=tree, roads=STRtree(RL), areas=STRtree([Polygon(a["ring"], a["holes"]) for a in rec["areas"]]), lines=STRtree([LineString(l["pts"]) for l in rec["lines"]]), tram=STRtree([LineString(t["pts"]) for t in tram])); c0 = lambda r: math.dist(((b := rbox(r))[0] + 1000, b[1] + 1000), (300, 400)); order = sorted(E["regions"], key=c0); idx = {}
    for r, nb, nt, nr in pool(_write, order): idx[r] = dict(bounds=rbox(r), cells=sorted(E["regions"][r]), buildings=nb, trees=nt, roads=nr)
    dumpj(CITY + "/index.json", dict(origin=[LAT0, LON0], z0=Z0, grid=[GX0, GY0], halo=HALO, regions=idx)); log("regions written", len(idx), "buildings", sum(v["buildings"] for v in idx.values()))
    own = set(E["cells"]); p = CITY + "/ids.sqlite.new"; os.path.exists(p) and os.remove(p); db = sqlite3.connect(p); db.execute("create table ids(id text primary key, region text, cell text) without rowid"); db.executemany("insert or ignore into ids values(?,?,?)", ((b["id"], reg(b["cell"]), b["cell"]) for b in rec["buildings"] if b["cell"] in own)); db.commit(); db.close(); os.replace(p, CITY + "/ids.sqlite")
    Q = []                                                               # quarters and villages with their outline or their centre
    for k, i, t in [("r", i, t) for i, (_, t) in O.rels.items()] + [("w", i, t) for i, (_, t) in O.ways.items() if "place" in t]:
        if t.get("name") and t.get("place") in ("suburb", "quarter", "neighbourhood", "village", "town", "locality", "allotments"): Q += [dict(g=g, t=t) for g in polys(O.geom(k, i)) if cover.intersects(g)]
    Q += [dict(g=Point(O.P[i]), t=t) for i, t in O.NT.items() if t.get("name") and t.get("place") in ("suburb", "quarter", "neighbourhood", "village", "town") and cover.contains(Point(O.P[i]))]; save(WK + "/places.pkl", Q); save(WK + "/owned.pkl", [{k: b[k] for k in ("id", "cell", "centre", "area", "levels", "height", "kind", "name", "addr", "tags", "year_est")} for b in rec["buildings"] if b["cell"] in own])
    own_ = [b for b in rec["buildings"] if b["cell"] in own]; log("owned height sources", dict(collections.Counter(b["height_src"] for b in own_)), "levels", dict(sorted(collections.Counter(min(b["levels"], 12) for b in own_).items()))); step_areas()

# ================================================================ areas (1 km squares with a human name)
TR = dict(zip("абвгдезийклмнопрстуфхцчшщъьюя", "a b v g d e z i y k l m n o p r s t u f h ts ch sh sht a y yu ya".split())) | {"ж": "zh", "ѝ": "i", "э": "e", "ы": "y"}
def latin(s):
    s = re.sub(r"ия\b", "ia", s); out = []
    for c in s: l = TR.get(c.lower()); out.append(c if l is None else l.capitalize() if c != c.lower() else l)
    return "".join(out)
def clean_name(n): return re.sub(r"^(ж\.?\s?к\.?|кв\.?|с\.|в\.\s?з\.|м\.|гр\.|район|промишлена зона(?= \w))\s*", "", n, flags=re.I).strip(" .\"„“”")
def step_areas():
    E, Q, B = load(WK + "/extent.pkl"), load(WK + "/places.pkl"), load(WK + "/owned.pkl"); LM = {l["id"]: l for l in json.load(open(CITY + "/landmarks.json", encoding="utf-8"))} if os.path.exists(CITY + "/landmarks.json") else {}; Ar, nb = {}, collections.Counter(b["cell"] for b in B); W = {"suburb": 1, "neighbourhood": 1.05, "quarter": 1.1, "village": 1, "town": 1, "allotments": .7, "locality": .6}
    for c in E["cells"]: b = cbox(c); k = ((b[0] - GX0) // 1000, (b[1] - GY0) // 1000); a = Ar.setdefault(k, dict(area=f"a{k[0]}_{k[1]}", bounds=[GX0 + k[0] * 1000, GY0 + k[1] * 1000, GX0 + k[0] * 1000 + 1000, GY0 + k[1] * 1000 + 1000], region=reg(c), cells=[], cell_buildings={}, buildings=0, named=0, landmarks=0)); a["cells"].append(c); a["cell_buildings"][c] = nb[c]; a["buildings"] += nb[c]
    PG = [q for q in Q if q["g"].area > 0]; PN = [q for q in Q if q["g"].area == 0]; pg = STRtree([q["g"] for q in PG]); cnt = collections.defaultdict(list); pts = collections.defaultdict(list)
    for b in B:
        k = ((b["centre"][0] - GX0) // 1000, (b["centre"][1] - GY0) // 1000); a = Ar.get((int(k[0]), int(k[1]))); pts[(int(k[0]), int(k[1]))].append(b["centre"])
        if a: a["named"] += bool(b["name"]); a["landmarks"] += b["id"] in LM
    DF = feats(SP + "/sp/350"); DN = [f["properties"]["obns_cyr"].title() for f in DF]; DT = STRtree([loc(shape(f["geometry"])).buffer(0) for f in DF])
    for k, a in Ar.items():
        P = [Point(*p) for p in pts[k]] or [Point(a["bounds"][0] + x, a["bounds"][1] + y) for x in (100, 300, 500, 700, 900) for y in (100, 300, 500, 700, 900)]; s = collections.Counter(); hit = set()
        for i, j in zip(*pg.query(P, predicate="intersects")): s[clean_name(PG[j]["t"]["name"])] += W.get(PG[j]["t"]["place"], 1) * (1 + 2e5 / (PG[j]["g"].area + 1e6)); hit.add(i)
        for i, p in enumerate(P):
            if i not in hit and PN: q = min(PN, key=lambda q: q["g"].distance(p) * {"village": .8}.get(q["t"]["place"], 1)); s[clean_name(q["t"]["name"])] += .9
        top = s.most_common(3); n = top[0][0]
        if n == "Център": d = collections.Counter(DN[j] for j in DT.query(P, predicate="intersects")[1]); n = f"Център, {d.most_common(1)[0][0]}" if d else n
        a["name_bg"] = n; a["also"] = [x for x, v in top[1:] if v > .2 * len(P)]; a["_c"] = np.mean([[p.x, p.y] for p in P], axis=0).tolist()
    en = {clean_name(q["t"]["name"]): q["t"].get("name:en") or q["t"].get("int_name") for q in Q}; by = collections.defaultdict(list)
    for a in Ar.values(): by[a["name_bg"]].append(a)
    S8 = [("изток", "East"), ("североизток", "Northeast"), ("север", "North"), ("северозапад", "Northwest"), ("запад", "West"), ("югозапад", "Southwest"), ("юг", "South"), ("югоизток", "Southeast")]
    for n, L in by.items():
        l = latin(n).replace("Tsentar,", "Centre,") if n.startswith("Център, ") or re.search("Американски", n) else re.sub(r"^(zh\.?\s?k\.?|kv\.?|v\.\s?z\.|s\.|District)\s*", "", en.get(n) or "", flags=re.I).strip(" .") or latin(n); c = np.mean([a["_c"] for a in L], axis=0); used = collections.Counter()
        for a in sorted(L, key=lambda a: -a["buildings"]):
            if len(L) == 1: s = None
            else: v = np.array(a["_c"]) - c; s = None if np.hypot(*v) < 330 else S8[int(round(math.degrees(math.atan2(v[1], v[0])) / 45)) % 8]
            used[s] += 1; k = f" {used[s]}" if used[s] > 1 else ""; a["quarter"] = n; a["name"] = n + (f" – {s[0]}" if s else (" – център" if len(L) > 2 else "")) + k; a["name_lat"] = l + (f" {s[1]}" if s else (" Centre" if len(L) > 2 else "")) + k
    ks = json.load(open(SAMPLE + "/cells.json")); L = sorted(Ar.values(), key=lambda a: math.dist(((a["bounds"][0] + a["bounds"][2]) / 2, (a["bounds"][1] + a["bounds"][3]) / 2), (300, 400)))
    for a in L: a.pop("_c"); a["name_bg"] = a["name"]; a["home"] = sum(ks.get(c, {}).get("in_district", 0) for c in a["cells"]) > 25
    dumpj(CITY + "/areas.json", L); log("areas", len(L), "with buildings", sum(a["buildings"] > 0 for a in L), [a["name_lat"] for a in L[:8]])

# ================================================================ surfaces
def cbr(g, *b):
    try: return shapely.clip_by_rect(g, *b)
    except shapely.errors.GEOSException: return shapely.make_valid(g).intersection(box(*b))       # GEOS trips over holes that shrink to nothing
BAD = ("ground", "dirt", "earth", "gravel", "fine_gravel", "unpaved", "grass", "compacted", "sand", "woodchips")
def _surf(r):
    """Same classes and order as tools/prep_surfaces.py; runways, taxiways and aprons are "carriageway" (as "parking" they would get bays and parked cars). Own cells only; step_surfaces adds the ring of neighbour cells."""
    d = f"{CITY}/regions/{r}/"; from ks.data import _load; from ks.roads import corner_fillets
    bl, rd, ar, tr, ce = (_load(n + ".json", d) for n in ("buildings", "roads", "areas", "tram", "cells")); bx = rbox(r); win = (bx[0] - 60, bx[1] - 60, bx[2] + 60, bx[3] + 60); W = box(*win)
    up = [q for q in rd if not q["tunnel"] and not q["bridge"] and q["layer"] >= 0 and q["tags"].get("indoor") != "yes"]; clip = lambda g: cbr(g, *win)
    def buf(L, f=lambda q: q["width"] / 2, cap=2): return clip(unary_union([g for q in L if (g := LineString(q["pts"]).buffer(f(q), cap_style=cap, join_style=1, quad_segs=4)).intersects(W)])) if L else Polygon()
    AP = [(a["kind"], clip(Polygon(a["ring"], a["holes"]).buffer(0))) for a in ar if int(num(a["tags"].get("layer")) or 0) >= 0 and a["tags"].get("parking") not in ("underground", "multi-storey", "rooftop")]
    A = lambda *k: unary_union([g for n, g in AP if n in k]); car = [q for q in up if q["kind"] in CAR or q["kind"] == "construction"]; foot = [q for q in up if q["kind"] in ("footway", "path", "pedestrian", "bridleway", "track")]; pav = [q for q in car if q["kind"] in PV and q["tags"].get("sidewalk") not in ("no", "none", "separate") and not q.get("own_sidewalk")]
    cut = buf([q for q in rd if q["layer"] < 0 and not q["tunnel"] and not q["bridge"] and q["kind"] in CAR], lambda q: q["width"] / 2 + .6); tram = clip(unary_union([LineString(t["pts"]).buffer(1.25, cap_style=2) for t in tr])); own = buf([q for q in up if q["kind"] == "rail_tram"], lambda q: 1.35)
    carriage = unary_union([buf(car), A("area:highway=residential", "area:highway=service", "area:highway=tertiary", "area:highway=secondary", "area:highway=primary", "aeroway=runway", "aeroway=taxiway", "aeroway=apron", "aeroway=helipad")] + [clip(g) for g in corner_fillets(car, 5.0)]).buffer(.8, join_style=1).buffer(-.8, join_style=1)
    order = [("building", unary_union([Polygon(b["ring"], b["holes"]).buffer(0) for b in bl if not b["min_height"] and b["kind"] not in ("roof", "carport")])), ("cut", cut), ("carriageway", carriage), ("tram_bed", unary_union([tram, own])), ("water", A("natural=water", "leisure=swimming_pool", "landuse=basin", "landuse=reservoir")),
        ("steps", buf([q for q in up if q["kind"] == "steps"])), ("cycleway", buf([q for q in up if q["kind"] == "cycleway"])), ("pavement", unary_union([buf(pav, lambda q: q["width"] / 2 + PV[q["kind"]]), buf([q for q in foot if q["tags"].get("footway") in ("sidewalk", "crossing", "traffic_island")])])),
        ("path_paved", unary_union([buf([q for q in foot if q["kind"] != "track" and q["tags"].get("surface") not in BAD or q["kind"] == "track" and q["tags"].get("surface") in ("asphalt", "paved", "concrete", "paving_stones")]), A("highway=pedestrian", "highway=footway", "platform", "place=square", "amenity=marketplace", "area:highway=footway", "area:highway=pedestrian", "leisure=outdoor_seating")])), ("path_unpaved", buf([q for q in foot if q["tags"].get("surface") in BAD or q["kind"] == "track" and q["tags"].get("surface") not in ("asphalt", "paved", "concrete", "paving_stones")])),
        ("parking", A("amenity=parking", "highway=service", "amenity=fuel", "amenity=car_wash")), ("pitch", A("leisure=pitch")), ("playground", A("leisure=playground", "leisure=dog_park", "leisure=fitness_station")), ("flowerbed", A("landuse=flowerbed", "natural=shrubbery")), ("wood", A("natural=wood", "natural=scrub", "landuse=forest")),
        ("grass", A("landuse=grass", "natural=grassland", "leisure=park", "leisure=garden", "landuse=meadow", "landuse=village_green", "landuse=recreation_ground", "landuse=cemetery", "landuse=farmland", "landuse=orchard", "landuse=vineyard", "landuse=plant_nursery", "natural=wetland", "natural=heath", "leisure=golf_course")), ("bare", A("landuse=construction", "landuse=brownfield", "natural=sand", "natural=bare_rock", "landuse=greenfield", "landuse=landfill", "landuse=quarry")), ("green", unary_union([clip(G["green"][k]) for k in G["gt"].query(W, predicate="intersects")])), ("industrial", A("landuse=industrial", "landuse=garages", "landuse=railway", "landuse=retail", "landuse=commercial"))]      # green = the city's own map of green plots between buildings: becomes grass
    P2 = lambda g: unary_union([p for p in shapely.get_parts(shapely.get_parts(g)) if p.geom_type == "Polygon"]) if not g.is_empty else g
    def clean(g): return P2(shapely.make_valid(shapely.set_precision(shapely.make_valid(g), .01)))
    out, stat = {}, collections.Counter(); order = [(k, g, (shapely.prepare(g), g.is_empty)[1]) for k, g in order]
    for c, v in ce.items():
        rest = box(*v["bounds"]); s = {}
        for k, g, e in order:
            if rest.is_empty: break
            if e or not g.intersects(rest): continue
            q = P2(shapely.intersection(clean(cbr(g, *v["bounds"])), rest, grid_size=.01))
            if q.area > .05: k = "grass" if k == "green" else k; s[k] = unary_union([s[k], q]) if k in s else q; rest = clean(shapely.difference(rest, q, grid_size=.01)); stat[k] += q.area
        rest = P2(rest)
        if rest.area > .05: s["yard"] = rest; stat["yard"] += rest.area
        out[c] = s
    save(f"{WK}/surf/{r}.pkl", out); return r, stat
def step_surfaces():
    E = load(WK + "/extent.pkl"); G["green"] = [g for f in feats(SP + "/sp/410") for g in polys(loc(shape(f["geometry"])).buffer(0)) if g.area > 2]; G["gt"] = STRtree(G["green"]); st = collections.Counter(); order = sorted(E["regions"], key=lambda r: math.dist(rbox(r)[:2], (-700, -600))); todo = sorted(order, key=lambda r: -os.path.getsize(f"{CITY}/regions/{r}/buildings.json"))
    for r, s in pool(_surf, todo): st.update(s)
    log("surfaces m2", {k: round(v) for k, v in st.most_common()}, "km2", R(sum(st.values()) / 1e6)); C = {r: load(f"{WK}/surf/{r}.pkl") for r in order}; al = {c: s for q in C.values() for c, s in q.items()}; ncell = lambda i, j: f"c{i:02d}_{j:02d}"
    for r in order:
        i0, j0 = [int(v) // CELL for v in (rbox(r)[0] - GX0, rbox(r)[1] - GY0)]; save(f"{CITY}/regions/{r}/surfaces.pkl", {**C[r], **{c: al[c] for i in range(i0 - 1, i0 + 11) for j in range(j0 - 1, j0 + 11) if (c := ncell(i, j)) in al and c not in C[r]}})
    log("surfaces.pkl written")

# ================================================================ surroundings
def step_far():
    """Copernicus GLO-30, 60 x 60 km at 75 m, levelled to the city terrain. Cells inside the city get the mean of the detailed terrain."""
    from scipy.ndimage import gaussian_filter, distance_transform_edt, map_coordinates
    S, N = 75, 801; x0, y0 = 4000 - 30000, 2000 - 30000; F = np.full((N, N), np.nan, "float32")
    for t in ("E022", "E023"): q = warp(f"{SP}/cop_N42_00_{t}.tif", x0, y0, N, N, S, resampling="average"); F = np.where(np.isfinite(F), F, q)
    F -= Z0; log("gaps", int(np.isnan(F).sum())); t = json.load(open(WK + "/terrain.json")); Z = np.load(WK + "/terrain.npy", mmap_mode="r"); X, Y = np.meshgrid(x0 + S * np.arange(N), y0 + S * np.arange(N)); u, v = (X - t["x0"]) / STEP, (Y - t["y0"]) / STEP; ins = (u >= 0) & (v >= 0) & (u <= t["cols"] - 1) & (v <= t["rows"] - 1); g = map_coordinates(gaussian_filter(np.array(Z[::4, ::4]), 4), [v[ins] / 4, u[ins] / 4], order=1, mode="nearest"); D = np.zeros_like(F); D[ins] = g - F[ins]; d, (iy, ix) = distance_transform_edt(~ins, return_indices=True); F = (F + D[iy, ix] * np.exp(-d * S / 1500)).astype("float32")
    np.save(CITY + "/far_terrain.npy", F); dumpj(CITY + "/far_terrain.json", dict(file="far_terrain.npy", step=S, cols=N, rows=N, x0=x0, y0=y0, z0=Z0, note="float32, row 0 = south, local frame; equals the detailed terrain inside the city", source="Contains modified Copernicus data (DEM GLO-30)")); log("far terrain", F.shape, F.min(), F.max())
if __name__ == "__main__":
    for s in sys.argv[1:] or ["all"]:
        for n in (("terrain", "build", "surfaces") if s == "all" else (s,)): log("==", n); globals()["step_" + n]()
