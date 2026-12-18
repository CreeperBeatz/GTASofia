"""c-8_09 - the depot / institution edge west of the village: four-storey workshop blocks
(w167324998, w443461463), a transport hall (w390139774) and small houses, wrapped by a
service road loop; the north half is woodland.

What the service yard lacks and a depot always has:
  * concrete aprons where the service road meets the workshop entrances;
  * a gravel parking strip along the road bend, with the shift's cars and a van;
  * waste containers by the big block and by the hall.
Everything is clipped against the cell's surfaces and box; sizes in metres.
"""
import math
import shapely
from shapely.geometry import LineString, Point
from shapely.ops import nearest_points
from ks import D, ground, rng, surfaces

# ---- sizes ---------------------------------------------------------------------
APRON_W = 3.2                 # concrete strip from road to entrance
APRON_DZ = 0.05
PAVE_DZ = 0.13
GRAVEL_DZ = 0.04
PARK = ((-3231.0, 220.0), (-3207.0, 229.0))     # the road bend the parking strip follows
PARK_W = 7.5
PARK_ROT = -68.0              # cars stand head-in, towards the road

def _blocked(cell):
    sf = surfaces(cell)
    keys = ("building", "carriageway", "tram_bed", "water", "cut", "pavement",
            "path_paved", "path_unpaved", "parking", "steps")
    gs = [sf[k] for k in keys if sf.get(k) is not None and not shapely.is_empty(sf[k])]
    g = shapely.union_all(gs) if gs else shapely.Polygon()
    shapely.prepare(g)
    return g

def _corridor(pts, w):
    return LineString(pts).buffer(w / 2.0, cap_style=1, join_style=1, quad_segs=3)

def _drape(m, cell, segs, mat, dz, step, keep=6.0):
    bad = _blocked(cell)
    bb = shapely.box(*D.cells[cell]["bounds"])
    for pts, w in segs:
        g = _corridor(pts, w).intersection(bb).difference(bad)
        if g.is_empty:
            continue
        for q in (g.geoms if g.geom_type == "MultiPolygon" else [g]):
            if q.area >= keep:
                m.drape(mat, q, dz, step)

def build(cell, m, lod):
    step = 2 if lod == 0 else 8
    roads = [LineString(r["pts"]) for r in D.in_cell("roads", cell) if len(r["pts"]) > 1]
    aprons, tracks = [], []
    for b in D.in_cell("buildings", cell):
        p = b.poly()
        best = None
        for g in roads:
            s, q = nearest_points(p, g)
            d = s.distance(q)
            if best is None or d < best[0]:
                best = (d, s, q)
        d, s, q = best
        if b["kind"] in ("transportation",) or b["levels"] >= 4:
            aprons.append((((s.x, s.y), (q.x, q.y)), APRON_W))      # concrete to the big doors
        elif d < 16:
            tracks.append((((s.x, s.y), (q.x, q.y)), 1.3))          # worn track to the small houses
    _drape(m, cell, aprons, "concrete", APRON_DZ, step)
    _drape(m, cell, tracks, "soil", 0.07, step)
    # gravel parking strip along the bend, north of the carriageway
    g = _corridor(PARK, PARK_W).intersection(shapely.box(*D.cells[cell]["bounds"])).difference(_blocked(cell))
    if not g.is_empty:
        for q in (g.geoms if g.geom_type == "MultiPolygon" else [g]):
            if q.area >= 20:
                m.drape("gravel", q, GRAVEL_DZ, step)

def place(cell):
    # the shift's cars, head-in along the bend; one van at the end of the row
    cars = (("logan", -3233.5, 224.5), ("punto", -3231.0, 225.5), ("hatch", -3228.2, 226.6),
            ("compact", -3225.4, 227.7), ("suzuki", -3222.6, 228.8), ("hatch5", -3219.8, 229.9))
    for n, x, y in cars:
        r = rng(x, y, "park")
        yield "vehicles/" + n, x, y, float(ground(x, y)) + GRAVEL_DZ, PARK_ROT + r.uniform(-4, 4), 1.0
    x, y = -3217.0, 231.0
    yield "vehicles/ducato", x, y, float(ground(x, y)) + GRAVEL_DZ, PARK_ROT + 2.0, 1.0
    # waste containers: by the workshop block and by the hall
    x, y = -3247.5, 213.5
    yield "furniture/container_green", x, y, float(ground(x, y)) + 0.06, 24.0, 1.0
    x, y = -3239.5, 298.5
    yield "furniture/container", x, y, float(ground(x, y)) + 0.06, 32.0, 1.0