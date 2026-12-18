"""Cell c41_09 — the SkyCity mall with its sea of parking, Б.С.Р. office, the two 15-storey
towers (бл.62/63) and the wood wedge between them.

Hand-made details (lod 0 only):
  - worn slab desire-line from the east car park across the grass to the mall's
    north-west doors (where the mapped steps are), and a short worn link from the
    paved court to the brick block's entrance steps;
  place(): benches and bins on the mall forecourt path, picnic tables in the wood,
    bike racks at the south entrance plaza.
Sizes in metres, everything follows the terrain.
"""
import math
import numpy as np
import shapely
from shapely.geometry import LineString, Point, Polygon
from ks import D, ground, rng, surfaces, cell_box
from ks import roads as R

WORN = ("#d8d4cc", "#c8c4bc", "#bcb8b0")   # paving_slab tints, same family as the paths module


def _polys(g):
    if g is None or g.is_empty: return []
    return list(g.geoms) if g.geom_type.startswith("Multi") else [g]


def _worn(cell, m, legs, half_w=0.8):
    """Worn slab path along a polyline; anything landing on road / building is cut away."""
    sf = surfaces(cell)
    cuts = [g for g in (sf.get("carriageway"), sf.get("building"), sf.get("tram_bed"), sf.get("water")) if g is not None and not g.is_empty]
    r = rng(cell, "worn")
    for line in legs:
        P = [np.array(p, float) for p in line]
        for i in range(len(P) - 1):
            d = P[i + 1] - P[i]; Ln = float(np.linalg.norm(d))
            if Ln < 1.0: continue
            n = np.array([-d[1], d[0]]) / Ln * half_w
            poly = Polygon([tuple(P[i] + n), tuple(P[i + 1] + n), tuple(P[i + 1] - n), tuple(P[i] - n)])
            for g in cuts:
                if not poly.intersects(g): continue
                poly = poly.difference(g.buffer(0.15))
            if poly.is_empty: continue
            for q in _polys(poly):
                if q.area < 2.0: continue
                m.drape("paving_slab", q, 0.13, 2, r.choice(WORN))


def build(cell, m, lod):
    if lod: return
    # east car park -> mall north-west doors (mapped steps at 6488,311)
    _worn(cell, m, [[(6546, 296), (6524, 306), (6500, 310), (6490, 308)]])
    # paved court (6479,324) -> brick block entrance steps (6457,325)
    _worn(cell, m, [[(6477, 323), (6462, 324), (6455, 325)]], half_w=0.9)


def _surf_at(sf, x, y):
    for k, g in sf.items():
        if g is not None and not g.is_empty and g.contains(Point(x, y)): return k
    return None


def place(cell):
    """Forecourt benches and bins, wood picnic tables, bike racks at the south plaza."""
    sf = surfaces(cell)
    blds = [Polygon(b["ring"]).buffer(0.4) for b in D.in_cell("buildings", cell)]
    def ok(x, y, allow):
        if R.in_lane(x, y, 0.2): return False
        if any(p.contains(Point(x, y)) for p in blds): return False
        return _surf_at(sf, x, y) in allow
    out = []
    items = [
        # mall forecourt, north-west doors
        ("furniture/bench", 6493.0, 306.0, 115), ("furniture/bin_steel", 6496.0, 307.5, 0),
        # along the worn desire-line, on the grass edge
        ("furniture/bench_iron", 6522.0, 309.0, 200),
        # paved court by the brick block
        ("furniture/bin_steel", 6472.0, 322.0, 0),
        # south entrance plaza
        ("furniture/bike_rack", 6531.0, 206.0, 15), ("furniture/bike_rack", 6532.5, 206.8, 15),
        ("furniture/bench", 6557.0, 210.0, 300), ("furniture/bin_steel", 6554.5, 209.0, 0),
        # wood wedge between the towers
        ("furniture/picnic_table", 6561.0, 320.0, 30), ("furniture/picnic_table", 6572.0, 312.0, 120),
        ("furniture/bench_iron", 6567.0, 322.0, 210),
        # north green by w286872259
        ("furniture/bench", 6547.0, 384.0, 160),
        # paved court by бл.63
        ("furniture/bench", 6535.0, 353.0, 90), ("furniture/bin_steel", 6538.0, 353.0, 0),
    ]
    for name, x, y, rot in items:
        if not ok(x, y, ("pavement", "yard", "grass", "path_paved", "wood", "steps")): continue
        z = ground(x, y) + (0.13 if _surf_at(sf, x, y) in ("pavement", "path_paved", "steps") else 0.0)
        out.append((name, x, y, z, rot, 1.0))
    return out