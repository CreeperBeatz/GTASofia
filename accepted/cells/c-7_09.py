"""c-7_09 - east end: the 1997 prefab dormitory "Военно общежитие Средец" (r6182048),
the old public building with the kindergarten and polyclinic (r6182049), a four-storey
block (w167323981), two construction sites and the tree-green of the residential area
w1311168757 between them.

What is missing on the ground and the place needs:
  * paved entrance strips from the street / pavement to the dormitory, the public
    building and w167323981 (the paths module only drew the pavement strips);
  * a worn footpath loop with a spur through the tree-green, connecting the mapped
    track and the paved path, with two benches and bins under the trees;
  * a bench and bins at the public building's entrance.
Everything is clipped against the cell's surfaces and box; sizes in metres.
"""
import math
import shapely
from shapely.geometry import LineString, Point
from shapely.ops import nearest_points
from ks import D, ground, rng, surfaces

# ---- sizes ---------------------------------------------------------------------
ENT_W = 2.8                   # entrance strip width
ENT_DZ = 0.13                 # same step as the pavement
LOOP_W = 1.2                  # worn footpath through the green
LOOP_DZ = 0.08
# the loop: from the track head, around the tree grove east of the construction sites,
# back to the track; plus a spur west to the paved north-south path
LOOP = [(-3123, 283), (-3114, 296), (-3107, 315), (-3105, 338), (-3109, 362),
        (-3118, 378), (-3130, 383), (-3136, 372), (-3130, 350), (-3124, 328),
        (-3122, 305), (-3123, 283)]
SPUR = [(-3136, 372), (-3142, 376)]

def _blocked(cell):
    sf = surfaces(cell)
    keys = ("building", "carriageway", "tram_bed", "water", "cut", "pavement",
            "path_paved", "path_unpaved", "parking", "steps", "playground", "pitch")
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
    ents = []
    for bid in ("r6182048", "r6182049", "w167323981"):
        b = D.by_id.get(bid)
        if b is None or b["cell"] != cell:
            continue
        best = None
        for g in roads:
            s, q = nearest_points(b.poly(), g)
            d = s.distance(q)
            if best is None or d < best[0]:
                best = (d, s, q)
        d, s, q = best
        ents.append((((s.x, s.y), ((s.x + q.x) / 2, (s.y + q.y) / 2), (q.x, q.y)), ENT_W))
    _drape(m, cell, ents, "paving", ENT_DZ, step)
    # worn loop + spur through the tree-green
    _drape(m, cell, [(LOOP, LOOP_W), (SPUR, LOOP_W)], "soil", LOOP_DZ, step, keep=4.0)

def place(cell):
    # benches and bins under the trees of the green, and at the public building
    z = lambda x, y: float(ground(x, y)) + 0.06
    yield "furniture/bench", -3103.5, 342.0, z(-3103.5, 342.0), 200.0, 1.0
    yield "furniture/bin_steel", -3101.5, 340.0, z(-3101.5, 340.0), 0.0, 1.0
    yield "furniture/bench", -3124.0, 374.0, z(-3124.0, 374.0), 150.0, 1.0
    yield "furniture/bin_stone", -3121.0, 371.0, z(-3121.0, 371.0), 0.0, 1.0
    yield "furniture/bench", -3052.5, 352.0, z(-3052.5, 352.0), 180.0, 1.0
    yield "furniture/bin_steel", -3051.0, 350.0, z(-3051.0, 350.0), 0.0, 1.0
    yield "furniture/bin_steel", -3053.5, 362.0, z(-3053.5, 362.0), 0.0, 1.0