"""c52_-3: the Obikolna corner - clinic, retail block with parking, car wash,
the big under-construction frame, and the metro line running along the road.

What the generic modules leave empty and this fills:
  - worn dirt paths from the clinic and the retail doors across the grass and
    yard to the footways, and from the car wash to the service road
  - benches by the clinic entrance, bins and a bike rack on the retail side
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
    # ---- worn paths from the main facade of the retail block and the site
    for bid, out in (("w467829062", 22), ("w1562161493", 16)):
        f = _long_free_edge(D.by_id[bid])
        if not f:
            continue
        mx, my, n = f
        a = (mx + n[0] * 0.4, my + n[1] * 0.4)
        bpt = (mx + n[0] * out, my + n[1] * out)
        _worn(m, og, a, bpt, lod=lod)
        ang = math.atan2(bpt[1] - a[1], bpt[0] - a[0]) + (0.5 if rng(bid, "cut").random() < 0.5 else -0.5)
        _worn(m, og, a, (a[0] + math.cos(ang) * out * 0.7, a[1] + math.sin(ang) * out * 0.7), w=1.1, lod=lod)
    # ---- the clinic: the long facade facing the Obikolna side (normal to the west)
    cl = [e for e in D.by_id["w1153492342"].edges if e["party"] < 0.5 and e["len"] > 6 and e["normal"][0] < -0.5]
    if cl:
        e = max(cl, key=lambda q: q["len"])
        i, ring = e["i"], D.by_id["w1153492342"]["ring"]
        p, q = ring[i], ring[(i + 1) % len(ring)]
        mx, my = (p[0] + q[0]) / 2, (p[1] + q[1]) / 2
        n = e["normal"]
        _worn(m, og, (mx + n[0] * 0.4, my + n[1] * 0.4), (8713.0, -2179.0), lod=lod)
    # ---- car wash to the service road, and the hut door to the footway
    f = _long_free_edge(D.by_id["w167326508"])
    if f:
        mx, my, n = f
        _worn(m, og, (mx + n[0] * 0.4, my + n[1] * 0.4), (mx + n[0] * 14, my + n[1] * 14), w=1.8, lod=lod)
    f = _long_free_edge(D.by_id["w1488406230"])
    if f:
        mx, my, n = f
        _worn(m, og, (mx + n[0] * 0.4, my + n[1] * 0.4), (mx + n[0] * 12, my + n[1] * 12), w=1.2, lod=lod)


def place(cell):
    global _SF
    _SF = surfaces(cell)
    r = rng(cell, "pl")
    # ---- clinic: benches on the grass in front of the long west facade, bin at the end
    cl = [e for e in D.by_id["w1153492342"].edges if e["party"] < 0.5 and e["len"] > 6 and e["normal"][0] < -0.5]
    if cl:
        e = max(cl, key=lambda q: q["len"])
        i, ring = e["i"], D.by_id["w1153492342"]["ring"]
        p, q = ring[i], ring[(i + 1) % len(ring)]
        mx, my = (p[0] + q[0]) / 2, (p[1] + q[1]) / 2
        n = e["normal"]
        dx, dy = q[0] - p[0], q[1] - p[1]
        L = math.hypot(dx, dy) or 1.0
        tx, ty = dx / L, dy / L
        rot = math.degrees(math.atan2(n[1], n[0]))
        for s in (-4.0, 2.0):
            x, y = mx + n[0] * 2.2 + tx * s, my + n[1] * 2.2 + ty * s
            yield "furniture/bench_iron", x, y, _pz(cell, x, y), rot, 1.0
        x, y = mx + n[0] * 2.5 + tx * 6.0, my + n[1] * 2.5 + ty * 6.0
        yield "furniture/bin_steel", x, y, _pz(cell, x, y), r.uniform(0, 360), 1.0
    # ---- retail: bins at the parking side, bike rack by the door
    f = _long_free_edge(D.by_id["w467829062"])
    if f:
        mx, my, n = f
        for t in (3.0, 7.0):
            x, y = mx + n[0] * t + n[1] * 5.0, my + n[1] * t - n[0] * 5.0
            yield "furniture/bin_steel", x, y, _pz(cell, x, y), r.uniform(0, 360), 1.0
        x, y = mx + n[0] * 2.0 - n[1] * 4.0, my + n[1] * 2.0 + n[0] * 4.0
        yield "furniture/bike_rack", x, y, _pz(cell, x, y), math.degrees(math.atan2(n[1], n[0])) + 90.0, 1.0
    # ---- construction site: a bin by the gate on the road side
    f = _long_free_edge(D.by_id["w1562161493"])
    if f:
        mx, my, n = f
        x, y = mx + n[0] * 2.5, my + n[1] * 2.5
        yield "furniture/bin_steel", x, y, _pz(cell, x, y), r.uniform(0, 360), 1.0