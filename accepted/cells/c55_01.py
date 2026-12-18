"""c55_01 — church Св. Преп. Наум Охридски, blk 154 and the water footbridge.

The church stands in a grass plot; only its south and west sides have the
mapped paving. Here: the churchyard paving wraps the rest (kerb edge like the
playgrounds get), blk 154 gets a paved apron along its entrance face with
spurs to the service road, and a few benches/bin join the mapped furniture.
"""
import math

import numpy as np
import shapely
from shapely.geometry import LineString, Point, Polygon
from shapely.ops import nearest_points

from ks import D, ground, rng, surfaces, cell_box

# ---- sizes (m) ----------------------------------------------------------------
YARD_DZ = 0.13          # same as the mapped path_paved
KERB_H = 0.15           # kerb edge around the churchyard
APRON_D = 2.6           # depth of the paved strip along blk 154
SPUR_W = 1.8            # entrance spurs to the road
DRIVE = set("motorway trunk primary secondary tertiary unclassified residential living_street service motorway_link trunk_link secondary_link tertiary_link busway road".split())


def _g(sf, k):
    q = sf.get(k)
    return q if q is not None and not q.is_empty else None


def _churchyard(cell, m, lod):
    """Paved churchyard around the church, minus what is already paved."""
    b = D.by_id["w167326893"]
    poly = Polygon(b["ring"]).buffer(3.4, join_style=1, quad_segs=6).intersection(cell_box(cell))
    sf = surfaces(cell)
    cut = shapely.union_all([q for q in (_g(sf, k) for k in
        ("building", "water", "cut", "steps", "parking", "path_paved", "pavement", "path_unpaved",
         "carriageway", "wood", "tram_bed")) if q is not None])
    p = poly.difference(cut)
    if p.is_empty:
        return
    m.drape("paving_slab", p, YARD_DZ, 2)
    if lod:
        return
    rings = [p] if p.geom_type == "Polygon" else list(p.geoms)
    for q in rings:
        if q.geom_type != "Polygon" or q.length < 6:
            continue
        m.sweep("kerb", [(-0.06, 0.0), (0.06, 0.0), (0.06, KERB_H), (-0.06, KERB_H)],
                list(q.exterior.coords), z=lambda xs, ys: ground(xs, ys) + YARD_DZ, closed=True, caps=False)


def _blk154(cell, m, lod):
    """Paved apron along the entrance face of blk 154 + spurs to the service road."""
    b = D.by_id["w167327040"]
    ring = b["ring"]
    e = b["edges"][0]                       # the long entrance face (SW)
    i = e["i"]
    p0, p1 = np.array(ring[i]), np.array(ring[(i + 1) % len(ring)])
    n = np.array(e["normal"])               # outwards, towards the road side
    strip = Polygon([tuple(p0), tuple(p1), tuple(p1 + n * APRON_D), tuple(p0 + n * APRON_D)])
    roads = [r for r in D.roads if r.get("kind") in DRIVE and not r.get("bridge") and not r.get("tunnel") and len(r["pts"]) > 1]
    sf = surfaces(cell)
    cut = shapely.union_all([q for q in (_g(sf, k) for k in
        ("building", "water", "carriageway", "path_paved", "pavement", "path_unpaved", "steps", "parking")) if q is not None])
    parts = [strip]
    for ent in b.get("entrances", []):
        if ent.get("edge") != i:
            continue
        at = float(ent.get("at", 0))
        L = float(np.hypot(*(p1 - p0)))
        q = p0 + (p1 - p0) * (at / L)
        a = Point(*(q + n * APRON_D))
        best = None
        for r in roads:
            rl = LineString(r["pts"])
            bp = nearest_points(a, rl)[1]
            d = float(a.distance(bp))
            if best is None or d < best[1]:
                best = (bp, d, r)
        if best is None:
            continue
        bp, d, r = best
        if not 1.0 < d < 12:
            continue
        # spur runs to the road centre; the carriageway cut trims it at the road edge
        parts.append(LineString([tuple(a.coords[0]), tuple(bp.coords[0])]).buffer(SPUR_W / 2, cap_style=2))
    p = shapely.union_all(parts).intersection(cell_box(cell)).difference(cut).difference(Polygon(b["ring"]).buffer(0.05))
    if p.is_empty:
        return
    m.drape("paving", p, YARD_DZ, 2)


def build(cell, m, lod):
    _churchyard(cell, m, lod)
    _blk154(cell, m, lod)


def place(cell):
    # benches by blk 154 (the church already has its three mapped ones)
    yield "furniture/bench", 9229.0, -1262.0, ground(9229.0, -1262.0) + 0.06, 145.0, 1.0
    yield "furniture/bin_steel", 9231.5, -1259.0, ground(9231.5, -1259.0) + 0.06, 0.0, 1.0