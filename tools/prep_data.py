"""Turns raw open data into clean, local, metric inputs for the Krasno Selo model.
Frame: x = east, y = north, z = up, metres. Origin = 42.6775 N, 23.2885 E. z = height above sea level - Z0."""
import json, os, math, re, sys, collections, xml.etree.ElementTree as ET
import numpy as np, pyproj, rasterio, duckdb, shapely
from rasterio.warp import reproject, Resampling
from rasterio.transform import from_origin
from scipy.ndimage import map_coordinates, gaussian_filter, distance_transform_edt
from shapely.geometry import Polygon, MultiPolygon, LineString, Point, shape, box
from shapely.ops import unary_union, polygonize, linemerge
from shapely.strtree import STRtree

RAW, OUT = "/srv/krasno/raw", "/srv/krasno/project/data"
os.makedirs(OUT, exist_ok=True)
LAT0, LON0, Z0, CELL, MARGIN = 42.6775, 23.2885, 580.0, 200, 150
CRS = f"+proj=tmerc +lat_0={LAT0} +lon_0={LON0} +k=1 +x_0=0 +y_0=0 +ellps=WGS84 +units=m +no_defs"
fwd = pyproj.Transformer.from_crs(4326, CRS, always_xy=True).transform
R = lambda v, n=2: round(float(v), n)
def dump(name, obj):
    p = f"{OUT}/{name}"; json.dump(obj, open(p, "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":")); print(f"{name}: {len(obj) if hasattr(obj,'__len__') else ''} {os.path.getsize(p)/1e6:.2f} MB")
def num(s):
    m = re.search(r"-?\d+(?:[.,]\d+)?", str(s or "")); return float(m.group().replace(",", ".")) if m else None

# ---- district and extent
gj = json.load(open(f"{RAW}/district.geojson")); dist = shapely.transform(shape(gj), lambda a: np.column_stack(fwd(a[:, 0], a[:, 1])))
area = dist.buffer(MARGIN); X0, Y0, X1, Y1 = [math.floor(v / CELL) * CELL if i < 2 else math.ceil(v / CELL) * CELL for i, v in enumerate(area.bounds)]
print("extent", X0, Y0, X1, Y1)
cell = lambda x, y: f"c{int((x - X0) // CELL):02d}_{int((y - Y0) // CELL):02d}"

# ---- terrain: 1 m city DTM where it exists, Copernicus 30 m (smoothed, levelled to the DTM) outside it
STEP = 2; W, H = int((X1 - X0) / STEP) + 1, int((Y1 - Y0) / STEP) + 1; T = from_origin(X0 - STEP / 2, Y1 + STEP / 2, STEP, STEP)
def warp(path, crs=None):
    with rasterio.open(path) as s:
        o = np.full((H, W), np.nan, "float32"); reproject(rasterio.band(s, 1), o, src_crs=crs or s.crs, dst_crs=CRS, dst_transform=T, dst_nodata=np.nan, resampling=Resampling.bilinear); return o
dtm = warp(f"{RAW}/roadsafe/sofia_krasno_selo_dtm_1m.tif", "EPSG:7801"); dtm[(dtm < 400) | (dtm > 900)] = np.nan
cop = gaussian_filter(warp(f"{RAW}/cop30.tif"), 25); ok = np.isfinite(dtm); print("DTM covers", R(100 * ok.mean(), 1), "% of the extent")
idx = distance_transform_edt(~ok, return_distances=True, return_indices=True); dist_px, (iy, ix) = idx
off = gaussian_filter(np.where(ok, dtm - cop, 0), 60) / np.maximum(gaussian_filter(ok.astype("float32"), 60), 1e-3)
edge = (dtm - cop)[iy, ix]; w = np.exp(-dist_px * STEP / 120)
z = np.where(ok, dtm, cop + edge * w + off[iy, ix] * (1 - w)).astype("float32"); z = np.where(ok, z, gaussian_filter(z, 6)) - Z0
np.save(f"{OUT}/terrain.npy", z[::-1].astype("float32"))           # row 0 = south
Zs = z[::-1]
def ground(x, y): return map_coordinates(Zs, [(np.atleast_1d(y) - Y0) / STEP, (np.atleast_1d(x) - X0) / STEP], order=1, mode="nearest")

# ---- OSM
nodes, ways, rels = {}, {}, {}
for _, e in ET.iterparse(f"{RAW}/ks.osm"):
    if e.tag in ("node", "way", "relation"):
        tg = {t.get("k"): t.get("v") for t in e.findall("tag")}; i = int(e.get("id"))
        if e.tag == "node": nodes[i] = (float(e.get("lon")), float(e.get("lat")), tg)
        elif e.tag == "way": ways[i] = ([int(n.get("ref")) for n in e.findall("nd")], tg)
        else: rels[i] = ([(m.get("type"), int(m.get("ref")), m.get("role")) for m in e.findall("member")], tg)
        e.clear()
ids = list(nodes); xs, ys = fwd([nodes[i][0] for i in ids], [nodes[i][1] for i in ids]); P = {i: (x, y) for i, x, y in zip(ids, xs, ys)}
pts = lambda w: [P[n] for n in ways[w][0] if n in P]
def poly_of_way(w):
    p = pts(w)
    if len(p) < 4 or ways[w][0][0] != ways[w][0][-1]: return None
    g = Polygon(p); g = g if g.is_valid else g.buffer(0); return g if g.area > .5 else None
def poly_of_rel(r):
    lines = {"outer": [], "inner": []}
    for t, ref, role in rels[r][0]:
        if t == "way" and ref in ways and role in ("outer", "inner", "outline", ""): lines["inner" if role == "inner" else "outer"].append(pts(ref))
    f = lambda L: unary_union([p for p in polygonize(unary_union([LineString(l) for l in L if len(l) > 1]))]) if L else Polygon()
    o = f(lines["outer"]); g = o.difference(f(lines["inner"])) if not o.is_empty else o; return g if g.area > .5 else None
def polys(g): return [] if g is None or g.is_empty else [g] if g.geom_type == "Polygon" else [p for p in getattr(g, "geoms", []) if p.geom_type == "Polygon"]
ring = lambda c: [[R(x), R(y)] for x, y in list(c)[:-1]]
def pj(p): p = shapely.geometry.polygon.orient(p, 1); return dict(ring=ring(p.exterior.coords), holes=[ring(h.coords) for h in p.interiors])
tagged = [("w", i, t) for i, (_, t) in ways.items() if t] + [("r", i, t) for i, (_, t) in rels.items() if t.get("type") == "multipolygon" or "building" in t]
geom = lambda k, i: poly_of_way(i) if k == "w" else poly_of_rel(i)

# ---- buildings
B, parts = [], []
for k, i, t in tagged:
    isb, isp = t.get("building") not in (None, "no"), t.get("building:part") not in (None, "no")
    if not (isb or isp): continue
    for n, g in enumerate(polys(geom(k, i))):
        if not g.intersects(area): continue
        g = g.simplify(.05); (B if isb else parts).append(dict(id=f"{k}{i}" + (f"_{n}" if n else ""), g=g, t=t))
tree = STRtree([b["g"] for b in B])
drop = set()                                                        # same outline mapped twice
for a, b in zip(*tree.query([x["g"] for x in B], predicate="intersects")):
    if a < b and B[a]["g"].intersection(B[b]["g"]).area > .9 * max(B[a]["g"].area, B[b]["g"].area): drop.add(b)
B = [b for i, b in enumerate(B) if i not in drop]; tree = STRtree([b["g"] for b in B])
t35g = pyproj.Transformer.from_crs(3035, CRS, always_xy=True).transform; nm = 0           # buildings only seen on satellite images (Microsoft), not yet in OSM
for gid, wkb, hh in duckdb.connect().execute(f"select id, g, height from '{RAW}/eubucco.parquet' where geometry_source='msft'").fetchall():
    g = shapely.transform(shapely.from_wkb(bytes(wkb)), lambda a: np.column_stack(t35g(a[:, 0], a[:, 1])))
    for g in polys(g)[:1]:
        if 25 < g.area < 5000 and g.intersects(area) and not len(tree.query(g.buffer(.5), predicate="intersects")): nm += 1; B.append(dict(id=f"m{nm}", g=g.simplify(.3), t={"building": "yes", "source": "satellite"}))
tree = STRtree([b["g"] for b in B]); print("added from satellite", nm); print("buildings", len(B), "duplicates dropped", len(drop), "parts", len(parts))
c = duckdb.connect(); eu = c.execute(f"select height,floors,construction_year,lo,hi,height_source,c from '{RAW}/eubucco.parquet'").fetchall()
t35 = pyproj.Transformer.from_crs(3035, CRS, always_xy=True); ep = [shapely.from_wkb(bytes(e[6])) for e in eu]; ex, ey = t35.transform([p.x for p in ep], [p.y for p in ep]); et = STRtree([Point(x, y) for x, y in zip(ex, ey)])
LOW = {"garage": 2.8, "garages": 2.8, "shed": 2.6, "kiosk": 3, "roof": 4, "carport": 2.6, "service": 3.2, "hut": 2.6, "greenhouse": 3, "transformer_tower": 5, "guardhouse": 2.8, "toilets": 3}
for b in B:
    t, g = b["t"], b["g"]; lv, h = num(t.get("building:levels")), num(t.get("height")); b["e"] = None
    cand = [j for j in et.query(g, predicate="intersects")]
    if cand: b["e"] = eu[min(cand, key=lambda j: Point(ex[j], ey[j]).distance(g.centroid))]
    e = b["e"]
    ty = t["building"]; fl = 3.5 if ty in ("retail", "commercial", "supermarket", "office", "industrial", "school", "hospital", "church") else 2.85
    if h and h > 1.5: b["h"], b["hs"] = h, "osm_height"
    elif lv: b["h"], b["hs"] = lv * fl + (.9 if lv > 2 else .5), "osm_levels"
    elif ty in LOW or g.area < 35: b["h"], b["hs"] = LOW.get(ty, 2.8), "type_default"
    elif e and e[0]: b["h"], b["hs"] = float(e[0]), "eubucco_estimate"
    else: b["h"], b["hs"] = None, "missing"
    b["lv"] = lv or (max(1, round(b["h"] / (fl + .1))) if b["h"] else None)
known = [b for b in B if b["hs"].startswith("osm")]; kt = STRtree([b["g"] for b in known])
for b in B:                                                        # similar mapped neighbours beat a continental estimate
    if b["hs"] in ("missing", "eubucco_estimate"):
        n = [known[j] for j in kt.query(b["g"].buffer(90)) if known[j]["t"]["building"] in (b["t"]["building"], "apartments" if b["t"]["building"] == "residential" else "") and .6 < known[j]["g"].area / b["g"].area < 1.7]
        if len(n) >= 2: b["h"], b["lv"], b["hs"] = float(np.median([q["h"] for q in n])), int(np.median([q["lv"] or 1 for q in n])), "similar_neighbours"
        elif b["h"] is None: b["h"], b["lv"], b["hs"] = (6.5, 2, "default")
print("height sources", collections.Counter(b["hs"] for b in B))
pt = STRtree([p["g"] for p in parts]) if parts else None

# ---- roads (needed for facade orientation)
WID = dict(motorway=15, trunk=14, primary=14, secondary=11, tertiary=8.5, unclassified=6.5, residential=6, living_street=5.5, service=4, primary_link=5.5, secondary_link=5, tertiary_link=5, busway=4, pedestrian=5, footway=1.8, path=1.4, cycleway=2, steps=2, track=3, bridleway=2, corridor=2.5, construction=7, raceway=5)
CAR = set("motorway trunk primary secondary tertiary unclassified residential living_street service primary_link secondary_link tertiary_link busway".split())
roads, carlines = [], []
for i, (_, t) in ways.items():
    k = t.get("highway") or (f"rail_{t['railway']}" if t.get("railway") in ("tram", "rail", "subway", "light_rail", "narrow_gauge") else None)
    if not k or k in ("proposed", "platform", "bus_stop", "elevator", "rest_area", "services") or t.get("area") == "yes": continue
    p = pts(i)
    if len(p) < 2: continue
    l = LineString(p)
    if not l.intersects(area): continue
    clip = l.intersection(box(X0, Y0, X1, Y1)); lanes = num(t.get("lanes"))
    wd, ws = num(t.get("width") or t.get("est_width")), "osm_width"
    if not wd: wd, ws = (lanes * 3.1 + .6, "osm_lanes") if lanes and k in CAR else (WID.get(k, 3), "class_default")
    if ws == "class_default" and t.get("service") == "parking_aisle": wd = 5
    if ws == "class_default" and t.get("oneway") == "yes" and k in ("primary", "secondary", "tertiary"): wd *= .6
    for q in ([clip] if clip.geom_type == "LineString" else getattr(clip, "geoms", [])):
        if q.geom_type != "LineString" or q.length < .3: continue
        co = np.array(q.coords); m = q.interpolate(.5, normalized=True)
        roads.append(dict(id=f"w{i}", kind=k, pts=[[R(x), R(y)] for x, y in co], z=[R(v) for v in ground(co[:, 0], co[:, 1])], width=R(wd, 1), width_src=ws, cell=cell(m.x, m.y), in_district=bool(q.intersects(dist)), bridge=t.get("bridge") not in (None, "no"), tunnel=t.get("tunnel") not in (None, "no") or t.get("covered") == "yes", layer=int(num(t.get("layer")) or 0),
            tags={a: v for a, v in t.items() if a in ("name", "surface", "lanes", "oneway", "sidewalk", "sidewalk:left", "sidewalk:right", "sidewalk:both", "cycleway", "parking:both", "parking:left", "parking:right", "maxspeed", "service", "footway", "crossing", "crossing:markings", "incline", "step_count", "handrail", "smoothness", "turn:lanes", "lit", "gauge", "tracks", "electrified", "junction", "indoor", "tunnel", "bridge", "ref")}))
        if k in CAR and not t.get("tunnel"): carlines.append((LineString(q.coords), t.get("name"), k))
print("roads", len(roads), R(sum(LineString(r["pts"]).length for r in roads) / 1000, 1), "km"); rt = STRtree([c[0] for c in carlines])

# ---- POIs on facades
poi, pkeys = [], ("shop", "amenity", "office", "craft", "tourism", "leisure", "healthcare")
for i, (lo, la, t) in nodes.items():
    if t and Point(P[i]).intersects(area):
        for k in pkeys:
            if k in t and t[k] not in ("bench", "waste_basket", "waste_disposal", "recycling", "parking_entrance", "bicycle_parking", "vending_machine", "shelter", "fountain", "drinking_water", "parking", "post_box"):
                poi.append((Point(P[i]), dict(kind=f"{k}={t[k]}", name=t.get("name"), level=t.get("level")))); break
ent = [(Point(P[i]), t.get("entrance")) for i, (_, _, t) in nodes.items() if t.get("entrance") not in (None, "no") and Point(P[i]).intersects(area)]
pT, eT = STRtree([p[0] for p in poi]), STRtree([e[0] for e in ent])
out = []
for bi, b in enumerate(B):
    g, t = b["g"], b["t"]; j = pj(g); r = j["ring"]; cx, cy = g.representative_point().coords[0]; co = np.array(r); gz = ground(co[:, 0], co[:, 1])
    near = [B[k]["g"] for k in tree.query(g.buffer(.4)) if k != bi]; nu = unary_union([n.buffer(.35) for n in near]) if near else None
    edges = []
    for a in range(len(r)):
        p, q = r[a], r[(a + 1) % len(r)]; s = LineString([p, q]); L = s.length
        if L < .05: continue
        party = R(s.intersection(nu).length / L) if nu is not None else 0.0
        nx, ny = (q[1] - p[1]) / L, -(q[0] - p[0]) / L; m = s.interpolate(.5, normalized=True); ray = LineString([(m.x + nx * .3, m.y + ny * .3), (m.x + nx * 45, m.y + ny * 45)])
        hits = [(ray.intersection(carlines[k][0]).distance(Point(m)), k) for k in rt.query(ray, predicate="intersects")]; hits.sort()
        edges.append(dict(i=a, len=R(L), normal=[R(nx, 3), R(ny, 3)], party=party, **({"road_dist": R(hits[0][0], 1), "road": carlines[hits[0][1]][1] or carlines[hits[0][1]][2]} if hits else {})))
    ext = LineString(r + [r[0]])
    def onedge(p):
        best = min(range(len(r)), key=lambda a: LineString([r[a], r[(a + 1) % len(r)]]).distance(p)); s = LineString([r[best], r[(best + 1) % len(r)]]); return dict(edge=best, at=R(s.project(p)))
    P_ = [dict(poi[k][1], **onedge(poi[k][0])) for k in pT.query(g.buffer(3), predicate="intersects")]
    E_ = [dict(kind=ent[k][1], **onedge(ent[k][0])) for k in eT.query(g.buffer(.6), predicate="intersects")]
    ps = []
    if pt is not None:
        for k in pt.query(g, predicate="intersects"):
            q = parts[k]
            if q["g"].intersection(g).area > .6 * q["g"].area:
                l2, h2, ml, mh = num(q["t"].get("building:levels")), num(q["t"].get("height")), num(q["t"].get("building:min_level")), num(q["t"].get("min_height"))
                for pp in polys(q["g"]): ps.append(dict(id=q["id"], **pj(pp), levels=l2, height=R(h2 or (l2 * 2.9 + .5 if l2 else b["h"])), min_height=R(mh if mh is not None else (ml or 0) * 2.9), roof=q["t"].get("roof:shape")))
    e = b["e"]; mr = g.minimum_rotated_rectangle; mc = list(mr.exterior.coords) if mr.geom_type == "Polygon" else [(0, 0)] * 4; s1, s2 = math.dist(mc[0], mc[1]), math.dist(mc[1], mc[2])
    out.append(dict(id=b["id"], cell=cell(cx, cy), in_district=bool(g.representative_point().intersects(dist)), centre=[R(cx), R(cy)], **j, area=R(g.area, 1), box=[R(max(s1, s2), 1), R(min(s1, s2), 1)], height=R(b["h"], 1), levels=int(b["lv"] or 1), height_src=b["hs"], min_height=num(t.get("min_height")) or (num(t.get("building:min_level")) or 0) * 2.9,
        ground_min=R(gz.min()), ground_max=R(gz.max()), kind=t["building"], year_est=int(e[2]) if e and e[2] else None, name=t.get("name"), addr=" ".join(x for x in (t.get("addr:street") or t.get("addr:place"), t.get("addr:housenumber")) if x) or None,
        roof=dict(shape=t.get("roof:shape"), material=t.get("roof:material"), levels=num(t.get("roof:levels")), colour=t.get("roof:colour")), edges=edges, pois=P_, entrances=E_, parts=ps,
        tags={k: v for k, v in t.items() if k in ("building:material", "building:design", "building:use", "amenity", "shop", "office", "power", "substation", "religion", "layer", "construction", "abandoned", "note", "description", "leisure", "healthcare", "tourism", "operator", "location")}))

# ---- areas, lines, points
ARE = dict(natural=("wood", "grassland", "scrub", "water", "shrubbery", "wetland", "sand", "bare_rock"), landuse=("grass", "flowerbed", "forest", "construction", "brownfield", "greenfield", "industrial", "commercial", "retail", "residential", "cemetery", "allotments", "meadow", "village_green", "recreation_ground", "garages", "railway", "orchard", "farmland", "religious"), leisure=("park", "pitch", "playground", "garden", "swimming_pool", "sports_centre", "stadium", "track", "dog_park", "fitness_station", "outdoor_seating"), amenity=("parking", "school", "kindergarten", "hospital", "marketplace", "fountain", "fuel", "car_wash", "clinic", "university"))
A, Ln, Pt = [], [], collections.defaultdict(list)
for k, i, t in tagged:
    a = None
    for key, vals in ARE.items():
        if t.get(key) in vals and "building" not in t: a = f"{key}={t[key]}"; break
    if not a and t.get("highway") and t.get("area") == "yes": a = f"highway={t['highway']}"
    if not a and t.get("area:highway"): a = f"area:highway={t['area:highway']}"
    if not a and (t.get("railway") == "platform" or t.get("public_transport") == "platform"): a = "platform"
    if not a and t.get("place") == "square": a = "place=square"
    if not a and t.get("man_made") == "bridge": a = "man_made=bridge"
    if a:
        for g in polys(geom(k, i)):
            g = g.intersection(box(X0, Y0, X1, Y1))
            for q in polys(g):
                if q.intersects(area): m = q.representative_point(); A.append(dict(id=f"{k}{i}", kind=a, cell=cell(m.x, m.y), area=R(q.area, 1), **pj(q.simplify(.1)), tags={x: v for x, v in t.items() if x in ("name", "surface", "sport", "parking", "access", "leaf_type", "capacity", "fence_type", "layer", "tunnel")}))
for i, (_, t) in ways.items():
    k = next((f"{a}={t[a]}" for a in ("barrier", "waterway", "man_made", "power", "natural") if t.get(a) and (a != "natural" or t[a] == "tree_row") and (a != "man_made" or t[a] in ("embankment", "pipeline", "cutline"))), None)
    p = pts(i)
    if k and len(p) > 1 and LineString(p).intersects(area):
        co = np.array(p); m = LineString(p).interpolate(.5, normalized=True); Ln.append(dict(id=f"w{i}", kind=k, cell=cell(m.x, m.y), pts=[[R(x), R(y)] for x, y in p], z=[R(v) for v in ground(co[:, 0], co[:, 1])], tags={a: v for a, v in t.items() if a in ("height", "fence_type", "material", "wall", "tunnel", "width", "layer", "voltage", "name")}))
def addp(kind, x, y, **kw):
    if Point(x, y).intersects(area): Pt[kind].append(dict(x=R(x), y=R(y), z=R(ground(x, y)[0]), cell=cell(x, y), **kw))
KEEP = {"highway": ("crossing", "traffic_signals", "stop", "give_way", "bus_stop", "street_lamp", "traffic_mirror", "speed_camera", "elevator"), "barrier": ("bollard", "gate", "lift_gate", "swing_gate", "wicket_gate", "entrance", "block", "kerb"), "amenity": ("bench", "waste_basket", "waste_disposal", "recycling", "bicycle_parking", "vending_machine", "shelter", "fountain", "drinking_water", "post_box", "parking_entrance", "atm", "telephone", "clock"), "railway": ("tram_stop", "subway_entrance", "switch", "level_crossing", "tram_level_crossing", "signal"), "man_made": ("street_cabinet", "manhole", "mast", "surveillance", "chimney", "flagpole", "utility_pole", "tower"), "power": ("pole", "tower", "transformer"), "historic": ("memorial", "monument"), "tourism": ("artwork", "information"), "advertising": ("billboard", "column", "poster_box", "board"), "emergency": ("fire_hydrant",), "leisure": ("picnic_table", "playground"), "natural": ("tree",), "traffic_sign": None}
roadl = [(LineString(r["pts"]), r) for r in roads if r["kind"] in CAR]; rlt = STRtree([a[0] for a in roadl])
for i, (_, _, t) in nodes.items():
    for k, vals in KEEP.items():
        if k in t and (vals is None or t[k] in vals):
            x, y = P[i]; kw = {}
            if k in ("highway", "traffic_sign", "railway") and len(roadl):                      # direction of the nearest carriageway
                q = roadl[rlt.nearest(Point(x, y))][0]; s = q.project(Point(x, y)); a, b2 = q.interpolate(max(0, s - 1)), q.interpolate(min(q.length, s + 1)); kw["road_dir"] = R(math.degrees(math.atan2(b2.y - a.y, b2.x - a.x)), 1); kw["road_dist"] = R(q.distance(Point(x, y)), 1)
            if k != "natural": addp("traffic_sign" if k == "traffic_sign" else t[k], x, y, src="osm", tags={a: v for a, v in t.items() if a in ("name", "traffic_sign", "direction", "crossing", "crossing:markings", "crossing:island", "tactile_paving", "backrest", "material", "colour", "shelter", "bin", "support", "covered", "capacity", "recycling_type", "ref", "height", "kerb", "display_surface", "artwork_type", "information", "vending", "lamp_type")}, **kw)
            break
def feats(p): return json.load(open(p, encoding="utf-8"))["features"]
def first(c):
    while isinstance(c[0], (list, tuple)): c = c[0]
    return c
TR = []
for f in feats(f"{RAW}/ds568.json"):
    lo, la = first(f["geometry"]["coordinates"])[:2]; x, y = fwd(lo, la); q = f["properties"]
    if Point(x, y).intersects(area): TR.append((x, y, dict(h=num(q.get("biometry_height")), crown=num(q.get("biometry_crown_diameter")), leaf="conifer" if "игло" in str(q.get("taxonomy_tree_type")) else "broad", species=q.get("taxonomy_specie_latin_name"), src="register")))
def tree_add(L, tol):
    global TR
    if not TR: base = None
    base = STRtree([Point(a[0], a[1]) for a in TR]); TR += [q for q in L if not len(base.query(Point(q[0], q[1]).buffer(tol), predicate="intersects"))]
tree_add([(*P[i], dict(h=num(t.get("height")), crown=num(t.get("diameter_crown")), leaf="conifer" if t.get("leaf_type") == "needleleaved" else "broad", species=t.get("species") or t.get("genus"), src="osm")) for i, (_, _, t) in nodes.items() if t.get("natural") == "tree" and Point(P[i]).intersects(area)], 1.5)
L = []
for f in feats(f"{RAW}/roadsafe/sofia_krasno_selo_trees_detected.geojson"):
    x, y = fwd(*first(f["geometry"]["coordinates"])[:2]); q = f["properties"]
    if Point(x, y).intersects(area): L.append((x, y, dict(h=None, crown=q.get("crown_diameter"), leaf="conifer" if q.get("leaf_type") == 2 else "broad", species=None, src="detected")))
tree_add(L, 2.5)
car_u = unary_union([l.buffer(max(1.5, r["width"] / 2 - .4)) for l, r in roadl if not r["tunnel"]]); bu = STRtree([b["g"].buffer(.3) for b in B]); shapely.prepare(car_u); bad = 0
for x, y, kw in TR:
    p = Point(x, y)
    if kw["src"] == "detected" and (len(bu.query(p, predicate="intersects")) or car_u.contains(p)): bad += 1; continue
    addp("tree", x, y, **{k: v for k, v in kw.items() if v is not None})
print("detected trees inside buildings or roads dropped:", bad)
for f in feats(f"{RAW}/ds155.json"):
    if not f.get("geometry"): continue
    x, y = fwd(*first(f["geometry"]["coordinates"])[:2]); q = f["properties"]
    if not Point(x, y).intersects(area): continue
    l = roadl[rlt.nearest(Point(x, y))][0]; s = l.interpolate(l.project(Point(x, y))); h = num(q.get("height"))
    addp("light_pole", x, y, h=R(h / 100 if h and h > 50 else h or 8, 1), material=q.get("material"), arms=int(num(q.get("poleconsol")) or 1), arm_dir=R(math.degrees(math.atan2(s.y - y, s.x - x)), 1), road_dist=R(s.distance(Point(x, y)), 1))
tram = []
for f in feats(f"{RAW}/ds611.json"):
    g = shapely.transform(shape(f["geometry"]), lambda a: np.column_stack(fwd(a[:, 0], a[:, 1]))).intersection(area)
    for q in ([g] if g.geom_type == "LineString" else getattr(g, "geoms", [])):
        if q.geom_type == "LineString" and q.length > 1: co = np.array(q.coords)[:, :2]; tram.append(dict(gauge=1.009, pts=[[R(x), R(y)] for x, y in co], z=[R(v) for v in ground(co[:, 0], co[:, 1])]))

# ---- photos: position, direction, and which buildings each one shows
ph, PH = [], "/srv/krasno/raw/photos"
DROP = {17, 26, 27, 28, 46, 47, 48, 57, 58, 60, 61, 62, 63, 65, 66, 69, 70, 72, 73, 74, 76, 77, 78, 79, 80, 81, 82, 83, 87, 93, 105, 106, 110, 116, 124, 127, 131, 133, 135, 138, 139} | set(range(37, 46)) | {51, 52, 53, 54}
for m in json.load(open(f"{PH}/survey/index.json", encoding="utf-8")):
    if m["lat"] and m["heading"] is not None: ph.append(dict(file=f"photos/survey/{m['file']}", xy=fwd(m["lon"], m["lat"]), heading=m["heading"], fov=m.get("fov") or 75, pitch=R((m.get("tilt") or 90) - 90, 1), date=m.get("date"), src="survey"))
if os.path.exists(f"{PH}/ref/meta.json"):
    for m in json.load(open(f"{PH}/ref/meta.json", encoding="utf-8")):
        if m["i"] in DROP: continue
        if m["lat"]: x, y = fwd(m["lon"], m["lat"]); ph.append(dict(file=f"photos/wikimedia/{m['i']:03d}.jpg", xy=(x, y), heading=None, title=m["title"], license=m["license"], author=m["author"], page=m["page"], src="wikimedia"))
seen = collections.defaultdict(list)
for p in ph:
    x, y = p.pop("xy"); p["x"], p["y"] = R(x, 1), R(y, 1)
    if p["heading"] is None: continue
    hits = collections.Counter(); far = {}
    for s in np.linspace(-.48, .48, 49):
        a = math.radians(p["heading"] + s * p["fov"]); ray = LineString([(x, y), (x + 140 * math.sin(a), y + 140 * math.cos(a))]); best = None
        for k in tree.query(ray, predicate="intersects"):
            d = B[k]["g"].intersection(ray).distance(Point(x, y))
            if best is None or d < best[0]: best = (d, k)
        if best and best[0] > .5: hits[best[1]] += 1; far[best[1]] = min(far.get(best[1], 999), best[0]); p.setdefault("_x", collections.defaultdict(list))[best[1]].append(s + .5)
    xr = p.pop("_x", {}); p["buildings"] = [dict(id=B[k]["id"], dist=R(far[k], 1), px=[int(min(xr[k]) * 960), int(max(xr[k]) * 960)]) for k, n in hits.most_common(8) if n > 1]
    for q in p["buildings"]: seen[q["id"]].append((q["dist"] - (q["px"][1] - q["px"][0]) / 8, p["file"], q["px"], q["dist"]))
for b in out: b["photos"] = [dict(file=f, px=px, dist=d) for _, f, px, d in sorted(seen.get(b["id"], []))[:4]]
for a in A: a["z"] = R(ground(*np.mean(a["ring"], axis=0))[0])

dump("buildings.json", out); dump("roads.json", roads); dump("areas.json", A); dump("lines.json", Ln); dump("points.json", dict(Pt)); dump("tram.json", tram); dump("photos.json", ph)
dump("district.json", dict(district=[pj(p) for p in polys(dist)], extent_polygon=[pj(p) for p in polys(area)]))
ce = collections.defaultdict(lambda: dict(buildings=0, in_district=0))
for b in out: ce[b["cell"]]["buildings"] += 1; ce[b["cell"]]["in_district"] += b["in_district"]
nx, ny = int((X1 - X0) / CELL), int((Y1 - Y0) / CELL); cells = {}
for i in range(nx):
    for j in range(ny):
        bx = [X0 + i * CELL, Y0 + j * CELL, X0 + (i + 1) * CELL, Y0 + (j + 1) * CELL]
        if box(*bx).intersects(area): k = f"c{i:02d}_{j:02d}"; cells[k] = dict(bounds=bx, **ce[k])
dump("cells.json", cells)
dump("meta.json", dict(origin_lat=LAT0, origin_lon=LON0, z0=Z0, proj=CRS, extent=[X0, Y0, X1, Y1], cell=CELL, terrain=dict(file="terrain.npy", step=STEP, cols=W, rows=H, x0=X0, y0=Y0, note="float32, row 0 = south, value = z in the local frame"), counts=dict(buildings=len(out), buildings_in_district=sum(b["in_district"] for b in out), roads=len(roads), trees=len(Pt["tree"])),
    attribution=["© OpenStreetMap contributors (ODbL)", "Terrain, trees, street-light poles, tram lines: Sofiaplan / Municipal Enterprise Sofproect OGP, sofiaplan.bg", "Contains modified Copernicus data (DEM GLO-30, Sentinel-2 2025)", "Building height estimates: EUBUCCO v0.2 (CC BY 4.0)"]))
print({k: len(v) for k, v in sorted(Pt.items(), key=lambda a: -len(a[1]))}); print("in district", sum(b["in_district"] for b in out), "with a survey photo", sum(bool(b["photos"]) for b in out), "cells", len(cells))
print("district height sources", collections.Counter(b["height_src"] for b in out if b["in_district"]))
