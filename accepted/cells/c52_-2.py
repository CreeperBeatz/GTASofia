"""c52_-2: the Druzhba 1 slab courtyard (bl. 58-62) around tower 60 and the metro square.

What the generic modules leave empty and this fills:
  - worn dirt paths people actually take from the stair doors of the slabs and
    tower across the yard to the footways and the two metro entrances
  - benches and bins by the facades, a clothes line in the sheltered corner
    between tower 60 and bl. 58, bike racks at the metro entrances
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
    # ---- worn paths from the main facade of each slab and the tower, plus the cut corner
    for bid, out in (("w19790828", 26), ("w16298327", 22), ("w16298273", 26), ("w16298294", 18)):
        f = _long_free_edge(D.by_id[bid])
        if not f:
            continue
        mx, my, n = f
        a = (mx + n[0] * 0.4, my + n[1] * 0.4)
        bpt = (mx + n[0] * out, my + n[1] * out)
        _worn(m, og, a, bpt, lod=lod)
        ang = math.atan2(bpt[1] - a[1], bpt[0] - a[0]) + (0.5 if rng(bid, "cut").random() < 0.5 else -0.5)
        _worn(m, og, a, (a[0] + math.cos(ang) * out * 0.7, a[1] + math.sin(ang) * out * 0.7), w=1.1, lod=lod)
    # ---- the old path from the little house past bl. 58 to the service road
    _worn(m, og, (8746, -1812), (8762, -1836), w=1.2, lod=lod)
    # ---- clothes line in the sheltered corner between tower 60 and bl. 58
    if lod:
        return
    r = rng(cell, "line")
    a, bpt, h = (8741.5, -1890.0), (8741.5, -1897.0), 2.1
    for t in (0.0, 1.0):
        x, y = a[0] + (bpt[0] - a[0]) * t, a[1] + (bpt[1] - a[1]) * t
        m.box("metal_dark", (x, y, ground(x, y) + h / 2 - 0.1), (0.09, 0.09, h), 0.0, "#8d9094", bottom=False)
    za, zb = ground(*a) + h, ground(*bpt) + h
    L = math.hypot(bpt[0] - a[0], bpt[1] - a[1])
    ang = math.degrees(math.atan2(bpt[1] - a[1], bpt[0] - a[0]))
    for dz in (0.0, -0.35):
        m.box("metal", ((a[0] + bpt[0]) / 2, (a[1] + bpt[1]) / 2, (za + zb) / 2 + dz),
              (L, 0.015, 0.015), ang, "#7d8083", bottom=False)
    for k, col in enumerate(("#d8d5cc", "#aebecd", "#cfc4a8", "#b0562e")):
        if r.random() < 0.25:
            continue
        t = 0.2 + 0.22 * k + r.uniform(-0.04, 0.04)
        x, y = a[0] + (bpt[0] - a[0]) * t, a[1] + (bpt[1] - a[1]) * t
        zt = za + (zb - za) * t
        m.quad("fabric", (x - 0.05, y - 0.35, zt - 0.05), (x - 0.05, y + 0.35, zt - 0.05),
               (x - 0.05, y + 0.35, zt - 0.85), (x - 0.05, y - 0.35, zt - 0.85), color=col)


def place(cell):
    global _SF
    _SF = surfaces(cell)
    r = rng(cell, "pl")
    for bid in ("w19790828", "w16298327", "w16298273", "w16298294"):
        f = _long_free_edge(D.by_id[bid])
        if not f:
            continue
        mx, my, n = f
        x, y = mx + n[0] * 3.0, my + n[1] * 3.0
        yield "furniture/bench_iron", x, y, _pz(cell, x, y), math.degrees(math.atan2(n[1], n[0])), 1.0
        x, y = mx + n[0] * 6.0 - n[1] * 4.0, my + n[1] * 6.0 + n[0] * 4.0
        yield "furniture/bin_steel", x, y, _pz(cell, x, y), r.uniform(0, 360), 1.0
    for x, y in ((8719.0, -1920.0), (8754.0, -1939.5)):        # bike racks at the two metro entrances
        yield "furniture/bike_rack", x, y, _pz(cell, x, y), 90.0, 1.0
    for x, y in ((8736.0, -1888.0), (8772.0, -1862.0)):        # picnic tables in the yard
        yield "furniture/picnic_table", x, y, _pz(cell, x, y), r.uniform(0, 180), 1.0