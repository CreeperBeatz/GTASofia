"""c07_04 — Borovo: blk 223 / 223А, the Ястребец 11 clinic, the Природа 2 offices and the
south commercial / garage zone.

Adds the worn-soil footpaths the map has no geometry for (the bench grove park, between the
garages and the pavilions), the courtyard paving of blk 223 / 223А, and small flower beds in
the park. Props: a few extra benches, bins, bike racks and shrubs.
"""
import math
import numpy as np
import shapely
from shapely.geometry import LineString, Point, Polygon
from shapely.ops import unary_union

from ks import D, ground, rng, surfaces, cell_box
from ks import roads

PAV_Z = 0.08          # over the yard patches (those reach 0.055 m)
DIRT_Z = 0.08
PAV_COL = "#b2aca1"
SOIL_COL = "#a8977c"

KEEP = ("building", "carriageway", "pavement", "path_paved", "path_unpaved", "playground",
        "parking", "water", "pitch", "steps", "cycleway", "tram_bed")


def _keep(sf):
    parts = [sf[k] for k in KEEP if sf.get(k) is not None and not sf[k].is_empty]
    return unary_union(parts) if parts else Point(1e9, 1e9)


def _park_paths(m, sf, keep, zone, step):
    """Worn soil paths through the bench-grove park: link benches, playground and pitch."""
    benches = [(p["x"], p["y"]) for p in D.points.get("bench", ()) if p["cell"] == "c07_04"]
    if len(benches) < 4:
        return
    lines = []
    # chain the benches into a couple of walks (nearest-neighbour, short hops only)
    pts = list(benches)
    for _ in range(3):
        if len(pts) < 2:
            break
        a = min(pts, key=lambda p: (p[0] + 280) ** 2 + (p[1] + 645) ** 2)
        chain, cur = [a], a
        rest = [p for p in pts if p != a]
        while rest:
            nxt = min(rest, key=lambda p: math.dist(cur, p))
            if math.dist(cur, nxt) > 25:
                break
            chain.append(nxt); rest.remove(nxt); cur = nxt
        if len(chain) > 1:
            lines.append(LineString(chain).buffer(0.9, join_style=2))
            for p in chain:
                pts.remove(p)
    # pitch and playground joins
    for aid in ("w1207888817", "w1208023332"):
        g = next((Polygon(a["ring"], a["holes"]) for a in D.areas if a["id"] == aid), None)
        if g is None:
            continue
        c = g.centroid
        lines.append(LineString([(c.x, c.y), (-280, -645)]).buffer(0.9, join_style=2))
    paths = unary_union(lines).intersection(zone).difference(keep)
    if not paths.is_empty:
        m.drape("soil", paths, DIRT_Z, step, SOIL_COL)


def build(cell, m, lod):
    sf = surfaces(cell)
    keep = _keep(sf)
    bx = cell_box(cell).buffer(2.0)
    r = rng(cell, "cells")
    step = 8 if lod == 0 else 16
    ground_area = unary_union([sf[k] for k in ("yard", "grass", "wood", "bare") if sf.get(k) is not None and not sf[k].is_empty])

    # ============================================================ bench-grove park
    park = ground_area.intersection(Polygon([(-320, -680), (-240, -680), (-240, -600), (-320, -600)]))
    _park_paths(m, sf, keep, park, step)
    # a small round flower bed in the grove centre
    bed = Point(-280, -645).buffer(3.0).difference(keep).intersection(park)
    if not bed.is_empty:
        m.drape("soil", bed, DIRT_Z, step, "#8a7355")

    # ============================================================ blk 223 / 223А courtyards
    for bid in ("w166218551", "w166218552", "w306973785"):
        b = D.by_id.get(bid)
        if b is None:
            continue
        skirt = b.poly().buffer(1.5, join_style=2).difference(b.poly().buffer(-0.2))
        paths = skirt.intersection(ground_area).difference(keep).intersection(bx)
        if not paths.is_empty:
            m.drape("paving", paths, PAV_Z, step, PAV_COL)
            m.cover(bid)

    # ============================================================ commercial / garage zone
    # paved forecourt along the shop pavilions (they stand on lawn otherwise)
    for b in D.in_cell("buildings", cell):
        if b["kind"] != "commercial" or b.get("arch_now") not in (None, "retail", "fallback"):
            continue
        skirt = b.poly().buffer(3.0, join_style=2).difference(b.poly().buffer(-0.2))
        fore = skirt.intersection(ground_area).difference(keep).intersection(bx)
        if not fore.is_empty and fore.area > 6:
            m.drape("paving", fore, PAV_Z, step, "#b6b0a5")
            m.cover(b["id"])

    # worn walks from the service road across the parking to the pavilions and garages
    zones = []
    for aid in ("w445820899", "w445820927"):
        g = next((Polygon(a["ring"], a["holes"]) for a in D.areas if a["id"] == aid), None)
        if g is not None:
            zones.append(g)
    if zones:
        zone = unary_union(zones).intersection(bx)
        gar = [b for b in D.in_cell("buildings", cell) if b["kind"] in ("garages", "garage")]
        lines = []
        for b in gar:
            c = b.poly().centroid
            lines.append(LineString([c, (c.x + 8, c.y - 6)]).buffer(1.0, join_style=2))
        # one walk along the garage rows
        if len(gar) >= 2:
            cs = sorted((b.poly().centroid for b in gar), key=lambda p: p.y)
            lines.append(LineString([(p.x, p.y) for p in cs]).buffer(1.0, join_style=2))
        paths = unary_union(lines).intersection(zone).difference(keep)
        if not paths.is_empty:
            m.drape("soil", paths, DIRT_Z, step, SOIL_COL)


def place(cell):
    r = rng(cell, "extra")
    hs = unary_union([b.poly().buffer(-0.3) for b in D.buildings])

    def ok(x, y):
        return not roads.in_lane(x, y, 0.4) and not hs.contains(Point(x, y))

    # extra benches along the new park walks
    for x, y, rot in ((-272, -652, 200), (-288, -638, 20), (-262, -641, 110), (-296, -655, 300)):
        if ok(x, y):
            yield "furniture/bench_flat", x, y, ground(x, y) + 0.07, rot + r.uniform(-6, 6), 1.0
    # shrubs around the grove flower bed
    for i in range(8):
        a = i * math.pi / 4 + r.uniform(-0.2, 0.2)
        x, y = -280 + math.cos(a) * 4.2, -645 + math.sin(a) * 4.2
        if ok(x, y):
            yield "trees/shrub", x, y, ground(x, y) + 0.07, r.uniform(0, 360), r.uniform(0.8, 1.4)
    # bins by the commercial pavilion entrance and the 223А staircases
    for x, y in ((-344, -701), (-352, -701), (-386, -668)):
        if ok(x, y):
            yield "furniture/bin_steel", x, y, ground(x, y) + 0.07, r.uniform(0, 360), 1.0
    # bike racks at the blk 223 staircase entrances
    for x, y in ((-262, -634), (-256, -628)):
        if ok(x, y):
            yield "furniture/bike_rack", x, y, ground(x, y) + 0.13, r.uniform(0, 180), 1.0