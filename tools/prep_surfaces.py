"""Splits the ground of every cell into surfaces that never overlap -> data/surfaces.pkl  {cell: {class: shapely geometry}}."""
import sys, os, pickle, collections; sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import shapely
from shapely.geometry import Polygon, LineString, box
from shapely.ops import unary_union
from shapely.strtree import STRtree
from ks.data import D, DATA
PV = {"primary": 2.6, "secondary": 2.6, "tertiary": 2.2, "residential": 1.7, "unclassified": 1.5, "living_street": 1.3}
CAR = set(PV) | {"service", "primary_link", "secondary_link", "tertiary_link", "busway", "construction"}
up = [r for r in D.roads if not r["tunnel"] and not r["bridge"] and r["layer"] >= 0 and r["tags"].get("indoor") != "yes"]; ln = lambda r: LineString(r["pts"])
buf = lambda R, f=lambda r: r["width"] / 2, cap=2: unary_union([ln(r).buffer(f(r), cap_style=cap, join_style=1, quad_segs=4) for r in R]) if R else Polygon()
car = [r for r in up if r["kind"] in CAR]; foot = [r for r in up if r["kind"] in ("footway", "path", "pedestrian", "bridleway", "track")]; side = STRtree([ln(r) for r in foot if r["tags"].get("footway") == "sidewalk"] or [LineString([(1e6, 0), (1e6, 1)])])
def mapped_sidewalk(r):
    l = ln(r); z = l.buffer(r["width"] / 2 + 6, cap_style=2); return sum(side.geometries[k].intersection(z).length for k in side.query(z, predicate="intersects")) > .6 * l.length
pav = [r for r in car if r["kind"] in PV and r["tags"].get("sidewalk") not in ("no", "none", "separate") and not mapped_sidewalk(r)]; print("streets given a standard pavement:", len(pav), "with mapped pavements:", sum(r["kind"] in PV for r in car) - len(pav))
A = lambda *k: unary_union([Polygon(a["ring"], a["holes"]).buffer(0) for a in D.areas if a["kind"] in k and int(a["tags"].get("layer") or 0) >= 0 and a["tags"].get("parking") not in ("underground", "multi-storey", "rooftop")])
cut = buf([r for r in D.roads if r["layer"] < 0 and not r["tunnel"] and r["kind"] in CAR], lambda r: r["width"] / 2 + .6)
tram = unary_union([LineString(t["pts"]).buffer(1.25, cap_style=2) for t in D.tram]); own = buf([r for r in up if r["kind"] == "rail_tram"], lambda r: 1.35)
carriage = unary_union([buf(car), A("area:highway=residential", "area:highway=service", "area:highway=tertiary", "area:highway=secondary", "area:highway=primary")]).buffer(.8, join_style=1).buffer(-.8, join_style=1)   # rounds the inner corners of junctions
order = [("building", unary_union([b.poly() for b in D.buildings if not b["min_height"] and b["kind"] not in ("roof", "carport")])), ("cut", cut), ("carriageway", carriage), ("tram_bed", unary_union([tram, own])), ("water", A("natural=water", "leisure=swimming_pool")),
    ("steps", buf([r for r in up if r["kind"] == "steps"])), ("cycleway", buf([r for r in up if r["kind"] == "cycleway"])), ("pavement", unary_union([buf(pav, lambda r: r["width"] / 2 + PV[r["kind"]]), buf([r for r in foot if r["tags"].get("footway") in ("sidewalk", "crossing", "traffic_island")])])),
    ("path_paved", unary_union([buf([r for r in foot if r["tags"].get("surface") not in ("ground", "dirt", "earth", "gravel", "fine_gravel", "unpaved", "grass", "compacted", "sand", "woodchips")]), A("highway=pedestrian", "highway=footway", "platform", "place=square", "amenity=marketplace", "area:highway=footway", "area:highway=pedestrian", "leisure=outdoor_seating")])), ("path_unpaved", buf([r for r in foot if r["tags"].get("surface") in ("ground", "dirt", "earth", "gravel", "fine_gravel", "unpaved", "grass", "compacted", "sand", "woodchips")])),
    ("parking", A("amenity=parking", "highway=service", "amenity=fuel", "amenity=car_wash")), ("pitch", A("leisure=pitch")), ("playground", A("leisure=playground", "leisure=dog_park", "leisure=fitness_station")), ("flowerbed", A("landuse=flowerbed", "natural=shrubbery")), ("wood", A("natural=wood", "natural=scrub", "landuse=forest")),
    ("grass", A("landuse=grass", "natural=grassland", "leisure=park", "leisure=garden", "landuse=meadow", "landuse=village_green", "landuse=recreation_ground", "landuse=cemetery")), ("bare", A("landuse=construction", "landuse=brownfield", "natural=sand", "natural=bare_rock", "landuse=greenfield")), ("industrial", A("landuse=industrial", "landuse=garages", "landuse=railway", "landuse=retail", "landuse=commercial"))]
def clean(g):
    g = shapely.make_valid(shapely.set_precision(shapely.make_valid(g), .01)); return unary_union([p for p in shapely.get_parts(shapely.get_parts(g)) if p.geom_type == "Polygon"]) if not g.is_empty else g
ext = unary_union([Polygon(a["ring"], a["holes"]) for a in D.district["extent_polygon"]]); out = {}; stat = collections.Counter()
for c, v in D.cells.items():
    rest = box(*v["bounds"]).intersection(ext); d = {}
    for k, g in order:
        if rest.is_empty: break
        g = shapely.intersection(clean(shapely.clip_by_rect(g, *v["bounds"])), rest, grid_size=.01); g = unary_union([p for p in (getattr(g, "geoms", [g])) if p.geom_type in ("Polygon", "MultiPolygon")]) if not g.is_empty else g
        if g.area > .05: d[k] = g; rest = clean(shapely.difference(rest, g, grid_size=.01)); stat[k] += g.area
    rest = unary_union([p for p in getattr(rest, "geoms", [rest]) if p.geom_type in ("Polygon", "MultiPolygon")]) if not rest.is_empty else rest
    if rest.area > .05: d["yard"] = rest; stat["yard"] += rest.area                    # everything between buildings: worn grass, soil, some paving
    out[c] = d
pickle.dump(out, open(DATA + "surfaces.pkl", "wb")); print({k: round(v) for k, v in stat.most_common()}, "m2; total km2", round(sum(stat.values()) / 1e6, 2), os.path.getsize(DATA + "surfaces.pkl") / 1e6, "MB")
