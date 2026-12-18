"""c53_-2: the tower-and-panel cluster east of the Druzhba 1 slabs.

What the generic modules leave empty and this fills:
  - worn dirt paths from the stair doors of towers 65/66/67/68 and panels
    63/64 across the yards to the service roads and footways
  - a path to the little playground beside the small house, benches and a
    bin around it, a bench by the restaurant door
Sizes in metres, all heights from ground(x, y); everything is clipped to the
cell box and to the open surfaces, so nothing lands on a road or in a wall.
"""
import math
from shapely.geometry import LineString, Polygon, Point, box as sbox
from ks import D, ground, rng, surfaces, cell_box

OPEN = ("yard", "grass", "bare", "path_paved", "path_unpaved", "parking", "wood", "playground")
PATH_W = 1.4          # worn path width
PATH_DZ = 0.09        # 3 cm over the yard surface (0.06): never in the same plane
DIRT = "#b4a68d"      # dusty earth tint so the worn paths read against the grass
_SF = {}


def _union(polys):
    g = polys[0]
    for p in polys[1:]:
        g = g.union(p)
    return g


def _open_ground(cell, clip):
    """Every surface a person walks on, minus the buildings: where a worn path may lie."""
    sf = _SF
    parts = [sf[k] for k in OPEN if sf.get(k) is not None and not sf.get(k).is_empty]
    if not parts:
        return None
    g = _union(parts).intersection(clip)
    bu = [Polygon(b["ring"]) for b in D.in_cell("buildings", cell)]
    if bu:
        g = g.difference(_union(bu).buffer(0.25))
    return g


def _worn(m, og, a, b, w=PATH_W, mat="soil", lod=0):
    """One worn path; the middle wavering a little so it is not a ruler line."""
    r = rng(round(a[0]), round(a[1]), "worn")
    mx, my = (a[0] + b[0]) / 2, (a[1] + b[1]) / 2
    dx, dy = b[0] - a[0], b[1] - a[1]
    L = math.hypot(dx, dy) or 1.0
    nx, ny = -dy / L, dx / L
    k = (r.random() - 0.5) * min(4.0, L * 0.25)
    poly = LineString([a, (mx + nx * k, my + ny * k), b]).buffer(w / 2, cap_style=1).intersection(og)
    if poly.is_empty or poly.area < 1.0:
        return
    m.drape(mat, poly, PATH_DZ, 4 if not lod else 8, DIRT)


def _long_free_edge(b):
    """Longest outline edge that touches no neighbour: the facade people use."""
    E = [e for e in b.edges if e["party"] < 0.5 and e["len"] > 6]
    if not E:
        return None
    e = max(E, key=lambda q: q["len"])
    i, ring = e["i"], b["ring"]
    p, q = ring[i], ring[(i + 1) % len(ring)]
    return (p[0] + q[0]) / 2, (p[1] + q[1]) / 2, e["normal"]


def _pz(cell, x, y):
    """Standing height of a prop: over pavement 0.13, over yard/grass 0.06."""
    z = ground(x, y)
    for k in ("pavement", "path_paved", "steps"):
        g = _SF.get(k)
        if g is not None and not g.is_empty and g.contains(Point(x, y)):
            return z + 0.13
    return z + 0.06


def build(cell, m, lod):
    global _SF
    _SF = surfaces(cell)
    x0, y0, x1, y1 = cell_box(cell).bounds
    og = _open_ground(cell, sbox(x0, y0, x1, y1))
    if og is None:
        return
    # ---- worn paths from the main facade of each tower and panel
    for bid, out in (("w19790951", 20), ("w315171507", 20), ("w167327229", 18),
                     ("w167327227", 18), ("w19790943", 24), ("w19790947", 22)):
        f = _long_free_edge(D.by_id[bid])
        if not f:
            continue
        mx, my, n = f
        a = (mx + n[0] * 0.4, my + n[1] * 0.4)
        bpt = (mx + n[0] * out, my + n[1] * out)
        _worn(m, og, a, bpt, lod=lod)
        ang = math.atan2(bpt[1] - a[1], bpt[0] - a[0]) + (0.5 if rng(bid, "cut").random() < 0.5 else -0.5)
        _worn(m, og, a, (a[0] + math.cos(ang) * out * 0.7, a[1] + math.sin(ang) * out * 0.7), w=1.1, lod=lod)
    # ---- path from the restaurant door to the service road, and to the playground
    f = _long_free_edge(D.by_id["w468150761"])
    if f:
        mx, my, n = f
        _worn(m, og, (mx + n[0] * 0.4, my + n[1] * 0.4), (mx + n[0] * 16, my + n[1] * 16), w=1.6, lod=lod)
    _worn(m, og, (8930.0, -2001.0), (8914.0, -1996.0), w=1.2, lod=lod)   # playground to the tower door
    _worn(m, og, (8936.0, -2006.0), (8936.0, -2016.0), w=1.2, lod=lod)   # playground south, to the service road


def place(cell):
    global _SF
    _SF = surfaces(cell)
    r = rng(cell, "pl")
    for bid in ("w19790951", "w19790943", "w19790947"):
        f = _long_free_edge(D.by_id[bid])
        if not f:
            continue
        mx, my, n = f
        x, y = mx + n[0] * 3.0, my + n[1] * 3.0
        yield "furniture/bench_iron", x, y, _pz(cell, x, y), math.degrees(math.atan2(n[1], n[0])), 1.0
        x, y = mx + n[0] * 6.0 + n[1] * 4.0, my + n[1] * 6.0 - n[0] * 4.0
        yield "furniture/bin_steel", x, y, _pz(cell, x, y), r.uniform(0, 360), 1.0
    # tower 65/66 pair: the yard strip on the west side, clear of the service lane
    yield "furniture/bench_iron", 8920.0, -1935.5, _pz(cell, 8920.0, -1935.5), 25.0, 1.0
    yield "furniture/bin_steel", 8916.5, -1932.5, _pz(cell, 8916.5, -1932.5), r.uniform(0, 360), 1.0
    # ---- around the playground and by the restaurant door
    for x, y, rot in ((8931.0, -1997.0, 20.0), (8941.0, -2003.0, 200.0)):
        yield "furniture/bench_iron", x, y, _pz(cell, x, y), rot, 1.0
    yield "furniture/bin_steel", 8934.0, -1994.0, _pz(cell, 8934.0, -1994.0), r.uniform(0, 360), 1.0
    f = _long_free_edge(D.by_id["w468150761"])
    if f:
        mx, my, n = f
        x, y = mx + n[0] * 2.5, my + n[1] * 2.5
        yield "furniture/bench_iron", x, y, _pz(cell, x, y), math.degrees(math.atan2(n[1], n[0])), 1.0
    yield "furniture/bike_rack", 8925.0, -1930.0, _pz(cell, 8925.0, -1930.0), 90.0, 1.0   # by the tower door