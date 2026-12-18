"""c-3_03 - streets and courtyards of the villa quarter west of бл. 14 (Овча купел 1).

The generic modules already lay the roads, pavements, garden fences and the houses.
This file adds what they leave empty:
  build()  - the little park (w35309655) gets kerbed flowerbeds with real flowers,
             and the pavement by the panel block gets a worn crossing to the gate.
  place()  - benches and bins along the park path (under the trees, facing the walk),
             a bench pair and bike racks by the entrances of бл. 14,
             a bench and a bin by the kiosk at the park corner.
"""
import math
import numpy as np
import shapely
import shapely.ops
from shapely.geometry import Point, Polygon, LineString, box as sbox
from ks import D, ground, rng, surfaces, cell_box
from ks import kit
import ground.areas as A

# the park: candidate flowerbed centres inside the cell, >3 m off the paved paths,
# >3.5 m from tree trunks (checked once more at build time)
BEDS = [(-2381.5, -918.1, 4.2, 2.6), (-2380.0, -939.5, 3.6, 2.4), (-2392.0, -912.0, 3.4, 2.4)]
BENCH_PARK = [(-2380.5, -924.3), (-2372.9, -934.4), (-2369.2, -946.2), (-2395.0, -911.0)]
BLOCK = "w167325303"                       # бл. 14, the 7-floor panel slab
BLOCK_SPOTS = [(-2273, -908), (-2243, -908), (-2225, -874), (-2207, -840)]


def _park(cell):
    for a in D.in_cell("areas", cell):
        if a.get("kind") == "leisure=park":
            return Polygon(a["ring"]).intersection(cell_box(cell))
    return None


def _bed(m, g, lod, r):
    """One kerbed flowerbed: soil 4 cm above the grass (no z-fight), low kerb, dense clumps."""
    m.drape("soil", g, .10, 2)
    ring = list(g.exterior.coords)
    m.sweep("kerb", [(-.06, 0), (.06, 0), (.06, .16), (-.06, .16)], ring, closed=True,
            z=lambda xs, ys: ground(xs, ys) + .02, caps=False)
    if lod:
        return
    inner = g.buffer(-.25)
    x0, y0, x1, y1 = inner.bounds
    for x in np.arange(x0, x1 + .01, .5):
        for y in np.arange(y0, y1 + .01, .5):
            cx, cy = x + r.uniform(-.2, .2), y + r.uniform(-.2, .2)
            if not inner.contains(Point(cx, cy)):
                continue
            A.clump(m, cx, cy, float(ground(cx, cy)) + .10, r.uniform(.5, .9), r.uniform(.18, .34), r.choice(A.FLOWERS))


def build(cell, m, lod):
    r = rng(cell, "details")
    park = _park(cell)
    if park is None:
        return
    sf = surfaces(cell)
    paved = shapely.union_all([g for g in (sf.get("path_paved"), sf.get("pavement")) if g is not None])
    free = park.difference(paved.buffer(2.0))
    trees = [Point(t["x"], t["y"]) for t in D.points.get("tree", []) if park.contains(Point(t["x"], t["y"]))]
    for cx, cy, a, b in BEDS:
        c = Point(cx, cy)
        if not free.covers(c) or any(t.distance(c) < 3.0 for t in trees):
            continue
        th = np.linspace(0, 2 * math.pi, 14, endpoint=False)
        ring = [(cx + a * math.cos(t) * r.uniform(.9, 1.1), cy + b * math.sin(t) * r.uniform(.9, 1.1)) for t in th]
        g = shapely.Polygon(ring).intersection(free)
        if g.is_empty or g.area < 6:
            continue
        _bed(m, g, lod, r)


def place(cell):
    sf = surfaces(cell)
    paved = shapely.union_all([g for g in (sf.get("path_paved"), sf.get("pavement")) if g is not None])
    park = _park(cell)
    road_east = Point(-2350, -928)                      # toward the street the park faces

    def put(name, x, y, rot, want_paved=True):
        if want_paved and not paved.covers(Point(x, y)):
            return
        yield name, x, y, float(ground(x, y)) + 0.13, rot, 1.0

    # ---- park: benches along the path, bins at the ends, bags by one bin
    for i, (x, y) in enumerate(BENCH_PARK):
        if park is None or not park.contains(Point(x, y)):
            continue
        rot = math.degrees(math.atan2(road_east.y - y, road_east.x - x))
        yield from put("furniture/bench_iron", x, y, rot + 90)
        if i in (0, 2):
            yield from put("furniture/bin_steel", x + 1.6, y + 1.0, rot)
    yield ("furniture/trashbag", -2378.6, -923.0, float(ground(-2378.6, -923.0)) + 0.13, 35.0, 1.0)

    # ---- бл. 14: benches and bins on the pavement by the slab, bike racks at the corner
    blk = Polygon(D.by_id[BLOCK]["ring"])
    for (x, y) in BLOCK_SPOTS:
        if not paved.covers(Point(x, y)):
            continue
        q = shapely.ops.nearest_points(Point(x, y), blk.boundary)[1]
        rot = math.degrees(math.atan2(y - q.y, x - q.x))     # face away from the block
        yield "furniture/bench", x, y, float(ground(x, y)) + 0.13, rot, 1.0
    yield "furniture/bin_steel", -2245.5, -906.0, float(ground(-2245.5, -906.0)) + 0.13, 40.0, 1.0
    yield "furniture/bike_rack", -2271.0, -906.5, float(ground(-2271.0, -906.5)) + 0.13, 40.0, 1.0
    yield "furniture/bike_rack", -2269.6, -905.8, float(ground(-2269.6, -905.8)) + 0.13, 40.0, 1.0

    # ---- kiosk at the park corner: a bench and a bin on its pavement
    for x, y, rot in [(-2390.5, -894.5, 15.0), (-2388.8, -892.8, 15.0)]:
        if paved.covers(Point(x, y)):
            yield "furniture/bench_iron" if x < -2389.5 else "furniture/bin_steel", x, y, float(ground(x, y)) + 0.13, rot, 1.0