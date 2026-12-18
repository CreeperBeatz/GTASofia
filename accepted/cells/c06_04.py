"""c06_04 — Krasno Selo, north-west of the sample: blk 212/213, ДГ №8 „Проф. д-р Елка Петрова“
with its yard, the Karpati 8/10 corner, and a construction site on Ген. Стефан Тошев.

This cell adds the things map data has no geometry for:
  * paved aprons and paths in the kindergarten yard (data only has bare yard + two playgrounds),
  * small flower beds by the kindergarten entrances,
  * a site fence + cabins around the new building at w1490229510.
Everything stays out of the traffic lanes and inside the cell box.
"""
import math
import numpy as np
import shapely
from shapely.geometry import LineString, Point, Polygon
from shapely.ops import unary_union

from ks import D, ground, rng, surfaces, cell_box
from ks import roads

PAV_Z = 0.08          # paved paths over the yard patches (those reach 0.055 m)
DIRT_Z = 0.08         # worn soil paths
PAV_COL = "#b2aca1"   # muted concrete dust, like paths.py path_paved
SOIL_COL = "#a5947a"

KEEP = ("building", "carriageway", "pavement", "path_paved", "path_unpaved", "playground",
        "parking", "water", "pitch", "steps", "cycleway", "tram_bed")


def _keep(sf):
    return unary_union([sf[k] for k in KEEP if sf.get(k) is not None and not sf[k].is_empty])


def _ds(m, mat, a, b, c, d, color=None):
    """One quad seen from both sides (fences are single sheets)."""
    m.quad(mat, a, b, c, d, color)
    m.quad(mat, d, c, b, a, color)


def build(cell, m, lod):
    sf = surfaces(cell)
    keep = _keep(sf)
    bx = cell_box(cell).buffer(2.0)
    r = rng(cell, "cells")
    step = 8 if lod == 0 else 16

    # ============================================================ ДГ №8 yard
    kg_area = next((Polygon(a["ring"], a["holes"]) for a in D.areas
                    if a["id"] == "w313321136"), None)
    kgs = [b for b in D.in_cell("buildings", cell) if b["kind"] == "kindergarten"]
    if kg_area is not None and kgs:
        zone = kg_area.buffer(10.0).intersection(bx)
        # paved apron 1.6 m around each kindergarten wing + corridors between them
        apron = unary_union([b.poly().buffer(1.7, join_style=2) for b in kgs])
        pts = sorted((b.poly().centroid for b in kgs), key=lambda p: (p.x, p.y))
        for a, b in zip(pts, pts[1:]):
            apron = unary_union([apron, LineString([a, b]).buffer(1.3, join_style=2)])
        # the playground by the middle wing gets a paved ring too
        play = sf.get("playground")
        if play is not None and not play.is_empty:
            pc = play.centroid
            near = min(pts, key=lambda p: p.distance(pc))
            apron = unary_union([apron, LineString([near, pc]).buffer(1.2, join_style=2)])
        paths = apron.intersection(zone).difference(keep).difference(
            unary_union([b.poly() for b in D.buildings if b.poly().intersects(zone)]))
        if not paths.is_empty:
            m.drape("paving", paths, PAV_Z, step, PAV_COL)
            m.cover("w313321136")
        # flower beds: small beds around the big wing, kept off the paved corridors
        big = max(kgs, key=lambda b: b.poly().area)
        bp = big.poly()
        x0, y0, x1, y1 = bp.bounds
        beds = []
        sides = (((x0 + x1) / 2, y0 - 2.4), ((x0 + x1) / 2, y1 + 2.4),
                 (x0 - 2.4, (y0 + y1) / 2), (x1 + 2.4, (y0 + y1) / 2))
        for sx, sy in sides:
            for t in (-0.22, 0.22):
                if abs(sx - (x0 + x1) / 2) > 0.1:               # east / west sides
                    cx, cy = sx, (y0 + y1) / 2 + t * (y1 - y0)
                else:
                    cx, cy = (x0 + x1) / 2 + t * (x1 - x0), sy
                bed = Point(cx, cy).buffer(1.5).difference(keep).intersection(zone)
                if not bed.is_empty and bed.area > 1.5:
                    beds.append(bed)
        if beds:
            m.drape("soil", unary_union(beds), DIRT_Z, step, "#8a7355")
        m.cover("w313321136")

    # ============================================================ construction site
    site = D.by_id.get("w1490229510")
    if site is not None:
        p = Polygon(site["ring"])
        hs = unary_union([b.poly().buffer(-0.3) for b in D.buildings])
        fence_line = p.exterior.buffer(0.7, join_style=1).exterior
        ring = list(fence_line.coords)
        # gate opening on the north side, towards Ген. Стефан Тошев
        gx = (p.bounds[0] + p.bounds[2]) / 2
        us = []
        u = 0.0
        for a, b in zip(ring, ring[1:] + ring[:1]):
            L = math.dist(a, b)
            if (a[0] - gx) * (b[0] - gx) < 0 and (a[1] + b[1]) / 2 > p.bounds[3] - 8:
                us.append(u + L * (gx - a[0]) / (b[0] - a[0]))
            u += L
        gate = (min(us) - 3, max(us) + 3) if us else None
        # panels: resample to ~1.5 m and skip any piece touching the cell border,
        # a lane or the building itself (the plot has sharp diagonal wings)
        segs = []
        u = 0.0
        closed = ring + ring[:1]
        for a, b in zip(closed, closed[1:]):
            L = math.dist(a, b)
            if L < 1e-6:
                u += L
                continue
            n = max(1, int(L / 1.5))
            for i in range(n):
                t0, t1 = i / n, (i + 1) / n
                p0 = (a[0] + (b[0] - a[0]) * t0, a[1] + (b[1] - a[1]) * t0)
                p1 = (a[0] + (b[0] - a[0]) * t1, a[1] + (b[1] - a[1]) * t1)
                mid = ((p0[0] + p1[0]) / 2, (p0[1] + p1[1]) / 2)
                su = u + L * t0
                in_gate = bool(gate and su + L / n > gate[0] and su < gate[1])
                clear = all(not hs.contains(Point(q)) for q in (p0, mid, p1)) \
                    and not roads.in_lane(*mid, 0.3)
                if all(bx.buffer(-1.0).covers(Point(q)) for q in (p0, mid, p1)) and clear and not in_gate:
                    segs.append((p0, p1))
            u += L
        for a, b in segs:
            za, zb = ground(*a), ground(*b)
            _ds(m, "metal", (a[0], a[1], za), (b[0], b[1], zb),
                (b[0], b[1], zb + 2.2), (a[0], a[1], za + 2.2), "#6b7880")
            if lod == 0:
                n = max(1, int(math.dist(a, b) / 2.5))
                ang = math.degrees(math.atan2(b[1] - a[1], b[0] - a[0]))
                for i in range(n + 1):
                    t = i / n
                    x, y = a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t
                    m.box("metal_dark", (x, y, ground(x, y) + 1.1), (0.07, 0.07, 2.2), rot=ang, color="#4c5254")
                m.tube("metal_dark", [(a[0], a[1], za + 2.2), (b[0], b[1], zb + 2.2)], 0.03, sides=5, color="#4c5254")
        m.cover("w1490229510")


def place(cell):
    from ks import roads
    kgs = [b for b in D.in_cell("buildings", cell) if b["kind"] == "kindergarten"]
    if not kgs:
        return
    big = max(kgs, key=lambda b: b.poly().area)
    bp = big.poly()
    x0, y0, x1, y1 = bp.bounds
    r = rng(cell, "kg")
    hs = unary_union([b.poly().buffer(-0.3) for b in D.buildings])

    def ok(x, y):
        return not roads.in_lane(x, y, 0.4) and not hs.contains(Point(x, y))

    # benches and bins on the paved apron just south of the big wing
    cx = (x0 + x1) / 2
    for dx, kind in ((-6.0, "furniture/bench_flat"), (-2.5, "furniture/bench_flat"),
                     (2.0, "furniture/bin_steel"), (4.5, "furniture/bin_steel")):
        x, y = cx + dx, y0 - 3.0 + r.uniform(-0.5, 0.5)
        if ok(x, y):
            yield kind, x, y, ground(x, y) + 0.07, r.uniform(160, 200), 1.0
    # shrubs in the flower beds along the same face
    for i in range(6):
        x = x0 + 3 + i * (x1 - x0 - 6) / 5 + r.uniform(-0.6, 0.6)
        y = y0 - 2.2 + r.uniform(-0.3, 0.3)
        if ok(x, y):
            yield "trees/shrub", x, y, ground(x, y) + 0.07, r.uniform(0, 360), r.uniform(0.8, 1.3)
